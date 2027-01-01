#include "runtime.hpp"
#include <numeric>
#include <sys/resource.h>
#include <sys/utsname.h>
namespace rr {
namespace {
struct Row {
    double start = 0, loop = 0, cpu = 0, wait = 0, swap = 0, interval = 0, scale = 1;
    Stats counts;
};
json distribution(vector<double> x) {
    if (x.empty())
        return nullptr;
    std::sort(x.begin(), x.end());
    auto rank = [&](double pct) { return x[size_t(ceil(x.size() * pct)) - 1]; };
    return {{"n", x.size()},    {"p50", rank(.50)},
            {"p95", rank(.95)}, {"p99", rank(.99)},
            {"max", x.back()},  {"mean", std::accumulate(x.begin(), x.end(), 0.) / x.size()}};
}
long rss() {
    rusage r{};
    getrusage(RUSAGE_SELF, &r);
    return r.ru_maxrss * 1024;
}
int sys(const char *path) {
    std::ifstream f(path);
    int i = -1;
    f >> i;
    return i;
}
json sensors() {
    return {{"cpu_mC", sys("/sys/class/thermal/thermal_zone1/temp")},
            {"AC", sys("/sys/class/power_supply/ACAD/online")},
            {"intel_MHz", sys("/sys/class/drm/card0/gt_act_freq_mhz")}};
}
void events(Device &d) {
    SDL_Event event;
    while (SDL_PollEvent(&event)) {
        if (event.type == SDL_EVENT_QUIT ||
            (event.type == SDL_EVENT_KEY_DOWN && event.key.key == SDLK_ESCAPE))
            throw std::runtime_error("benchmark cancelled");
        if (event.type == SDL_EVENT_WINDOW_MINIMIZED)
            throw std::runtime_error("benchmark minimized");
        if (event.type == SDL_EVENT_WINDOW_PIXEL_SIZE_CHANGED)
            require(event.window.data1 == d.w && event.window.data2 == d.h, "drawable changed");
    }
}
} // namespace
void benchmark(Renderer &r, const Route &route, const json &spec, double startup) {
    const auto &args = r.args;
    auto &d = r.device;
    auto dir = fs::path(args.get("out", "runs/bench"));
    fs::create_directories(dir);
    bool adaptive = args.has("adaptive"), paced = args.has("paced");
    string profile = args.get("profile", "uhd720");
    auto &target = spec.at("profiles").at(profile);
    int count = args.num("frames", spec.at("replay").at("frame_count")),
        runs = args.num("runs", paced ? 1 : 3);
    require(count >= 1 && count <= 36000 && runs > 0 && runs <= 100, "invalid run length");
    require(d.bits > 0, "timer unavailable");
    bool candidate = spec == readJson(root / "spec/targets.json") && string(RR_BUILD) == "Release" &&
                     profile == "uhd720" && !adaptive && !paced && count == 900 && d.w == 1280 &&
                     d.h == 720 && d.swap == 0 && r.scene.court && r.baked &&
                     d.info.at("renderer").get<string>().find("UHD Graphics 630") != string::npos;
    for (auto &[key, value] : args.opts)
        if (key != "profile" && key != "runs" && key != "out" && key != "spec" && key != "expect" &&
            key != "frames")
            candidate = false;
    utsname os{};
    uname(&os);
    json setup = {{"device", d.info},
                  {"os", os.release},
                  {"startup_s", startup},
                  {"programs", compileTimes},
                  {"options", args.opts},
                  {"capacity_candidate", candidate},
                  {"spec_sha256", hash(spec.dump())},
                  {"lock_sha256", hash(load(root / "spec/dependencies.json"))},
                  {"binary_sha256", hash(load("/proc/self/exe"))},
                  {"initial", sensors()},
                  {"memory", r.ledger()}};
    // A fixed study shot is a separate throughput diagnostic. It never qualifies
    // as a run of the walking capacity route.
    Pose fixedPose;
    const bool still = r.scene.riad || r.scene.paris;
    if (still) {
        require(!adaptive, "study benchmark uses fixed resolution");
        fixedPose = camera(route, r.scene, args, 0);
        setup["measurement"] = args.get("scene") + " fixed pose, one raster sample per frame";
        setup["camera"] = {fixedPose.eye.x, fixedPose.eye.y, fixedPose.eye.z, fixedPose.yaw,
                           fixedPose.pitch};
    }
    report(dir / "device.json", setup);
    std::cout << d.info["renderer"] << " | " << d.w << " x " << d.h << " | swap " << d.swap
              << " | warm-up + " << runs << " runs\n"
              << std::flush;
    const int warm = args.num("warmup", 900);
    require(warm >= 0 && warm <= 1800, "bad warmup");
    auto stage = now();
    json summaries = json::array();
    int compileCount = int(compileTimes.size());
    for (int rep = 0; rep <= runs; rep++) {
        int n = rep ? count : warm;
        if (!n)
            continue;
        vector<Times> times(n);
        vector<Row> rows(n);
        Timer timer(true);
        Fence gate[2];
        Adaptive policy;
        if (r.w != d.w || r.h != d.h)
            r.resize(d.w, d.h, false);
        r.reset();
        std::fill(r.coarse.begin(), r.coarse.end(), false);
        r.shadows(0);
        checkGL("begin run");
        Fence prepared;
        prepared.put();
        prepared.wait();
        auto initial = sensors();
        json shifts = json::array();
        double start = now(), lastSwap = 0;
        int acceptedIntervals = 0;
        for (int i = 0; i < n; i++) {
            auto &row = rows[i];
            row.start = now();
            if (i)
                rows[i - 1].loop = (row.start - rows[i - 1].start) * 1000;
            gate[i % 2].wait();
            double active = now();
            row.wait = (active - row.start) * 1e3;
            events(d);
            timer.begin(i, times);
            if (adaptive && i >= 4 && policy.observe(times[i - 4].gpu, rows[i - 4].cpu)) {
                shifts.push_back({{"frame", i}, {"scale", policy.scale()}});
                r.resize(int(std::lround(d.w * policy.scale())), int(std::lround(d.h * policy.scale())),
                         false);
            }
            row.scale = policy.scale();
            Frame frame{still ? fixedPose : route.at(float(i % 900) / 30.f)};
            frame.planar = args.has("planar");
            r.render(frame, &timer);
            row.counts = r.stats;
            gate[i % 2].put();
            glFlush();
            double end = now();
            row.cpu = (end - active) * 1e3;
            if (rep && paced) {
                double wait = start + double(i + 1) / 30. - now();
                if (wait > 0.)
                    SDL_DelayPrecise(Uint64(wait * 1e9));
            }
            double flip = now();
            d.flip();
            double returned = now();
            row.swap = 1e3 * (returned - flip);
            if (i) {
                row.interval = 1e3 * (returned - lastSwap);
                acceptedIntervals += std::abs(row.interval - 1000. / 30.) <= 2.;
            }
            lastSwap = returned;
        }
        auto submitted = now();
        for (auto &f : gate)
            f.wait();
        double end = now();
        rows.back().loop = 1000 * (submitted - rows.back().start);
        timer.collect(times);
        checkGL("end run");
        if (!rep) {
            setup["warmup_seconds"] = end - stage;
            setup["warmup_frames"] = n;
            report(dir / "device.json", setup);
            continue;
        }
        json j = {{"run", rep},
                  {"frames", n},
                  {"throughput_fps", n / (end - start)},
                  {"drain_ms", 1000 * (end - submitted)},
                  {"elapsed_s", end - start},
                  {"rss_bytes", rss()},
                  {"memory", r.ledger()},
                  {"start", initial},
                  {"end", sensors()},
                  {"changes", shifts},
                  {"compilations", int(compileTimes.size()) - compileCount},
                  {"pacing_fraction", n > 1 ? double(acceptedIntervals) / (n - 1) : 0.}};
        std::map<string, vector<double>> columns;
        std::ostringstream csv;
        csv << "frame,pose_s,start_s,loop_ms,active_ms,wait_ms,swap_ms,interval_ms,gpu_ms";
        for (auto &name : labels)
            csv << ',' << name << "_ms";
        csv << ",main_draws,main_triangles,draws,triangles,instances,masked_instances,culled,coarse,"
               "static_maps,dynamic_maps,mirrors,scale\n";
        csv << std::fixed << std::setprecision(6);
        int missing = 0;
        for (int i = 0; i < n; i++) {
            auto &t = times[i];
            auto &a = rows[i];
            auto &s = a.counts;
            csv << i << ',' << (still ? 0. : (i % 900) / 30.) << ',' << a.start - start << ',' << a.loop
                << ',' << a.cpu << ',' << a.wait << ',' << a.swap << ',' << a.interval << ',' << t.gpu;
            columns["loop"].push_back(a.loop);
            columns["cpu"].push_back(a.cpu);
            columns["wait"].push_back(a.wait);
            columns["swap"].push_back(a.swap);
            if (i)
                columns["interval"].push_back(a.interval);
            if (t.gpu > 0)
                columns["gpu"].push_back(t.gpu);
            else
                ++missing;
            for (int k = 0; k < Passes; k++) {
                csv << ',' << t.pass[k];
                if (t.gpu > 0)
                    columns[labels[k]].push_back(t.pass[k]);
            }
            csv << ',' << s.mainCalls << ',' << s.mainTris << ',' << s.calls << ',' << s.tris << ','
                << s.instances << ',' << s.masks << ',' << s.culled << ',' << s.coarse << ','
                << s.shadow << ',' << s.dynamic << ',' << s.mirror << ',' << a.scale << '\n';
            columns["draws"].push_back(s.calls);
            columns["triangles"].push_back(s.tris);
            columns["main_triangles"].push_back(s.mainTris);
            columns["main_draws"].push_back(s.mainCalls);
        }
        for (auto &kv : columns)
            j[kv.first] = distribution(kv.second);
        j["missing_gpu"] = missing;
        if (paced && n >= 3600) {
            auto &a = columns["loop"];
            j["first_minute"] = distribution({a.begin(), a.begin() + 1800});
            j["last_minute"] = distribution({a.end() - 1800, a.end()});
            j["p95_change"] =
                j["last_minute"]["p95"].get<double>() / j["first_minute"]["p95"].get<double>() - 1;
        }
        if (candidate) {
            auto &ms = target.at("frame_ms");
            j["capacity_pass"] =
                missing == 0 && j["throughput_fps"] >= 30. && j["loop"]["p95"] <= ms["p95"] &&
                j["loop"]["p99"] <= ms["p99"] && j["loop"]["max"] <= ms["max"] &&
                j["gpu"]["p95"] <= ms["gpu_p95"] && j["cpu"]["p95"] <= ms["cpu_active_p95"] &&
                r.peakBytes <= 320 * 1024 * 1024 && rss() <= 768 * 1024 * 1024 &&
                j["compilations"] == 0 && r.geometryTransfers == r.initialGeometryTransfers;
        }
        save(dir / ("frames-" + std::to_string(rep) + ".csv"), csv.str());
        summaries.push_back(j);
        report(dir / "summary.json", summaries);
        std::cout << rep << ": " << j["throughput_fps"] << " fps, p95 loop/cpu/gpu (ms) "
                  << j["loop"]["p95"] << " / " << j["cpu"]["p95"] << " / " << j["gpu"]["p95"]
                  << ", max " << j["loop"]["max"] << ", missing " << missing << ", cadence "
                  << j["pacing_fraction"] << "\n"
                  << std::flush;
    }
}
} // namespace rr
