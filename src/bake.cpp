#include "image.hpp"
#include "scene.hpp"
#include <atomic>
#include <cstring>
#include <thread>
namespace rr {
namespace {
constexpr float pi = 3.14159265f;
struct Triangle {
    vec3 p, e, f, n, base;
    vec2 uv, du, dv, lm, ls, lt;
    int tex, mode;
    bool water;
    vec3 center() const { return p + (e + f) * (1.f / 3); }
};
struct Node {
    Box box;
    int left = 0, right = 0, first = 0, count = 0;
};
struct Hit {
    float dist = 200, u = 0, v = 0;
    const Triangle *face = nullptr;
};
struct Rng {
    unsigned seed;
    float operator()() {
        seed ^= seed << 13;
        seed ^= seed >> 17;
        seed ^= seed << 5;
        return (seed & 0xffffff) * (1.f / 16777216);
    }
};
vec3 cosine(vec3 n, float a, float u) {
    vec3 t = glm::normalize(glm::cross(n, std::abs(n.y) > .86f ? vec3(1, 0, 0) : vec3(0, 1, 0)));
    float phi = 2 * pi * a;
    return n * sqrtf(1 - u) + sqrtf(u) * (t * cosf(phi) + glm::cross(n, t) * sinf(phi));
}
struct World {
    const Scene &sc;
    vector<Triangle> tris;
    vector<Node> nodes;
    World(const Scene &s, bool reference = false, float angle = 0) : sc(s) {
        for (auto &inst : s.items) {
            const auto &mesh = s.meshes[inst.mesh];
            const auto &m = s.materials[mesh.material];
            bool water = m.name == "water";
            if (!reference && (water || inst.door))
                continue;
            mat4 world = (inst.door ? doorMatrix(angle) : mat4(1)) * inst.model;
            for (size_t k = 0; k < mesh.indices.size(); k += 3) {
                auto vert = [&](int i) -> const Vertex & { return mesh.vertices[mesh.indices[k + i]]; };
                auto &a = vert(0);
                auto &b = vert(1);
                auto &c = vert(2);
                vec3 p = world * vec4(a.p, 1), e = mat3(world) * (b.p - a.p),
                     f = mat3(world) * (c.p - a.p);
                tris.push_back({p, e, f, glm::normalize(glm::cross(e, f)), vec3(m.base) * vec3(a.color),
                                a.uv, b.uv - a.uv, c.uv - a.uv, a.lm, b.lm - a.lm, c.lm - a.lm,
                                m.maps[0], m.mode, water});
            }
        }
        require(!tris.empty(), "no surfaces");
        build(0, int(tris.size()));
    }
    int build(int begin, int end) {
        int id = int(nodes.size());
        nodes.emplace_back();
        Node n;
        Box centers;
        for (int i = begin; i < end; i++) {
            auto &t = tris[i];
            n.box.add(t.p);
            n.box.add(t.p + t.e);
            n.box.add(t.p + t.f);
            centers.add(t.center());
        }
        n.box.lo -= .0001f;
        n.box.hi += .0001f;
        if (end - begin <= 5) {
            n.first = begin;
            n.count = end - begin;
        } else {
            vec3 d = centers.extent();
            int ax = d.y > d.x ? 1 : 0;
            if (d.z > d[ax])
                ax = 2;
            int mid = (begin + end) / 2;
            std::nth_element(tris.begin() + begin, tris.begin() + mid, tris.begin() + end,
                             [&](auto &a, auto &b) { return a.center()[ax] < b.center()[ax]; });
            n.left = build(begin, mid);
            n.right = build(mid, end);
        }
        nodes[id] = n;
        return id;
    }
    const unsigned char *lookup(const Triangle &t, float u, float v) const {
        auto &m = sc.images[t.tex];
        auto f = glm::fract(t.uv + t.du * u + t.dv * v);
        int x = std::clamp(int(f.x * m.w), 0, m.w - 1), y = std::clamp(int(f.y * m.h), 0, m.h - 1);
        return &m.data[4 * (x + y * m.w)];
    }
    Hit ray(vec3 eye, vec3 dir, bool any = false, bool skipWater = false, float limit = 200.f) const {
        vec3 inv = 1.f / dir;
        int stack[64]{}, top = 1;
        Hit hit;
        hit.dist = limit;
        while (top) {
            auto &node = nodes[stack[--top]];
            vec3 a = (node.box.lo - eye) * inv, b = (node.box.hi - eye) * inv, lo = glm::min(a, b),
                 hi = glm::max(a, b);
            if (std::max({lo.x, lo.y, lo.z, 0.f}) > std::min({hi.x, hi.y, hi.z, hit.dist}))
                continue;
            if (!node.count) {
                stack[top++] = node.left;
                stack[top++] = node.right;
                continue;
            }
            for (int i = node.first; i < node.first + node.count; i++) {
                auto &t = tris[i];
                if (skipWater && t.water)
                    continue;
                vec3 p = glm::cross(dir, t.f);
                float det = glm::dot(p, t.e);
                if (fabsf(det) < 1e-10f)
                    continue;
                vec3 q = eye - t.p;
                float u = glm::dot(q, p) / det;
                if (u < 0 || u > 1)
                    continue;
                vec3 r = glm::cross(q, t.e);
                float v = glm::dot(dir, r) / det;
                if (v < 0 || u + v > 1)
                    continue;
                float d = glm::dot(t.f, r) / det;
                if (d < .0002f || d >= hit.dist)
                    continue;
                if (t.mode == 1 && t.tex >= 0 && lookup(t, u, v)[3] < 112)
                    continue;
                hit = {d, u, v, &t};
                if (any)
                    return hit;
            }
        }
        return hit;
    }
    vec3 albedo(Hit h) const {
        auto &t = *h.face;
        if (t.tex < 0)
            return t.base;
        auto *tex = lookup(t, h.u, h.v);
        vec3 c = vec3(tex[0], tex[1], tex[2]) / 255.f;
        return t.base * c * c;
    }
    // Cosine-weighted path sampling: returns outgoing radiance for a unit-albedo receiver.
    vec3 incoming(vec3 p, vec3 d, Rng &rng, int depth) const {
        vec3 gain(1), sum(0);
        for (int i = 0; i < depth; i++) {
            auto h = ray(p, d, false, true);
            if (!h.face)
                return sum + gain * sky;
            auto &t = *h.face;
            vec3 n = glm::dot(t.n, d) < 0 ? t.n : -t.n;
            p += d * h.dist + n * .001f;
            float nl = glm::dot(n, sun);
            gain *= albedo(h);
            if (nl > 0 && !ray(p, sun, true, true).face)
                sum += gain * solar * (nl / pi);
            d = cosine(n, rng(), rng());
        }
        return sum + gain * sky * .35f;
    }
    vec3 irradiance(vec3 p, vec3 n, int samples, unsigned seed, int depth = 1) const {
        Rng r{seed | 1u};
        float offset = r();
        vec3 value(0);
        for (int i = 0; i < samples; ++i)
            value += incoming(p + n * .0012f, cosine(n, offset + i * .61803399f, (i + r()) / samples),
                              r, depth);
        return value / float(samples);
    }
    // Directional radiance through the open roof. A bright zenith and soft side
    // light; the aperture geometry and the BVH determine visibility at each point.
    static float skyWeight(vec3 d) {
        float zenith = std::max(d.y, 0.f);
        float y2 = zenith * zenith, y6 = y2 * y2 * y2;
        return (.71f + .26f * d.x + .088f * d.z + .073f * zenith) + 1.92f * y6 * y6 * y6 * y6;
    }
    float opening(vec3 p, vec3 n, int samples, unsigned seed) const {
        constexpr vec3 centre(0.f, 7.68f, -.06f);
        constexpr float area = 4.08f * 4.28f;
        Rng rng{seed | 1u};
        vec3 origin = p + n * .0016f;
        float spin = rng(), total = 0;
        for (int i = 0; i < samples; ++i) {
            float a = (i + rng()) / samples, b = glm::fract(i * .618033989f + spin);
            // Cosine sampling near the lip bounds variance as distance tends to zero.
            if (p.y > 5.46f) {
                vec3 d = cosine(n, b, a);
                if (d.y > 0.f && !ray(origin, d, true).face)
                    total += skyWeight(d);
            } else {
                vec3 delta = centre + vec3((b - .5f) * 4.08f, 0, (a - .5f) * 4.28f) - origin;
                float r2 = glm::dot(delta, delta), proj = glm::dot(n, delta) * delta.y;
                if (proj > 0) {
                    vec3 d = delta * glm::inversesqrt(r2);
                    if (!ray(origin, d, true).face)
                        total += skyWeight(d) * area * proj / (pi * r2 * r2);
                }
            }
        }
        return total / float(samples);
    }
    // Lambertian patch transport. A cosine sample is weighted by the previous
    // irradiance field at its first actual surface hit, including textured albedo.
    // The last gather also estimates near-field contact visibility.
    vec3 gather(vec3 p, vec3 n, int samples, unsigned seed, const vector<vec3> &field,
                const vector<float> &patchSky, const vector<float> &texelSky, bool finish) const {
        Rng rng{seed | 1u};
        float spin = rng();
        vec3 sum(0);
        float access = 0;
        for (int i = 0; i < samples; i++) {
            auto d = cosine(n, spin + i * .618033989f, (i + rng()) / samples);
            auto h = ray(p + n * .0017f, d);
            if (!h.face) {
                access += 1;
                continue;
            }
            access += 1.f - expf(-h.dist * 4.5f);
            const auto &t = *h.face;
            if (glm::dot(t.n, d) > .00001f)
                continue;
            size_t id = h.face - tris.data();
            float direct = patchSky[id];
            if (t.lm.x >= 0.f) {
                auto l = (t.lm + h.u * t.ls + h.v * t.lt) * 2048.f;
                float q = texelSky[int(l.x) + 2048 * int(l.y)];
                if (q >= 0)
                    direct = q;
            }
            sum += albedo(h) * (vec3(direct) + field[id]);
        }
        sum /= float(samples);
        if (finish) {
            // A low residual for orders above three. Recesses receive less.
            float near = glm::clamp(access / float(samples), 0.f, 1.f);
            sum += vec3(.021f, .017f, .015f) * near * near;
        }
        return sum;
    }
    float visibility(vec3 p, vec3 n, int count) const {
        float v = 0, w = 0;
        for (int i = 0; i < count; i++) {
            float y = (i + .5f) / count, a = i * 2.399963f, r = sqrtf(1 - y * y);
            vec3 d(cosf(a) * r, y, sinf(a) * r);
            float weight = std::max(0.f, glm::dot(n, d));
            w += weight;
            if (weight > 0 && !ray(p + n * .0015f, d, true, true).face)
                v += weight;
        }
        return w == 0 ? 0 : v / w;
    }
    vec3 trace(vec3 p, vec3 d, Rng &rng, bool mirror = false) const {
        auto h = ray(p, d, false, mirror);
        if (!h.face)
            return sky * glm::mix(2.9f, 1.4f, std::max(d.y, 0.f));
        auto &t = *h.face;
        vec3 n = glm::dot(t.n, d) < 0 ? t.n : -t.n;
        p += d * h.dist + n * .001f;
        if (t.water && !mirror) {
            float f = .02037f + .97963f * powf(1 + glm::dot(n, d), 5);
            return glm::mix(vec3(.017, .212, .203), trace(p, glm::reflect(d, n), rng, true), f);
        }
        vec3 rgb = albedo(h), light = incoming(p, cosine(n, rng(), rng()), rng, 3);
        float nl = glm::dot(n, sun);
        if (nl > 0 && !ray(p, sun, true, true).face)
            light += solar * (nl / pi);
        return rgb * light;
    }
};
template <class F> void parallel(int n, F fn) {
    std::atomic_int job = 0;
    std::vector<std::jthread> threads;
    for (int i = 0; i < 4; i++)
        threads.emplace_back([&] {
            for (int j; (j = job++) < n;)
                fn(j);
        });
}
struct Point {
    vec3 p, n;
};
struct Packed {
    uint16_t r, g, b;
};
Packed pack(vec3 v) {
    auto f = [](float x) { return uint16_t(std::clamp(x * 16384.f + .5f, 0.f, 65535.f)); };
    return {f(v.r), f(v.g), f(v.b)};
}
struct RiadSample {
    uint16_t direct, r, g, b;
    RiadSample() = default;
    RiadSample(float skyLight, vec3 bounced) {
        auto value = pack(bounced);
        direct = pack(vec3(skyLight)).r;
        r = value.r;
        g = value.g;
        b = value.b;
    }
};
static_assert(sizeof(RiadSample) == 8);
// Local visibility of the overcast dome on architecture and fittings.
void cookParis(const World &world, const vector<Point> &atlas, int coverage, int spp, double start) {
    const Scene &sc = world.sc;
    // For each instanced fitting sample one representative mounting and reuse
    // its occlusion; all instances cast shadows into the surrounding atlas.
    vector<mat4> placement(sc.meshes.size());
    for (const Item &item : sc.items)
        placement[item.mesh] = item.model;
    vector<Point> vertices;
    vector<int> ids;
    for (size_t i = 0; i < sc.meshes.size(); ++i) {
        const auto &mesh = sc.meshes[i];
        const auto &material = sc.materials[mesh.material];
        bool receive = !material.mode && !mesh.name.starts_with("Eiffel") && material.name != "Glass" &&
                       material.name != "Bark";
        const mat4 &m = placement[i];
        mat3 n = glm::transpose(glm::inverse(mat3(m)));
        for (const auto &v : mesh.vertices) {
            if (receive && v.lm.x < 0)
                ids.push_back(int(vertices.size()));
            vertices.push_back({m * vec4(v.p, 1), glm::normalize(n * v.n)});
        }
    }
    auto integrate = [&](const Point &pt, int k, int rays) {
        const auto &[p, n] = pt;
        Rng rng{(unsigned(k) * 2654435761u) | 1u};
        float phase = rng(), lit = 0, weight = 0;
        for (int i = 0; i < rays; ++i) {
            vec3 d = cosine(n, phase + i * .61803399f, (i + rng()) / rays);
            float w = .23f + std::max(0.f, d.y);
            auto h = world.ray(p + .006f * n, d, false, false, 6.f);
            float open = h.face ? 1.f - expf(-h.dist * .7f) : 1.f;
            lit += w * open;
            weight += w;
        }
        return lit / weight;
    };
    constexpr int side = 2048, plane = side * side;
    vector<float> samples(plane, -1.f);
    parallel(side, [&](int y) {
        for (int x = 0; x < side; ++x) {
            int k = x + y * side;
            if (glm::dot(atlas[k].n, atlas[k].n) > .5f)
                samples[k] = integrate(atlas[k], k, spp);
        }
    });
    auto byte = [](float value) {
        return char(static_cast<unsigned char>(std::clamp(value, 0.f, 1.f) * 255.f + .5f));
    };
    string values(plane + vertices.size(), char(255));
    // Small cross-bilateral gather inside each island. Fill the border for
    // bilinear fetches from UVs exactly at the outer edges of each chart.
    parallel(side - 2, [&](int row) {
        for (int x = 1; x < side - 1; ++x) {
            int k = (row + 1) * side + x;
            if (samples[k] < 0)
                continue;
            float sum = 0, wt = 0;
            for (int j = -1; j <= 1; ++j)
                for (int i = -1; i <= 1; ++i) {
                    int v = k + i + j * side;
                    if (samples[v] < 0)
                        continue;
                    float weight = (2 - abs(i)) * (2 - abs(j));
                    sum += weight * samples[v];
                    wt += weight;
                }
            values[k] = byte(sum / wt);
        }
    });
    for (int k = side + 1; k < plane - side - 1; ++k) {
        if (samples[k] < 0)
            continue;
        for (int i = -1; i <= 1; ++i)
            for (int j = -1; j <= 1; ++j) {
                int v = k + i + j * side;
                if (samples[v] < 0)
                    values[v] = values[k];
            }
    }
    parallel(int(ids.size()), [&](int i) {
        int k = ids[i];
        values[plane + k] = byte(integrate(vertices[k], k, std::min(spp, 24)));
    });
    save(assets() / "paris.light.bin", values);
    json meta = {{"schema", 2},
                 {"atlas", 2048},
                 {"coverage", coverage},
                 {"source", sc.digest},
                 {"light_sha256", hash(values)},
                 {"method", "cosine-weighted overcast access, 6 m local radius, atlas + vertex R8"},
                 {"vertices", vertices.size()},
                 {"receivers", ids.size()},
                 {"vertex_samples", std::min(spp, 24)},
                 {"samples", spp},
                 {"triangles", world.tris.size()},
                 {"seconds", now() - start}};
    report(assets() / "paris.bake.json", meta);
    std::cout << meta.dump(2) << '\n';
}
void cookRiad(const World &world, const vector<Point> &atlas, int spp, int coverage, double start) {
    constexpr int A = 2048;
    auto &sc = world.sc;
    require(sc.items.size() == sc.meshes.size(), "riad requires unique meshes");
    for (auto &item : sc.items)
        require(item.model == mat4(1), "riad needs applied world transforms");
    vector<const Vertex *> verts;
    for (auto &mesh : sc.meshes)
        for (auto &v : mesh.vertices)
            verts.push_back(&v);
    int nv = int(verts.size()), nt = int(world.tris.size());
    const int patchRays = std::clamp(spp, 8, 40), vertexRays = std::clamp(spp, 8, 64);
    const int gatherRays = std::clamp(spp / 2, 6, 32);
    vector<float> skyAtlas(A * A, -1.f), skyTri(nt);
    parallel(nt, [&](int i) {
        auto &t = world.tris[i];
        skyTri[i] = world.opening(t.center(), t.n, patchRays, i * 2654435761u);
    });
    parallel(A, [&](int y) {
        for (int k = y * A; k < (y + 1) * A; k++) {
            auto &p = atlas[k];
            if (glm::dot(p.n, p.n) > .5f)
                skyAtlas[k] = world.opening(p.p, p.n, spp, k * 2654435761u);
        }
    });
    vector<vec3> field(nt, vec3(0)), next(nt);
    for (int pass = 0; pass < 2; ++pass) {
        parallel(nt, [&](int i) {
            auto &t = world.tris[i];
            next[i] = world.gather(t.center(), t.n, patchRays, i * 2654435761u + pass * 77, field,
                                   skyTri, skyAtlas, false);
        });
        field.swap(next);
    }
    vector<vec3> indirect(A * A);
    parallel(A, [&](int y) {
        for (int k = y * A; k < (y + 1) * A; k++)
            if (skyAtlas[k] >= 0)
                indirect[k] = world.gather(atlas[k].p, atlas[k].n, gatherRays, k * 974711u, field,
                                           skyTri, skyAtlas, true);
    });
    vector<RiadSample> out(A * A + nv);
    parallel(A - 6, [&](int y) {
        for (int x = 3; x < A - 3; x++) {
            int k = x + (y + 3) * A;
            if (skyAtlas[k] < 0)
                continue;
            float s = 0, wt = 0;
            vec3 q(0);
            for (int j = -2; j <= 2; j++)
                for (int i = -2; i <= 2; i++) {
                    int v = k + j * A + i;
                    if (skyAtlas[v] < 0 || glm::dot(atlas[v].n, atlas[k].n) < .99f)
                        continue;
                    float w = (3 - abs(i)) * (3 - abs(j));
                    s += w * skyAtlas[v];
                    q += w * indirect[v];
                    wt += w;
                }
            out[k] = RiadSample(s / wt, q / wt);
        }
    });
    // Nearest valid texel extension across each chart's 3-pixel guard band.
    vector<int> dist(A * A, 999);
    for (int k = 3 * A + 3; k < A * (A - 3) - 3; k++)
        if (skyAtlas[k] >= 0) {
            for (int j = -3; j <= 3; j++)
                for (int i = -3; i <= 3; i++) {
                    int v = k + j * A + i, d2 = i * i + j * j;
                    if (skyAtlas[v] < 0 && d2 < dist[v]) {
                        out[v] = out[k];
                        dist[v] = d2;
                    }
                }
        }
    parallel(nv, [&](int i) {
        auto &v = *verts[i];
        if (v.lm.x >= 0)
            return;
        // Share the sample rotation at duplicated positions to avoid split-vertex seams.
        unsigned seed = unsigned((v.p.x + 8) * 997) * 15031u + unsigned((v.p.y + 2) * 991) * 33871u +
                        unsigned((v.p.z + 8) * 967) * 40177u;
        float f = world.opening(v.p, v.n, vertexRays, seed);
        vec3 bounced = world.gather(v.p, v.n, vertexRays, seed + 1559, field, skyTri, skyAtlas, true);
        out[A * A + i] = RiadSample(f, bounced);
    });
    string payload((char *)out.data(), out.size() * sizeof(RiadSample));
    save(assets() / "riad.light.bin", payload);
    json info = {{"schema", 2},
                 {"source", sc.digest},
                 {"light_sha256", hash(payload)},
                 {"atlas", A},
                 {"coverage", coverage},
                 {"spp", spp},
                 {"vertex_samples", vertexRays},
                 {"patch_samples", patchRays},
                 {"gather_samples", gatherRays},
                 {"diffuse_bounces", 3},
                 {"triangles", nt},
                 {"vertices", nv},
                 {"discarded_degenerate", sc.degenerate},
                 {"seconds", now() - start},
                 {"channels", "sky integral, indirect radiance RGB (unit diffuse receiver)"}};
    report(assets() / "riad.bake.json", info);
    std::cout << info.dump(2) << '\n';
}
void reference(const World &world, Pose pose, const Args &args) {
    int w = args.num("width", 640), h = args.num("height", 360), spp = args.num("spp", 32);
    require(w > 0 && h > 0 && w <= 4096 && h <= 4096 && spp > 0, "bad dimensions");
    vector<vec3> rgb(w * h);
    auto f = pose.forward(), right = glm::normalize(glm::cross(f, vec3(0, 1, 0))),
         up = glm::cross(right, f);
    parallel(h, [&](int y) {
        for (int x = 0; x < w; ++x) {
            Rng rng{unsigned(1 + x + y * w) * 2654435761u};
            vec3 sum(0);
            for (int j = 0; j < spp; j++) {
                auto dir =
                    glm::normalize(f + (right * (x + rng() - w * .5f) + up * (h * .5f - y - rng())) *
                                           (2 * std::tan(glm::radians(27.5f)) / h));
                sum += world.trace(pose.eye, dir, rng);
            }
            rgb[x + w * y] = sum / float(spp);
        }
    });
    writePair(args.get("out", "runs/reference"), w, h, rgb);
}
} // namespace
void cook(const Args &args) {
    double start = now();
    auto sc = loadScene(scenePath(args));
    auto spec = readJson(root / "spec/targets.json");
    auto p = camera(Route(sc.paris ? readJson(root / "spec/paris.json") : spec), sc, args,
                    args.real("time", 0));
    bool ref = args.cmd == "reference";
    World world(sc, ref, p.angle);
    if (ref) {
        reference(world, p, args);
        return;
    }
    require(sc.court || sc.riad || sc.paris, "cook expects canal-court, riad or paris");
    constexpr int A = 2048;
    int spp = args.num("spp", 24);
    require(spp > 0, "bad spp");
    vector<Point> atlas(A * A, Point{vec3(0), vec3(0)});
    int coverage = 0;
    for (auto &t : world.tris) {
        if (t.lm.x < 0)
            continue;
        vec2 a = t.lm * float(A), e = t.ls * float(A), f = t.lt * float(A);
        glm::mat2 inv = glm::inverse(glm::mat2(e, f));
        auto low = glm::min(a, glm::min(a + e, a + f)), high = glm::max(a, glm::max(a + e, a + f));
        require(low.x >= 0 && low.y >= 0 && high.x <= A && high.y <= A, "invalid UV1");
        for (int y = int(low.y); y < high.y; y++)
            for (int x = int(low.x); x < high.x; x++) {
                auto q = inv * (vec2(x + .5f, y + .5f) - a);
                if (q.x >= 0 && q.y >= 0 && q.x + q.y <= 1.00001f) {
                    atlas[y * A + x] = {t.p + t.e * q.x + t.f * q.y, t.n};
                    coverage++;
                }
            }
    }
    if (sc.paris) {
        cookParis(world, atlas, coverage, spp, start);
        return;
    }
    if (sc.riad) {
        cookRiad(world, atlas, spp, coverage, start);
        return;
    }
    vector<vec3> lighting(A * A);
    parallel(A, [&](int y) {
        for (int x = 0; x < A; x++) {
            int i = y * A + x;
            auto point = atlas[i];
            if (glm::dot(point.n, point.n) > .1f)
                lighting[i] = world.irradiance(point.p, point.n, spp, i * 2654435761u);
        }
    });
    // Four-pixel reconstruction kernel restricted to a chart; fill the three-pixel gutters afterwards.
    vector<Packed> out(A * A);
    parallel(A - 6, [&](int row) {
        int y = row + 3;
        for (int x = 3; x < A - 3; x++) {
            int k = x + y * A;
            auto &n = atlas[k].n;
            if (glm::dot(n, n) < .5f)
                continue;
            vec3 sum(0);
            float wt = 0;
            for (int j = -2; j <= 2; j++)
                for (int i = -2; i <= 2; i++) {
                    int v = k + j * A + i;
                    if (glm::dot(n, atlas[v].n) < .99f)
                        continue;
                    float w = (3 - abs(i)) * (3 - abs(j));
                    sum += w * lighting[v];
                    wt += w;
                }
            out[k] = pack(sum / wt);
        }
    });
    for (int y = 3; y < A - 3; y++)
        for (int x = 3; x < A - 3; x++) {
            int k = x + y * A;
            if (glm::dot(atlas[k].n, atlas[k].n) < .5f)
                continue;
            for (int j = -3; j <= 3; j++)
                for (int i = -3; i <= 3; i++) {
                    int v = k + j * A + i;
                    if (glm::dot(atlas[v].n, atlas[v].n) < .5f)
                        out[v] = out[k];
                }
        }
    vector<Packed> probes(25 * 6 * 21);
    parallel(21, [&](int z) {
        for (int y = 0; y < 6; y++)
            for (int x = 0; x < 25; x++) {
                int i = (z * 6 + y) * 25 + x;
                vec3 pos(x - 12.f, y + .19f, z - 12.f);
                probes[i] = pack(world.irradiance(pos, {0, 1, 0}, 64, i + 11));
            }
    });
    // Keep a paired 20/64 direction scalar bake for the alternate sky path.
    vector<unsigned char> vis;
    double diff = 0;
    int comparisons = 0;
    for (auto &mesh : sc.meshes) {
        for (auto &v : mesh.vertices) {
            float a = 1, b = 1;
            if (mesh.name.starts_with("court_") && sc.materials[mesh.material].name != "water") {
                a = world.visibility(v.p, v.n, 20);
                b = world.visibility(v.p, v.n, 64);
                diff += std::abs(a - b);
                comparisons++;
            }
            vis.push_back((unsigned char)std::lround(a * 255));
        }
    }
    auto raw = [](auto &v) { return string((char *)v.data(), v.size() * sizeof(v[0])); };
    auto payload = raw(out) + raw(probes) + raw(vis);
    save(assets() / "light.bin", payload);
    json j = {{"schema", 2},
              {"source", sc.digest},
              {"light_sha256", hash(payload)},
              {"sun", {.48, .8, .36}},
              {"atlas", A},
              {"coverage", coverage},
              {"spp", spp},
              {"triangles", world.tris.size()},
              {"discarded_degenerate", sc.degenerate},
              {"seconds", now() - start},
              {"visibility_20_64_mae", diff / std::max(1, comparisons)},
              {"vertices_compared", comparisons},
              {"units",
               "cosine-integrated incoming diffuse divided by pi, no receiver albedo, no primary sun"}};
    report(assets() / "bake.json", j);
    std::cout << j.dump(2) << '\n';
}
} // namespace rr
