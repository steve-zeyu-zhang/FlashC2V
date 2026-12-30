#!/bin/bash
# h3.sh bf16|nvfp4 PLAN [SEGMENT...]: render the layout with MiniMax-H3 (after flashc2v/prepare.py)
set -e; ROOT="$(cd "$(dirname "$0")/.." && pwd)"; V=$1; shift; export PYTORCH_ALLOC_CONF=expandable_segments:True
case $V in bf16) exec "$ROOT/envs/diffusers/bin/python" "$ROOT/render/h3_bf16.py" "$@" ;; nvfp4) exec "$ROOT/envs/fasth3/bin/python" "$ROOT/render/h3_nvfp4.py" "$@" ;; *) echo "bf16 or nvfp4" >&2; exit 2 ;; esac
