#include "image.hpp"
#include "runtime.hpp"
namespace rr {
namespace {
struct Rect {
    vec2 center, half;
    float gap(vec2 p) const { return glm::length(glm::max(glm::abs(p - center) - half, vec2(0))); }
};
struct Walk {
    vector<Rect> solid;
    float distance = 0;
    bool street;
    explicit Walk(bool paris = false) : street(paris) {
        if (street)
            return;
        auto spec = readJson(assets() / "canal-court.json");
        for (auto &b : spec["objects"])
            solid.push_back({{b["x"].get<float>(), b["z"].get<float>()},
                             {b["w"].get<float>() / 2, b["d"].get<float>() / 2}});
        for (float x : {-1.f, 1.f}) {
            solid.push_back({{x * 1.24f, -7.48f}, {.24f, .21f}});
            solid.push_back({{x * 1.51f, -7.29f}, {.12f, .16f}});
        }
    }
    float gap(vec2 pt, float angle) const {
        if (street) {
            float d = -pt.y;
            float east = .89f + .121f * d - .38f * glm::smoothstep(6.f, 10.f, d);
            return std::min({pt.x + 13.4f - .131f * d, east - pt.x, d + 6.f, 114.f - d});
        }
        float g = std::min({11.62f - std::abs(pt.x), pt.y + 11.7f, 7.91f - pt.y});
        for (auto &b : solid)
            g = std::min(g, b.gap(pt));
        vec2 q = pt - vec2(-.99f, -8);
        float a = glm::radians(angle);
        vec2 local(cosf(a) * q.x - sinf(a) * q.y, sinf(a) * q.x + cosf(a) * q.y);
        return std::min({g, Rect{{.99f, .066f}, {.99f, .066f}}.gap(local),
                         Rect{{1.7f, .18f}, {.06f, .057f}}.gap(local)});
    }
    bool move(Pose &p, vec2 direction, float dt) {
        if (glm::length(direction) < .001f)
            return false;
        float y = glm::radians(p.yaw);
        vec2 step = glm::normalize(vec2(cosf(y) * direction.x + sinf(y) * direction.y,
                                        sinf(y) * direction.x - cosf(y) * direction.y)) *
                    (1.5f * dt);
        vec2 start(p.eye.x, p.eye.z), pt = start;
        for (int axis = 0; axis < 2; axis++) {
            vec2 next = pt;
            next[axis] += step[axis];
            if (gap(next, p.angle) >= .25f)
                pt = next;
        }
        if (pt == start)
            return false;
        distance += glm::length(pt - start);
        p.eye.x = pt.x;
        p.eye.z = pt.y;
        p.eye.y = 1.65f + .012f * sinf(distance * 9.35f);
        return true;
    }
};
struct Rest {
    double last = 0;
    int samples = 0;
    void invalidate(Renderer &r, double t) {
        last = t;
        samples = 0;
        r.reset();
    }
    bool ready(double t) const { return t - last >= .2 && samples < 8; }
    bool draw(Renderer &r, const Pose &pose, double t, bool capture) {
        if (!ready(t))
            return false;
        if (r.w != r.device.w || r.h != r.device.h)
            r.resize(r.device.w, r.device.h, capture);
        Frame f{pose};
        f.capture = capture;
        f.planar = true;
        f.sample = ++samples;
        f.jitter = {radical(samples, 2) - .5f, radical(samples, 3) - .5f};
        r.render(f);
        return true;
    }
};
} // namespace
void viewer(Renderer &r, const Route &route, Pose p) {
    auto &d = r.device;
    auto &args = r.args;
    Walk walk(r.scene.paris || r.scene.thames);
    float rail = args.real("time", 0);
    Rest rest;
    Adaptive policy;
    bool adaptive = args.has("adaptive");
    bool replay = args.has("tour") || args.get("mode") == "replay", liveWater = args.has("live"),
         mouse = false, done = false, door = false, dirty = true, bookmark = false;
    double start = now(), previous = start, tourStart = start, clock = 0;
    float from = 0, to = 0, elapsed = 0;
    int frames = 0, drawn = 0, changes = 0;
    int limit = args.num("frames", 0);
    int w = d.w, h = d.h;
    double cpu = 0;
    Timer timer(adaptive && d.bits > 0);
    vector<Times> samples(2048);
    Fence queue[2];
    auto release = [&]() {
        SDL_SetWindowRelativeMouseMode(d.window, false);
        mouse = false;
    };
    const string title =
        r.scene.thames ? "London Bridge | R play/pause   •   W/S scrub   •   E change era   •   Click "
                         "to look   •   1–6 views   •   Space tide"
        : r.scene.paris
            ? "Paris | WASD walk   •   Click to look   •   R tour   •   1–6 views   •   Esc exit"
            : "Canal Court  |  WASD walk   •   Click to look   •   E door   •   R tour   •  "
              " 1–6 views   •   Space water   •   Esc exit";
    SDL_SetWindowTitle(d.window, title.c_str());
    std::cout << title << '\n' << std::flush;
    while (!done) {
        bool resized = false;
        SDL_Event event;
        while (SDL_PollEvent(&event)) {
            switch (event.type) {
            case SDL_EVENT_QUIT:
                done = true;
                break;
            case SDL_EVENT_WINDOW_PIXEL_SIZE_CHANGED:
            case SDL_EVENT_WINDOW_MINIMIZED:
            case SDL_EVENT_WINDOW_RESTORED:
                resized = true;
                break;
            case SDL_EVENT_WINDOW_EXPOSED:
                dirty = true;
                break;
            case SDL_EVENT_WINDOW_FOCUS_LOST:
                release();
                break;
            case SDL_EVENT_MOUSE_BUTTON_DOWN:
                mouse = SDL_SetWindowRelativeMouseMode(d.window, true);
                break;
            case SDL_EVENT_MOUSE_MOTION:
                if (mouse) {
                    p.yaw += event.motion.xrel * .118f;
                    p.pitch = std::clamp(p.pitch - event.motion.yrel * .118f, -88.f, 88.f);
                    replay = false;
                    dirty = true;
                }
                break;
            case SDL_EVENT_KEY_DOWN: {
                if (event.key.repeat)
                    break;
                auto key = event.key.key;
                if (key == SDLK_ESCAPE) {
                    if (mouse)
                        release();
                    else
                        done = true;
                }
                if (key == SDLK_F)
                    SDL_SetWindowFullscreen(d.window,
                                            !(SDL_GetWindowFlags(d.window) & SDL_WINDOW_FULLSCREEN));
                if (key == SDLK_R) {
                    replay = !replay;
                    door = false;
                    if (r.scene.thames && rail >= route.duration() - .001f)
                        rail = 0;
                    tourStart = now() - rail;
                }
                if (key == SDLK_SPACE && !r.scene.paris)
                    liveWater = !liveWater;
                if (key == SDLK_TAB)
                    r.debugView = (r.debugView + 1) % 10;
                if (key == SDLK_E && r.scene.thames) {
                    rail =
                        rail >= route.passSeconds ? rail - route.passSeconds : rail + route.passSeconds;
                    p = route.at(rail);
                    tourStart = now() - rail;
                } else if (key == SDLK_E && !r.scene.paris) {
                    from = p.angle;
                    to = p.angle > 45 ? 0 : 90;
                    door = true;
                    elapsed = 0;
                    replay = false;
                }
                if (key >= SDLK_1 && key <= SDLK_6) {
                    constexpr float t[] = {0, 10, 16, 19, 22, 30};
                    if (r.scene.thames) {
                        constexpr float river[] = {.1f, 4.35f, 8.45f, 12.8f, 20.4f, 34.6f};
                        rail = river[key - SDLK_1];
                        p = route.at(rail);
                    } else
                        p = route.at(t[key - SDLK_1]);
                    replay = door = false;
                    bookmark = true;
                }
                dirty = true;
                break;
            }
            default:
                break;
            }
        }
        if (done || (args.has("seconds") && now() - start >= args.real("seconds", 0)))
            break;
        if (resized) {
            d.resize();
            policy = {};
            if (d.w > 0 && d.h > 0 && (d.w != w || d.h != h)) {
                w = d.w;
                h = d.h;
                r.resize(w, h, false);
            }
            dirty = true;
        }
        if (d.w <= 0 || d.h <= 0) {
            SDL_WaitEventTimeout(nullptr, 200);
            previous = now();
            continue;
        }
        double tick = now(), delta = std::clamp(tick - previous, 0., .08);
        previous = tick;
        clock += delta;
        const bool *k = SDL_GetKeyboardState(nullptr);
        vec2 dir(int(k[SDL_SCANCODE_D]) - k[SDL_SCANCODE_A],
                 int(k[SDL_SCANCODE_W]) - k[SDL_SCANCODE_S]);
        if (dir != vec2(0))
            replay = false;
        const int rotateYaw = int(k[SDL_SCANCODE_RIGHT]) - int(k[SDL_SCANCODE_LEFT]);
        const int tilt = int(k[SDL_SCANCODE_UP]) - int(k[SDL_SCANCODE_DOWN]);
        if (rotateYaw || tilt) {
            replay = false;
            dirty = true;
            p.yaw += float(delta) * 75 * rotateYaw;
            p.pitch = std::clamp(p.pitch + float(delta) * 65 * tilt, -88.f, 88.f);
        }
        bool moving = false;
        if (r.scene.thames && !replay && (dir.x != 0 || dir.y != 0)) {
            // Advance or rewind along the surveyed camera rail, preserving the clearance tests.
            rail = std::clamp(rail + float(delta) * (dir.y + dir.x * .25f), 0.f, route.duration());
            p = route.at(rail);
            moving = true;
            clock = 0;
        }
        if (replay) {
            if (r.scene.thames)
                rail = std::min(float(tick - tourStart), route.duration());
            p = route.at(float(tick - tourStart));
            if (tick - tourStart >= route.duration()) {
                p = route.at(route.duration());
                replay = false;
            }
            moving = true;
            clock = 0;
        }
        constexpr float dt = 1.f / 120.f;
        while (clock >= dt) {
            clock -= dt;
            if (door) {
                elapsed += dt;
                float next = std::lerp(from, to, glm::smoothstep(0.f, 2.f, elapsed));
                if (walk.gap({p.eye.x, p.eye.z}, next) < .25f)
                    door = false;
                else
                    p.angle = next;
                if (elapsed >= 2)
                    door = false;
                moving = true;
            }
            if (!r.scene.thames && walk.move(p, dir, dt))
                moving = true;
        }
        if (liveWater || moving || dir != vec2(0) || rotateYaw || tilt) {
            if (r.scene.thames) {
                if (liveWater && !moving && !replay)
                    p.time = std::fmod(p.time + float(delta), route.passSeconds);
            } else if (!replay && !(moving && p.time == 30.f && !liveWater && dir == vec2(0)))
                p.time += float(delta);
            dirty = true;
        }
        bool liveView = liveWater && !moving && !replay && !rotateYaw && !tilt;
        if (dirty) {
            rest.invalidate(r, tick);
            if (bookmark && !liveWater) {
                rest.last = tick - .21;
                dirty = false;
            }
            bookmark = false;
        }
        if (!dirty && !rest.ready(tick)) {
            int delay =
                rest.samples == 8 ? 250 : std::clamp(int((rest.last + .2 - tick) * 1000 + 1), 1, 200);
            SDL_WaitEventTimeout(nullptr, delay);
            previous = now();
            continue;
        }
        queue[drawn % 2].wait();
        double active = now();
        if (dirty) {
            if (adaptive && !liveView) {
                int i = frames % 2048;
                if (i == 0 && frames)
                    timer.collect(samples);
                timer.begin(i, samples);
                if (frames >= 4 && policy.observe(samples[(frames - 4) % 2048].gpu, cpu)) {
                    changes++;
                    std::cout << "internal scale " << policy.scale() << '\n';
                }
                samples[i] = {};
            }
            float scale = liveView ? 1.f : policy.scale();
            int x = std::lround(w * scale), y = std::lround(h * scale);
            if (r.w != x || r.h != y)
                r.resize(x, y, false);
            Frame frame{p};
            frame.planar = liveView;
            r.render(frame, adaptive && !liveView ? &timer : nullptr);
            if (!liveView)
                frames++;
            dirty = false;
        } else {
            rest.draw(r, p, tick, false);
            policy = {};
        }
        queue[drawn % 2].put();
        cpu = (now() - active) * 1e3;
        d.flip();
        drawn++;
        if (limit && (drawn >= limit || rest.samples == 8))
            done = true;
    }
    for (auto &f : queue)
        f.wait();
    release();
    if (args.has("out"))
        report(args.get("out"), {{"drawn", drawn},
                                 {"interactive", frames},
                                 {"adaptations", changes},
                                 {"distance", walk.distance},
                                 {"angle", p.angle},
                                 {"yaw", p.yaw},
                                 {"pitch", p.pitch},
                                 {"eye", {p.eye.x, p.eye.y, p.eye.z}},
                                 {"samples", rest.samples},
                                 {"drawable", {w, h}}});
}
void checks(Renderer &r, const Route &route) {
    auto dir = fs::path(r.args.get("out", "runs/check"));
    json results;
    if (r.scene.thames) {
        std::vector<unsigned char> prev;
        for (float t : {.1f, 4.6f, 8.3f, 11.4f, 17.f, 17.57f, 26.f, 32.f}) {
            Frame f{route.at(t)};
            f.capture = true;
            r.reset();
            r.render(f);
            require(r.stats.mirror == 1, "river reflection missing");
            auto pix = r.pixels();
            require(prev != pix, "frozen river");
            prev = pix;
            r.reset();
            r.render(f);
            auto second = r.pixels();
            int maxDiff = 0, changed = 0;
            for (size_t i = 0; i < pix.size(); ++i) {
                int err = std::abs(int(pix[i]) - int(second[i]));
                maxDiff = std::max(maxDiff, err);
                changed += err > 0;
            }
            if (changed) {
                fs::create_directories(dir);
                writePng(dir / (std::to_string(t) + "-A.png"), r.w, r.h, pix.data());
                writePng(dir / (std::to_string(t) + "-B.png"), r.w, r.h, second.data());
            }
            results["diffs"].push_back({{"time", t}, {"max", maxDiff}, {"changed", changed}});
            if (changed)
                results["pass"] = false;
            results["times"].push_back(t);
        }
        results["peak_bytes"] = r.peakBytes;
        results["device"] = r.device.info["renderer"];
        if (!results.contains("pass"))
            results["pass"] = true;
        report(dir / "checks.json", results);
        require(results["pass"].get<bool>(), "non-repeatable river");
        return;
    }
    Walk walk(r.scene.paris);
    float clearance = 10;
    for (int i = 0; i <= 3600; i++) {
        auto p = route.at(i / 120.f);
        clearance = std::min(clearance, walk.gap({p.eye.x, p.eye.z}, p.angle) - .25f);
    }
    require(clearance > .4f, "walk collision");
    results["path_clearance_m"] = clearance;
    Pose q = route.at(0);
    if (r.scene.paris) {
        // Approach the east boundary, slide along it and stop at the end of
        // the navigable street. The free camera is still available to captures.
        for (int i = 0; i < 120; i++)
            walk.move(q, {1, 0}, 1.f / 120);
        require(q.eye.x > .60f && q.eye.x <= .641f, "east footway");
        for (int i = 0; i < 160; i++)
            walk.move(q, {1, 1}, 1.f / 120);
        require(q.eye.z < -1.3f, "east footway slide");
        q = route.at(0);
        for (int i = 0; i < 12000; i++)
            walk.move(q, {.131f, 1}, 1.f / 120);
        require(q.eye.z < -113.70f && q.eye.z >= -113.751f, "street boundary");
        results["stop_z_m"] = q.eye.z;
    } else {
        q.pitch = -88;
        for (int i = 0; i < 600; i++)
            walk.move(q, {0, 1}, 1.f / 120);
        require(q.eye.z >= 3.37f && q.eye.z < 3.39f, "rim");
        float z = q.eye.z;
        for (int i = 0; i < 100; i++)
            walk.move(q, {0, 1}, 1.f / 120);
        require(z == q.eye.z, "blocked walk");
        for (int i = 0; i < 120; i++)
            walk.move(q, {1, 0}, 1.f / 120);
        require(abs(q.eye.x - 1.5f) < .002, "strafe");
        q = route.at(16);
        for (int i = 0; i < 250; i++)
            walk.move(q, {0, 1}, 1.f / 120);
        require(q.eye.z >= -7.62f, "closed door");
        q.angle = 90;
        for (int i = 0; i < 200; i++)
            walk.move(q, {0, 1}, 1.f / 120);
        require(q.eye.z < -9.5f, "open door");
    }
    results["collision_checks"] = true;
    Adaptive policy;
    for (int i = 0; i < 600; i++)
        policy.observe(40., 9.);
    require(policy.tier == 0, "CPU bound");
    for (int i = 0; i < 240; i++)
        policy.observe(30, 2);
    require(policy.tier == 2, "adaptive drop");
    for (int i = 0; i < 480; i++)
        policy.observe(20, 2);
    require(policy.tier == 0, "adaptive return");
    results["adaptive_hysteresis"] = true;
    Rest rest;
    int idx = 0;
    bool pass = true;
    for (float t : {0.f, 10.f, 16.f, 19.f, 22.f, 30.f}) {
        string name(1, char('A' + idx++));
        auto pose = route.at(t);
        Frame f{pose};
        f.capture = true;
        r.render(f);
        auto walking = r.pixels();
        writePng(dir / (name + "-walk.png"), r.w, r.h, walking.data());
        if (idx == 1)
            r.resize(int(r.w * .8), int(r.h * .8), true);
        double start = now();
        rest.invalidate(r, start);
        int mirrors = 0;
        while (rest.samples < 8) {
            double time = now();
            if (!rest.draw(r, pose, time, true)) {
                SDL_WaitEventTimeout(nullptr, 3);
                SDL_PumpEvents();
                SDL_FlushEvents(SDL_EVENT_FIRST, SDL_EVENT_LAST);
            } else
                mirrors += r.stats.mirror;
        }
        Fence done;
        done.put();
        done.wait();
        double ms = (now() - start) * 1000;
        auto pixels = r.pixels();
        writePng(dir / (name + ".png"), r.w, r.h, pixels.data());
        require(r.w == r.device.w && r.h == r.device.h, "resize not restored");
        int idle = 0;
        double began = now();
        while (now() - began < 2.) {
            SDL_Event event;
            SDL_WaitEventTimeout(&event, 100);
            idle += rest.draw(r, pose, now(), true);
        }
        double idleTime = now() - began;
        rest.invalidate(r, now());
        Frame cut{route.at(t > 0 ? 0 : 19)};
        cut.capture = true;
        r.render(cut);
        auto changed = r.pixels();
        bool fresh = r.historyIndex == 0 && changed != pixels;
        r.reset();
        r.render(f);
        bool repeat = r.pixels() == walking;
        results[name] = {{"settle_ms", ms},    {"mirror_updates", mirrors}, {"idle_s", idleTime},
                         {"idle_draws", idle}, {"fresh_cut", fresh},        {"repeat", repeat},
                         {"samples", 8}};
        pass &= ms < 1000 && idle == 0 && fresh && repeat;
        report(dir / "checks.json", results);
    }
    checkGL("checks");
    results["pass"] = pass;
    report(dir / "checks.json", results);
    require(pass, "rest/wake gate missed");
}
} // namespace rr
