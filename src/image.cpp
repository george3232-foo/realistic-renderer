#include "image.hpp"
#include <bit>
#include <stb_image_write.h>
namespace rr {
void writePng(const fs::path &path, int w, int h, const unsigned char *pixels) {
    string bytes;
    stbi_write_png_compression_level = 3;
    require(stbi_write_png_to_func(
                [](void *p, void *b, int n) { static_cast<string *>(p)->append((char *)b, n); }, &bytes,
                w, h, 3, pixels, w * 3),
            "encode png");
    save(path, bytes);
}
// OpenEXR v2, increasing uncompressed scanlines. Native B,G,R FLOAT channels; linear Rec.709.
void writeExr(const fs::path &path, int w, int h, const vec3 *pixels) {
    static_assert(std::endian::native == std::endian::little);
    auto bytes = [](auto x) { return string((char *)&x, sizeof(x)); };
    auto z = [](string s) { return s + '\0'; };
    string s = bytes(20000630) + bytes(2);
    auto attr = [&](string name, string type, const string &value) {
        s += z(name) + z(type) + bytes(int(value.size())) + value;
    };
    string channels;
    for (char c : {'B', 'G', 'R'})
        channels += z(string(1, c)) + bytes(2) + bytes(0) + bytes(1) + bytes(1);
    attr("channels", "chlist", z(channels));
    attr("compression", "compression", z(""));
    for (auto name : {"dataWindow", "displayWindow"})
        attr(name, "box2i", bytes(0) + bytes(0) + bytes(w - 1) + bytes(h - 1));
    attr("lineOrder", "lineOrder", z(""));
    attr("pixelAspectRatio", "float", bytes(1.f));
    attr("screenWindowCenter", "v2f", bytes(0.f) + bytes(0.f));
    attr("screenWindowWidth", "float", bytes(1.f));
    s += '\0';
    uint64_t offset = s.size() + 8 * h;
    s.reserve(offset + size_t(h) * (w * 12 + 8));
    for (int y = 0; y < h; y++)
        s += bytes(offset + uint64_t(y) * (w * 12 + 8));
    for (int y = 0; y < h; y++) {
        s += bytes(y) + bytes(w * 12);
        for (int c = 2; c >= 0; c--)
            for (int x = 0; x < w; x++) {
                float v = pixels[y * w + x][c];
                require(std::isfinite(v), "nonfinite export");
                s.append((char *)&v, 4);
            }
    }
    save(path, s);
}
vec3 display(vec3 v) {
    v = glm::max(v, vec3(0));
    float low = std::min({v.r, v.g, v.b});
    v -= low < .08f ? low - 6.25f * low * low : .04f;
    float peak = std::max({v.r, v.g, v.b});
    if (peak >= .76f) {
        float q = 1 - .24f * .24f / (peak + .24f - .76f);
        v = glm::mix(v * (q / peak), vec3(q), 1 - 1 / (.15f * (peak - q) + 1));
    }
    for (int i = 0; i < 3; i++)
        v[i] = v[i] <= .0031308f ? v[i] * 12.92f : 1.055f * std::pow(v[i], 1 / 2.4f) - .055f;
    return glm::clamp(v, 0.f, 1.f);
}
void writePair(const fs::path &base, int w, int h, const vector<vec3> &rgb) {
    require(rgb.size() == size_t(w * h), "image size");
    writeExr(base.string() + ".exr", w, h, rgb.data());
    vector<unsigned char> out(w * h * 3);
    for (int i = 0; i < w * h; i++) {
        vec3 c = display(rgb[i]);
        for (int k = 0; k < 3; k++)
            out[3 * i + k] = (unsigned char)std::lround(c[k] * 255);
    }
    writePng(base.string() + ".png", w, h, out.data());
}
} // namespace rr