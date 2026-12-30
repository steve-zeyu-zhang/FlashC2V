"""magi2.py PLAN [SEGMENT ...]: MAGI-2 for a finished Blender film. Start it with render/magi2.sh.

The model starts from the noised Blender render instead of pure noise, so the film gives the composition and the camera and the model draws the surfaces.
"strength" in the plan is the step (of 16) to start at: a later step keeps more of the Blender film. Segment i starts from the last frame of segment i-1.
The references of a segment (pictures or videos) are called ref_1, ref_2, ... in its prompt. All frames are treated as 25 fps."""
import json, os, subprocess, sys, time
from pathlib import Path
import numpy as np, torch, torch.distributed as dist
from inference.common.magi2_config import load_config
from inference.infra import parallel
from inference.pipeline import pipeline as mp
R = Path(__file__).resolve().parents[1]; P = json.load(open(sys.argv[1])); S = P["segments"]; todo = [int(x) for x in sys.argv[2:]] or range(len(S))
O = R / "runs" / P["name"] / f"magi2_{os.environ.get('VARIANT', 'bf16')}"; device = parallel.init_distributed(); main = dist.get_rank() == 0
config = load_config(str(Path(os.environ["MAGI2_HOME"]) / "configs/magi2.json")); pipe = None; NOW = {}


@torch.no_grad()
def denoise(model, seq, *, video, audio, first_frame, steps, video_shift, audio_shift):
    """The sampler of the pipeline, but the video starts at step NOW['from'] from (1 - t) source + t noise; the sound runs its whole schedule in the remaining steps."""
    k = NOW["from"]; vt = mp._shift(torch.linspace(1.0, 0.0, steps + 1), video_shift)[k:]; at = mp._shift(torch.linspace(1.0, 0.0, steps - k + 1), audio_shift); T = video.shape[1]
    src = NOW["latent"].to(video); assert src.shape == video.shape, (src.shape, video.shape)
    t0 = float(vt[0]); video = (1 - t0) * src + t0 * video; hold = lambda x: x if first_frame is None else torch.cat([first_frame.to(x), x[:, 1:]], dim=1)
    for i in range(steps - k):
        tic = time.perf_counter(); video = hold(video); tt = vt[i].repeat(T)
        if first_frame is not None: tt[0] = 0
        vv, va = seq.forward(model, video, tt, audio, audio_t=float(at[i])); video = hold(video - vv * float(vt[i] - vt[i + 1])); audio = audio - va * float(at[i] - at[i + 1]); torch.cuda.synchronize()
        if main: print(f"[magi2] step {k + i + 1}/{steps} {time.perf_counter() - tic:.1f} s", flush=True)
    return video, audio


mp.denoise = denoise


def frames(s, w, h, n):
    """n RGB frames of the Blender film; the last one is repeated when the segment is shorter."""
    vf = f"trim=start_frame={s['start']}:end_frame={s['end'] + 1},setpts=N/(25*TB),scale={w}:{h}:flags=lanczos"
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(R / P["final"]), "-vf", vf, "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, stdout=subprocess.PIPE).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3); return np.concatenate([a, np.repeat(a[-1:], max(0, n - len(a)), 0)])[:n]


for i in todo:
    s = S[i]; out = O / f"seg_{i}.mp4"; image = O / f"seg_{i - 1}.png" if i else None
    if out.exists(): continue
    if pipe is None: pipe = mp.Magi2Pipeline(config, device)
    res, asp = "720p", P.get("aspect", "16:9"); w, h = mp.SIZES[res][asp]; sec = (s["end"] - s["start"] + 2) / 25; T, _ = mp.latent_lengths(sec, 25.0, pipe.ec.vae_stride[0]); lat = None
    if main: O.mkdir(parents=True, exist_ok=True); lat = pipe._encode_frames(frames(s, w, h, 1 + 4 * (T - 1))).cpu()
    NOW["latent"] = parallel.broadcast_object(lat); NOW["from"] = s.get("strength", P.get("strength", 8))
    refs = [{"video_path" if r.endswith(".mp4") else "image_path": str(R / r)} for r in s.get("references", [])]
    pipe.run(mp.Request(prompt=s["prompt"], image=str(image) if image else None, reference_groups=refs, seconds=sec, resolution=res, aspect_ratio=asp, fps=25.0, seed=P.get("seed", 42), enhance_prompt=False), str(out)); dist.barrier()
    if main: subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(out), "-vf", f"select=eq(n\\,{s['end'] - s['start']})", "-frames:v", "1", str(out.with_suffix(".png"))], check=True); print("[magi2]", out, flush=True)
    dist.barrier()
dist.destroy_process_group()
