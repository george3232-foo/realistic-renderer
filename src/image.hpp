#pragma once
#include "common.hpp"
namespace rr {
void writePng(const fs::path &, int w, int h, const unsigned char *topDown);
void writeExr(const fs::path &, int w, int h, const vec3 *topDown);
vec3 display(vec3 radiance);
void writePair(const fs::path &base, int w, int h, const vector<vec3> &rgb);
} // namespace rr