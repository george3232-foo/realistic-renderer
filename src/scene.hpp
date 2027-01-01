#pragma once
#include "common.hpp"
namespace rr {
struct Vertex {
    vec3 p{}, n{};
    vec4 t{1, 0, 0, 1};
    vec2 uv{}, lm{-1};
    vec4 color{1};
};
struct Box {
    vec3 lo{1e20f}, hi{-1e20f};
    void add(vec3 p) {
        lo = glm::min(p, lo);
        hi = glm::max(p, hi);
    }
    void add(Box b) {
        add(b.lo);
        add(b.hi);
    }
    vec3 center() const { return (lo + hi) * .5f; }
    vec3 extent() const { return (hi - lo) * .5f; }
    Box transform(mat4 m) const {
        vec3 c = m * vec4(center(), 1), e = extent(),
             r = glm::abs(vec3(m[0])) * e.x + glm::abs(vec3(m[1])) * e.y + glm::abs(vec3(m[2])) * e.z;
        return {c - r, c + r};
    }
};
struct Mesh {
    string name;
    int material = 0, era = -1, motion = 0;
    Box bounds;
    vector<Vertex> vertices;
    vector<unsigned> indices, lod;
    float error = 0;
};
struct Image {
    int w, h;
    int s = 10497, t = 10497;
    bool srgb = false;
    vector<unsigned char> data;
};
struct Material {
    string name;
    vec4 base{1};
    vec3 emission{0};
    float rough = 1, metal = 1, cut = .5f, normalScale = 1, occStrength = 1;
    int mode = 0;
    bool two = false;
    std::array<int, 5> maps{-1, -1, -1, -1, -1};
};
struct Item {
    mat4 model;
    int mesh;
    Box bounds;
    bool door = false;
};
struct Scene {
    vector<Mesh> meshes;
    vector<Material> materials;
    vector<Image> images;
    vector<Item> items;
    Box bounds;
    string digest;
    size_t degenerate = 0;
    bool court = false, riad = false, paris = false, thames = false;
};
Scene loadScene(const fs::path &path);
struct Pose {
    vec3 eye{0, 1.65f, 6.5f};
    float yaw = 0, pitch = -6, time = 0, angle = 0, bank = 0;
    vec3 forward() const {
        float y = glm::radians(yaw), p = glm::radians(pitch);
        return {sin(y) * cos(p), sin(p), -cos(y) * cos(p)};
    }
};
inline mat4 doorMatrix(float angle) {
    vec3 hinge(-.99f, 0, -8);
    return glm::translate(
        glm::rotate(glm::translate(mat4(1), hinge), glm::radians(angle), vec3(0, 1, 0)), -hinge);
}
inline constexpr vec3 sun(.48f, .80f, .36f), solar(4, 3.7f, 3.3f), sky(.16f, .21f, .30f);
struct Route {
    vector<std::array<float, 5>> keys;
    // Flight samples are (seconds, x, y, z, yaw, pitch, bank). Each pass has
    // its own table, so a shutter sample never interpolates across the cut.
    using Flight = vector<std::array<float, 7>>;
    vector<Flight> passes;
    float passSeconds = 0;
    float duration() const { return passes.empty() ? keys.back()[0] : passSeconds * passes.size(); }
    explicit Route(const json &spec) {
        const auto &rp = spec.at("replay");
        if (rp.contains("flights")) {
            passes = rp.at("flights").get<vector<Flight>>();
            passSeconds = rp.at("pass_seconds").get<float>();
            require(passes.size() == 2 && passSeconds > 0, "two river passes");
            for (auto &flight : passes) {
                require(flight.size() > 1 && flight.front()[0] == 0 &&
                            flight.back()[0] >= passSeconds - .00001f,
                        "flight length");
                for (size_t i = 1; i < flight.size(); i++)
                    require(flight[i][0] > flight[i - 1][0], "flight order");
            }
            return;
        }
        keys = rp.at("keyframes").get<decltype(keys)>();
        require(keys.size() >= 2, "replay keys");
        for (size_t i = 1; i < keys.size(); i++)
            require(keys[i][0] > keys[i - 1][0], "replay order");
    }
    Pose at(float t) const {
        if (!passes.empty()) {
            int era = t >= passSeconds - 1.f / 60.f;
            t = std::clamp(t - era * passSeconds, 0.f, passSeconds);
            auto &path = passes[era];
            auto it = std::lower_bound(path.begin() + 1, path.end() - 1, t,
                                       [](const auto &key, float target) { return key[0] < target; });
            const auto &a = *(it - 1), &b = *it;
            float u = (t - a[0]) / (b[0] - a[0]);
            auto lerp = [&](int k) { return std::lerp(a[k], b[k], u); };
            return {{lerp(1), lerp(2), lerp(3)}, lerp(4), lerp(5), t, float(era), lerp(6)};
        }
        t = std::clamp(t, keys.front()[0], keys.back()[0]);
        size_t i = 1;
        while (keys[i][0] < t)
            i++;
        auto &a = keys[i - 1];
        auto &b = keys[i];
        float u = (t - a[0]) / (b[0] - a[0]);
        auto lerp = [&](int k) { return std::lerp(a[k], b[k], u); };
        return {{lerp(1), 1.65f, lerp(2)}, lerp(3), lerp(4), t, 90 * glm::smoothstep(16.f, 18.f, t)};
    }
};
inline fs::path assets() {
    return root / "assets/generated";
}
inline fs::path scenePath(const Args &a) {
    auto s = a.get("scene", "canal-court");
    if (s == "thames" || s == "paris" || s == "riad" || s == "canal-court" || s == "chart" ||
        s == "cards" || s == "pole")
        return assets() / (s + ".glb");
    if (s.ends_with(".glb"))
        return s;
    return root / "assets/fixtures" / s / (s + ".glb");
}
inline Pose camera(const Route &route, const Scene &scene, const Args &a, float time) {
    Pose p = route.at(time);
    if (scene.paris)
        p.angle = 0;
    if (!scene.court && !scene.paris && !scene.thames) {
        auto e = scene.bounds.extent();
        p.eye = scene.bounds.center() + vec3(0, 0, e.z + std::max(e.x * .65f, e.y) * 2.2f);
        p.yaw = p.pitch = 0;
    }
    if (scene.riad)
        p = {{-.131f, 9.06f, 2.43f}, 0, -56.44f};
    auto name = a.get("pose");
    if (name == "pool")
        p = {{0, .4f, 3.6f}, 0, 5};
    if (name == "edge")
        p = {{.9f, .5f, 3.42f}, 0, -55};
    if (name == "hinge")
        p = {{-.59f, 1.5f, -7.25f}, -22, -45, 17, 45};
    if (name == "inside")
        p = {{0, 1.6f, -11}, 180, 6, 19, 90};
    if (name == "soffit")
        p = {{0, 1.6f, -6.4f}, -155, 47, 19, 90};
    if (name == "west")
        p = {{-7, 1.65f, 1}, 70, 4};
    p.eye.x = a.real("x", p.eye.x);
    p.eye.y = a.real("y", p.eye.y);
    p.eye.z = a.real("z", p.eye.z);
    p.yaw = a.real("yaw", p.yaw);
    p.pitch = a.real("pitch", p.pitch);
    p.angle = a.real("angle", p.angle);
    return p;
}
} // namespace rr
