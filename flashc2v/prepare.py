"""prepare.py PLAN [SEGMENT...]: per segment, cut the layout (24 and 25 fps) and save the keyframes as pictures.
Keyframes come from the "reference" video of the plan, or from its Blender render ("final") when there is no reference.
Frames are padded by edge copy to a multiple of 64 lines, because LTX needs multiples of 64; the final crop removes it."""
import json, subprocess, sys
from pathlib import Path
import cv2
R = Path(__file__).parents[1]; plan = json.load(open(sys.argv[1])); out = R / "runs" / plan["name"]; out.mkdir(parents=True, exist_ok=True)
W, H = plan["size"]; PH = -(-H // 64) * 64; top = (PH - H) // 2
def frames(path):
    cap = cv2.VideoCapture(str(R / path)); n = 0
    while True:
        ok, f = cap.read()
        if not ok: break
        assert f.shape[:2] == (H, W); yield n, f; n += 1
    assert n == plan["frames"], (path, n)
pad = lambda f: cv2.copyMakeBorder(f, top, PH - H - top, 0, 0, cv2.BORDER_REPLICATE)
only = {int(x) for x in sys.argv[2:]} or set(range(len(plan["segments"])))
want = {n for i, s in enumerate(plan["segments"]) if i in only for n in (s["start"], s["end"], *s["keyframes"])}
for n, f in frames(plan.get("reference") or plan["final"]):
    if n in want: cv2.imwrite(str(out / f"key_{n:04d}.png"), pad(f))
def writer(path, fps):
    return subprocess.Popen(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{PH}", "-r", str(fps), "-i", "-",
                             "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", str(path)], stdin=subprocess.PIPE)
ws = [(s, [writer(out / f"layout_{i}_{fps}.mp4", fps) for fps in (24, 25)]) for i, s in enumerate(plan["segments"]) if i in only]
for n, f in frames(plan["layout"]):
    b = pad(f).tobytes()
    for s, w in ws:
        if s["start"] <= n <= s["end"]: [x.stdin.write(b) for x in w]
for _, w in ws:
    for x in w: x.stdin.close(); assert x.wait() == 0
print("prepared", len(want), "keyframes", len(ws), "segments")
