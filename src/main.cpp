#include "runtime.hpp"
namespace rr {
void cook(const Args &);
}
int main(int argc, char **argv) {
    try {
        rr::Args a(argc, argv);
        if (a.has("help") || a.cmd.empty() || a.cmd == "help") {
            std::cout << R"DOC(Canal Court | C++20, SDL3, desktop GL 3.3 Core
  rr probe    [--expect TEXT] [--lifecycle --cycles 100] [--out FILE.json]
  rr cook     [--spp 24]                 bake static indirect lighting
  rr view     [--tour] [--live] [--adaptive] [--seconds N]
  rr capture  --out PREFIX [--time SEC] [--planar] [--exr] [--spp N] [--optics] [--aperture M --focus M]
  rr reference --out PREFIX [--spp 32]  CPU lighting guide
  rr stream   --out DIR                 cold paving texture replacement trial
  rr check    --out DIR                 run rest, wake and collision checks
  rr bench    --out DIR [--profile uhd720|gtx1080] [--runs N] [--paced]
  rr film     --out DIR [--first I] [--frames N] [--fps N] [--spp N]
              [--start SEC] [--shutter DEGREES] [--aperture METRES] [--focus METRES]
  Common: --root PROJECT --width W --height H --scene canal-court|riad|paris|thames|chart|FILE.glb
  View: WASD walk, click to look, E door, Space live water, R tour, 1..6 views,
        Tab diagnostics, F fullscreen, Esc release mouse or exit.
)DOC";
            return 0;
        }
        const std::string names =
            " help root profile spec scene expect optics out width height debug ev time x y z yaw "
            "pitch angle "
            "pose spp frames first runs start mode fps aperture shutter focus seconds cycles warmup "
            "trim lifecycle planar hidden no-instance no-cull no-shadow no-mirror refresh "
            "unlit-preview prepass "
            "vertex-sky "
            "receiver beacon dense-trees bypass exr lod live adaptive tour paced linear-only preview ";
        for (const auto &[key, value] : a.opts)
            rr::require(!key.empty() && names.find(" " + key + " ") != std::string::npos,
                        "unknown option --" + key);
        if (a.cmd == "probe")
            rr::probe(a);
        else if (a.cmd == "cook" || a.cmd == "reference")
            rr::cook(a);
        else
            rr::run(a);
        return 0;
    } catch (const std::exception &e) {
        std::cerr << "rr: " << e.what() << '\n';
        return 1;
    }
}
