#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
clang++ -fobjc-arc -O3 -std=c++17 -framework Metal -framework Foundation engine.mm -o engine
./engine coast.metal 1080 1350 0 150 60 14 | ffmpeg -v error -y -f rawvideo -pixel_format rgba -video_size 1080x1350 -framerate 60 -i - -an \
 -c:v libx264 -vf 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709' \
 -colorspace bt709 -color_trc bt709 -color_primaries bt709 -color_range tv -crf 12 -threads 4 -preset fast -movflags +faststart coast.mp4
