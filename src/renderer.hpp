#pragma once
#include "gl.hpp"
#include "scene.hpp"
namespace rr {
struct Stats {
    int calls = 0, tris = 0, mainCalls = 0, mainTris = 0, shadow = 0, dynamic = 0, mirror = 0,
        culled = 0, instances = 0, coarse = 0, masks = 0;
};
struct Frame {
    Pose p;
    vec2 jitter{0}, lens{0};
    float focus = 6;
    int sample = 0;
    bool planar = false, capture = false; // sample 0 overwrites without history
};
struct Batch {
    Vao array;
    Buffer vbo, index, sky;
};
struct Cell {
    Box bounds;
    vector<int> ids;
};
struct Camera {
    mat4 vp;
    vec3 pos;
    bool reflected = false, probe = false;
};
struct Draw {
    int id;
    mat4 model;
    float depth;
    bool flip, lod;
};
struct Renderer {
    Device &device;
    const Scene &scene;
    const Args &args;
    Program opaque, masked, blend, depth, cut, water, background, post, mean;
    std::optional<Program> scatter, lensResponse;
    Texture white, normal, atlas, grid, env, brdf, waves;
    vector<Texture> textures;
    vector<Batch> batches;
    Vao quad;
    Target fixed, moving, far, hdr, mirror, output, history[2];
    mat4 nearVP, farVP, mirrorVP{0};
    Target horizontal, glare, sensor;
    bool sensorReady = false;
    int w = 0, h = 0, historyIndex = 0;
    size_t meshBytes = 0, imageBytes = 0, peakBytes = 0;
    bool baked = false, shadowValid = false, mirrorValid = false, fp32 = false;
    float lastAngle = -1, refAngle = -1;
    int debugView = 0, bed = -1;
    float exposure = 1;
    int riverEra = 0, wakeCount = 0;
    float riverTime = 0, mirrorTime = -1;
    std::array<vec4, 24> wakes{};
    vector<int> actors;
    vector<mat4> riverModels;
    Stats stats;
    vector<Cell> cells;
    vector<Draw> list;
    vector<bool> coarse;
    Renderer(Device &, const Scene &, const Args &);
    ~Renderer();
    void resize(int width, int height, bool capture, bool fullPrecision = false);
    size_t geometryTransfers = 0, initialGeometryTransfers = 0;
    void upload();
    void geometryData(GLenum target, size_t bytes, const void *data) {
        glBufferData(target, bytes, data, GL_STATIC_DRAW);
        geometryTransfers += bytes;
    }
    void streamTrial(const Route &route, const fs::path &dir);
    void makeProbe();
    void common(Program &, const Camera &);
    void visibility(const Camera &, float angle, int caster = 0);
    void draw(const Camera &, int pass, bool zOnly = false, bool main = false);
    void shadows(float angle);
    void skyPass(const Camera &);
    void clear(const Target &);
    void render(const Frame &f, Timer *timer = nullptr);
    void accumulate(int sample);
    void resolveLens();
    void present(bool capture);
    void reset() {
        mirrorValid = false;
        sensorReady = false;
        historyIndex = 0;
    }
    size_t targetBytes() const;
    json ledger() const;
    const Target &linear() const {
        return sensorReady ? sensor : (historyIndex ? history[(historyIndex - 1) % 2] : hdr);
    }
    vector<unsigned char> pixels() const;
    vector<vec3> radiance() const;
};
void run(const Args &);
} // namespace rr
