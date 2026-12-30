"""Give a generated video the size, aspect ratio, frame rate and length of a reference video.

conform.py GENERATED REFERENCE OUT.mp4 [--frames N]

* smaller than the reference: AI super-resolution (Kandinsky VSR 2.0, x2 or x4), then scaled down to fit;
* same size or larger: no super-resolution;
* another aspect ratio: scaled to cover the reference frame and cropped at the centre, never stretched;
* a frame rate within 5 % of the reference (25 vs 24 fps): frame for frame, the sound is slowed by the same factor, so no
  frame is dropped or doubled; any other rate is resampled.
--frames is the length in frames (default: that of the reference).
"""
import argparse, json, subprocess, tempfile

FF = "ffmpeg"


def probe(path):
    import cv2
    v = cv2.VideoCapture(str(path))
    assert v.isOpened(), path
    w, h, n, fps = (v.get(k) for k in (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT, cv2.CAP_PROP_FRAME_COUNT, cv2.CAP_PROP_FPS))
    sound = "Audio:" in subprocess.run([FF, "-i", str(path)], stderr=subprocess.PIPE, text=True).stderr
    return dict(w=int(w), h=int(h), n=int(n), fps=round(fps, 3), sound=sound)


def conform(src, ref, out, frames=None):
    s, r = probe(src), probe(ref)
    W, H, fps, N = r["w"], r["h"], r["fps"], frames or r["n"]
    cover = max(W / s["w"], H / s["h"])
    with tempfile.TemporaryDirectory() as tmp:
        video = str(src)
        if cover > 1.001:
            from sr import upscale
            video = f"{tmp}/sr.mp4"
            upscale(src, video, 2 if cover <= 2 else 4)
        speed = fps / s["fps"]
        near = abs(speed - 1) < 0.05
        vf = [f"setpts=N/({fps}*TB)" if near else f"fps={fps}", f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos",
              f"crop={W}:{H}", "setsar=1", "tpad=stop=-1:stop_mode=clone"]
        cmd = [FF, "-nostdin", "-v", "error", "-y", *(["-r", str(fps)] if near else []), "-i", video, "-i", str(src)]
        cmd += ["-map", "0:v:0", "-vf", ",".join(vf), "-r", str(fps), "-frames:v", str(N)]
        if s["sound"]:
            af = ([f"atempo={speed:.6f}"] if near and speed != 1 else []) + ["apad", f"atrim=0:{N / fps:.6f}"]
            cmd += ["-map", "1:a:0", "-af", ",".join(af), "-ar", "48000", "-c:a", "aac", "-b:a", "192k"]
        cmd += ["-c:v", "libx264", "-crf", "15", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
        subprocess.run(cmd, check=True)
    o = probe(out)
    assert (o["w"], o["h"], o["n"], o["fps"]) == (W, H, N, fps), (o, r)
    print(json.dumps({"in": s, "out": o, "super_resolution": cover > 1.001}))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("src"); p.add_argument("ref"); p.add_argument("out"); p.add_argument("--frames", type=int)
    a = p.parse_args()
    conform(a.src, a.ref, a.out, a.frames)
