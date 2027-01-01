#include "gl.hpp"
namespace rr {
static void exercise(Device &d, json &doc, bool trace) {
    Target dz(64, 64, 0, true), hdr(64, 64, GL_RGBA16F, true), srgb(64, 64, GL_SRGB8_ALPHA8, true);
    Vao a = vao();
    glBindVertexArray(a);
    Program p("const vec2 pt[3]=vec2[3](vec2(-.9,-.9),vec2(.9,-.9),vec2(0,.9));void "
              "main(){gl_Position=vec4(pt[gl_VertexID],0,1);}",
              "out vec4 frag;void main(){frag=vec4(1,.25,.125,1);}", "", "triangle");
    p.use();
    for (float v : {0.f, .18f, .5f, 1.f, 2.f}) {
        hdr.use();
        glClearColor(v, v, v, 1);
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
        float lin;
        glReadPixels(0, 0, 1, 1, GL_RED, GL_FLOAT, &lin);
        require(std::abs(v - lin) < .001, "HDR ramp");
        srgb.use();
        glEnable(GL_FRAMEBUFFER_SRGB);
        glClear(GL_COLOR_BUFFER_BIT);
        unsigned char code[4];
        glReadPixels(0, 0, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, code);
        glDisable(GL_FRAMEBUFFER_SRGB);
        require(std::abs(int(code[0]) - (v == 0      ? 0
                                         : v == .18f ? 118
                                         : v == .5f  ? 188
                                                     : 255)) <= 1,
                "sRGB ramp");
        if (trace)
            doc["ramp"].push_back({v, lin, code[0]});
    }
    hdr.use();
    glEnable(GL_DEPTH_TEST);
    glDrawArrays(GL_TRIANGLES, 0, 3);
    float pixel[4];
    glReadPixels(32, 32, 1, 1, GL_RGBA, GL_FLOAT, pixel);
    require(pixel[0] == 1 && pixel[1] == .25f && pixel[2] == .125f, "triangle pixel");
    glReadPixels(0, 63, 1, 1, GL_RGBA, GL_FLOAT, pixel);
    require(pixel[0] == 2, "triangle background");
    glDisable(GL_DEPTH_TEST);
    if (trace) {
        Timer timer(d.bits > 0);
        vector<Times> t(32);
        Fence queue[2];
        for (int i = 0; i < 32; i++) {
            queue[i % 2].wait();
            double start = now();
            timer.begin(i, t);
            for (int j = 0; j < Passes; j++) {
                for (int c = 0; c < 16; c++) {
                    glViewport(c % 4 * 16, c / 4 * 16, 16, 16);
                    glDrawArraysInstanced(GL_TRIANGLES, 0, 3, 8);
                }
                timer.mark(j);
            }
            queue[i % 2].put();
            glFlush();
            doc["cpu_ms"].push_back((now() - start) * 1e3);
        }
        for (auto &f : queue)
            f.wait();
        timer.collect(t);
        for (auto v : t) {
            doc["gpu_ms"].push_back(v.gpu);
            if (d.bits)
                require(v.gpu >= 0, "timer missing or wrapped");
        }
    }
    glBindVertexArray(0);
    glUseProgram(0);
    glBindFramebuffer(GL_FRAMEBUFFER, 0);
    checkGL("probe");
}
void probe(const Args &a) {
    Video init;
    json doc;
    auto file = a.get("out", "runs/device.json");
    int count = a.num("cycles", 1);
    require(count >= 1, "invalid cycles");
    try {
        for (int n = 0; n < count; n++) {
            Device d(320, 180, n == 0 && a.has("lifecycle"), 0);
            if (!n)
                doc = d.info;
            d.verify(a.get("expect"));
            exercise(d, doc, n == 0);
            require(live == 0, "live handles");
            checkGL("teardown");
            if (!n && a.has("lifecycle")) {
                auto sync = [&] {
                    SDL_SyncWindow(d.window);
                    SDL_PumpEvents();
                    d.resize();
                    doc["sizes"].push_back({d.w, d.h});
                };
                SDL_SetWindowSize(d.window, 480, 270);
                sync();
                require(d.w == 480, "resize failed");
                SDL_MinimizeWindow(d.window);
                sync();
                require(!d.w, "minimize failed");
                SDL_RestoreWindow(d.window);
                sync();
                require(d.w == 480 && d.h == 270, "restore failed");
                Target r(d.w, d.h, GL_RGBA16F, true);
            }
            doc["cycles"] = n + 1;
        }
        doc["live_objects"] = live;
        doc["ok"] = true;
        doc["programs"] = compileTimes;
        report(file, doc);
        std::cout << doc["renderer"] << " probe passed: " << file << '\n';
    } catch (const std::exception &e) {
        doc["ok"] = false;
        doc["error"] = e.what();
        report(file, doc);
        throw;
    }
}
} // namespace rr