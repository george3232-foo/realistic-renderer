#pragma once
#include "common.hpp"
namespace rr {
void checkGL(const string &stage);
struct Video {
    Video() { require(SDL_Init(SDL_INIT_VIDEO), SDL_GetError()); }
    ~Video() { SDL_Quit(); }
};
struct Device {
    SDL_Window *window = nullptr;
    SDL_GLContext context = nullptr;
    int w = 0, h = 0, swap = -9, bits = 0;
    bool srgb = false;
    json info;
    Device(int x, int y, bool visible, int interval, bool exact = false);
    Device(const Device &) = delete;
    ~Device();
    void close();
    void resize();
    void verify(const string &expected) const;
    void flip() const { require(SDL_GL_SwapWindow(window), "swap: " + string(SDL_GetError())); }
};
// Every name is destroyed while its context is current. Count outstanding application objects in tests.
inline int live = 0;
template <void (*del)(GLuint)> struct Name {
    GLuint id = 0;
    Name() = default;
    explicit Name(GLuint v) : id(v) { live += v != 0; }
    Name(Name &&o) noexcept : id(std::exchange(o.id, 0)) {}
    Name &operator=(Name &&o) noexcept {
        std::swap(id, o.id);
        return *this;
    }
    ~Name() {
        if (id) {
            del(id);
            --live;
        }
    }
    operator GLuint() const { return id; }
};
inline void texDel(GLuint v) {
    glDeleteTextures(1, &v);
}
inline void bufDel(GLuint v) {
    glDeleteBuffers(1, &v);
}
inline void vaoDel(GLuint v) {
    glDeleteVertexArrays(1, &v);
}
inline void fboDel(GLuint v) {
    glDeleteFramebuffers(1, &v);
}
inline void pgDel(GLuint v) {
    glDeleteProgram(v);
}
inline void shDel(GLuint v) {
    glDeleteShader(v);
}
using Texture = Name<texDel>;
using Buffer = Name<bufDel>;
using Vao = Name<vaoDel>;
using Fbo = Name<fboDel>;
inline Texture texture() {
    GLuint v;
    glGenTextures(1, &v);
    return Texture(v);
}
inline Buffer buffer() {
    GLuint v;
    glGenBuffers(1, &v);
    return Buffer(v);
}
inline Vao vao() {
    GLuint v;
    glGenVertexArrays(1, &v);
    return Vao(v);
}
inline Fbo framebuffer() {
    GLuint v;
    glGenFramebuffers(1, &v);
    return Fbo(v);
}
struct Program {
    Name<pgDel> id;
    std::map<string, GLint, std::less<>> loc;
    Program(const string &vs, const string &fsSrc, const string &defines = "",
            const string &label = "");
    void use() const { glUseProgram(id); }
    GLint location(const char *name) {
        auto it = loc.find(name);
        if (it != loc.end())
            return it->second;
        return loc[name] = glGetUniformLocation(id, name);
    }
    void set(const char *key, int v) { glUniform1i(location(key), v); }
    void set(const char *key, float v) { glUniform1f(location(key), v); }
    void set(const char *key, vec2 v) { glUniform2fv(location(key), 1, glm::value_ptr(v)); }
    void set(const char *key, vec3 v) { glUniform3fv(location(key), 1, glm::value_ptr(v)); }
    void set(const char *key, vec4 v) { glUniform4fv(location(key), 1, glm::value_ptr(v)); }
    void set(const char *key, const mat4 &m) {
        glUniformMatrix4fv(location(key), 1, GL_FALSE, glm::value_ptr(m));
    }
};
inline json compileTimes = json::array();
inline void bind(int unit, GLuint tex, GLenum target = GL_TEXTURE_2D) {
    glActiveTexture(GL_TEXTURE0 + unit);
    glBindTexture(target, tex);
}
struct Target {
    int w = 0, h = 0;
    size_t bytes = 0;
    Fbo fb;
    Texture color, depth;
    Target() = default;
    Target(int x, int y, GLenum format, bool depthWanted);
    void use() const {
        glBindFramebuffer(GL_FRAMEBUFFER, fb);
        glViewport(0, 0, w, h);
    }
};
struct Fence {
    GLsync handle = nullptr;
    ~Fence() {
        if (handle)
            glDeleteSync(handle);
    }
    Fence() = default;
    Fence(const Fence &) = delete;
    void put() {
        require(!handle, "busy fence");
        handle = glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE, 0);
        require(handle, "no fence");
    }
    void wait() {
        if (!handle)
            return;
        GLenum r = glClientWaitSync(handle, GL_SYNC_FLUSH_COMMANDS_BIT, 5000000000ull);
        require(r == GL_CONDITION_SATISFIED || r == GL_ALREADY_SIGNALED, "GPU timeout");
        glDeleteSync(handle);
        handle = nullptr;
    }
};
constexpr int Passes = 6;
inline const std::array<string, Passes> labels = {"shadow", "mirror",      "opaque_sky",
                                                  "masked", "water_blend", "output"};
struct Times {
    double gpu = -1;
    std::array<double, Passes> pass{};
};
// A busy slot drops a sample; it never forces a read or changes the owning frame ID.
class Timer {
    struct Slot {
        GLuint q[Passes + 1]{};
        int id = -1;
    };
    std::array<Slot, 8> ring{};
    Slot *cur = nullptr;
    int cursor = 0;
    bool enabled;

  public:
    explicit Timer(bool active) : enabled(active) {
        if (enabled)
            for (auto &s : ring)
                glGenQueries(Passes + 1, s.q);
    }
    ~Timer() {
        if (enabled)
            for (auto &s : ring)
                glDeleteQueries(Passes + 1, s.q);
    }
    void collect(vector<Times> &samples, int before = INT_MAX);
    void begin(int id, vector<Times> &samples) {
        if (!enabled)
            return;
        collect(samples, id - 2);
        auto &s = ring[cursor++ % ring.size()];
        cur = s.id == -1 ? &s : nullptr;
        if (cur) {
            cur->id = id;
            glQueryCounter(cur->q[0], GL_TIMESTAMP);
        }
    }
    void mark(int index) {
        if (cur)
            glQueryCounter(cur->q[index + 1], GL_TIMESTAMP);
    }
};
void probe(const Args &);
} // namespace rr