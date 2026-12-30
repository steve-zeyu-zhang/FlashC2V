"""layout.py PLAN: write the layout of every segment at the clip length of H3 (17 n + 5 frames)."""
import json, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]


def longer_layout(D, i, need, last):
    """layout_i with frames 1, 2, ... of layout_(i+1) added (they share one boundary frame), or with its last frame held."""
    out = D / f"layout_{i}_24_{need}.mp4"
    if out.exists(): return out
    a, ff = D / f"layout_{i}_24.mp4", "ffmpeg"; tmp = out.with_suffix(".tmp.mp4"); enc = ["-r", "24", "-frames:v", str(need), "-an", "-threads", "8", "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", str(tmp)]
    if last: subprocess.run([ff, "-nostdin", "-v", "error", "-y", "-i", str(a), "-vf", "tpad=stop=-1:stop_mode=clone", *enc], check=True)
    else: subprocess.run([ff, "-nostdin", "-v", "error", "-y", "-i", str(a), "-i", str(D / f"layout_{i + 1}_24.mp4"), "-filter_complex", "[1:v]trim=start_frame=1,setpts=PTS-STARTPTS[n];[0:v]setpts=PTS-STARTPTS[m];[m][n]concat=n=2:v=1", *enc], check=True)
    import av
    c = av.open(str(tmp)); n = sum(1 for _ in c.decode(video=0)); assert n == need, (n, need); tmp.rename(out); return out


if __name__ == "__main__":
    p = json.load(open(sys.argv[1])); S = p["segments"]
    for i, s in enumerate(S): n = s["end"] - s["start"] + 1; print(longer_layout(R / "runs" / p["name"], i, max(124, -(-(n - 5) // 17) * 17 + 5), i == len(S) - 1), flush=True)
