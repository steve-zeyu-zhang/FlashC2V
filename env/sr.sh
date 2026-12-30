#!/bin/bash
# Environment of Kandinsky VSR 2.0 (super-resolution) and MiniMax-H3 BF16; both run in diffusers.
set -e; cd "$(dirname "$0")/.."
[ -d envs/diffusers ] || python3.12 -m venv envs/diffusers
P="envs/diffusers/bin/pip install -q"
$P torch==2.9.1 torchvision==0.24.1 --index-url https://download.pytorch.org/whl/cu128
$P "diffusers>=0.43" transformers accelerate safetensors imageio imageio-ffmpeg opencv-python-headless ftfy av
$P --no-deps "nvidia-cudnn-cu12>=9.15"   # bf16 3D convolutions are very slow with older versions
envs/diffusers/bin/python -c "from diffusers import Kandinsky6SRPipeline, ModularPipeline; print('diffusers ready')"
