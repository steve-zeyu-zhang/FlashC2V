#!/bin/bash
# Environment of FastH3-Omni (MiniMax-H3 in NVFP4) with FastVideo; needs a driver for CUDA 13.
set -e; cd "$(dirname "$0")/.."; mkdir -p third_party/fastvideo
[ -d envs/fasth3 ] || python3.12 -m venv envs/fasth3
envs/fasth3/bin/pip install -q uv
UV_TORCH_BACKEND=cu130 VIRTUAL_ENV=$PWD/envs/fasth3 envs/fasth3/bin/uv pip install "fastvideo[fasth3]" av
curl -sSfL -o third_party/fastvideo/basic_fasth3_omniref_pdd.py \
  https://raw.githubusercontent.com/hao-ai-lab/FastVideo/4b54afe2434baa3811baf746a406174a5948e9ce/examples/inference/basic/basic_fasth3_omniref_pdd.py
echo "FastH3 ready"
