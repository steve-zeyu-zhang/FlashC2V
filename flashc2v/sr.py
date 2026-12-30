"""sr.py IN.mp4 OUT.mp4 [--scale 2|4]: super-resolution with Kandinsky VSR 2.0 (2 steps); the sound of the input is kept."""
import argparse, os, subprocess, tempfile
from pathlib import Path

CKPT = Path(os.environ.get("FLASHC2V_CKPT", Path(__file__).resolve().parents[1] / "ckpt"))


def upscale(src, dst, scale):
    """Writes dst without sound."""
    import numpy as np, torch
    from diffusers import Kandinsky6SRPipeline
    from diffusers.utils import load_video
    torch._inductor.config.max_autotune = True
    pipe = Kandinsky6SRPipeline.from_pretrained(CKPT / "kandinsky-vsr2", torch_dtype=torch.bfloat16).to("cuda")
    pipe.transformer.set_attention_backend("flex")
    pipe.transformer.compile_repeated_blocks(fullgraph=True)
    video = load_video(str(src)); n = len(video)
    video = video + [video[-1]] * ((1 - n) % 4)  # the model takes 4 k + 1 frames; the added copies are cut below
    fps = subprocess.run(["ffmpeg", "-i", str(src)], stderr=subprocess.PIPE, text=True).stderr.split(" fps")[0].split()[-1]
    out = pipe(video=video, resolution_scale=scale, num_inference_steps=2, generator=torch.Generator("cuda").manual_seed(42),
               output_type="np").frames[0]
    out = (np.asarray(out).clip(0, 1) * 255).round().astype(np.uint8)
    assert len(out) == len(video), (len(out), len(video))
    out = out[:n]
    h, w = out.shape[1:3]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", fps, "-i", "pipe:",
                    "-c:v", "libx264", "-crf", "10", "-preset", "fast", "-pix_fmt", "yuv420p", str(dst)], input=out.tobytes(), check=True)
    print(f"super-resolution x{scale}: {len(out)} frames {w}x{h}", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__); p.add_argument("src"); p.add_argument("dst"); p.add_argument("--scale", type=int, choices=(2, 4), default=2)
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as t:
        upscale(a.src, f"{t}/sr.mp4", a.scale)
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", f"{t}/sr.mp4", "-i", a.src, "-map", "0:v:0", "-map", "1:a:0?", "-c", "copy", a.dst], check=True)
