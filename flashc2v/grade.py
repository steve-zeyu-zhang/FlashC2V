"""grade.py PLAN IN.mp4 OUT.mp4: the camera look of the finished film: saturation, lifted shadows, fine grain (plan["grade"], ffmpeg filters). H.264, sound copied."""
import json, subprocess, sys
p = json.load(open(sys.argv[1])); f = p.get("grade", "eq=saturation=0.88,curves=all='0/0.02 0.25/0.26 0.75/0.77 1/1',noise=alls=3:allf=t")
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", sys.argv[2], "-vf", f + ",format=yuv420p", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-threads", "8", "-c:a", "copy", "-movflags", "+faststart", sys.argv[3]], check=True)
