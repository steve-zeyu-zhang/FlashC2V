#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $# == 1 && ($1 == layout || $1 == final) ]] || { echo 'Use bash render.sh layout or bash render.sh final' >&2; exit 2; }
mode=$1
export TMPDIR="$PWD/.tmp" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
d="$TMPDIR/$mode"
workers=7
if [[ $mode == final ]]; then workers=6; fi
mkdir -p out build "$d"
python3 flight.py
python3 model.py "$mode"
if [[ $mode == final ]]; then
    python3 audio.py
    g++ -O3 -ffast-math -fopenmp lens.cpp -o build/lens
    blender -b -t 16 --python-exit-code 1 -P scene.py -- final
fi
start=$SECONDS
pids=()
for ((i=0;i<workers;i++)); do
    lo=$((i*577/workers))
    hi=$(((i+1)*577/workers-1))
    blender -b -t "$((32/workers))" --python-exit-code 1 -P scene.py -o "$d/f" -s "$lo" -e "$hi" -a -- "$mode" >"$d/$i.log" 2>&1 &
    pids+=("$!")
done
for i in "${!pids[@]}"; do
    wait "${pids[$i]}" || { tail -n 35 "$d/$i.log" >&2; exit 1; }
    echo "$mode worker $((i+1)) of $workers finished" >&2
done
echo "577 frames rendered in $((SECONDS-start)) seconds" >&2
if [[ $mode == layout ]]; then
    ffmpeg -hide_banner -loglevel warning -y -framerate 24 -start_number 0 -i "$d/f%04d.tga" -c:v libx264 -preset fast -crf 15 -pix_fmt yuv420p -movflags +faststart "$d/layout.mp4"
    mv "$d/layout.mp4" out/layout.mp4
else
    ffmpeg -hide_banner -loglevel error -framerate 24 -start_number 0 -i "$d/f%04d.tga" -f rawvideo -pix_fmt rgb24 - | \
     OMP_NUM_THREADS=6 build/lens | \
     ffmpeg -hide_banner -loglevel error -y -f rawvideo -pixel_format rgb24 -video_size 1920x1080 -framerate 24 -i - -i build/audio.wav -map 0:v -map 1:a:0 -c:a aac -b:a 256k -c:v libx264 -threads 20 -preset fast -crf 14 -pix_fmt yuv420p -movflags +faststart "$d/film.mp4"
    mv "$d/film.mp4" out/final.mp4
fi
