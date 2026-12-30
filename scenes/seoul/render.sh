#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $# == 1 && ($1 == final || $1 == layout) ]] || { echo 'Usage: bash render.sh layout|final' >&2; exit 2; }
mode=$1
mkdir -p out build/"$mode" .tmp
export TMPDIR=$PWD/.tmp OPENBLAS_NUM_THREADS=1
python3 prepare.py
sound=(-an)
quality=16
if [[ $mode == final ]]; then
    quality=15
    python3 surfaces.py
    python3 audio.py
    blender -b -t 24 --python-exit-code 1 -P scene.py -P probes.py -- final >.tmp/probes.log 2>&1 || { tail -35 .tmp/probes.log >&2; exit 1; }
    # Deepen only the lowest shadows by one 10-bit step before dithering.
    sound=(-i build/audio.wav -map 0:v -map 1:a -c:a aac -b:a 256k -vf "format=yuv420p10le,lutyuv=y='val-between(val,66,124)',format=yuv420p,noise=c0s=3:c0f=t+u")
fi
start=$SECONDS
pids=()
for first in 0 169 337 505; do
    last=$((first+167))
    if ((first==0)); then last=168; fi
    log=.tmp/"$mode-$first.log"
    ( blender -b -t 8 --python-exit-code 1 -P scene.py -s "$first" -e "$last" -a -- "$mode" >"$log" 2>&1 || { tail -35 "$log" >&2; exit 1; }
      echo "$mode frames $first to $last completed" >&2 ) &
    pids+=($!)
done
for p in "${pids[@]}"; do wait "$p"; done
echo "Rendered $mode in $((SECONDS-start)) s" >&2
ffmpeg -xerror -v error -y -framerate 24 -start_number 0 -i "build/$mode/f%04d.png" "${sound[@]}" -c:v libx264 -preset fast -crf "$quality" -pix_fmt yuv420p -movflags +faststart "build/$mode.mp4"
mv "build/$mode.mp4" "out/$mode.mp4"
