#!/bin/bash
# macOS with Metal, Xcode Command Line Tools and FFmpeg including libx264.
# ./render.sh
# ./render.sh previews # six spaced JPGs for a quick lighting test
set -euo pipefail
cd "$(dirname "$0")"
clang++ -fobjc-arc -O3 -std=c++17 dust.mm -framework Foundation -framework Metal -o dust-render
width=${WIDTH:-1080}
height=$((width * 16 / 9))
count=${COUNT:-4500000}
samples=${SAMPLES:-12}
ff=(ffmpeg -y -hide_banner -loglevel error -f rawvideo -pixel_format rgba -framerate 30 -video_size "${width}x${height}" -i -)
if [ "${1:-}" = previews ]; then
    ./dust-render "$width" "${START:-0}" "${STOP:-180}" "${STEP:-30}" "$count" "$samples" |
    "${ff[@]}" -q:v 2 -pix_fmt yuvj444p -start_number 0 "preview-%02d.jpg"
else
    ./dust-render "$width" 0 180 1 "$count" "$samples" |
    "${ff[@]}" -an -c:v libx264 -vf 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709' \
       -crf 11 -tune grain -preset veryfast -threads 4 \
       -color_range tv -colorspace bt709 -color_trc bt709 -color_primaries bt709 \
       -movflags +faststart dust.mp4
fi
