"""stitch.py PLAN OUT.mp4 SEG0.mp4 SEG1.mp4 ...: join the segments frame for frame; each gives the frames [start, end), the last one also its end.
Sound is joined with 0.25 s crossfades. The output keeps the size and frame rate of the segments."""
import json, subprocess, sys
from pathlib import Path
import cv2, numpy as np
plan = json.load(open(sys.argv[1])); out, clips = sys.argv[2], sys.argv[3:]; S = plan["segments"]; assert len(S) == len(clips)
SR = 48000; X = SR // 4; w = None; total = 0; sound = np.zeros((0, 2), np.float32)
for i, (s, c) in enumerate(zip(S, clips)):
    n = plan["frames"] - total if i == len(S) - 1 else s["end"] - s["start"]; cap = cv2.VideoCapture(c); fps = cap.get(cv2.CAP_PROP_FPS)
    if w is None:
        W, H = int(cap.get(3)), int(cap.get(4)); F = fps; tmp = str(Path(out).with_suffix(".silent.mp4"))
        w = subprocess.Popen(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    assert abs(fps - F) < .01 and (int(cap.get(3)), int(cap.get(4))) == (W, H), c
    for k in range(n):
        ok, f = cap.read(); assert ok, (c, k); w.stdin.write(f.tobytes())
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", c, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).reshape(-1, 2).copy(); start = round(total / F * SR); end = round((total + n) / F * SR); need = end - start
    if len(a) < need: a = np.pad(a, ((0, need - len(a)), (0, 0)))
    a = a[:need]; r = np.sqrt(np.linspace(0, 1, X, dtype=np.float32))[:, None]
    if i: a[:X] = a[:X] * r + tail * r[::-1]
    full = np.frombuffer(raw, np.float32).reshape(-1, 2); tail = full[need:need + X]; tail = np.pad(tail, ((0, X - len(tail)), (0, 0)))
    sound = np.concatenate([sound, a]); total += n
w.stdin.close(); assert w.wait() == 0 and total == plan["frames"], total
subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", tmp, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", out], input=sound.tobytes(), check=True); Path(tmp).unlink()
print("stitched", total, "frames", f"{W}x{H}@{F:g}")
