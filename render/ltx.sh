#!/bin/bash
# ltx.sh bf16|nvfp4 PLAN [SEGMENT...]: render the layout with LTX-2.5 and its Layout-To-Render IC-LoRA (after flashc2v/prepare.py)
set -e; ROOT="$(cd "$(dirname "$0")/.." && pwd)"; V=$1; PLAN=$2; shift 2; L=${FLASHC2V_CKPT:-$ROOT/ckpt}/ltx-2.5
D=$ROOT/runs/$(jq -r .name "$PLAN"); O=$D/ltx_$V; mkdir -p "$O"; W=$(jq .size[0] "$PLAN"); H=$(( ($(jq .size[1] "$PLAN") + 63) / 64 * 64 ))
Q=(); [ "$V" = nvfp4 ] && Q=(--quantization nvfp4-prequant)
export PYTORCH_ALLOC_CONF=expandable_segments:True
for i in ${@:-$(seq 0 $(($(jq '.segments|length' "$PLAN")-1)))}; do
  s=$(jq .segments[$i].start "$PLAN"); e=$(jq .segments[$i].end "$PLAN"); img=(--image "$D/key_$(printf %04d $s).png" 0 1.0)
  for k in $(jq .segments[$i].keyframes[] "$PLAN"); do img+=(--image "$D/key_$(printf %04d $k).png" $((k-s)) 0.8); done
  img+=(--image "$D/key_$(printf %04d $e).png" $((e-s)) 1.0)
  "$ROOT/envs/ltx/bin/python" -m ltx_pipelines.ic_lora "${Q[@]}" \
    --transformer-path $L/diffusion_models/ltx-2.5-22b-distilled-transformer-$V.safetensors \
    --text-encoder-path $L/text_encoders/gemma4-12b-with-proj-ltx-2.5-bf16.safetensors \
    --video-vae-path $L/vae/ltx-2.5-video-vae-bf16.safetensors --audio-vae-path $L/vae/ltx-2.5-audio-vae-bf16.safetensors \
    --spatial-upsampler-path $L/latent_upscale_models/ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors \
    --lora $L/loras/ltx-2.5-22b-ic-lora-layout-to-render-1.0.safetensors 1.0 --video-conditioning "$D/layout_${i}_24.mp4" 1.0 \
    --num-frames $((e-s+1)) --frame-rate 24 --width $W --height $H --seed 42 "${img[@]}" \
    --output-path "$O/seg_$i.mp4" --prompt "$(jq -r .segments[$i].prompt "$PLAN")"
done
