#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $# == 1 && ( $1 == final || $1 == layout ) ]] || { echo 'Use bash render.sh final or bash render.sh layout' >&2; exit 2; }
mode=$1
mkdir -p "build/$mode" out
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
if [[ prepare.py -nt build/day.png || ! -s build/horizon.npz || ! -s build/city.npz || ! -s build/bays.png ]]; then python3 prepare.py; fi
if [[ detail.py -nt build/details.npz ]]; then python3 detail.py; fi
name=$mode
if [[ $mode == final ]]; then
 python3 audio.py
 if [[ probes.py -nt build/probes.npz || build/city.npz -nt build/probes.npz ]]; then
  blender -b -t 8 --python-exit-code 1 -P probes.py
 fi
 if [[ surfaces.py -nt build/materials.npz || build/probes.npz -nt build/materials.npz || build/day.png -nt build/materials.npz || ! -s build/distant.png || ! -s build/finish.png || ! -s build/panels.png || ! -s build/graphics.png || ! -s build/reflections.png ]]; then
  python3 surfaces.py
 fi
fi
start=$SECONDS
# Only reuse a contiguous run of intact frames from this scene revision.
mapfile -t first < <(python3 - "$mode" <<'PYTHON'
import sys,os
from PIL import Image
files=['scene.py','out/camera.json','prepare.py','detail.py','build/details.npz','build/city.npz','build/horizon.npz']
if sys.argv[1]=='final':files.extend(['build/'+f for f in ('day.png','distant.png','bays.png','materials.npz','panels.png','finish.png','reflections.png','graphics.png')])
stamp=max(map(os.path.getmtime,files))
for i in range(4):
 a,b=i*577//4,(i+1)*577//4
 while a<b:
  f='build/%s/f%04d.png'%(sys.argv[1],a)
  try:
   if os.path.getmtime(f)<stamp:break
   with Image.open(f) as image:image.verify()
  except (OSError,ValueError,SyntaxError):break
  a+=1
 print(a)
PYTHON
)
pids=()
for i in {0..3}; do
 a=${first[$i]}
 b=$(((i+1)*577/4-1))
 echo "$mode range $i starting at $a" >&2
 if (( a>b )); then continue; fi
 blender -b -t 8 --python-exit-code 1 -P scene.py -s "$a" -e "$b" -a -- "$mode" > "${TMPDIR:-build}/$mode-$i.log" 2>&1 &
 pids[$i]=$!
done
for i in "${!pids[@]}"; do
 if ! wait "${pids[$i]}"; then tail -60 "${TMPDIR:-build}/$mode-$i.log" >&2; exit 1; fi
 echo "$mode finished range $i in $((SECONDS-start)) seconds" >&2
done
filter=scale=out_color_matrix=bt709:out_range=tv
if [[ $mode == final ]]; then
 filter+=,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709
fi
encode=(-vf "$filter" -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:v libx264 -threads 20 -crf 15 -preset fast -pix_fmt yuv420p -movflags +faststart)
if [[ $mode == final ]]; then
 python3 film.py | ffmpeg -v error -xerror -y -f rawvideo -pix_fmt rgb24 -s:v 1920x1080 -framerate 24 -i - -i build/audio.wav \
  -map 0:v:0 -map 1:a:0 -c:a aac -b:a 256k "${encode[@]}" "build/$name.mp4"
else
 ffmpeg -v error -xerror -y -framerate 24 -start_number 0 -i "build/$mode/f%04d.png" -an "${encode[@]}" "build/$name.mp4"
fi
mv "build/$name.mp4" "out/$name.mp4"
