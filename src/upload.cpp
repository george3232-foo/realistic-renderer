#include "renderer.hpp"
#include <cstring>
namespace rr {
namespace {
void filter(GLenum target, bool mip = false, bool wrap = false) {
    glTexParameteri(target, GL_TEXTURE_MIN_FILTER, mip ? GL_LINEAR_MIPMAP_LINEAR : GL_LINEAR);
    glTexParameteri(target, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    for (auto p : {GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_TEXTURE_WRAP_R})
        glTexParameteri(target, p, wrap ? GL_REPEAT : GL_CLAMP_TO_EDGE);
}
size_t mips(int w, int h, int stride) {
    size_t b = 0;
    for (;;) {
        b += w * h * stride;
        if (w == 1 && h == 1)
            return b;
        w = std::max(w / 2, 1);
        h = std::max(h / 2, 1);
    }
}
// Optional coarse allocations are genuinely smaller GL objects. For normal and leaf chains,
// filter in vector/linear space and preserve the mask's passing fraction at the authored cutoff.
struct Level {
    int w, h;
    vector<unsigned char> rgba;
    Level smaller(bool srgb, bool normalMap, float cutoff, float desired) const {
        Level m{std::max(1, w / 2), std::max(1, h / 2), {}};
        m.rgba.resize(m.w * m.h * 4);
        auto byte = [](float x) { return (unsigned char)std::clamp(std::lround(x * 255.f), 0l, 255l); };
        for (int y = 0; y < m.h; y++)
            for (int x = 0; x < m.w; x++) {
                vec4 sum(0);
                for (int j = 0; j < 2; j++)
                    for (int i = 0; i < 2; i++) {
                        auto k = (std::min(2 * y + j, h - 1) * w + std::min(2 * x + i, w - 1)) * 4;
                        vec4 v = vec4(rgba[k], rgba[k + 1], rgba[k + 2], rgba[k + 3]) / 255.f;
                        if (srgb)
                            v = vec4(glm::pow(vec3(v), vec3(2.2f)), v.a);
                        sum += v;
                    }
                sum *= .25f;
                if (srgb)
                    sum = vec4(glm::pow(vec3(sum), vec3(1.f / 2.2f)), sum.a);
                if (normalMap) {
                    auto n = vec3(sum) * 2.f - 1.f;
                    n = glm::dot(n, n) > 1e-7f ? glm::normalize(n) : vec3(0, 0, 1);
                    sum = vec4(n * .5f + .5f, sum.a);
                }
                for (int i = 0; i < 4; i++)
                    m.rgba[(y * m.w + x) * 4 + i] = byte(sum[i]);
            }
        if (cutoff > 0 && m.w * m.h >= 16) {
            float low = 0, high = 4, best = 1, err = 1;
            for (int j = 0; j < 10; j++) {
                float scale = .5f * (low + high);
                int kept = 0;
                for (size_t i = 3; i < m.rgba.size(); i += 4)
                    kept += m.rgba[i] * scale >= cutoff * 255;
                float rate = float(kept) / (m.w * m.h);
                if (abs(rate - desired) < err) {
                    best = scale;
                    err = abs(rate - desired);
                }
                if (rate > desired)
                    high = scale;
                else
                    low = scale;
            }
            for (size_t i = 3; i < m.rgba.size(); i += 4)
                m.rgba[i] = byte(m.rgba[i] * best / 255.f);
        }
        return m;
    }
};
size_t imageChain(const Image &im, bool normalMap, float cutoff, int trim) {
    const auto format = im.srgb ? GL_SRGB8_ALPHA8 : GL_RGBA8;
    if (trim == 0 && !normalMap && cutoff == 0) {
        glTexImage2D(GL_TEXTURE_2D, 0, format, im.w, im.h, 0, GL_RGBA, GL_UNSIGNED_BYTE,
                     im.data.data());
        glGenerateMipmap(GL_TEXTURE_2D);
        return mips(im.w, im.h, 4);
    }
    Level level{im.w, im.h, im.data};
    int kept = 0;
    if (cutoff)
        for (size_t i = 3; i < im.data.size(); i += 4)
            kept += im.data[i] >= cutoff * 255;
    const float coverage = float(kept) / (im.w * im.h);
    size_t bytes = 0;
    int index = 0;
    while (true) {
        bool last = level.w == 1 && level.h == 1;
        if (trim > 0 && !last)
            --trim;
        else {
            glTexImage2D(GL_TEXTURE_2D, index++, format, level.w, level.h, 0, GL_RGBA, GL_UNSIGNED_BYTE,
                         level.rgba.data());
            bytes += level.rgba.size();
        }
        if (last)
            break;
        level = level.smaller(im.srgb, normalMap, cutoff, coverage);
    }
    return bytes;
}
// Split-sum BRDF integral for the correlated Smith visibility used in pbr.frag.
vector<vec2> integrate() {
    constexpr int n = 64, spp = 128;
    vector<vec2> lut(n * n);
    for (int y = 0; y < n; ++y) {
        float r = (y + .5f) / n, a = r * r, a2 = a * a;
        for (int x = 0; x < n; ++x) {
            float nv = (x + .5f) / n;
            vec3 v(sqrtf(1 - nv * nv), 0, nv);
            vec2 sum(0);
            for (int i = 0; i < spp; ++i) {
                float u = radical(i, 2), phi = 6.2831853f * i / spp,
                      nh = sqrtf((1 - u) / (1 + (a2 - 1) * u)), s = sqrtf(std::max(0.f, 1 - nh * nh));
                vec3 h(cosf(phi) * s, sinf(phi) * s, nh);
                float vh = glm::dot(v, h), nl = 2 * vh * nh - nv;
                if (nl <= 0)
                    continue;
                float vis =
                    .5f / (nl * sqrtf(nv * nv * (1 - a2) + a2) + nv * sqrtf(nl * nl * (1 - a2) + a2));
                float fc = powf(1 - vh, 5);
                sum += vec2(1 - fc, fc) * (4 * nl * vis * vh / nh);
            }
            lut[y * n + x] = sum / float(spp);
        }
    }
    return lut;
}
} // namespace
void Renderer::upload() {
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    glPixelStorei(GL_PACK_ALIGNMENT, 1);
    auto solid = [&](std::array<unsigned char, 4> color) {
        Texture t = texture();
        bind(0, t);
        filter(GL_TEXTURE_2D);
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, 1, 1, 0, GL_RGBA, GL_UNSIGNED_BYTE, color.data());
        imageBytes += 4;
        return t;
    };
    white = solid({255, 255, 255, 255});
    normal = solid({128, 128, 255, 255});
    int trim = args.num("trim", 0);
    require(trim >= 0 && trim <= 4, "trim 0..4");
    for (auto &im : scene.images) {
        Texture t = texture();
        bind(0, t);
        filter(GL_TEXTURE_2D, true);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, im.s);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, im.t);
        int slot = int(textures.size());
        bool isNormal = false;
        float threshold = 0;
        for (auto &m : scene.materials) {
            isNormal |= m.maps[2] == slot;
            if (m.mode == 1 && m.maps[0] == slot && m.base.a > 0)
                threshold = m.cut / m.base.a;
        }
        imageBytes += imageChain(im, isNormal, threshold, trim);
        textures.push_back(std::move(t));
    }
    for (auto &m : scene.materials)
        if (m.name == "bed" || (scene.thames && m.name == "water"))
            bed = m.maps[0];
    brdf = texture();
    bind(0, brdf);
    filter(GL_TEXTURE_2D);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RG16F, 64, 64, 0, GL_RG, GL_FLOAT, integrate().data());
    imageBytes += 64 * 64 * 4;
    waves = texture();
    bind(0, waves);
    filter(GL_TEXTURE_2D, true, true);
    vector<vec2> wind(256 * 256);
    for (int y = 0; y < 256; y++)
        for (int x = 0; x < 256; x++) {
            vec2 sum(0);
            for (int i = 1; i < 28; i++) {
                vec2 f(1 + (i * 17) % 23, 1 + (i * 31) % 29);
                if (i % 2)
                    f.x *= -1;
                sum += glm::normalize(f) * sinf(.02454369f * glm::dot(f, vec2(x, y)) + i * 1.34f);
            }
            wind[x + y * 256] = sum * .062f + .5f;
        }
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RG8, 256, 256, 0, GL_RG, GL_FLOAT, wind.data());
    glGenerateMipmap(GL_TEXTURE_2D);
    imageBytes += mips(256, 256, 2);
    size_t count = 0;
    for (auto &m : scene.meshes)
        count += m.vertices.size();
    string payload;
    constexpr size_t chartBytes = 2048 * 2048 * 6, gridBytes = 25 * 6 * 21 * 6;
    if (scene.paris && !args.has("unlit-preview")) {
        auto data = readJson(assets() / "paris.bake.json");
        payload = load(assets() / "paris.light.bin");
        baked = data.at("schema") == 2 && data.at("source") == scene.digest &&
                payload.size() == 2048 * 2048 + count && data.at("light_sha256") == hash(payload);
        require(baked, "stale Paris lighting; run rr cook --scene paris");
    }
    if (scene.riad) {
        auto data = readJson(assets() / "riad.bake.json");
        payload = load(assets() / "riad.light.bin");
        baked = data.at("schema") == 2 && data.at("source") == scene.digest &&
                payload.size() == (2048 * 2048 + count) * 8 && data.at("light_sha256") == hash(payload);
        require(baked, "stale riad lighting; run rr cook --scene riad");
    }
    if (scene.court && fs::exists(assets() / "bake.json")) {
        auto j = readJson(assets() / "bake.json");
        payload = load(assets() / "light.bin");
        baked = j.at("schema") == 2 && j.at("source") == scene.digest &&
                payload.size() == chartBytes + gridBytes + count &&
                j.at("light_sha256") == hash(payload);
    }
    if (scene.court && !baked) {
        std::cerr << "stale or missing illumination; using uniform sky. Run rr cook.\n";
        require(args.cmd != "bench" && args.cmd != "film", "valid bake required");
    }
    atlas = texture();
    bind(0, atlas);
    filter(GL_TEXTURE_2D);
    unsigned short fallback[3] = {2800, 3600, 4915};
    int edge = baked ? 2048 : 1;
    if (scene.paris && baked) {
        glTexImage2D(GL_TEXTURE_2D, 0, GL_R8, edge, edge, 0, GL_RED, GL_UNSIGNED_BYTE, payload.data());
        imageBytes += edge * edge;
    } else {
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA16, edge, edge, 0, scene.riad ? GL_RGBA : GL_RGB,
                     GL_UNSIGNED_SHORT, baked ? (void *)payload.data() : fallback);
        imageBytes += edge * edge * 8;
    }
    grid = texture();
    bind(0, grid, GL_TEXTURE_3D);
    filter(GL_TEXTURE_3D);
    bool hasGrid = baked && scene.court;
    glTexImage3D(GL_TEXTURE_3D, 0, GL_RGBA16, hasGrid ? 25 : 1, hasGrid ? 6 : 1, hasGrid ? 21 : 1, 0,
                 GL_RGB, GL_UNSIGNED_SHORT, hasGrid ? (void *)(payload.data() + chartBytes) : fallback);
    imageBytes += hasGrid ? 25 * 6 * 21 * 8 : 8;
    size_t off = scene.riad ? 2048 * 2048 * 8 : chartBytes + (hasGrid ? gridBytes : 0);
    if (scene.paris)
        off = 2048 * 2048;
    const int skyStride = scene.riad ? 8 : 1;
    vector<unsigned char> unoccluded(count, 255);
    for (auto &m : scene.meshes) {
        Batch b{vao(), buffer(), buffer(), buffer()};
        glBindVertexArray(b.array);
        glBindBuffer(GL_ARRAY_BUFFER, b.vbo);
        size_t bytes = m.vertices.size() * sizeof(Vertex);
        geometryData(GL_ARRAY_BUFFER, bytes, m.vertices.data());
        meshBytes += bytes;
        auto att = [](int i, int n, size_t offset) {
            glEnableVertexAttribArray(i);
            glVertexAttribPointer(i, n, GL_FLOAT, GL_FALSE, sizeof(Vertex),
                                  reinterpret_cast<void *>(offset));
        };
        att(0, 3, offsetof(Vertex, p));
        att(1, 3, offsetof(Vertex, n));
        att(2, 4, offsetof(Vertex, t));
        att(3, 2, offsetof(Vertex, uv));
        att(4, 2, offsetof(Vertex, lm));
        att(5, 4, offsetof(Vertex, color));
        glBindBuffer(GL_ARRAY_BUFFER, b.sky);
        geometryData(GL_ARRAY_BUFFER, m.vertices.size() * skyStride,
                     baked ? (void *)(payload.data() + off) : unoccluded.data());
        off += m.vertices.size() * skyStride;
        meshBytes += m.vertices.size() * skyStride;
        glEnableVertexAttribArray(6);
        glVertexAttribPointer(6, scene.riad ? 4 : 1, scene.riad ? GL_UNSIGNED_SHORT : GL_UNSIGNED_BYTE,
                              GL_TRUE, skyStride, nullptr);
        vector<unsigned> indices = m.indices;
        indices.insert(indices.end(), m.lod.begin(), m.lod.end());
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, b.index);
        geometryData(GL_ELEMENT_ARRAY_BUFFER, indices.size() * 4, indices.data());
        meshBytes += indices.size() * 4;
        batches.push_back(std::move(b));
    }
    glBindVertexArray(0);
    quad = vao();
    glEnable(GL_TEXTURE_CUBE_MAP_SEAMLESS);
    env = texture();
    bind(0, env, GL_TEXTURE_CUBE_MAP);
    filter(GL_TEXTURE_CUBE_MAP, true);
    for (int i = 0; i < 6; i++)
        glTexImage2D(GL_TEXTURE_CUBE_MAP_POSITIVE_X + i, 0, GL_RGBA16F, 128, 128, 0, GL_RGBA, GL_FLOAT,
                     nullptr);
    glGenerateMipmap(GL_TEXTURE_CUBE_MAP);
    imageBytes += 6 * mips(128, 128, 8);
    std::map<std::pair<int, int>, Cell> buckets;
    for (size_t k = 0; k < scene.items.size(); ++k) {
        auto &item = scene.items[k];
        auto p = item.bounds.center();
        auto &cell = buckets[{int(floor(p.x * .25f)), int(floor(p.z * .25f))}];
        cell.bounds.add(item.bounds);
        if (scene.meshes[item.mesh].motion) {
            actors.push_back(int(k));
            cell.bounds.add(item.bounds.lo - vec3(56, 4, 56));
            cell.bounds.add(item.bounds.hi + vec3(56, 4, 56));
        }
        if (item.door)
            cell.bounds.add(Box{{-1, 0, -10}, {1.2f, 2.4f, -7.6f}});
        cell.ids.push_back(int(k));
    }
    for (auto &kv : buckets)
        cells.push_back(std::move(kv.second));
    coarse.resize(scene.items.size());
    list.reserve(scene.items.size());
    initialGeometryTransfers = geometryTransfers;
    checkGL("scene upload");
}
size_t Renderer::targetBytes() const {
    return horizontal.bytes + glare.bytes + sensor.bytes + fixed.bytes + moving.bytes + far.bytes +
           mirror.bytes + hdr.bytes + history[0].bytes + history[1].bytes + output.bytes;
}
json Renderer::ledger() const {
    return {{"sampled_bytes", imageBytes},
            {"mesh_bytes", meshBytes},
            {"target_bytes", targetBytes()},
            {"peak_bytes", peakBytes},
            {"static_uploads_after_load", geometryTransfers - initialGeometryTransfers},
            {"initial_mesh_upload_bytes", initialGeometryTransfers},
            {"lod_meshes", std::count_if(scene.meshes.begin(), scene.meshes.end(),
                                         [](const auto &m) { return !m.lod.empty(); })},
            {"baked", baked},
            {"asset_sha256", scene.digest},
            {"cells", cells.size()},
            {"instances", scene.items.size()},
            {"textures", textures.size()},
            {"rejected_degenerate", scene.degenerate}};
}
void Renderer::resize(int width, int height, bool capture, bool fullPrecision) {
    require(width > 0 && height > 0 && width <= 8192 && height <= 8192, "invalid target size");
    size_t px = size_t(width) * height;
    size_t estimate = imageBytes + meshBytes + fixed.bytes + moving.bytes + far.bytes +
                      px * (12 + 3 + (capture ? 4 : 0) + (fullPrecision ? 32 : 16));
    int qw = std::max(1, width / 4), qh = std::max(1, height / 4);
    if (lensResponse)
        estimate += px * 8 + size_t(qw) * qh * 16;
    require(estimate <= (fullPrecision && !scene.thames ? 1024u : 320u) * 1024 * 1024,
            "target memory cap exceeded");
    if (w) {
        Fence last;
        last.put();
        last.wait();
    }
    horizontal = {};
    glare = {};
    sensor = {};
    hdr = {};
    mirror = {};
    output = {};
    history[0] = {};
    history[1] = {};
    w = width;
    h = height;
    fp32 = fullPrecision;
    if (lensResponse) {
        horizontal = Target(qw, qh, GL_RGBA16F, false);
        glare = Target(qw, qh, GL_RGBA16F, false);
        sensor = Target(w, h, GL_RGBA16F, false);
    }
    hdr = Target(w, h, GL_RGBA16F, true);
    mirror = Target(std::max(w / 2, 1), std::max(h / 2, 1), GL_RGBA16F, true);
    if (capture)
        output = Target(w, h, GL_RGBA8, false);
    for (auto &t : history)
        t = Target(w, h, fp32 ? GL_RGBA32F : GL_RGBA16F, false);
    peakBytes = std::max(peakBytes, targetBytes() + meshBytes + imageBytes);
    reset();
}
// Cold residency trial: the original fine image remains pinned while a new generation is staged.
// Only the rendering thread creates GL names. Independent file decoding stays outside the draw loop.
void Renderer::streamTrial(const Route &route, const fs::path &dir) {
    require(scene.court && args.num("trim", 0) == 0, "stream trial needs the full court");
    int slot = -1;
    for (const auto &mat : scene.materials)
        if (mat.name == "tile")
            slot = mat.maps[0];
    require(slot >= 0, "no paving");
    const auto &source = scene.images[slot];
    const size_t fine = mips(source.w, source.h, 4);
    const int chunk = 2 * 1024 * 1024;
    Frame f{route.at(0)};
    f.capture = true;
    render(f);
    const auto baseline = pixels();
    const size_t original = imageBytes;
    auto uploadSmall = [&] {
        Texture t = texture();
        bind(0, t);
        filter(GL_TEXTURE_2D, true, true);
        size_t size = imageChain(source, false, 0, 2);
        peakBytes = std::max(peakBytes, imageBytes + meshBytes + targetBytes() + size);
        Fence used;
        used.put();
        used.wait();
        textures[slot] = std::move(t);
        imageBytes = imageBytes - fine + size;
        return size;
    };
    size_t small = uploadSmall();
    reset();
    render(f);
    auto low = pixels();
    const size_t smallBytes = imageBytes;
    auto &im = source;
    Texture replacement = texture();
    bind(0, replacement);
    filter(GL_TEXTURE_2D, true, true);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_SRGB8_ALPHA8, im.w, im.h, 0, GL_RGBA, GL_UNSIGNED_BYTE, nullptr);
    peakBytes = std::max(peakBytes, imageBytes + meshBytes + targetBytes() + fine);
    int row = 0;
    json transfers = json::array();
    while (row < im.h) {
        double begin = now();
        int first = row;
        bind(0, replacement);
        do {
            int lines = std::min({64, im.h - row, chunk / (im.w * 4) - (row - first)});
            if (lines <= 0)
                break;
            glTexSubImage2D(GL_TEXTURE_2D, 0, 0, row, im.w, lines, GL_RGBA, GL_UNSIGNED_BYTE,
                            im.data.data() + row * im.w * 4);
            row += lines;
        } while (row != im.h && (now() - begin) < .001);
        require(row > first, "source row exceeds upload budget");
        if (row == im.h)
            glGenerateMipmap(GL_TEXTURE_2D);
        transfers.push_back(
            {{"bytes", (row - first) * im.w * 4}, {"submit_ms", 1000 * (now() - begin)}});
        render(f);
    }
    Fence retired;
    retired.put();
    double start = now();
    retired.wait();
    double wait = 1000 * (now() - start);
    textures[slot] = std::move(replacement);
    imageBytes = imageBytes - small + fine;
    reset();
    render(f);
    auto final = pixels();
    checkGL("streaming");
    json j = {{"fine_bytes", fine},
              {"coarse_bytes", small},
              {"full_assets", original},
              {"coarse_assets", smallBytes},
              {"peak_including_both", peakBytes},
              {"chunks", transfers},
              {"fence_ms", wait},
              {"restored", final == baseline},
              {"coarse_changed", low != baseline}};
    report(dir / "stream.json", j);
    require(final == baseline && low != baseline && imageBytes == original, "residency restoration");
}
} // namespace rr
