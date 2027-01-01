#include "gl.hpp"
namespace rr {
void checkGL(const string &stage) {
    const auto code = glGetError();
    require(code == GL_NO_ERROR, stage + " GL error: " + std::to_string(code));
}
void Device::close() {
    if (context)
        SDL_GL_DestroyContext(context);
    if (window)
        SDL_DestroyWindow(window);
    context = nullptr;
    window = nullptr;
}
Device::~Device() {
    close();
}
void Device::resize() {
    require(SDL_GetWindowSizeInPixels(window, &w, &h), "drawable size");
    if (SDL_GetWindowFlags(window) & SDL_WINDOW_MINIMIZED)
        w = h = 0;
}
Device::Device(int x, int y, bool visible, int interval, bool exact) {
    try {
        SDL_GL_ResetAttributes();
        SDL_GL_SetAttribute(SDL_GL_CONTEXT_MAJOR_VERSION, 3);
        SDL_GL_SetAttribute(SDL_GL_CONTEXT_MINOR_VERSION, 3);
        SDL_GL_SetAttribute(SDL_GL_CONTEXT_PROFILE_MASK, SDL_GL_CONTEXT_PROFILE_CORE);
        SDL_GL_SetAttribute(SDL_GL_DOUBLEBUFFER, 1);
        SDL_GL_SetAttribute(SDL_GL_FRAMEBUFFER_SRGB_CAPABLE, 1);
        SDL_Rect display{};
        const bool borderless = exact && visible &&
                                SDL_GetDisplayBounds(SDL_GetPrimaryDisplay(), &display) &&
                                (x >= display.w || y >= display.h);
        SDL_WindowFlags flags = SDL_WINDOW_OPENGL | (exact ? 0 : SDL_WINDOW_RESIZABLE) |
                                (visible ? 0 : SDL_WINDOW_HIDDEN) |
                                (borderless ? SDL_WINDOW_BORDERLESS : 0);
        window = SDL_CreateWindow("Canal Court  |  Realistic Renderer", x, y, flags);
        require(window, "SDL window: " + string(SDL_GetError()));
        if (borderless) {
            SDL_SetWindowPosition(window, display.x, display.y);
            SDL_SyncWindow(window);
        }
        context = SDL_GL_CreateContext(window);
        require(context, "SDL GL 3.3: " + string(SDL_GetError()));
        require(gladLoadGL((GLADloadfunc)SDL_GL_GetProcAddress) != 0 && GLAD_GL_VERSION_3_3,
                "OpenGL 3.3 unavailable");
        bool set = SDL_GL_SetSwapInterval(interval);
        bool queried = SDL_GL_GetSwapInterval(&swap);
        if (!queried)
            swap = -9;
        resize();
        if (exact)
            require(w == x && h == y, "drawable differs from requested size: " + std::to_string(w) +
                                          "x" + std::to_string(h));
        auto str = [](GLenum k) { return string(reinterpret_cast<const char *>(glGetString(k))); };
        auto integer = [](GLenum k) {
            GLint v;
            glGetIntegerv(k, &v);
            return v;
        };
        GLint encoding = 0;
        glGetFramebufferAttachmentParameteriv(GL_FRAMEBUFFER, GL_BACK_LEFT,
                                              GL_FRAMEBUFFER_ATTACHMENT_COLOR_ENCODING, &encoding);
        srgb = encoding == GL_SRGB;
        glGetQueryiv(GL_TIMESTAMP, GL_QUERY_COUNTER_BITS, &bits);
        int profile = integer(GL_CONTEXT_PROFILE_MASK);
        require(profile & GL_CONTEXT_CORE_PROFILE_BIT, "not core");
        const auto *mode = SDL_GetCurrentDisplayMode(SDL_GetDisplayForWindow(window));
        info = {{"renderer", str(GL_RENDERER)},
                {"vendor", str(GL_VENDOR)},
                {"version", str(GL_VERSION)},
                {"glsl", str(GL_SHADING_LANGUAGE_VERSION)},
                {"driver", SDL_GetCurrentVideoDriver()},
                {"SDL", SDL_GetVersion()},
                {"profile", profile},
                {"timestamp_bits", bits},
                {"drawable", {w, h}},
                {"refresh_hz", mode ? mode->refresh_rate : 0},
                {"srgb_backbuffer", srgb},
                {"swap_interval", swap},
                {"swap_request_ok", set},
                {"ubo_alignment", integer(GL_UNIFORM_BUFFER_OFFSET_ALIGNMENT)},
                {"max_ubo", integer(GL_MAX_UNIFORM_BLOCK_SIZE)},
                {"max_texture", integer(GL_MAX_TEXTURE_SIZE)},
                {"samplers", integer(GL_MAX_TEXTURE_IMAGE_UNITS)},
                {"attributes", integer(GL_MAX_VERTEX_ATTRIBS)},
                {"build", RR_BUILD}};
        int n = integer(GL_NUM_EXTENSIONS);
        for (int i = 0; i < n; i++)
            info["extensions"].push_back(
                reinterpret_cast<const char *>(glGetStringi(GL_EXTENSIONS, i)));
        checkGL("device init");
    } catch (...) {
        close();
        throw;
    }
}
void Device::verify(const string &expected) const {
    string device = info.at("renderer");
    string lc = device;
    for (char &c : lc)
        c = char(std::tolower((unsigned char)c));
    for (auto s : {"llvmpipe", "softpipe", "swiftshader", "software rasterizer"})
        require(lc.find(s) == string::npos, "software: " + device);
    require(device.find(expected) != string::npos,
            "expected adapter '" + expected + "', got '" + device + "'");
}
Program::Program(const string &vs, const string &fsSrc, const string &defines, const string &label)
    : id(glCreateProgram()) {
    auto start = now();
    char log[4096];
    GLint ok = 0;
    auto compile = [&](GLenum type, const string &code) {
        Name<shDel> sh(glCreateShader(type));
        string src = "#version 330 core\n" + defines + "\n" + code;
        const char *p = src.c_str();
        glShaderSource(sh, 1, &p, nullptr);
        glCompileShader(sh);
        glGetShaderiv(sh, GL_COMPILE_STATUS, &ok);
        if (!ok) {
            glGetShaderInfoLog(sh, sizeof log, nullptr, log);
            throw std::runtime_error(label + " shader: " + log);
        }
        glAttachShader(id, sh);
    };
    compile(GL_VERTEX_SHADER, vs);
    compile(GL_FRAGMENT_SHADER, fsSrc);
    glLinkProgram(id);
    glGetProgramiv(id, GL_LINK_STATUS, &ok);
    if (!ok) {
        glGetProgramInfoLog(id, sizeof log, nullptr, log);
        throw std::runtime_error(label + " link: " + log);
    }
    compileTimes.push_back({{"program", label}, {"ms", (now() - start) * 1e3}});
}
Target::Target(int x, int y, GLenum format, bool depthWanted) : w(x), h(y), fb(framebuffer()) {
    require(x > 0 && y > 0, "zero target");
    use();
    auto attach = [&](GLenum f, bool z) {
        Texture t = texture();
        bind(0, t);
        glTexImage2D(GL_TEXTURE_2D, 0, f, w, h, 0, z ? GL_DEPTH_COMPONENT : GL_RGBA, GL_FLOAT, nullptr);
        for (auto p : {GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER})
            glTexParameteri(GL_TEXTURE_2D, p, z ? GL_NEAREST : GL_LINEAR);
        for (auto p : {GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T})
            glTexParameteri(GL_TEXTURE_2D, p, GL_CLAMP_TO_EDGE);
        glFramebufferTexture2D(GL_FRAMEBUFFER, z ? GL_DEPTH_ATTACHMENT : GL_COLOR_ATTACHMENT0,
                               GL_TEXTURE_2D, t, 0);
        bytes += size_t(w) * h * (f == GL_RGBA32F ? 16 : f == GL_RGBA16F ? 8 : 4);
        return t;
    };
    if (format)
        color = attach(format, false);
    else {
        glDrawBuffer(GL_NONE);
        glReadBuffer(GL_NONE);
    }
    if (depthWanted)
        depth = attach(GL_DEPTH_COMPONENT24, true);
    require(glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE,
            "incomplete framebuffer");
    bind(0, 0);
    glBindFramebuffer(GL_FRAMEBUFFER, 0);
    checkGL("allocate target");
}
void Timer::collect(vector<Times> &samples, int before) {
    if (!enabled)
        return;
    for (auto &slot : ring) {
        if (slot.id < 0 || slot.id >= before)
            continue;
        GLint ready = 0;
        glGetQueryObjectiv(slot.q[Passes], GL_QUERY_RESULT_AVAILABLE, &ready);
        if (!ready)
            continue;
        GLuint64 ticks[Passes + 1];
        bool ordered = true;
        auto &out = samples.at(slot.id);
        for (int i = 0; i <= Passes; i++) {
            glGetQueryObjectui64v(slot.q[i], GL_QUERY_RESULT, &ticks[i]);
            if (i) {
                ordered &= ticks[i] >= ticks[i - 1];
                out.pass[i - 1] = double(ticks[i] - ticks[i - 1]) * 1e-6;
            }
        }
        out.gpu = ordered ? double(ticks[Passes] - ticks[0]) * 1e-6 : -1;
        slot.id = -1;
    }
}
} // namespace rr