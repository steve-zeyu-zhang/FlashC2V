"""h3_bf16.py PLAN [SEGMENT...]: render the layout with MiniMax-H3 Ref2VA in BF16 on 1 GPU (diffusers), one model load for all segments.

The prompt of a segment is "prompt_h3" (or "prompt"). In it <Video 1> is the layout and <Picture 1>, <Picture 2>, ... are the first frame, the keyframes and the last frame.
H3_STEPS=8 (default) uses the 8-step LoRA of LightX2V with references of 768 pixels; H3_STEPS=49 runs the model without the LoRA, as released."""
import json, os, sys
from pathlib import Path
import torch
from diffusers import ComponentsManager, ModularPipeline
from diffusers.modular_pipelines.minimax_h3 import MiniMaxH3ImageReference, MiniMaxH3VideoReference
from diffusers.utils.export_utils import encode_video
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "flashc2v")); from layout import longer_layout; from patch_embed import linear_patch_embed

CKPT = Path(os.environ.get("FLASHC2V_CKPT", R / "ckpt")); steps = int(os.environ.get("H3_STEPS", 8)); few = steps < 20
plan = json.load(open(sys.argv[1])); S = plan["segments"]; todo = [int(x) for x in sys.argv[2:]] or range(len(S)); D = R / "runs" / plan["name"]; O = D / "h3_bf16"; O.mkdir(parents=True, exist_ok=True)
W, H = plan["size"][0], -(-plan["size"][1] // 64) * 64


def fuse_lora(model, path):
    """W += alpha / rank * B A, computed in fp32 on the GPU and stored in the type of W. Every tensor of the file must be used."""
    from safetensors import safe_open
    layers = dict(model.named_modules()); change = []
    with safe_open(path, "pt", device="cuda") as f:
        keys = set(f.keys()); names = sorted(k.removesuffix(".lora_A.default.weight") for k in keys if k.endswith(".lora_A.default.weight")); used = set()
        for n in names:
            A, B = f.get_tensor(n + ".lora_A.default.weight").float(), f.get_tensor(n + ".lora_B.default.weight").float(); used |= {n + ".lora_A.default.weight", n + ".lora_B.default.weight"}
            if n + ".alpha" in keys: alpha = f.get_tensor(n + ".alpha").item(); used.add(n + ".alpha")
            else: alpha = float(f.metadata()["alpha"])
            w = layers[n].weight; d = alpha / A.shape[0] * (B @ A); W0 = w.data.to("cuda", torch.float32); assert d.shape == W0.shape, n
            change.append((d.norm() / W0.norm()).item()); w.data = (W0 + d).to(w.dtype).to(w.device)
        assert used == keys, sorted(keys - used)[:5]
    torch.cuda.empty_cache(); print(f"[h3] fused {Path(path).name}: {len(names)} layers, relative change {min(change):.4f} to {max(change):.4f}", flush=True)


manager = ComponentsManager(); pipe = ModularPipeline.from_pretrained(str(CKPT / "minimax-h3"), workflow="ref2va", components_manager=manager)
pipe.load_components(dtype=torch.bfloat16); T = getattr(pipe, "transformer_ref", None) or pipe.transformer
if few: fuse_lora(T, str(CKPT / "minimax-h3-turbo/minimax_h3_ref2v_turbo_fusion_8step_v1.0.safetensors"))
pipe.update_components(reference_image_short_edge=768 if few else 2048)
linear_patch_embed(pipe.text_encoder.model.visual.patch_embed)  # bf16 Conv3d is very slow in PyTorch 2.9
manager.enable_auto_cpu_offload(device="cuda", memory_reserve_margin="24GB")
for i in todo:
    s = S[i]; n = s["end"] - s["start"] + 1; frames = max(124, -(-(n - 5) // 17) * 17 + 5); keys = [s["start"], *s["keyframes"], s["end"]][:9]  # H3 makes clips of 17 k + 5 frames
    if s["end"] not in keys: keys[-1] = s["end"]
    refs = [MiniMaxH3VideoReference.from_file(str(longer_layout(D, i, frames, i == len(S) - 1))), *(MiniMaxH3ImageReference.from_file(str(D / f"key_{k:04d}.png")) for k in keys)]
    r = pipe(prompt=s.get("prompt_h3") or s["prompt"], references=refs, num_frames=frames, width=W, height=H, num_inference_steps=steps + 1, generator=torch.Generator().manual_seed(42), output=["videos", "audio", "sampling_rate"])
    encode_video(r["videos"][0], fps=24, output_path=str(O / f"seg_{i}.mp4"), audio=r["audio"][0], audio_sample_rate=r["sampling_rate"]); print("[h3]", O / f"seg_{i}.mp4", flush=True)
