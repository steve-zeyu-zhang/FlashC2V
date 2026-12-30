#!/bin/bash
# magi2.sh bf16|nvfp4 PLAN [SEGMENT...]: render a plan with MAGI-2 on NPROC GPUs (default: all visible).
# RESIDENT = number of expert layers that stay on the GPU in BF16; fewer layers need less GPU memory and more time.
set -e; ROOT="$(cd "$(dirname "$0")/.." && pwd)"; V=$1; P=$(realpath "$2"); shift 2; CKPT=${FLASHC2V_CKPT:-$ROOT/ckpt}
export MAGI2_HOME=${MAGI2_HOME:-$ROOT/third_party/MAGI-2} MAGI2_CKPT_ROOT=$CKPT/magi2 PYTORCH_ALLOC_CONF=expandable_segments:True NCCL_ALGO=^NVLS NCCL_NVLS_ENABLE=0
export PYTHONPATH=$MAGI2_HOME VARIANT=$V
case $V in bf16) [ -z "$RESIDENT" ] || export MAGI2_RESIDENT_MOE_LAYERS=$RESIDENT ;; nvfp4) export MAGI2_NVFP4=$CKPT/magi2-nvfp4 ;; *) echo "bf16 or nvfp4" >&2; exit 2 ;; esac
SCRIPT=magi2_modes.py; [ "$(jq -r '.mode // "code"' "$P")" = code ] && SCRIPT=magi2.py
cd "$MAGI2_HOME"; exec "$ROOT/envs/magi2/bin/torchrun" --standalone --nproc_per_node="${NPROC:-$(nvidia-smi -L | wc -l)}" "$ROOT/render/$SCRIPT" "$P" "$@"
