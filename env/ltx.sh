#!/bin/bash
# Environment of LTX-2.5. The NVFP4 kernels are compiled, so CUDA_HOME has to point to a CUDA 12.8 toolkit.
set -e; cd "$(dirname "$0")/.."; mkdir -p third_party
[ -d third_party/LTX-2 ] || git clone -q https://github.com/Lightricks/LTX-2 third_party/LTX-2
git -C third_party/LTX-2 checkout -q c3a7efb18256cba2d76cc32f5b47811d7c9ad642
[ -d envs/ltx ] || python3.12 -m venv envs/ltx
P="envs/ltx/bin/pip install -q"
$P torch==2.9.1 torchvision==0.24.1 torchaudio==2.9.1 --index-url https://download.pytorch.org/whl/cu128
$P -e third_party/LTX-2/packages/ltx-core -e third_party/LTX-2/packages/ltx-pipelines ninja setuptools wheel packaging "triton>=3.0"
$P --no-deps "nvidia-cudnn-cu12>=9.15"
if [ "$1" != bf16 ]; then   # "bash env/ltx.sh bf16" skips the kernels
  : "${CUDA_HOME:?set CUDA_HOME to a CUDA 12.8 toolkit}"
  ARCH=$(envs/ltx/bin/python -c "import torch; print('%d.%d' % torch.cuda.get_device_capability())")   # build for the GPU of this machine
  PATH="$CUDA_HOME/bin:$PWD/envs/ltx/bin:$PATH" TORCH_CUDA_ARCH_LIST=$ARCH $P --no-build-isolation --no-deps -e third_party/LTX-2/packages/ltx-kernels
fi
envs/ltx/bin/python -c "import ltx_pipelines.ic_lora; print('LTX ready')"
