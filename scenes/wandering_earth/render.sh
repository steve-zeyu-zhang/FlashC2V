#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build out
case "${1-}:$#" in
  final:1) python3 title.py; python3 audio.py ;;
  layout:1) ;;
  *) echo 'usage: bash render.sh layout|final' >&2; exit 2 ;;
esac
blender -b --factory-startup --python-exit-code 1 -P scene.py -- "$1"
mv "build/$1.mp4" "out/$1.mp4"
