#include "image.hpp"
#include "runtime.hpp"
namespace rr {
void run(const Args &args) {
    double start = now();
    auto spec = readJson(args.get("spec", (root / "spec/targets.json").string()));
    bool bench = args.cmd == "bench", view = args.cmd == "view";
    if (bench)
        require(args.get("scene", "canal-court") == "canal-court" || args.get("scene") == "riad" ||
                    args.get("scene") == "paris",
                "bench requires canal-court, riad or paris");
    auto profile = spec.at("profiles").at(args.get("profile", "uhd720"));
    int w = args.num("width", profile["output_px"][0]), h = args.num("height", profile["output_px"][1]);
    require(w > 0 && h > 0 && w <= 8192 && h <= 8192, "invalid size");
    if (bench)
        require(profile.contains("expected_renderer_contains"),
                "benchmark profile has no verified hardware target");
    Video init;
    Device d(w, h, view || (bench && !args.has("hidden")), view ? 1 : 0, !view);
    if (bench)
        d.verify(profile.at("expected_renderer_contains").get<string>());
    d.verify(args.get("expect"));
    auto scene = loadScene(scenePath(args));
    Route route(scene.thames  ? readJson(root / "spec/thames.json")
                : scene.paris ? readJson(root / "spec/paris.json")
                              : spec);
    if (args.has("dense-trees") && scene.court) {
        // Diagnostic geometry comparator: three extra angled layers of the same leaf asset per tree.
        size_t count = scene.items.size();
        for (size_t j = 0; j < count; j++) {
            auto source = scene.items[j];
            auto &mesh = scene.meshes[source.mesh];
            if (mesh.name != "crown_green")
                continue;
            for (int k = 1; k <= 3; k++) {
                auto tr = glm::rotate(source.model, glm::radians(15.f * k), vec3(0, 1, 0));
                auto m = glm::rotate(tr, glm::radians((k - 2) * 8.f), vec3(1, 0, 0));
                scene.items.push_back({m, source.mesh, mesh.bounds.transform(m), false});
            }
        }
    }
    {
        Renderer r(d, scene, args);
        double startup = now() - start;
        auto p = camera(route, scene, args, args.real("time", 0));
        auto base = args.get("out", "runs/frame");
        if (args.cmd == "capture") {
            int n = args.num("spp", 1);
            require(n > 0 && n <= 256, "spp 1..256");
            const float radius = args.real("aperture", 0), focus = args.real("focus", 6.f);
            require(radius >= 0 && radius <= .2f && focus > .1f && focus <= 180,
                    "invalid capture lens");
            Stats sum{};
            int captureDraws = 0;
            double first = now();
            for (int i = 1; i <= n; i++) {
                Frame f{p};
                f.capture = true;
                f.planar = args.has("planar");
                if (n > 1) {
                    f.sample = i;
                    if (radius > 0) {
                        float phase = 6.2831853f * radical(i + 629, 5);
                        f.lens = radius * sqrtf((i - .5f) / n) * vec2(cosf(phase), sinf(phase));
                        f.focus = focus;
                    }
                    f.jitter = {radical(i, 2) - .5f, radical(i, 3) - .5f};
                }
                r.render(f);
                captureDraws += r.stats.calls;
                if (i == 1)
                    sum = r.stats;
            }
            auto pixels = r.pixels();
            double end = now();
            writePng(base + ".png", r.w, r.h, pixels.data());
            if (args.has("exr"))
                writeExr(base + ".exr", r.w, r.h, r.radiance().data());
            json j = r.ledger();
            j.update({{"device", d.info.at("renderer")},
                      {"version", d.info.at("version")},
                      {"startup_s", startup},
                      {"samples", n},
                      {"capture_draws_total", captureDraws},
                      {"render_read_s", end - first},
                      {"main_draws", sum.mainCalls},
                      {"main_tris", sum.mainTris},
                      {"all_draws", sum.calls},
                      {"all_tris", sum.tris},
                      {"mirror", sum.mirror},
                      {"static_maps", sum.shadow},
                      {"dynamic_map", sum.dynamic},
                      {"coarse", sum.coarse},
                      {"pose", {p.eye.x, p.eye.y, p.eye.z, p.yaw, p.pitch, p.time, p.angle}},
                      {"options", args.opts}});
            if (scene.thames)
                j["bank"] = p.bank;
            report(base + ".json", j);
            std::cout << base << "  " << sum.mainCalls << " draws, " << sum.mainTris << " triangles, "
                      << j["device"] << "\n";
        } else if (args.cmd == "stream")
            r.streamTrial(route, args.get("out", "runs/stream"));
        else if (args.cmd == "film")
            film(r, route);
        else if (bench)
            benchmark(r, route, spec, startup);
        else if (view)
            viewer(r, route, p);
        else if (args.cmd == "check")
            checks(r, route);
        else
            throw std::runtime_error("unknown command: " + args.cmd);
        checkGL("output");
    }
    require(live == 0, "leaked GPU resources");
    checkGL("shutdown");
}
} // namespace rr
