#pragma once
#include "renderer.hpp"
namespace rr {
struct Adaptive {
    std::array<double, 60> block{};
    int n = 0, hot = 0, cool = 0, tier = 0;
    bool observe(double gpu, double cpu) {
        if (!(gpu > 0) || cpu >= 8) {
            n = hot = cool = 0;
            return false;
        }
        block[n++] = gpu;
        if (n != 60)
            return false;
        n = 0;
        std::sort(block.begin(), block.end());
        double p95 = block[56];
        hot = p95 > 28 ? hot + 1 : 0;
        cool = p95 < 22 ? cool + 1 : 0;
        int next = std::clamp(tier + (hot >= 2) - (cool >= 4), 0, 2);
        if (next == tier)
            return false;
        tier = next;
        hot = cool = 0;
        return true;
    }
    float scale() const { return 1.f - .1f * tier; }
};
void benchmark(Renderer &, const Route &, const json &, double);
void viewer(Renderer &, const Route &, Pose);
void film(Renderer &, const Route &);
void checks(Renderer &, const Route &);
} // namespace rr