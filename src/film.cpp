#include "image.hpp"
#include "runtime.hpp"
#include <cstring>
#include <future>
#include <iomanip>
#include <sstream>
namespace rr {
namespace {
string indexName(int i) {
    std::ostringstream out;
    out << "frame-" << std::setfill('0') << std::setw(6) << i;
    return out.str();
}
struct Job {
    fs::path dir;
    int first, count, spp, fps;
    float shutter, aperture, focus, start;
    bool png, preview;
    string id;
    Job(const Renderer &r) {
        auto &a = r.args;
        dir = a.get("out", "runs/film");
        first = a.num("first", 0);
        count = a.num("frames", 48);
        spp = a.num("spp", 8);
        fps = a.num("fps", 24);
        shutter = a.real("shutter", 0);
        aperture = a.real("aperture", 0);
        focus = a.real("focus", 6.f);
        start = a.real("start", 0);
        png = !a.has("linear-only");
        preview = a.has("preview");
        require(first >= 0 && first <= 999999 && count > 0 && count <= 1000000 - first && spp >= 1 &&
                    spp <= 512 && fps > 0 && fps <= 240 && shutter >= 0 && shutter <= 360 &&
                    aperture >= 0 && aperture <= .2f && focus > .1f && focus <= 180 && start >= 0 &&
                    start <= (r.scene.thames ? 35 : 30),
                "invalid film range, samples, shutter or lens");
        require(!a.has("lod") && !a.has("adaptive"), "film requires fixed LOD and scale");
        require(png || !preview, "preview needs SDR");
        if (preview)
            return;
        fs::create_directories(dir);
        json files;
        for (auto &entry : fs::directory_iterator(root / "shaders"))
            if (entry.is_regular_file())
                files[entry.path().filename().string()] = hash(load(entry.path()));
        json flags = a.opts;
        for (auto name : {"out", "frames", "first", "expect", "root", "spec"})
            flags.erase(name);
        json manifest = {
            {"schema", 1},
            {"asset", r.scene.digest},
            {"bake", r.baked ? readJson(assets() / (r.scene.riad ? "riad.bake.json" : "bake.json"))
                                   .at("light_sha256")
                             : json(nullptr)},
            {"code", hash(load("/proc/self/exe"))},
            {"shaders", files},
            {"spec", hash(load(a.get("spec", (root / "spec/targets.json").string())))},
            {"renderer", r.device.info["renderer"]},
            {"version", r.device.info["version"]},
            {"width", r.w},
            {"height", r.h},
            {"fps", fps},
            {"start_s", start},
            {"spp", spp},
            {"shutter_degrees", shutter},
            {"aperture_radius_m", aperture},
            {"focus_m", focus},
            {"seed", 630},
            {"flags", flags},
            {"linear", "RGB float32 OpenEXR, linear Rec.709 before exposure"},
            {"display", png ? "PNG, same display program as viewer" : "none"}};
        if (r.scene.thames)
            manifest["flight"] = hash(load(root / "spec/thames.json"));
        id = hash(manifest.dump());
        manifest["id"] = id;
        auto path = dir / "manifest.json";
        if (fs::exists(path))
            require(readJson(path) == manifest,
                    "film configuration changed: choose a new output directory");
        else {
            require(fs::is_empty(dir), "film destination has no matching manifest");
            report(path, manifest);
        }
    }
    bool complete(int index) const {
        if (preview)
            return false;
        auto prefix = dir / indexName(index);
        auto path = prefix.string() + ".json";
        if (!fs::exists(path))
            return false;
        auto record = readJson(path);
        require(record.at("job") == id && record.at("frame") == index, "foreign completion record");
        for (string ext : {"exr", "png"}) {
            if (ext == "png" && !png)
                continue;
            auto image = prefix.string() + "." + ext;
            if (!fs::exists(image) || hash(load(image)) != record.at(ext + "_sha256").get<string>())
                return false;
        }
        return true;
    }
    Frame evaluate(const Route &route, const Renderer &r, int index, int k) const {
        double offset = ((k + .5) / spp - .5) * shutter / 360.;
        float t = float(start + (index + offset) / fps);
        Frame f{camera(route, r.scene, r.args, t)};
        f.planar = f.capture = true;
        f.sample = k + 1;
        f.focus = focus;
        if (spp > 1) {
            f.jitter = {radical(k + 1, 2) - .5f, radical(k + 1, 3) - .5f};
            float radius = aperture * sqrtf((k + .5f) / spp);
            float phase = 6.2831853f * radical(k + 630, 5);
            f.lens = {radius * cosf(phase), radius * sinf(phase)};
        }
        return f;
    }
};
struct Readback {
    Buffer pbo = buffer();
    Fence fence;
    int index = -1;
    size_t hdrBytes = 0, sdrBytes = 0;
    double began = 0;
    void issue(Renderer &r, const Job &job, int frame, double time) {
        require(index < 0, "readback queue full");
        index = frame;
        began = time;
        size_t n = size_t(r.w) * r.h;
        hdrBytes = job.preview ? 0 : n * sizeof(vec3);
        sdrBytes = job.png ? n * 3 : 0;
        glBindBuffer(GL_PIXEL_PACK_BUFFER, pbo);
        glBufferData(GL_PIXEL_PACK_BUFFER, hdrBytes + sdrBytes, nullptr, GL_STREAM_READ);
        if (hdrBytes) {
            r.linear().use();
            glReadPixels(0, 0, r.w, r.h, GL_RGB, GL_FLOAT, nullptr);
        }
        if (sdrBytes) {
            r.output.use();
            glReadPixels(0, 0, r.w, r.h, GL_RGB, GL_UNSIGNED_BYTE, reinterpret_cast<void *>(hdrBytes));
        }
        glBindBuffer(GL_PIXEL_PACK_BUFFER, 0);
        fence.put();
        glFlush();
        checkGL("film readback");
    }
    void finish(Renderer &r, const Job &job, std::future<void> &writer) {
        if (index < 0)
            return;
        fence.wait();
        glBindBuffer(GL_PIXEL_PACK_BUFFER, pbo);
        auto *bytes = (const unsigned char *)glMapBufferRange(GL_PIXEL_PACK_BUFFER, 0,
                                                              hdrBytes + sdrBytes, GL_MAP_READ_BIT);
        require(bytes, "film map failed");
        int w = r.w, h = r.h;
        vector<vec3> linear(hdrBytes / sizeof(vec3));
        vector<unsigned char> displayPixels(sdrBytes);
        for (int y = 0; y < h; y++) {
            int src = (h - y - 1) * w;
            if (hdrBytes)
                std::memcpy(&linear[y * w], bytes + src * sizeof(vec3), w * sizeof(vec3));
            if (sdrBytes)
                std::memcpy(&displayPixels[3 * y * w], bytes + hdrBytes + 3 * src, 3 * w);
        }
        require(glUnmapBuffer(GL_PIXEL_PACK_BUFFER), "readback corrupted");
        glBindBuffer(GL_PIXEL_PACK_BUFFER, 0);
        if (writer.valid())
            writer.get();
        int i = std::exchange(index, -1);
        double latency = now() - began;
        if (job.preview) {
            std::cout.write((const char *)displayPixels.data(), displayPixels.size());
            require(bool(std::cout), "preview stream closed");
            return;
        }
        writer = std::async(std::launch::async, [&job, w, h, i, latency, linear = std::move(linear),
                                                 pixels = std::move(displayPixels)] {
            auto prefix = (job.dir / indexName(i)).string();
            writeExr(prefix + ".exr", w, h, linear.data());
            json record = {{"job", job.id},
                           {"frame", i},
                           {"time_s", job.start + double(i) / job.fps},
                           {"queue_latency_s", latency},
                           {"exr_sha256", hash(load(prefix + ".exr"))}};
            if (job.png) {
                writePng(prefix + ".png", w, h, pixels.data());
                record["png_sha256"] = hash(load(prefix + ".png"));
            }
            // The completion record is published only after every image was atomically renamed.
            report(prefix + ".json", record);
        });
    }
};
} // namespace
void film(Renderer &r, const Route &route) {
    static_assert(sizeof(vec3) == 12);
    Job job(r);
    Readback queue[2];
    std::future<void> writer;
    int generated = 0;
    double start = now();
    for (int i = job.first; i < job.first + job.count; i++) {
        if (job.complete(i))
            continue;
        if (!job.preview) {
            auto free = fs::space(job.dir).available;
            require(free > uint64_t(r.w) * r.h * 40 + 256ull * 1024 * 1024,
                    "film stopped at disk reserve; resume after freeing space");
        }
        auto &slot = queue[generated % 2];
        slot.finish(r, job, writer);
        r.reset();
        double began = now();
        for (int k = 0; k < job.spp; k++)
            r.render(job.evaluate(route, r, i, k));
        slot.issue(r, job, i, began);
        generated++;
        SDL_Event event;
        while (SDL_PollEvent(&event))
            if (event.type == SDL_EVENT_QUIT)
                throw std::runtime_error("film interrupted");
    }
    for (int i = 0; i < 2; i++)
        queue[(generated + i) % 2].finish(r, job, writer);
    if (writer.valid())
        writer.get();
    double elapsed = now() - start;
    json metrics = {
        {"first", job.first},
        {"count", job.count},
        {"rendered", generated},
        {"skipped", job.count - generated},
        {"elapsed_s", elapsed},
        {"seconds_per_generated_frame", generated ? elapsed / generated : 0},
        {"gpu_bytes_including_pbos", r.peakBytes + 2 * (queue[0].hdrBytes + queue[0].sdrBytes)}};
    if (r.scene.thames)
        metrics["device"] = r.device.info["renderer"];
    if (!job.preview)
        report(job.dir / "last-run.json", metrics);
    std::cerr << metrics.dump() << '\n';
}
} // namespace rr
