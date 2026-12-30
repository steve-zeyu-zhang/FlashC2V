"""h3_nvfp4.py PLAN [SEGMENT...]: render the layout with FastH3-Omni, MiniMax-H3 in NVFP4 by FastVideo (8 steps, Ref2VA), on 1 GPU.
The prompt of a segment is "prompt_h3" (or "prompt"); see h3_bf16.py for the names of the references.

H3 makes clips of 17 n + 5 frames, so a clip is a little longer than its segment. The layout reference is continued with the first
frames of the next segment to the same length; otherwise the camera of the clip can fall behind. stitch.py cuts the surplus.
"""
import json, os, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / "flashc2v"), str(R / "third_party/fastvideo")]; CKPT = Path(os.environ.get("FLASHC2V_CKPT", R / "ckpt"))
import basic_fasth3_omniref_pdd as E
from layout import longer_layout


def main():
    plan = json.load(open(sys.argv[1])); S = plan["segments"]; todo = [int(x) for x in sys.argv[2:]] or range(len(S))
    D = R / "runs" / plan["name"]; O = D / "h3_nvfp4"; O.mkdir(parents=True, exist_ok=True); W, H = plan["size"][0], -(-plan["size"][1] // 64) * 64
    export = CKPT / "fasth3-omni-nvfp4"; model = E.compose_model_dir(export, export, R / "cache/fasth3_nvfp4"); contract = E.load_contract(export)
    for x in ("vae", "audio_vae"): E._link(model / x, CKPT / "minimax-h3" / x)  # the VAEs of the release
    profile = E.DEVICE_PROFILES["rtx-pro-6000"]; E.apply_profile(profile, str(export / "vae_decoder_nvfp4/decoder-nvfp4.safetensors"))  # a settings profile that ships with FastVideo
    g = E.VideoGenerator.from_config(E.build_generator_config(model, 1, False, profile, None))
    try:
        for i in todo:
            s = S[i]; n = s["end"] - s["start"] + 1; frames = max(124, -(-(n - 5) // 17) * 17 + 5); keys = [s["start"], *s["keyframes"], s["end"]][:9]
            if s["end"] not in keys: keys[-1] = s["end"]
            refs = [E.MiniMaxH3Reference(source=str(longer_layout(D, i, frames, i == len(S) - 1)), media_type="video"), *(E.MiniMaxH3Reference(source=str(D / f"key_{k:04d}.png"), media_type="image") for k in keys)]
            g.generate(E.GenerationRequest(prompt=s.get("prompt_h3") or s["prompt"], negative_prompt="", inputs=E.InputConfig(references=refs),
                sampling=E.SamplingConfig(height=H, width=W, num_frames=frames, fps=24, num_inference_steps=contract["num_inference_steps"], guidance_scale=1.0, batch_cfg=False, seed=42),
                output=E.OutputConfig(output_path=str(O / f"seg_{i}.mp4"), save_video=True, return_frames=False)))
            print("[h3]", O / f"seg_{i}.mp4", flush=True)
    finally: g.shutdown()


if __name__ == "__main__": main()
