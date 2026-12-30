"""Berkeley campus: footprints from OpenStreetMap, roofs, terrain and trees from the USGS 2021 lidar, colours from the 2024 NAIP photo."""
import sys, json, math, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
from scipy import ndimage as nd
sys.path.insert(0, str(Path(__file__).parent)); from city_common import *
D = Path(__file__).resolve().parents[1] / "scenes/berkeley/data"; F = Frame(37.8720, -122.2578)
X0, Y0 = [math.ceil(float(v)) for v in F.xy(37.8672, -122.2660)]; X1, Y1 = [math.floor(float(v)) for v in F.xy(37.8778, -122.2500)]; s = 0.5; W, H = int((X1 - X0) / s), int((Y1 - Y0) / s)
z = np.load(next(D.glob("lidar_*.npz"))); P, C = z["xyz"], z["cls"]; print("points", len(P), dict(zip(*np.unique(C, return_counts=True))), flush=True)
k = (C != 7) & (C != 18); P, C = P[k], C[k]; i = ((P[:, 1] - Y0) / s).astype(int); j = ((P[:, 0] - X0) / s).astype(int); k = (i >= 0) & (i < H) & (j >= 0) & (j < W); P, C, i, j = P[k], C[k], i[k], j[k]
def fill(a): idx = nd.distance_transform_edt(~np.isfinite(a), return_distances=False, return_indices=True); return a[tuple(idx)]
top = np.full(H * W, -np.inf); np.maximum.at(top, i * W + j, P[:, 2]); top = top.reshape(H, W); top[~np.isfinite(top)] = np.nan
g = C == 2; lo = np.full(H * W, np.inf); np.minimum.at(lo, i[g] * W + j[g], P[g, 2]); lo = lo.reshape(H, W); lo[~np.isfinite(lo)] = np.nan
ground = nd.gaussian_filter(fill(lo), 1.5); dsm = fill(top); print("grid", H, W, "ground", ground.min(), ground.max(), flush=True)
np.savez(D / "ground.npz", z=ground[::2, ::2].astype("f4"), x0=X0, y0=Y0, step=1.0)
E = json.load(open(D / "osm_raw.json" if (D / "osm_raw.json").exists() else D / "osm.json"))["elements"]
if not (D / "osm_raw.json").exists(): (D / "osm.json").rename(D / "osm_raw.json")
o = Image.open(D / "ortho_src.jpg").convert("RGB"); la = np.linspace(37.8778, 37.8672, o.height); a0, b0 = [(np.array(v)) for v in (F.xy(37.8672, -122.2660), F.xy(37.8778, -122.2500))]
px = lambda x, y: ((x - a0[0]) / (b0[0] - a0[0]) * o.width, (b0[1] - y) / (b0[1] - a0[1]) * o.height)
l, t = px(X0, Y1); r, b = px(X1, Y0); o = o.crop((round(l), round(t), round(r), round(b))); o.save(D / "ortho.jpg", quality=94); oa = np.asarray(o)
col = lambda x, y: oa[np.clip(((Y1 - y) / (Y1 - Y0) * o.height).astype(int), 0, o.height - 1), np.clip(((x - X0) / (X1 - X0) * o.width).astype(int), 0, o.width - 1)]
M, B, mask = Mesh(), [], np.zeros((H, W), bool); RGB = []
def loops(e):
    if e["type"] == "way": return [np.array(e["geometry"] and [(p["lat"], p["lon"]) for p in e["geometry"]])], []
    out, inn = [], []
    for role, dst in (("outer", out), ("inner", inn)):
        seg = [[(p["lat"], p["lon"]) for p in m["geometry"]] for m in e.get("members", []) if m.get("role") == role and m.get("geometry")]
        while seg:
            c = seg.pop()
            while c[0] != c[-1]:
                n = next((q for q in seg if q[0] == c[-1] or q[-1] == c[-1]), None)
                if n is None: break
                seg.remove(n); c = c + (n[1:] if n[0] == c[-1] else n[::-1][1:])
            if len(c) > 3: dst.append(np.array(c))
    return out, inn
for e in E:
    T = e.get("tags", {})
    if e["type"] == "node" or "building" not in T or T.get("location") == "underground" or T["building"] == "roof" and not T.get("name"): continue
    try: out, inn = loops(e)
    except Exception: continue
    for ring in out:
        if len(ring) < 4: continue
        rs = []
        for q in [ring] + (inn if len(out) == 1 else []): x, y = F.xy(q[:, 0], q[:, 1]); rs.append(np.c_[x, y][:-1] if np.allclose(q[0], q[-1]) else np.c_[x, y])
        c = rs[0].mean(0)
        if not (X0 + 5 < c[0] < X1 - 5 and Y0 + 5 < c[1] < Y1 - 5): continue
        im = Image.new("1", (W, H)); dr = ImageDraw.Draw(im); f = lambda q: [((x - X0) / s, (y - Y0) / s) for x, y in q]
        dr.polygon(f(rs[0]), fill=1); [dr.polygon(f(q), fill=0) for q in rs[1:]]; m = np.asarray(im)
        if m.sum() < 12: continue
        ys, xs = np.nonzero(m); y0, y1, x0, x1 = max(ys.min() - 3, 0), ys.max() + 4, max(xs.min() - 3, 0), xs.max() + 4; m = m[y0:y1, x0:x1]; h = dsm[y0:y1, x0:x1].copy(); gr = ground[y0:y1, x0:x1]; base = float(np.percentile(gr[m[:gr.shape[0], :gr.shape[1]]], 5)); inner = nd.binary_erosion(m, iterations=2); inner = inner if inner.sum() > 8 else m
        h[~inner] = np.nan; h = nd.median_filter(fill(h), 5); hh = h[m]; med = float(np.median(hh)) - base
        if med < 2: continue
        h = np.minimum(h, np.percentile(hh, 99.5) + .3); mask[y0:y1, x0:x1] |= m; bid = len(B); st = 2 if m.sum() * s * s > 60 else 1
        at = lambda q: h[np.clip(((q[:, 1] - Y0) / s).astype(int) - y0, 0, h.shape[0] - 1), np.clip(((q[:, 0] - X0) / s).astype(int) - x0, 0, h.shape[1] - 1)]
        for q in rs:                                                   # walls, split every 2 m so that their top follows the roof
            seg = []
            for a, d in zip(q, np.roll(q, -1, 0)): n = max(1, int(np.hypot(*(d - a)) / 2)); seg.append(a + (d - a) * np.arange(n)[:, None] / n)
            q = np.concatenate(seg); n = len(q); zt = at(q); V = np.r_[np.c_[q, np.full(n, base - 1)], np.c_[q, zt]]; k = np.arange(n); k2 = (k + 1) % n; M.add(V, np.r_[np.c_[k, k2, k2 + n], np.c_[k, k2 + n, k + n]], cls=0, bld=bid); RGB.append(np.full((2 * n, 3), 200)) if 0 else RGB.append(np.full((2 * n, 3), (196, 188, 172)))
        gy, gx = np.mgrid[0:m.shape[0]:st, 0:m.shape[1]:st]; mm = m[::st, ::st]; q = np.c_[(gx[mm] + x0 + .5) * s + X0, (gy[mm] + y0 + .5) * s + Y0]; edge = np.concatenate(rs)
        idx = np.full(mm.shape, -1); idx[mm] = np.arange(mm.sum()); a, b_, c_, d_ = idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]; ok = (a >= 0) & (b_ >= 0) & (c_ >= 0) & (d_ >= 0); T3 = np.r_[np.c_[a[ok], b_[ok], c_[ok]], np.c_[a[ok], c_[ok], d_[ok]]]
        rgb = np.median(col(q[:, 0], q[:, 1]), 0) if len(q) else np.array([180] * 3)
        P3, t3 = tri([np.c_[r_, at(r_)] for r_ in rs])                  # a flat cap from the outline closes the rim under the lidar roof
        M.add(np.c_[P3[:, :2], P3[:, 2] - .15], t3, cls=1, bld=bid); RGB.append(np.tile(rgb, (len(P3), 1))) if len(t3) else None
        if len(T3): M.add(np.c_[q, h[::st, ::st][mm]], T3, cls=1, bld=bid); RGB.append(np.tile(rgb, (len(q), 1)))
        B.append({"id": bid, "name": T.get("name"), "tags": {k: v for k, v in T.items() if k in ("building", "building:levels", "height", "start_date", "building:material", "roof:shape", "building:colour", "architect")}, "footprint": rs[0].round(2).tolist(), "ground": round(base, 2), "roof_median_height": round(med, 2), "roof_max_height": round(float(hh.max()) - base, 2), "roof_rgb": [int(v) for v in rgb]})
A3 = M.arrays(); rgb = np.concatenate(RGB).astype("u1"); assert len(rgb) == len(A3["V"]), (len(rgb), len(A3["V"])); np.savez(D / "city.npz", rgb=rgb, **A3); json.dump(B, open(D / "buildings.json", "w")); print("buildings", len(B), {k: v.shape for k, v in A3.items()}, flush=True)
print([(b["name"], b["roof_median_height"], b["roof_max_height"]) for b in B if b["name"]][:60])
chm = nd.gaussian_filter(np.where(nd.binary_dilation(mask, iterations=3), 0, dsm - ground), 1.2); pk = (chm == nd.maximum_filter(chm, 9)) & (chm > 3) & (chm < 65); ty, tx = np.nonzero(pk); lab = np.zeros_like(chm, int); lab[ty, tx] = np.arange(1, len(ty) + 1); idx = nd.distance_transform_edt(lab == 0, return_distances=False, return_indices=True); own = np.where(chm > .45 * chm[tuple(idx)], lab[tuple(idx)], 0); ar = np.bincount(own.ravel(), minlength=len(ty) + 1)[1:] * s * s
tr = [{"x": round(float(X0 + (x + .5) * s), 1), "y": round(float(Y0 + (y + .5) * s), 1), "ground": round(float(ground[y, x]), 1), "height": round(float(chm[y, x]), 1), "crown_radius": round(min(9, max(1, math.sqrt(a / math.pi))), 1), "rgb": [int(v) for v in col(np.array([X0 + x * s]), np.array([Y0 + y * s]))[0]]} for x, y, a in zip(tx, ty, ar) if a > 3]
json.dump(tr, open(D / "trees.json", "w")); print("trees", len(tr))
L = []
for e in E:
    T = e.get("tags", {})
    if "building" in T or e["type"] == "relation" or not T: continue
    q = e.get("geometry") or [{"lat": e["lat"], "lon": e["lon"]}]; x, y = F.xy([p["lat"] for p in q], [p["lon"] for p in q]); L.append({"type": e["type"], "tags": T, "xy": np.c_[x, y].round(2).tolist()})
json.dump(L, open(D / "osm.json", "w")); print("map features", len(L)); hs = np.clip((dsm[::-4, ::4] - 60) * 1.2, 0, 255).astype("u1"); Image.fromarray(hs).save(D / "dsm_preview.png")
c = np.hypot(P[:, 0], P[:, 1]) < 30; q = P[c]; a = q[:, 2].argmax(); print("highest point near the origin (Campanile)", q[a], "ground", ground[int((q[a, 1] - Y0) / s), int((q[a, 0] - X0) / s)], "box", X0, X1, Y0, Y1); print("done")
