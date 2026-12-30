"""West Shinjuku: textured LOD2 buildings, bridges and terrain from PLATEAU, the GSI aerial photo, and OpenStreetMap."""
import sys, re, json, io, zipfile, os, glob, math, numpy as np, urllib.request, concurrent.futures as cf, time
from pathlib import Path
from lxml import etree
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent)); from city_common import *
A = Path(__file__).resolve().parents[1] / "scenes/shinjuku"; O = A / "data"; O.mkdir(exist_ok=True); F = Frame(35.6896, 139.6950); X0, X1, Y0, Y1 = -1500, 1700, -1400, 1500
Z = {z[:5]: zipfile.ZipFile(A / "zip" / z) for z in os.listdir(A / "zip") if z.endswith(".zip")}; NAMES = {k: {n.split("/udx/")[-1]: n for n in z.namelist()} for k, z in Z.items()}
q = lambda e: etree.QName(e).localname; ID = "{http://www.opengis.net/gml}id"
CLS = {"WallSurface": 0, "RoofSurface": 1, "GroundSurface": 2, "OuterFloorSurface": 1, "OuterCeilingSurface": 0, "ClosureSurface": 0}
M, B, tex, texf = Mesh(), [], {}, []
def ring(r):
    p = np.array(r.find(".//{*}posList").text.split(), "f8").reshape(-1, 3); x, y = F.xy(p[:, 0], p[:, 1]); return np.c_[x, y, p[:, 2]][:-1], r.get(ID)
def polys(root, uv, z, base, cls, bid):
    for g in root.iter("{http://www.opengis.net/gml}Polygon"):
        rs = [ring(r) for r in g.iter("{http://www.opengis.net/gml}LinearRing")]; rs = [r for r in rs if len(r[0]) >= 3]
        if not rs: continue
        P, t = tri([r[0] for r in rs]); u = [uv.get(r[1]) for r in rs]; ok = all(x is not None and len(x[1]) == len(r[0]) for x, r in zip(u, rs)) and len({x[0] for x in u}) == 1; k = -1; U = None
        if ok:
            key = (z, base + u[0][0])
            if key not in tex: tex[key] = len(texf); texf.append((lambda z=z, n=NAMES[z].get(key[1]): Image.open(io.BytesIO(Z[z].read(n))) if n else Image.new("RGB", (4, 4), (150, 150, 150))))
            k, U = tex[key], np.concatenate([x[1] for x in u])
        M.add(P, t, U, k, cls, bid)
for kind in ("bldg", "brid"):
    for m in ("14", "15", "16", "24", "25", "26", "34", "35", "36"):
        c = [(z, NAMES[z].get(f"{kind}/533945{m}_{kind}_6697_op.gml")) for z in ("13104", "13113", "13114")]; c = [x for x in c if x[1]]
        if not c: print("no", kind, m); continue
        z, n = c[0]; root = etree.parse(io.BytesIO(Z[z].read(n)), etree.XMLParser(huge_tree=True)).getroot(); uv = {}
        for t in root.iter("{*}ParameterizedTexture"):
            img = t.find("{*}imageURI").text
            for tc in t.iter("{*}textureCoordinates"): uv[tc.get("ring")[1:]] = (img, np.array(tc.text.split(), "f8").reshape(-1, 2)[:-1])
        n0 = len(B)
        for b in root.iter("{*}Building" if kind == "bldg" else "{*}Bridge"):
            p = b.find(".//{*}posList")
            if p is None: continue
            v = np.array(p.text.split()[:3], "f8"); x, y = F.xy(v[0], v[1])
            if not (X0 < x < X1 and Y0 < y < Y1): continue
            bid = len(B); nv = M.n; S = [e for e in b.iter() if isinstance(e.tag, str) and q(e) in ("lod2MultiSurface", "lod2Geometry")]
            if S:
                for s in S:
                    a = s.getparent(); polys(s, uv, z, kind + "/", CLS.get(q(a), 0) if kind == "bldg" else 3, bid)
            else:
                for s in b.iter("{*}lod1Solid"): polys(s, uv, z, kind + "/", 0 if kind == "bldg" else 3, bid)
            if M.n == nv: continue
            i = len(M.V); P = []; k = M.n
            while k > nv: i -= 1; P.append(M.V[i]); k -= len(M.V[i])
            P = np.concatenate(P); nm = b.find("{http://www.opengis.net/gml}name"); h = b.find("{*}measuredHeight")
            B.append({"id": bid, "kind": kind, "name": nm.text if nm is not None else None, "lod": 2 if S else 1, "min": P.min(0).round(2).tolist(), "max": P.max(0).round(2).tolist(), "height": float(h.text) if h is not None else None})
        print(kind, m, z, "objects", len(B) - n0, "textures", len(texf), "vertices", M.n, flush=True)
px = 0
with cf.ThreadPoolExecutor(1) as ex:
    for f in texf: w, h = f().size; px += w * h
print("texture pixels", px / 1e6, "M in", len(texf), flush=True); sc = min(1.0, math.sqrt(8 * 0.85 * 8192 ** 2 / px)); print("scale", sc)
D = M.arrays(); R = atlas(texf, str(O), scale=sc); r = np.array(R, "f8"); vt = np.full(len(D["V"]), -1); vt[D["T"]] = D["tex"][:, None]; m = vt >= 0; a = r[vt[m]]; u = D["UV"][m].astype("f8") % 1.0000001
D["UV"][m] = np.c_[(a[:, 1] + u[:, 0] * a[:, 3]) / 8192, 1 - (a[:, 2] + (1 - u[:, 1]) * a[:, 4]) / 8192]; D["tex"] = np.where(D["tex"] >= 0, r[D["tex"], 0], -1).astype("i4")
np.savez(O / "city.npz", **D); json.dump(B, open(O / "buildings.json", "w"), ensure_ascii=False); print({k: v.shape for k, v in D.items()})
print([(b["name"], b["max"][2]) for b in sorted(B, key=lambda b: -b["max"][2])[:30]])
# terrain: 4 m grid from the TIN of the elevation model
G = np.full(((Y1 - Y0) // 4 + 1, (X1 - X0) // 4 + 1, 2), 0.0); num = re.compile(rb"<gml:posList>([^<]+)</gml:posList>")
for f in sorted(glob.glob(str(A / "plateau/*_dem_*.gml"))):
    if os.path.basename(f)[:5] not in ("13104", "13113", "13114"): continue
    for g in num.finditer(open(f, "rb").read()):
        s = g.group(1).split(None, 2)
        if abs(float(s[0]) - F.lat0) > .0145 or abs(float(s[1]) - F.lon0) > .02: continue
        p = np.array(g.group(1).split(), "f8").reshape(-1, 3); x, y = F.xy(p[:, 0], p[:, 1]); c = np.c_[x, y, p[:, 2]][:3]
        i = ((c.mean(0)[1] - Y0) / 4); j = ((c.mean(0)[0] - X0) / 4)
        if 0 <= i < G.shape[0] - 1 and 0 <= j < G.shape[1] - 1: G[round(i), round(j)] += (c[:, 2].mean(), 1)
    print("dem", os.path.basename(f), int((G[..., 1] > 0).sum()), "cells", flush=True)
from scipy.ndimage import distance_transform_edt
h = np.divide(G[..., 0], G[..., 1], out=np.zeros(G.shape[:2]), where=G[..., 1] > 0); idx = distance_transform_edt(G[..., 1] == 0, return_distances=False, return_indices=True); h = h[tuple(idx)]
np.savez(O / "ground.npz", z=h.astype("f4"), x0=X0, y0=Y0, step=4); print("ground", h.min(), h.max())
# orthophoto, GSI seamless photo, zoom 18
z = 18; n = 2 ** z; tx = lambda lo: (lo + 180) / 360 * n; ty = lambda la: (1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * n
lo0, lo1 = F.lon0 + X0 / F.kx, F.lon0 + X1 / F.kx; la0, la1 = F.lat0 + Y0 / F.ky, F.lat0 + Y1 / F.ky; a0, a1, b0, b1 = int(tx(lo0)), int(tx(lo1)), int(ty(la1)), int(ty(la0)); im = Image.new("RGB", ((a1 - a0 + 1) * 256, (b1 - b0 + 1) * 256))
def tile(t):
    for k in range(5):
        try: return t, urllib.request.urlopen(urllib.request.Request(f"https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/{z}/{t[0]}/{t[1]}.jpg", headers={"User-Agent": "flashc2v/1.0"}), timeout=30).read()
        except Exception as e: time.sleep(2 + 3 * k)
    return t, None
with cf.ThreadPoolExecutor(4) as ex:
    for t, d in ex.map(tile, [(a, b) for a in range(a0, a1 + 1) for b in range(b0, b1 + 1)]):
        if d: im.paste(Image.open(io.BytesIO(d)), ((t[0] - a0) * 256, (t[1] - b0) * 256))
box = tuple(int(round(v)) for v in ((tx(lo0) - a0) * 256, (ty(la1) - b0) * 256, (tx(lo1) - a0) * 256, (ty(la0) - b0) * 256)); im = im.crop(box); im.save(O / "ortho.jpg", quality=93); print("ortho", im.size, "covers x", X0, X1, "y", Y0, Y1)
qy = f'[out:json][timeout:90];(way["railway"]({la0},{lo0},{la1},{lo1});way["highway"]({la0},{lo0},{la1},{lo1});node["natural"="tree"]({la0},{lo0},{la1},{lo1});way["leisure"="park"]({la0},{lo0},{la1},{lo1}););out body geom;'
for k in range(4):
    try: d = urllib.request.urlopen(urllib.request.Request("https://overpass-api.de/api/interpreter", data=urllib.parse.urlencode({"data": qy}).encode(), headers={"User-Agent": "flashc2v/1.0"}), timeout=120).read(); break
    except Exception as e: print("osm retry", e); time.sleep(20); d = None
if d:
    L = []
    for e in json.loads(d)["elements"]:
        g = e.get("geometry") or [{"lat": e["lat"], "lon": e["lon"]}]; x, y = F.xy([p["lat"] for p in g], [p["lon"] for p in g]); L.append({"type": e["type"], "tags": e.get("tags", {}), "xy": np.c_[x, y].round(2).tolist()})
    json.dump(L, open(O / "osm.json", "w"), ensure_ascii=False); print("osm", len(L), "rail", sum("railway" in e["tags"] for e in L), "trees", sum(e["type"] == "node" for e in L))
print("done")
