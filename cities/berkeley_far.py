"""Real buildings around the campus (Overture Maps) as blocks: runs up to 9 km; height = mapped height, else floors, else 5.5 to 8 m by footprint."""
import sys, json, re, math, urllib.request, numpy as np, duckdb
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from city_common import *
D = Path(__file__).resolve().parents[1] / "scenes/berkeley/data"; F = Frame(37.8720, -122.2578); R = 9000; W, E, S, N = F.lon0 - R / F.kx, F.lon0 + .35 * R / F.kx, F.lat0 - R / F.ky, F.lat0 + .8 * R / F.ky
x = urllib.request.urlopen("https://overturemaps-us-west-2.s3.amazonaws.com/?list-type=2&prefix=release/&delimiter=/", timeout=30).read().decode(); r = sorted(re.findall(r"<Prefix>release/([^/<]+)/</Prefix>", x))[-1]
c = duckdb.connect(); c.execute("install httpfs; load httpfs; install spatial; load spatial; set s3_region='us-west-2'; set threads=12; set enable_progress_bar=false")
L = c.execute(f"select ST_AsGeoJSON(geometry::GEOMETRY), height, num_floors from read_parquet('s3://overturemaps-us-west-2/release/{r}/theme=buildings/type=building/*') where bbox.xmin>{W} and bbox.xmax<{E} and bbox.ymin>{S} and bbox.ymax<{N}").fetchall()
g = np.load(D / "far_ground.npz"); Z, x0, y0, st = g["z"], float(g["x0"]), float(g["y0"]), float(g["step"]); G = np.load(D / "ground.npz"); a0, b0 = float(G["x0"]), float(G["y0"]); a1, b1 = a0 + G["z"].shape[1] * float(G["step"]), b0 + G["z"].shape[0] * float(G["step"]); from scipy.ndimage import map_coordinates
M = Mesh(); n = [0, 0, 0]
for js, h, fl in L:
    j = json.loads(js)
    for P in ([j["coordinates"]] if j["type"] == "Polygon" else j["coordinates"]):
        q = np.array(P[0])[:-1, :2]
        if len(q) < 3: continue
        X, Y = F.xy(q[:, 1], q[:, 0]); q = np.c_[X, Y]; m = q.mean(0); a = (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum() / 2
        if abs(a) < 45 or (a0 < m[0] < a1 and b0 < m[1] < b1): continue
        if a < 0: q = q[::-1]
        z = float(h) if h else fl * 3.3 + 1 if fl else 5.5 + 2.5 * min(1, abs(a) / 1500); n[0 if h else 1 if fl else 2] += 1
        gz = map_coordinates(Z, [[(m[1] - y0) / st], [(m[0] - x0) / st]], order=1)[0]; k = np.arange(len(q)); k2 = (k + 1) % len(q); o = len(q); V = np.r_[np.c_[q, np.full(o, gz - 4)], np.c_[q, np.full(o, gz + z)]]; M.add(V, np.r_[np.c_[k, k2, k2 + o], np.c_[k, k2 + o, k + o]], cls=0); P3, t = tri([np.c_[q, np.full(o, gz + z)]]); M.add(P3, t, cls=1)
A = M.arrays(); np.savez(D / "far_city.npz", V=A["V"], T=A["T"], cls=A["cls"]); print("release", r, "buildings", sum(n), "height/floors/assumed", n, "triangles", len(A["T"])); print("done")
