#!/bin/bash
# Blender 4.5.18 in tools/blender and a Python environment for the scene code, the city data and the finishing steps.
set -e; cd "$(dirname "$0")/.."; mkdir -p tools
if [ ! -x tools/blender/blender ]; then
  cd tools; V=blender-4.5.18-linux-x64.tar.xz
  curl -sSfLO https://download.blender.org/release/Blender4.5/$V
  curl -sSf https://download.blender.org/release/Blender4.5/blender-4.5.18.sha256 | grep linux-x64.tar.xz | sha256sum -c
  mkdir -p blender; tar xf $V -C blender --strip-components=1; rm $V; cd ..
fi
[ -d envs/base ] || python3 -m venv envs/base
envs/base/bin/pip install -q numpy scipy pillow opencv-python-headless lxml mapbox-earcut laspy lazrs duckdb huggingface_hub
tools/blender/blender -b --version | head -1
echo "Now run: source env/activate.sh"
