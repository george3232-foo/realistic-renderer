#include "renderer.hpp"
#include "thames.hpp"
namespace rr {
namespace {
string shader(const char *path) {
    return load(root / "shaders" / path);
}
// Named surface families used by the Paris exterior shader. Generic glTFs keep
// the original PBR program, including ones with similarly named materials.
int parisSurface(const string &name) {
    constexpr const char *names[] = {"Limestone", "Course", "Glass",  "Slate",    "Zinc",
                                     "Tower",     "Iron",   "Louver", "Leaf",     "Bark",
                                     "Asphalt",   "Clock",  "Rail",   "Freestone"};
    for (size_t i = 0; i < std::size(names); ++i)
        if (name == names[i])
            return int(i + 1);
    return 0;
}
string surfaceShader(const Scene &s) {
    if (s.thames)
        return shader("river-light.glsl") + shader("quay.frag");
    if (s.paris)
        return shader("paris.frag");
    auto source = shader("pbr.frag");
    if (s.riad)
        source += "\n" + shader("riad.glsl");
    return source;
}
string profileDefines(const Scene &s, const char *other = "") {
    return (s.riad ? string("#define RIAD\n") : string()) + other;
}
struct Planes {
    vec4 p[6];
    explicit Planes(mat4 vp) {
        auto m = glm::transpose(vp);
        for (int i = 0; i < 6; ++i)
            p[i] = m[3] + m[i / 2] * (i % 2 ? 1.f : -1.f);
    }
    bool visible(const Box &bounds) const {
        vec4 center(bounds.center(), 1);
        auto extent = bounds.extent();
        for (auto &plane : p)
            if (glm::dot(plane, center) + glm::dot(glm::abs(vec3(plane)), extent) < -.001f)
                return false;
        return true;
    }
};
void fullScreen(GLuint quad) {
    glDisable(GL_DEPTH_TEST);
    glDisable(GL_CULL_FACE);
    glDisable(GL_BLEND);
    glBindVertexArray(quad);
    glDrawArrays(GL_TRIANGLES, 0, 3);
}
} // namespace
Renderer::Renderer(Device &d, const Scene &sc, const Args &options)
    : device(d), scene(sc), args(options),
      opaque(shader("surface.vert"), surfaceShader(sc), profileDefines(sc, ""), "opaque"),
      masked(shader("surface.vert"), surfaceShader(sc), profileDefines(sc, "#define MASKED"), "masks"),
      blend(shader("surface.vert"), surfaceShader(sc), profileDefines(sc, "#define TRANSLUCENT"),
            "blend"),
      depth(shader("surface.vert"), shader("depth.frag"), "#define DEPTH", "depth"),
      cut(shader("surface.vert"), shader("depth.frag"), "#define DEPTH\n#define MASKED", "alpha depth"),
      water(shader(sc.thames ? "tide.vert" : "surface.vert"),
            sc.thames ? shader("river-light.glsl") + shader("tide.frag") : shader("water.frag"), "",
            "pool"),
      background(shader("screen.vert"),
                 sc.thames ? shader("river-light.glsl") + shader("thames-sky.frag")
                           : shader(sc.paris ? "overcast.frag" : "sky.frag"),
                 "", "sky"),
      post(shader("screen.vert"), shader("output.frag"), "", "display"),
      mean(shader("screen.vert"), shader("history.frag"), "", "mean"), fixed(1024, 1024, 0, true),
      moving(1024, 1024, 0, true), far(512, 512, 0, true) {
    if (args.has("optics")) {
        scatter.emplace(shader("screen.vert"), shader("lens.frag"), "#define HALATION",
                        "optics scatter");
        lensResponse.emplace(shader("screen.vert"), shader("lens.frag"),
                             sc.thames  ? "#define THAMES"
                             : sc.paris ? "#define PARIS"
                                        : "",
                             "optics resolve");
    }
    upload();
    auto view = glm::lookAt(vec3(0, 1, -2) + sun * 43.f, vec3(0, 1, -2), vec3(0, 1, 0));
    nearVP = glm::ortho(-12.f, 12.f, -12.f, 12.f, 2.f, 86.f) * view;
    farVP = glm::ortho(-32.f, 32.f, -32.f, 32.f, 2.f, 86.f) * view;
    if (scene.thames) {
        vec3 centre(12.f, 6.f, 12.f);
        auto light =
            glm::lookAt(centre + glm::normalize(vec3(.49f, .74f, .46f)) * 440.f, centre, vec3(0, 1, 0));
        nearVP = glm::ortho(-92.f, 92.f, -92.f, 92.f, 250.f, 630.f) * light;
        farVP = glm::ortho(-280.f, 280.f, -280.f, 280.f, 25.f, 855.f) * light;
        fixed = Target(3072, 3072, 0, true);
        moving = Target(1536, 1536, 0, true);
        far = Target(2048, 2048, 0, true);
        for (auto *t : {&fixed, &moving, &far}) {
            bind(0, t->depth);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_MODE, GL_COMPARE_REF_TO_TEXTURE);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_FUNC, GL_LEQUAL);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
        }
        require(bed >= 0, "Thames sky missing");
        background.use();
        background.set("clouds", 14);
        for (auto *pg : {&opaque, &masked, &blend, &water}) {
            pg->use();
            pg->set("clouds", 14);
        }
    }
    for (auto *pg : {&opaque, &masked, &blend, &cut, &water}) {
        pg->use();
        int i = 0;
        for (auto name :
             {"albedo", "metalRough", "detail", "occlusion", "emissive", "fixedDepth", "movingDepth",
              "farDepth", "lightmap", "grid", "environment", "brdf", "mirrorTex", "waves", "bedMap"})
            pg->set(name, i++);
    }
    if (!scene.thames)
        shadows(0);
    makeProbe();
    debugView = args.num("debug", 0);
    exposure = std::exp2(args.real("ev", 0));
    resize(d.w, d.h,
           args.cmd == "capture" || args.cmd == "stream" || args.cmd == "check" || args.cmd == "film",
           args.cmd == "film");
    checkGL("renderer ready");
}
Renderer::~Renderer() {
    glUseProgram(0);
    glBindVertexArray(0);
    glBindFramebuffer(GL_FRAMEBUFFER, 0);
}
void Renderer::visibility(const Camera &c, float angle, int caster) {
    list.clear();
    Planes planes(c.vp);
    mat4 door = doorMatrix(angle);
    bool cull = !args.has("no-cull");
    const bool lod = args.has("lod") && !caster && !c.probe && !c.reflected;
    for (const auto &cell : cells) {
        if (cull && !planes.visible(cell.bounds)) {
            stats.culled += int(cell.ids.size());
            continue;
        }
        for (int i : cell.ids) {
            auto &o = scene.items[i];
            auto &mesh = scene.meshes[o.mesh];
            if (scene.thames && mesh.era >= 0 && mesh.era != riverEra)
                continue;
            bool mobile = o.door || mesh.motion != 0;
            if ((caster == 1 && mobile) || (caster == 2 && !mobile))
                continue;
            auto &material = scene.materials[mesh.material];
            if ((caster || c.probe || c.reflected) && (scene.court || scene.thames) &&
                material.name == "water")
                continue;
            mat4 m = o.door ? door * o.model : o.model;
            if (mesh.motion)
                m = riverModels[i];
            Box b = mobile ? mesh.bounds.transform(m) : o.bounds;
            if (cull && !planes.visible(b)) {
                stats.culled++;
                continue;
            }
            float dist = glm::length(b.center() - c.pos);
            bool cheap = false;
            if (lod && !mesh.lod.empty()) {
                float scale = std::max({glm::length(m[0]), glm::length(m[1]), glm::length(m[2])});
                vec3 direction = vec3(glm::transpose(c.vp)[3]);
                float nearest =
                    glm::dot(direction, b.center() - c.pos) - glm::dot(glm::abs(direction), b.extent());
                float px = mesh.error * scale * (device.h * .96049f) / std::max(nearest, .01f);
                cheap = nearest > .1f && px < (coarse[i] ? 1.2f : .8f);
                coarse[i] = cheap;
            }
            list.push_back({i, m, dist, glm::determinant(mat3(m)) < 0, cheap});
        }
    }
    std::sort(list.begin(), list.end(), [&](auto &a, auto &b) {
        auto ma = scene.items[a.id].mesh, mb = scene.items[b.id].mesh;
        auto mode = [&](int id) { return scene.materials[scene.meshes[id].material].mode; };
        if (mode(ma) != mode(mb))
            return mode(ma) < mode(mb);
        if (mode(ma) == 2 && a.depth != b.depth)
            return a.depth > b.depth;
        return std::tie(ma, a.flip, a.lod, a.id) < std::tie(mb, b.flip, b.lod, b.id);
    });
}
void Renderer::common(Program &pg, const Camera &c) {
    pg.use();
    pg.set("vp", c.vp);
    pg.set("clipHeight", c.reflected ? (scene.thames ? -.015f : -.069f) : -1000.f);
    if (&pg == &depth || &pg == &cut)
        return;
    pg.set("eye", c.pos);
    pg.set("lightNear", nearVP);
    pg.set("lightFar", farVP);
    pg.set("view", debugView);
    pg.set("noShadow",
           int(args.has("no-shadow") || (!scene.court && !scene.thames && !args.has("receiver"))));
    pg.set("beacon", int(args.has("beacon") && !c.probe));
    pg.set("probeCapture", int(c.probe));
    pg.set("vertexOnly", int(args.has("vertex-sky")));
    pg.set("hasBake", int(baked));
    pg.set("isCourt", int(scene.court));
    if (scene.thames) {
        bind(14, textures.at(bed));
        pg.set("time", riverTime);
        pg.set("era", riverEra);
        pg.set("reflection", int(c.reflected));
        if (&pg == &water) {
            pg.set("wakeCount", wakeCount);
            glUniform4fv(pg.location("vessels[0]"), wakeCount, glm::value_ptr(wakes[0]));
        }
    }
    bind(5, fixed.depth);
    bind(6, moving.depth);
    bind(7, far.depth);
    bind(8, atlas);
    bind(9, grid, GL_TEXTURE_3D);
    bind(10, c.probe ? 0 : GLuint(env), GL_TEXTURE_CUBE_MAP);
    bind(11, brdf);
}
void Renderer::draw(const Camera &c, int pass, bool zOnly, bool main) {
    Program &pg = zOnly ? (pass == 1 ? cut : depth)
                        : (pass == 0   ? opaque
                           : pass == 1 ? masked
                           : pass == 2 ? blend
                                       : water);
    bool started = false;
    const bool instanced = !args.has("no-instance");
    for (size_t i = 0; i < list.size();) {
        auto &a = list[i];
        int id = scene.items[a.id].mesh;
        auto &mesh = scene.meshes[id];
        auto &mat = scene.materials[mesh.material];
        if (((scene.court || scene.thames) && mat.name == "water" ? 3 : mat.mode) != pass) {
            ++i;
            continue;
        }
        if (!started) {
            common(pg, c);
            glEnable(GL_DEPTH_TEST);
            if (pass == 2) {
                glEnable(GL_BLEND);
                glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
                glDepthMask(GL_FALSE);
            }
            started = true;
        }
        mat4 matrices[48];
        int n = 0;
        do {
            matrices[n++] = list[i++].model;
        } while (instanced && pass != 2 && i < list.size() && n < 48 &&
                 scene.items[list[i].id].mesh == id && list[i].lod == a.lod && list[i].flip == a.flip);
        glUniformMatrix4fv(pg.location("model[0]"), n, GL_FALSE, glm::value_ptr(matrices[0]));
        if (mat.two || (zOnly && !main) || mat.name == "leaf")
            glDisable(GL_CULL_FACE);
        else
            glEnable(GL_CULL_FACE);
        glFrontFace(a.flip != c.reflected ? GL_CW : GL_CCW);
        if ((!zOnly || pass == 1) && pass != 3) {
            for (int unit = 0; unit < (zOnly ? 1 : 5); unit++) {
                int map = mat.maps[unit];
                bind(unit, map < 0 ? (unit == 2 ? normal : white) : textures[map]);
            }
            if (scene.thames && !zOnly)
                pg.set("family", thames::family(mat.name));
            if (scene.paris && !zOnly)
                pg.set("family", parisSurface(mat.name));
            pg.set("base", mat.base);
            pg.set("cutoff", mat.cut);
            pg.set("properties", vec4(mat.rough, mat.metal, mat.normalScale, mat.occStrength));
            pg.set("emission", mat.emission);
        }
        auto size = int(a.lod ? mesh.lod.size() : mesh.indices.size());
        auto offset = a.lod ? mesh.indices.size() * 4 : 0;
        glBindVertexArray(batches[id].array);
        glDrawElementsInstanced(GL_TRIANGLES, size, GL_UNSIGNED_INT, (void *)offset, n);
        stats.calls++;
        stats.tris += n * size / 3;
        stats.instances += n;
        stats.coarse += a.lod ? n : 0;
        if (main) {
            stats.mainCalls++;
            stats.mainTris += n * size / 3;
            if (pass == 1)
                stats.masks += n;
        }
    }
    glDisable(GL_BLEND);
    glDepthMask(GL_TRUE);
    glFrontFace(GL_CCW);
}
void Renderer::clear(const Target &t) {
    t.use();
    glDepthMask(GL_TRUE);
    glDepthFunc(GL_LESS);
    glClearColor(.2, .24, .29, 1);
    glClear(GL_DEPTH_BUFFER_BIT | GL_COLOR_BUFFER_BIT);
}
void Renderer::shadows(float angle) {
    if (scene.paris)
        return;
    auto refresh = [&](const Target &t, mat4 vp, int caster) {
        t.use();
        glDepthMask(GL_TRUE);
        glDepthFunc(GL_LESS);
        glClear(GL_DEPTH_BUFFER_BIT);
        Camera c{vp, sun * 43.f};
        if (scene.thames) {
            glEnable(GL_POLYGON_OFFSET_FILL);
            glPolygonOffset(1.35f, 2.f);
        }
        visibility(c, angle, caster);
        draw(c, 0, true);
        draw(c, 1, true);
        if (scene.thames)
            glDisable(GL_POLYGON_OFFSET_FILL);
    };
    bool force = args.has("refresh");
    if (!shadowValid || force) {
        refresh(fixed, nearVP, 1);
        refresh(far, farVP, 1);
        shadowValid = true;
        stats.shadow = 2;
    }
    float key = scene.thames ? riverTime + 40.f * float(riverEra) : angle;
    if (lastAngle != key || force) {
        refresh(moving, nearVP, 2);
        lastAngle = key;
        stats.dynamic = 1;
    }
}
void Renderer::skyPass(const Camera &c) {
    glDisable(GL_CLIP_DISTANCE0);
    glDisable(GL_CULL_FACE);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LEQUAL);
    background.use();
    if (scene.thames) {
        bind(14, textures.at(bed));
        background.set("time", riverTime);
    }
    background.set("unproject", glm::inverse(c.vp));
    background.set("eye", c.pos);
    glBindVertexArray(quad);
    glDrawArrays(GL_TRIANGLES, 0, 3);
    glDepthFunc(GL_LESS);
    stats.calls++;
    stats.tris++;
}
void Renderer::makeProbe() {
    if (!scene.court && !scene.riad)
        return;
    Target scratch(128, 128, GL_RGBA16F, true);
    vec3 eye = scene.riad ? vec3(0.f, 1.36f, 0.f) : vec3(0.f, .36f, 0.f);
    for (int i = 0; i < 6; i++) {
        vec3 direction(0);
        direction[i / 2] = i % 2 ? -1.f : 1.f;
        vec3 up = i / 2 == 1 ? vec3(0, 0, direction.y) : vec3(0, -1, 0);
        Camera c{glm::perspective(glm::radians(90.f), 1.f, .08f, 180.f) *
                     glm::lookAt(eye, eye + direction, up),
                 eye, false, true};
        clear(scratch);
        visibility(c, 0);
        draw(c, 0);
        draw(c, 1);
        skyPass(c);
        bind(10, env, GL_TEXTURE_CUBE_MAP);
        glCopyTexSubImage2D(GL_TEXTURE_CUBE_MAP_POSITIVE_X + i, 0, 0, 0, 0, 0, 128, 128);
    }
    glGenerateMipmap(GL_TEXTURE_CUBE_MAP);
    checkGL("probe");
}
void Renderer::accumulate(int sample) {
    if (!sample) {
        historyIndex = 0;
        return;
    }
    require(sample == 1 || historyIndex + 1 == sample, "stale history");
    int i = (sample - 1) % 2;
    history[i].use();
    mean.use();
    mean.set("sampleTex", 0);
    mean.set("previous", 1);
    mean.set("weight", 1.f / sample);
    bind(0, hdr.color);
    bind(1, history[1 - i].color);
    fullScreen(quad);
    historyIndex = sample;
    stats.calls++;
    stats.tris++;
}
void Renderer::resolveLens() {
    if (!lensResponse || debugView != 0)
        return;
    auto sample = linear().color.id;
    scatter->use();
    scatter->set("reciprocal", vec2(1.f / glare.w, 1.f / glare.h));
    scatter->set("opticalInput", 0);
    horizontal.use();
    scatter->set("widePass", 1);
    bind(0, sample);
    fullScreen(quad);
    glare.use();
    scatter->set("widePass", 2);
    bind(0, horizontal.color);
    fullScreen(quad);
    sensor.use();
    lensResponse->use();
    lensResponse->set("opticalInput", 0);
    lensResponse->set("haze", 1);
    lensResponse->set("reciprocal", vec2(1.f / w, 1.f / h));
    bind(0, sample);
    bind(1, glare.color);
    fullScreen(quad);
    stats.calls += 3;
    stats.tris += 3;
    sensorReady = true;
}
void Renderer::present(bool capture) {
    bool convert = !capture && device.srgb;
    if (capture) {
        require(output.fb != 0, "no capture target");
        output.use();
    } else {
        glBindFramebuffer(GL_FRAMEBUFFER, 0);
        glViewport(0, 0, device.w, device.h);
    }
    if (convert)
        glEnable(GL_FRAMEBUFFER_SRGB);
    else
        glDisable(GL_FRAMEBUFFER_SRGB);
    post.use();
    post.set("exposure", exposure);
    post.set("manual", int(!convert));
    post.set("bypass", int(args.has("bypass")));
    post.set("hdr", 0);
    bind(0, linear().color);
    fullScreen(quad);
    glDisable(GL_FRAMEBUFFER_SRGB);
    stats.calls++;
    stats.tris++;
}
void Renderer::render(const Frame &f, Timer *timer) {
    stats = {};
    auto mark = [&](int i) {
        if (timer)
            timer->mark(i);
    };
    const auto &p = f.p;
    if (scene.thames) {
        if (riverEra != int(p.angle))
            shadowValid = mirrorValid = false;
        riverEra = int(p.angle);
        riverTime = p.time;
        // Dynamic transforms are identical in all passes of this exposure.
        wakeCount = 0;
        if (riverModels.empty())
            riverModels.resize(scene.items.size());
        for (int i : actors) {
            auto &o = scene.items[i];
            auto &mesh = scene.meshes[o.mesh];
            mat4 m = thames::animate(o.model, mesh.motion, riverTime);
            riverModels[i] = m;
            if (wakeCount < int(wakes.size()) && scene.materials[mesh.material].name == "Hull" &&
                (mesh.era < 0 || mesh.era == riverEra))
                wakes[wakeCount++] = vec4(m[3].x, m[3].z, m[0].x, m[0].z);
        }
    }
    shadows(p.angle);
    mark(0);
    auto proj = scene.paris ? glm::perspective(glm::radians(32.727955f), float(w) / h, .35f, 1200.f)
                            : glm::perspective(glm::radians(55.f), float(w) / h, .1f, 180.f);
    vec3 direction = p.forward(), right = glm::normalize(glm::cross(direction, vec3(0, 1, 0))),
         up = glm::cross(right, direction);
    if (scene.thames) {
        proj = glm::perspective(glm::radians(51.f), float(w) / h, .12f, 1200.f);
        float roll = glm::radians(p.bank);
        right = cosf(roll) * right + sinf(roll) * up;
        up = glm::cross(right, direction);
    }
    vec3 pos = p.eye + right * f.lens.x + up * f.lens.y;
    proj[2][0] -= proj[0][0] * f.lens.x / f.focus;
    proj[2][1] -= proj[1][1] * f.lens.y / f.focus;
    mat4 view = glm::lookAt(pos, pos + direction, up);
    mat4 reflection = glm::translate(mat4(1), vec3(0, -.14f, 0)) * glm::scale(mat4(1), vec3(1, -1, 1));
    if (scene.thames)
        reflection = glm::scale(mat4(1), vec3(1, -1, 1));
    mat4 reflected = proj * view * reflection;
    if (scene.thames)
        reflected = glm::scale(mat4(1), vec3(.81f, .78f, 1)) * reflected;
    proj[2][0] -= 2 * f.jitter.x / w;
    proj[2][1] -= 2 * f.jitter.y / h;
    Camera c{proj * view, pos};
    bool planar = (scene.thames && !args.has("no-mirror")) ||
                  (f.planar && scene.court && Planes(c.vp).visible({{-3, -.071f, -3}, {3, -.069f, 3}}));
    if (planar && (!mirrorValid || (scene.thames && mirrorTime != riverTime) || reflected != mirrorVP ||
                   p.angle != refAngle || args.has("refresh"))) {
        clear(mirror);
        Camera rc{reflected, reflection * vec4(pos, 1), true};
        glEnable(GL_CLIP_DISTANCE0);
        visibility(rc, p.angle);
        draw(rc, 0);
        draw(rc, 1);
        skyPass(rc);
        mirrorValid = true;
        mirrorVP = reflected;
        mirrorTime = riverTime;
        refAngle = p.angle;
        stats.mirror++;
    }
    mark(1);
    clear(hdr);
    visibility(c, p.angle);
    if (args.has("prepass")) {
        // Offset the riad depth seed by two units. The colour pass
        // uses LESS, preserving the normal first-fragment tie break at coplanar joins.
        if (scene.riad) {
            glEnable(GL_POLYGON_OFFSET_FILL);
            glPolygonOffset(0.f, 2.f);
        }
        glColorMask(0, 0, 0, 0);
        draw(c, 0, true, true);
        glColorMask(1, 1, 1, 1);
        if (scene.riad)
            glDisable(GL_POLYGON_OFFSET_FILL);
        else
            glDepthFunc(GL_LEQUAL);
    }
    draw(c, 0, false, true);
    skyPass(c);
    mark(2);
    draw(c, 1, false, true);
    mark(3);
    if ((scene.court || scene.thames) && bed >= 0) {
        water.use();
        water.set("time", p.time);
        water.set("reflectionVP", mirrorVP);
        water.set("planar", int(planar));
        bind(12, mirror.color);
        bind(13, waves);
        bind(14, textures.at(bed));
        draw(c, 3, false, true);
    }
    draw(c, 2, false, true);
    mark(4);
    sensorReady = false;
    accumulate(f.sample);
    if (scene.thames && args.cmd == "film" && f.sample < args.num("spp", 8))
        return;
    if (args.cmd != "capture" || f.sample == 0 || f.sample == args.num("spp", 1))
        resolveLens();
    present(f.capture);
    mark(5);
}
vector<unsigned char> Renderer::pixels() const {
    vector<unsigned char> pixels(w * h * 3);
    output.use();
    glReadPixels(0, 0, w, h, GL_RGB, GL_UNSIGNED_BYTE, pixels.data());
    for (int y = 0; y < h / 2; y++)
        std::swap_ranges(pixels.begin() + 3 * y * w, pixels.begin() + 3 * (y + 1) * w,
                         pixels.begin() + 3 * (h - 1 - y) * w);
    return pixels;
}
vector<vec3> Renderer::radiance() const {
    vector<vec3> rgb(w * h);
    linear().use();
    glReadPixels(0, 0, w, h, GL_RGB, GL_FLOAT, rgb.data());
    for (int y = 0; y < h / 2; y++)
        std::swap_ranges(rgb.begin() + y * w, rgb.begin() + (y + 1) * w, rgb.begin() + (h - 1 - y) * w);
    return rgb;
}
} // namespace rr
