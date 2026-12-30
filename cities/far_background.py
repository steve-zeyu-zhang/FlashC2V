"""far_background.py SCENE: real far background: terrain (AWS elevation tiles), Sentinel-2 colours (Planetary Computer) for berkeley, shinjuku or seoul."""
import sys, io, json, math, time, urllib.request, urllib.parse, numpy as np, concurrent.futures as cf
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent)); from city_common import *
S = {"berkeley": (37.8720, -122.2578, 24000), "shinjuku": (35.6896, 139.6950, 12000), "seoul": (37.5530, 126.9870, 14000)}; n, (la, lo, R) = sys.argv[1], S[sys.argv[1]]; F = Frame(la, lo); D = Path(__file__).resolve().parents[1] / "scenes" / n / "data"; D.mkdir(parents=True, exist_ok=True); UA = {"User-Agent": "flashc2v/1.0"}
def get(u, d=None, h={}, t=60):
    for k in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(u, data=d, headers={**UA, **h}), timeout=t).read()
        except Exception as e: x = e; time.sleep(3 + 5 * k)
    raise x
W, E, So, N = lo - R / F.kx, lo + R / F.kx, la - R / F.ky, la + R / F.ky
Z = 12; q = 2 ** Z; tx = lambda x: (x + 180) / 360 * q; ty = lambda y: (1 - np.arcsinh(np.tan(np.radians(y))) / math.pi) / 2 * q
a0, a1, b0, b1 = int(tx(W)), int(tx(E)), int(ty(N)), int(ty(So)); G = np.zeros(((b1 - b0 + 1) * 256, (a1 - a0 + 1) * 256))
def tile(t): return t, np.asarray(Image.open(io.BytesIO(get(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{t[0]}/{t[1]}.png"))).convert("RGB"), float)
with cf.ThreadPoolExecutor(6) as ex:
    for (a, b), v in ex.map(tile, [(a, b) for a in range(a0, a1 + 1) for b in range(b0, b1 + 1)]): G[(b - b0) * 256:(b - b0 + 1) * 256, (a - a0) * 256:(a - a0 + 1) * 256] = v[..., 0] * 256 + v[..., 1] + v[..., 2] / 256 - 32768
st = 40.0; m = int(2 * R / st) + 1; c = -R + st * np.arange(m); X, Y = np.meshgrid(c, c); lon, lat = lo + X / F.kx, la + Y / F.ky; i = np.clip(((ty(lat) - b0) * 256).astype(int), 0, G.shape[0] - 1); j = np.clip(((tx(lon) - a0) * 256).astype(int), 0, G.shape[1] - 1)
np.savez(D / "far_ground.npz", z=np.maximum(G[i, j], -5).astype("f4"), x0=-R, y0=-R, step=st); print("terrain", m, G[i, j].min(), G[i, j].max(), flush=True)
r = json.loads(get("https://planetarycomputer.microsoft.com/api/stac/v1/search", json.dumps({"collections": ["sentinel-2-l2a"], "bbox": [W, So, E, N], "datetime": "2023-01-01/2026-12-01", "limit": 100, "query": {"eo:cloud_cover": {"lt": 3}}}).encode(), {"Content-Type": "application/json"})); f = [x for x in r["features"] if x["bbox"][0] <= W and x["bbox"][2] >= E and x["bbox"][1] <= So and x["bbox"][3] >= N and x["properties"].get("s2:nodata_pixel_percentage", 0) < 2] or r["features"]; f.sort(key=lambda x: x["properties"]["eo:cloud_cover"]); print("sentinel scenes", len(r["features"]), len(f), flush=True)
acc = np.zeros((2000, 2000, 3), "u1")
for x in f:
    try: a = np.asarray(Image.open(io.BytesIO(get(f"https://planetarycomputer.microsoft.com/api/data/v1/item/bbox/{W},{So},{E},{N}/2000x2000.png?collection=sentinel-2-l2a&item={x['id']}&assets=visual&asset_bidx=visual%7C1%2C2%2C3", None, {}, 120))).convert("RGB"))
    except Exception as e: print("failed", x["id"], e, flush=True); continue
    hole = acc.sum(2) == 0; new = hole & (a.sum(2) > 0)
    if new.mean() < .003: continue
    if not hole.all():
        both = ~hole & (a.sum(2) > 0)
        if both.sum() > 5000: a = np.clip(a * (acc[both].mean(0) / a[both].mean(0)), 1, 255).astype("u1")
    acc = np.where(new[..., None], a, acc); print("far photo", x["id"], x["properties"]["datetime"][:10], "holes left", round(float((acc.sum(2) == 0).mean()), 4), flush=True)
    if (acc.sum(2) == 0).mean() < .002: break
Image.fromarray(acc).save(D / "far_ortho.jpg", quality=93)
print("done", n)
