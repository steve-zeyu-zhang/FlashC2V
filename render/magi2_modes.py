"""magi2_modes.py PLAN [SEGMENT ...]: MAGI-2 for the plan modes "reference", "edit" and "story". Start it with render/magi2.sh.

reference   the film is rebuilt in Blender; ref_1 = layout, ref_2, ref_3, ... = the keyframes and the last frame of the original film; its first frame is the first frame of the clip
            (run flashc2v/prepare.py first)
edit        something in a film is changed; ref_1 = layout with the change, ref_2 = the same passage of the original film, ref_3, ... = the pictures in "references".
            A segment with "cut": true starts from its own first frame, a short still clip made from the prompt "still"; the others start from the last frame of the segment before.
            Here "end" is the first frame that no longer belongs to the segment.
story       shots without a 3D scene; ref_1, ref_2, ... = the pictures and videos in "references", "image" = first frame (optional), "seconds" = length"""
import json, os, subprocess, sys
from pathlib import Path
import torch.distributed as dist
from inference.common.magi2_config import load_config
from inference.infra import parallel
from inference.pipeline.pipeline import Magi2Pipeline, Request
R = Path(__file__).resolve().parents[1]; P = json.load(open(sys.argv[1])); S = P["segments"]; todo = [int(x) for x in sys.argv[2:]] or range(len(S)); MIN = 54   # references have to run at least 2 s
D = R / "runs" / P["name"]; O = D / f"magi2_{os.environ.get('VARIANT', 'bf16')}"; W = O / "in"; device = parallel.init_distributed(); main = dist.get_rank() == 0
config = load_config(str(Path(os.environ["MAGI2_HOME"]) / "configs/magi2.json")); pipe = None


def on_main(f):
    if main: f()
    dist.barrier()


def ff(*a): subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *map(str, a)], check=True)


def frame(video, n, out):
    ff("-i", video, "-vf", f"select=eq(n\\,{n})", "-frames:v", 1, out); assert out.exists() and out.stat().st_size, (video, n)


def clip(video, start, n, total, out):
    """n frames from start, the last one held up to total, read as 25 fps"""
    ff("-i", video, "-vf", f"trim=start_frame={start}:end_frame={start + n},setpts=N/(25*TB),tpad=stop_mode=clone:stop={total - n}", "-r", 25, "-frames:v", total, "-an", "-c:v", "libx264", "-crf", 10, "-pix_fmt", "yuv420p", out)


def media(paths): return [{"video_path" if str(p).endswith(".mp4") else "image_path": str(R / p)} for p in paths]


def render(out, prompt, image, refs, seconds):
    global pipe
    if pipe is None: pipe = Magi2Pipeline(config, device)
    pipe.run(Request(prompt=prompt, image=str(image) if image else None, reference_groups=media(refs), seconds=seconds, resolution="720p", aspect_ratio=P.get("aspect", "16:9"), fps=25.0, seed=int(P.get("seed", 42)), enhance_prompt=False), str(out)); dist.barrier()
    if main: print("[magi2]", out, flush=True)


def reference(i, s, out):
    key = lambda k: D / f"key_{k:04d}.png"
    render(out, s["prompt"], key(s["start"]), [D / f"layout_{i}_25.mp4", *map(key, s["keyframes"]), key(s["end"])], (s["end"] - s["start"] + 2) / 25)


def edit(i, s, out):
    chained = i + 1 < len(S) and not S[i + 1].get("cut"); n = s["end"] - s["start"] + (1 if chained else 0); image = W / f"start_{i}.png"; first = O / f"first_{i}.mp4"
    def clips(name, n, total):
        a, b = W / f"{name}_layout.mp4", W / f"{name}_film.mp4"; on_main(lambda: [clip(R / v, s["start"], n, total, o) for v, o in ((P["layout"], a), (P["reference"], b))]); return [a, b, *s.get("references", [])]
    if s.get("cut") and not first.exists(): render(first, s["still"], None, clips(f"first_{i}", 1, MIN), (MIN + 1) / 25)
    on_main(lambda: frame(first, 45, image) if s.get("cut") else frame(O / f"seg_{i - 1}.mp4", S[i - 1]["end"] - S[i - 1]["start"], image))
    total = max(n, MIN); render(out, s["prompt"], image, clips(f"seg_{i}", n, total), (total + 1) / 25)


def story(i, s, out): render(out, s["prompt"], R / s["image"] if s.get("image") else None, s.get("references", []), s["seconds"])


on_main(lambda: W.mkdir(parents=True, exist_ok=True))
for i in todo:
    out = O / f"seg_{i}.mp4"
    if not parallel.broadcast_object(out.exists() if main else None): {"reference": reference, "edit": edit, "story": story}[P["mode"]](i, S[i], out)
dist.destroy_process_group()
