#pragma once
#include <SDL3/SDL.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <glad/gl.h>
#include <glm/glm.hpp>
#include <glm/gtc/matrix_transform.hpp>
#include <glm/gtc/type_ptr.hpp>
#include <iostream>
#include <json.hpp>
#include <map>
#include <memory>
#include <openssl/evp.h>
#include <optional>
#include <span>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
namespace rr {
namespace fs = std::filesystem;
using std::string;
using std::vector;
using json = nlohmann::json;
using glm::mat3;
using glm::mat4;
using glm::vec2;
using glm::vec3;
using glm::vec4;
inline fs::path root = RR_ROOT;
inline double now() {
    return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
}
inline void require(bool ok, const string &reason) {
    if (!ok)
        throw std::runtime_error(reason);
}
inline string load(const fs::path &path) {
    std::ifstream in(path, std::ios::binary);
    require(bool(in), "cannot open " + path.string());
    return {std::istreambuf_iterator<char>(in), {}};
}
inline json readJson(const fs::path &path) {
    return json::parse(load(path));
}
inline void save(const fs::path &path, const string &bytes) {
    if (path.has_parent_path())
        fs::create_directories(path.parent_path());
    auto tmp = path.string() + ".part";
    std::ofstream out(tmp, std::ios::binary);
    out.write(bytes.data(), bytes.size());
    out.close();
    require(bool(out), "cannot write " + tmp);
    fs::rename(tmp, path);
}
inline void report(const fs::path &path, const json &value) {
    save(path, value.dump(2) + "\n");
}
inline string hash(const string &data) {
    unsigned char buf[EVP_MAX_MD_SIZE];
    unsigned len = 0;
    require(EVP_Digest(data.data(), data.size(), buf, &len, EVP_sha256(), nullptr) == 1,
            "digest failed");
    string s;
    for (unsigned i = 0; i < len; i++) {
        const char *h = "0123456789abcdef";
        s += h[buf[i] >> 4];
        s += h[buf[i] & 15];
    }
    return s;
}
struct Args {
    string cmd;
    std::map<string, string> opts;
    Args(int argc, char **argv) {
        cmd = fs::path(argv[0]).filename();
        if (cmd.starts_with("rr-"))
            cmd.erase(0, 3);
        else
            cmd = "";
        for (int i = 1; i < argc; i++) {
            string a = argv[i];
            if (!a.starts_with("--")) {
                require(cmd.empty(), "unexpected: " + a);
                cmd = a;
                continue;
            }
            a.erase(0, 2);
            require(!opts.contains(a), "duplicate option: " + a);
            opts[a] = (i + 1 < argc && !string(argv[i + 1]).starts_with("--")) ? argv[++i] : "true";
        }
        if (opts.contains("root"))
            root = fs::absolute(opts.at("root"));
    }
    string get(string k, string fallback = "") const {
        auto it = opts.find(k);
        return it == opts.end() ? fallback : it->second;
    }
    bool has(string k) const { return opts.contains(k); }
    int num(string k, int d) const { return has(k) ? std::stoi(get(k)) : d; }
    float real(string k, float d) const { return has(k) ? std::stof(get(k)) : d; }
};
inline float radical(int n, int base) {
    float f = 1, r = 0;
    while (n > 0) {
        f /= base;
        r += f * (n % base);
        n /= base;
    }
    return r;
}
} // namespace rr