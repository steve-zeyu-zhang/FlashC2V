"""Seoul, Itaewon to Gwanghwamun: real outlines (Overture Maps: OpenStreetMap + Microsoft), height = mapped height, else mapped floors, else the satellite estimate of GlobalBuildingAtlas; terrain, roads, shops and trees from open data."""
import sys, io, json, math, time, re, urllib.request, urllib.parse, numpy as np, concurrent.futures as cf, duckdb
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent)); from city_common import *
from scipy.spatial import cKDTree
D = Path(__file__).resolve().parents[1] / "scenes/seoul/data"; D.mkdir(parents=True, exist_ok=True); F = Frame(37.5530, 126.9870); UA = {"User-Agent": "flashc2v/1.0"}
def get(u, d=None, t=90):
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(u, data=d, headers=UA), timeout=t).read()
        except Exception as e: x = e; time.sleep(4 + 8 * k)
    raise x
W, S, E, N = 126.965, 37.526, 127.012, 37.580; R = 6000; W2, E2, S2, N2 = 126.9870 - R / F.kx, 126.9870 + R / F.kx, 37.5530 - R / F.ky, 37.5530 + R / F.ky
def osm():
    q = f'[out:json][timeout:150];(way["highway"]({S},{W},{N},{E});way["railway"]({S},{W},{N},{E});way["leisure"]({S},{W},{N},{E});way["natural"]({S},{W},{N},{E});way["waterway"]({S},{W},{N},{E});way["barrier"="city_wall"]({S},{W},{N},{E});way["aerialway"]({S},{W},{N},{E});node["natural"="tree"]({S},{W},{N},{E});node["highway"~"street_lamp|traffic_signals|crossing"]({S},{W},{N},{E});node["name"]["amenity"]({S},{W},{N},{E});node["name"]["shop"]({S},{W},{N},{E});node["name"]["tourism"]({S},{W},{N},{E});way["man_made"]({S},{W},{N},{E}););out body geom;'
    o = json.loads(get("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": q}).encode(), 170)); L, P = [], []
    for e in o["elements"]:
        g = e.get("geometry") or [{"lat": e["lat"], "lon": e["lon"]}]; x, y = F.xy([p["lat"] for p in g], [p["lon"] for p in g]); T = e.get("tags", {}); r = {"type": e["type"], "tags": T, "xy": np.c_[x, y].round(2).tolist()}
        if e["type"] == "node" and "name" in T and ("shop" in T or "amenity" in T or "tourism" in T): P.append({"name": T["name"], "name_en": T.get("name:en"), "kind": T.get("amenity") or T.get("shop") or T.get("tourism"), "level": T.get("level"), "xy": r["xy"][0]})
        else: L.append(r)
    json.dump(L, open(D / "osm.json", "w"), ensure_ascii=False); json.dump(P, open(D / "places.json", "w"), ensure_ascii=False); return f"osm {len(L)} places {len(P)}"
def con():
    c = duckdb.connect(); c.execute("install httpfs; load httpfs; install spatial; load spatial; set s3_region='us-west-2'; set threads=12; set enable_progress_bar=false"); return c
def overture():
    x = get("https://overturemaps-us-west-2.s3.amazonaws.com/?list-type=2&prefix=release/&delimiter=/").decode(); r = sorted(re.findall(r"<Prefix>release/([^/<]+)/</Prefix>", x))[-1]
    return r, con().execute(f"select id, ST_AsGeoJSON(geometry::GEOMETRY), height, num_floors, names.primary, names.common['en'], class, sources[1].dataset, min_height from read_parquet('s3://overturemaps-us-west-2/release/{r}/theme=buildings/type=building/*') where bbox.xmin>{W2} and bbox.xmax<{E2} and bbox.ymin>{S2} and bbox.ymax<{N2}").fetchall()
def gba():
    c = con(); u = "https://data.source.coop/tge-labs/globalbuildingatlas-lod1/e125_n40_e130_n35.parquet"; col = c.execute(f"describe select * from read_parquet('{u}')").fetchall(); print("gba columns", [(a[0], a[1]) for a in col], flush=True); n = [a[0] for a in col]
    b = "bbox.xmin>{0} and bbox.xmax<{1} and bbox.ymin>{2} and bbox.ymax<{3}".format(W2, E2, S2, N2) if "bbox" in n else f"ST_Intersects(geometry::GEOMETRY, ST_MakeEnvelope({W2},{S2},{E2},{N2}))"
    return c.execute(f"select ST_X(ST_Centroid(geometry::GEOMETRY)), ST_Y(ST_Centroid(geometry::GEOMETRY)), height, ST_Area(geometry::GEOMETRY) from read_parquet('{u}') where {b}").fetchall()
Z = 14; q = 2 ** Z; tx = lambda x: (x + 180) / 360 * q; ty = lambda y: (1 - np.arcsinh(np.tan(np.radians(y))) / math.pi) / 2 * q; a0, a1, b0, b1 = int(tx(W2)), int(tx(E2)), int(ty(N2)), int(ty(S2)); G = np.zeros(((b1 - b0 + 1) * 256, (a1 - a0 + 1) * 256))
def tile(t): v = np.asarray(Image.open(io.BytesIO(get(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{t[0]}/{t[1]}.png"))).convert("RGB"), float); G[(t[1] - b0) * 256:(t[1] - b0 + 1) * 256, (t[0] - a0) * 256:(t[0] - a0 + 1) * 256] = v[..., 0] * 256 + v[..., 1] + v[..., 2] / 256 - 32768
ex = cf.ThreadPoolExecutor(12); fo, fv, fg = ex.submit(osm), ex.submit(overture), ex.submit(gba); list(ex.map(tile, [(a, b) for a in range(a0, a1 + 1) for b in range(b0, b1 + 1)])); print("terrain", G.min(), G.max(), flush=True)
from scipy import ndimage as nd
G = nd.gaussian_filter(nd.median_filter(G, 5), 1.5); zat = lambda x, y: nd.map_coordinates(G, [(ty(F.lat0 + np.asarray(y) / F.ky) - b0) * 256 - .5, (tx(F.lon0 + np.asarray(x) / F.kx) - a0) * 256 - .5], order=1, mode="nearest")
X0, Y0 = (float(v) for v in F.xy(S, W)); X1, Y1 = (float(v) for v in F.xy(N, E)); st = 5.0; gx, gy = np.meshgrid(np.arange(X0, X1, st), np.arange(Y0, Y1, st)); np.savez(D / "ground.npz", z=zat(gx, gy).astype("f4"), x0=X0, y0=Y0, step=st)
print(fo.result(), flush=True); rel, L = fv.result(); print("overture", rel, len(L), flush=True); g = np.array([[a, b, h if h is not None else np.nan, s] for a, b, h, s in fg.result()], float); g = g[np.isfinite(g[:, 2]) & (g[:, 2] > 0)]; print("gba", len(g), "height quantiles", np.percentile(g[:, 2], [5, 50, 95, 100]).round(1), flush=True)
gx_, gy_ = F.xy(g[:, 1], g[:, 0]); K = cKDTree(np.c_[gx_, gy_]); rec, cal = [], []
def area(r): x, y = r[:, 0], r[:, 1]; return abs((x * np.roll(y, -1) - y * np.roll(x, -1)).sum()) / 2
for i, js, h, fl, nm, en, cl, src, mh in L:
    j = json.loads(js); 
    for P in ([j["coordinates"]] if j["type"] == "Polygon" else j["coordinates"] if j["type"] == "MultiPolygon" else []):
        rs = [];
        for r in P: r = np.array(r)[:-1, :2]; x, y = F.xy(r[:, 1], r[:, 0]); rs.append(np.c_[x, y])
        if len(rs[0]) < 3: continue
        a = area(rs[0]); c = rs[0].mean(0); d, k = K.query(c); e = float(g[k, 2]) if d < max(6, .35 * math.sqrt(a)) else None
        known = h if h else fl * 3.5 + 1 if fl else None
        if known and e and a > 60: cal.append((known, e, a, X0 < c[0] < X1 and Y0 < c[1] < Y1))
        rec.append([rs, a, c, h, fl, e, nm, en, cl, src])
cal = np.array(cal); print("check of the satellite estimate against", len(cal), "mapped heights: median error", np.median(cal[:, 1] - cal[:, 0]).round(1), "median absolute", np.median(abs(cal[:, 1] - cal[:, 0])).round(1), "for mapped > 60 m: median ratio", np.median((cal[:, 1] / cal[:, 0])[cal[:, 0] > 60]).round(2), "of", int((cal[:, 0] > 60).sum()), flush=True)
# the satellite estimate is too low: correct it with the mapped buildings of the near area, by size of the footprint and by estimate
EB, AB, tab = [0, 4, 6, 8, 12, 18, 28, 45, 1e9], [0, 200, 600, 1500, 1e9], {}; nr = cal[cal[:, 3] > 0]
for i in range(4):
    for k in range(8):
        m = (nr[:, 2] >= AB[i]) & (nr[:, 2] < AB[i + 1]) & (nr[:, 1] >= EB[k]) & (nr[:, 1] < EB[k + 1])
        if m.sum() >= 12: tab[i, k] = (float(np.median(nr[m, 0])), int(m.sum()), float(np.median(nr[m, 1])))
print("correction (area bin, estimate bin): median mapped, count, median estimate", {k: tuple(round(x, 1) for x in v) for k, v in tab.items()}, flush=True)
def fix(e, a):
    i = int(np.searchsorted(AB, a, "right")) - 1; ks = sorted((v[2], v[0]) for (i2, k), v in tab.items() if i2 == i)
    if not ks: return e
    x, y = np.array(ks).T; y = np.maximum.accumulate(y); r = float(np.interp(e, x, y)) * (e / x[-1] if e > x[-1] else 1); return max(3.2, e, min(r, 170))
for r in rec: r.append(float(r[3]) if r[3] else r[4] * 3.5 + 1 if r[4] else fix(r[5], r[1]) if r[5] else None)
kn = [r for r in rec if r[-1]]; KT = cKDTree(np.array([r[2] for r in kn])); kh, ka = np.array([r[-1] for r in kn]), np.array([r[1] for r in kn])
def guess(c, a): _, k = KT.query(c, 14); w = np.exp(-abs(np.log(ka[k] / a))); o = np.argsort(kh[k]); cw = np.cumsum(w[o]); return float(kh[k][o][np.searchsorted(cw, cw[-1] / 2)])
M, FM, B, n = Mesh(), Mesh(), [], dict(height=0, floors=0, satellite=0, guess=0)
for rs, a, c, h, fl, e, nm, en, cl, src, zz in rec:
    near = X0 < c[0] < X1 and Y0 < c[1] < Y1
    if not near and a < 60: continue
    if h: z, how = float(h), "height"
    elif fl: z, how = fl * 3.5 + 1, "floors"
    elif e: z, how = zz, "satellite"
    else: z, how = max(3.2, min(guess(c, a), 25)), "guess"
    zg = zat(rs[0][:, 0], rs[0][:, 1]); lo, hi = float(zg.min()), float(np.median(zg)); top = hi + z; m = M if near else FM; bid = len(B) if near else -1
    for r in rs:
        r = np.r_[r, r[:1]]; ln = np.hypot(*np.diff(r, axis=0).T); u = np.r_[0, np.cumsum(ln)]
        for k in range(len(ln)):
            if ln[k] < .05: continue
            V = np.array([[*r[k], lo - 1], [*r[k + 1], lo - 1], [*r[k + 1], top], [*r[k], top]]); m.add(V, np.array([[0, 1, 2], [0, 2, 3]]), np.array([[u[k], lo - 1 - hi], [u[k + 1], lo - 1 - hi], [u[k + 1], z], [u[k], z]]), cls=0, bld=bid)
    P3, t3 = tri([np.c_[r, np.full(len(r), top)] for r in rs]); m.add(P3, t3, P3[:, :2], cls=1, bld=bid)
    if near: n[how] += 1; B.append({"id": bid, "name": nm, "name_en": en, "class": cl, "floors": fl, "height": round(float(z), 1), "height_from": how, "ground": round(hi, 1), "area": round(a), "centre": c.round(1).tolist(), "footprint": rs[0].round(2).tolist(), "outline_source": src})
A = M.arrays()
# walls must point outwards whatever the direction of the outline: orient by the signed area of each building
sg = {b["id"]: np.sign(sum(p[0] * q_[1] - q_[0] * p[1] for p, q_ in zip(b["footprint"], b["footprint"][1:] + b["footprint"][:1]))) for b in B}; s = np.array([sg[i] for i in range(len(B))])[A["bld"]]; f = (A["cls"] == 0) & (s < 0); A["T"][f] = A["T"][f][:, ::-1]; v = A["V"][A["T"]]; nz = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])[:, 2]; f = (A["cls"] == 1) & (nz < 0); A["T"][f] = A["T"][f][:, ::-1]
np.savez(D / "city.npz", **A); FA = FM.arrays(); np.savez(D / "far_city.npz", **{k: FA[k] for k in ("V", "T", "UV", "cls")}); json.dump(B, open(D / "buildings.json", "w"), ensure_ascii=False); print("near buildings", len(B), n, "triangles", len(A["T"]), "far triangles", len(FA["T"]), flush=True)
LM = {"Hamilton Hotel": (37.53475, 126.99385), "Seoul Central Mosque": (37.53323, 126.99763), "Cheil Worldwide": (37.5383, 127.0003), "Leeum": (37.5384, 126.9990), "Grand Hyatt Seoul": (37.5393, 126.9973), "N Seoul Tower": (37.55117, 126.98822), "Dong-A Media Center": (37.5699, 126.9782), "Ilmin Museum": (37.5697, 126.9779), "Seoul City Hall": (37.5665, 126.9780), "Lotte Hotel": (37.5652, 126.9810), "Seoul Square": (37.5556, 126.9738), "Gwanghwamun gate": (37.5759, 126.9768)}; O = {}
for k, (la, lo) in LM.items():
    p = np.array([float(v) for v in F.xy(la, lo)]); w = k.lower().split()[0]; near = sorted(B, key=lambda b: np.hypot(*(np.array(b["centre"]) - p)) - (400 if w in ((b["name_en"] or "") + " " + (b["name"] or "")).lower() and np.hypot(*(np.array(b["centre"]) - p)) < 300 else 0))[:3]; O[k] = {"xy_approx": p.round().tolist(), "nearest": [{x: b[x] for x in ("id", "name", "name_en", "height", "height_from", "area", "centre")} for b in near]}
json.dump(O, open(D / "landmarks.json", "w"), indent=1, ensure_ascii=False)
for k, v_ in O.items(): print(k, v_["xy_approx"], [(b["name_en"] or b["name"], b["height"], b["height_from"], b["area"]) for b in v_["nearest"]])
it = [b["height"] for b in B if abs(b["centre"][0] - 650) < 350 and abs(b["centre"][1] + 2050) < 250]; print("Itaewon heights quantiles", len(it), np.percentile(it, [10, 50, 90, 99]).round(1)); print("tallest", [(b["name_en"] or b["name"], b["height"], b["height_from"]) for b in sorted(B, key=lambda b: -b["height"])[:25]]); print("done")
