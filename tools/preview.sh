#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p runs
out="${1:-runs/canal-court.mp4}"
shift || true
build/linux-release/rr film --preview --width 1280 --height 720 --start 0 --fps 30 --frames 900 --spp 4 --shutter 135 "$@" |
 ffmpeg -hide_banner -v error -f rawvideo -pixel_format rgb24 -video_size 1280x720 -framerate 30 -i - -an -c:v libx264 -preset veryfast -threads 3 -crf 16 -vf 'scale=out_color_matrix=bt709,format=yuv420p' -colorspace bt709 -color_trc iec61966-2-1 -color_primaries bt709 -movflags +faststart -y "${out%.mp4}.partial.mp4"
mv -- "${out%.mp4}.partial.mp4" "$out"