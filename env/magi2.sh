#!/bin/bash
# MAGI-2 with our patch: experts streamed from host memory (BF16) or packed in 4 bit (NVFP4), and the 23:9 format.
# flash-attn is compiled, so CUDA_HOME has to point to a CUDA 12.8 toolkit.
set -e; cd "$(dirname "$0")/.."; ROOT=$PWD; mkdir -p third_party; : "${CUDA_HOME:?set CUDA_HOME to a CUDA 12.8 toolkit}"
if [ ! -d third_party/MAGI-2 ]; then
  git clone -q https://github.com/SandAI-org/MAGI-2 third_party/MAGI-2
  git -C third_party/MAGI-2 checkout -q bb7cae9e853ea0e598c585470ec6cc4bbeffaffe
  git -C third_party/MAGI-2 apply "$ROOT/patches/magi2.patch"
fi
[ -d envs/magi2 ] || python3.12 -m venv envs/magi2
P="envs/magi2/bin/pip install -q"
$P torch==2.9.1 torchvision==0.24.1 --index-url https://download.pytorch.org/whl/cu128
grep -vE '^(torch|torchvision|flash-attn)([=<>]|$)' third_party/MAGI-2/requirements.txt > envs/magi2/requirements.txt
$P -r envs/magi2/requirements.txt ninja packaging wheel setuptools psutil
$P --no-deps "nvidia-cudnn-cu12>=9.15"
PATH="$CUDA_HOME/bin:$PWD/envs/magi2/bin:$PATH" $P --no-build-isolation --no-binary flash-attn "flash-attn>=2.7.4"
echo "MAGI-2 ready"
