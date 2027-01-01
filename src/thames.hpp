#pragma once
#include "scene.hpp"
namespace rr::thames {
// The asset uses old./new. for the two sets of dressing. Motion is local to the
// instanced root; the same sampled matrix drives depth, reflection and beauty.
enum Motion {
    Still,
    Lighter,
    Sail,
    Scull,
    Port,
    Starboard,
    Stroll,
    LeftFoot,
    RightFoot,
    LeftArm,
    RightArm,
    Hammer,
    Haul,
    WingL,
    WingR,
    Gull
};
inline void classify(Mesh &m) {
    std::string_view n = m.name;
    if (n.starts_with("old.") || n.starts_with("new.")) {
        m.era = n[0] == 'o' ? 0 : 1;
        n.remove_prefix(4);
    }
    constexpr std::string_view tags[] = {"boat.", "sail.", "skiff.", "port.",  "starboard.",
                                         "walk.", "legL.", "legR.",  "armL.",  "armR.",
                                         "maul.", "lift.", "wingL.", "wingR.", "bird."};
    for (int i = 0; i < int(std::size(tags)); ++i)
        if (n.starts_with(tags[i])) {
            m.motion = i + 1;
            break;
        }
}
inline mat4 animate(const mat4 &base, int action, float t) {
    const vec3 X(1, 0, 0), Y(0, 1, 0), Z(0, 0, 1);
    float seed = base[3].x * .53f + base[3].z * .286f;
    auto hinge = [](mat4 m, vec3 pivot, float rad, vec3 axis) {
        return glm::translate(glm::rotate(glm::translate(m, pivot), rad, axis), -pivot);
    };
    if (action <= Starboard) {
        float speed = action == Sail ? 1.73f : action == Lighter ? .69f : .93f;
        mat4 m = glm::translate(base, vec3((t - 8.7f) * speed, .039f * sinf(t * 2.4f + seed), 0));
        m = glm::rotate(glm::rotate(m, .019f * sinf(1.91f * t + seed), X),
                        .008f * cosf(1.64f * t + seed), Z);
        if (action == Port || action == Starboard) {
            float side = action == Port ? 1.f : -1.f, phase = t * 2.76f + seed;
            vec3 pivot(.34f, .59f, side * .87f);
            m = hinge(m, pivot, .45f * side * sinf(phase), Y);
            m = hinge(m, pivot, .14f * side * cosf(phase), X);
        }
        return m;
    }
    if (action <= RightArm) {
        float phase = 5.8f * t + seed;
        // Keep at least one boot on the roadway throughout the stride. The
        // support point is the lower of the heel and toe of either straight leg.
        float stride = .335f * sinf(phase);
        float rise = .86f * (cosf(stride) - 1.f) + .235f * std::abs(sinf(stride));
        mat4 m = glm::translate(base, vec3((t - 8.7f) * .99f, rise, 0));
        if (action == LeftFoot || action == RightFoot)
            return hinge(m, Y * .86f, action == LeftFoot ? stride : -stride, Z);
        if (action == LeftArm || action == RightArm)
            return hinge(m, Y * 1.38f, action == LeftArm ? -stride : stride, Z);
        return m;
    }
    if (action == Hammer)
        return hinge(base, Y * 1.41f, .36f * (1.f + cosf(3.34f * t + seed)), Z);
    if (action == Haul)
        return glm::translate(base, Y * (.75f + .72f * sinf(.51f * t + seed)));
    mat4 m = glm::translate(base, vec3(5.2f * (t - 8.7f), 1.05f * sinf(.79f * t + seed), 0));
    if (action != Gull)
        m = glm::rotate(m, (action == WingL ? 1.f : -1.f) * (.16f + .42f * sinf(t * 8.1f + seed)), X);
    return m;
}
inline int family(const string &name) {
    constexpr std::string_view names[] = {
        "Granite", "Ochre", "Vault", "OldVault", "Ashlar", "Timber", "Brick",  "Pane",  "Slate", "Iron",
        "Cloth",   "Hull",  "Dial",  "Canvas",   "Copper", "Coping", "Basalt", "Stone", "Stucco"};
    for (int i = 0; i < int(std::size(names)); ++i)
        if (name == names[i])
            return i + 1;
    return 0;
}
} // namespace rr::thames
