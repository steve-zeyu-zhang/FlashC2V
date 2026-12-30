"""search.py COMMAND ...: find and download real data for any place. Coordinates are LAT LON in degrees; --radius is in metres.

  place     "Sather Tower, Berkeley"                      name -> coordinates
  map       LAT LON OUT [--radius 1000]                   roads, railways, trees, parks, building tags    -> OUT/osm.json
  terrain   LAT LON OUT [--radius 1000] [--step 5]        height of the ground                            -> OUT/ground.npz
  aerial    LAT LON OUT [--radius 5000]                   satellite photo with few clouds, 10 m per pixel -> OUT/aerial.jpg
  buildings LAT LON OUT [--radius 1000]                   3D blocks with real outlines and heights        -> OUT/city.npz, OUT/buildings.json
  models    LAT LON                                       lists better 3D data: lidar scans (USA) and textured city models (Japan)
  photos    OUT "query" ["query" ...] [--limit 10]        real photographs with author and licence        -> OUT/00.jpg ..., OUT/list.json

All files use the same local metres: x east, y north, z up, with LAT LON as the origin."""
import argparse, io, json, math, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

UA = {"User-Agent": "flashc2v/1.0"}


def get(url, data=None, headers={}, timeout=90):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(url, data=data, headers={**UA, **headers}), timeout=timeout).read()
        except Exception as e: err = e; time.sleep(3 + 5 * k)
    raise err


def box(a):
    """west, south, east, north in degrees, and the local frame"""
    from city_common import Frame
    F = Frame(a.lat, a.lon); return F, (a.lon - a.radius / F.kx, a.lat - a.radius / F.ky, a.lon + a.radius / F.kx, a.lat + a.radius / F.ky)


def place(a):
    for r in json.loads(get("https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({"q": a.name, "format": "json", "limit": 5}))): print(r["lat"], r["lon"], r["display_name"])


def map_(a):
    F, (W, S, E, N) = box(a); b = f"({S},{W},{N},{E})"; keys = ("highway", "railway", "leisure", "natural", "waterway", "landuse", "man_made", "building")
    q = f"[out:json][timeout:150];({''.join(f'way[{k}]{b};' for k in keys)}node[natural=tree]{b};node[highway]{b};node[name][shop]{b};node[name][amenity]{b};);out body geom;"; L = []
    for e in json.loads(get("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": q}).encode(), timeout=170))["elements"]:
        g = e.get("geometry") or [{"lat": e["lat"], "lon": e["lon"]}]; x, y = F.xy([p["lat"] for p in g], [p["lon"] for p in g]); L.append({"type": e["type"], "tags": e.get("tags", {}), "xy": [[round(float(u), 2), round(float(v), 2)] for u, v in zip(x, y)]})
    json.dump(L, open(a.out / "osm.json", "w"), ensure_ascii=False); print(len(L), "map features")


def terrain(a):
    import numpy as np
    from PIL import Image
    from scipy.ndimage import map_coordinates
    F, (W, S, E, N) = box(a); Z = 14 if a.radius <= 8000 else 12; q = 2 ** Z; tx = lambda x: (x + 180) / 360 * q; ty = lambda y: (1 - np.arcsinh(np.tan(np.radians(y))) / math.pi) / 2 * q
    a0, a1, b0, b1 = int(tx(W)), int(tx(E)), int(ty(N)), int(ty(S)); G = np.zeros(((b1 - b0 + 1) * 256, (a1 - a0 + 1) * 256))
    def tile(t):
        v = np.asarray(Image.open(io.BytesIO(get(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{t[0]}/{t[1]}.png"))).convert("RGB"), float)
        G[(t[1] - b0) * 256:(t[1] - b0 + 1) * 256, (t[0] - a0) * 256:(t[0] - a0 + 1) * 256] = v[..., 0] * 256 + v[..., 1] + v[..., 2] / 256 - 32768
    with ThreadPoolExecutor(8) as ex: list(ex.map(tile, [(i, j) for i in range(a0, a1 + 1) for j in range(b0, b1 + 1)]))
    c = np.arange(-a.radius, a.radius + a.step, a.step); X, Y = np.meshgrid(c, c)
    z = map_coordinates(G, [(ty(a.lat + Y / F.ky) - b0) * 256 - .5, (tx(a.lon + X / F.kx) - a0) * 256 - .5], order=1, mode="nearest")
    np.savez(a.out / "ground.npz", z=z.astype("f4"), x0=-a.radius, y0=-a.radius, step=a.step); print("terrain", z.shape, f"{z.min():.0f} to {z.max():.0f} m")


def aerial(a):
    from PIL import Image
    F, b = box(a); P = "https://planetarycomputer.microsoft.com/api/"; n = min(2000, max(256, round(2 * a.radius / 10)))
    q = {"collections": ["sentinel-2-l2a"], "bbox": b, "limit": 100, "query": {"eo:cloud_cover": {"lt": 5}}}
    f = json.loads(get(P + "stac/v1/search", json.dumps(q).encode(), {"Content-Type": "application/json"}))["features"]
    f = [x for x in f if x["bbox"][0] <= b[0] and x["bbox"][1] <= b[1] and x["bbox"][2] >= b[2] and x["bbox"][3] >= b[3]] or f; f.sort(key=lambda x: (x["properties"].get("s2:nodata_pixel_percentage", 0) > 2, x["properties"]["eo:cloud_cover"]))
    if not f: sys.exit("no photo with few clouds found")
    u = f"{P}data/v1/item/bbox/{','.join(map(str, b))}/{n}x{n}.png?collection=sentinel-2-l2a&item={f[0]['id']}&assets=visual&asset_bidx=visual%7C1%2C2%2C3"
    Image.open(io.BytesIO(get(u))).convert("RGB").save(a.out / "aerial.jpg", quality=94); print("satellite photo of", f[0]["properties"]["datetime"][:10], f"{n}x{n}")


def buildings(a):
    import duckdb, numpy as np
    from city_common import Mesh, tri
    F, (W, S, E, N) = box(a); x = get("https://overturemaps-us-west-2.s3.amazonaws.com/?list-type=2&prefix=release/&delimiter=/").decode(); r = sorted(re.findall(r"<Prefix>release/([^/<]+)/</Prefix>", x))[-1]
    c = duckdb.connect(); c.execute("install httpfs; load httpfs; install spatial; load spatial; set s3_region='us-west-2'")
    rows = c.execute(f"select ST_AsGeoJSON(geometry::GEOMETRY), height, num_floors, names.primary from read_parquet('s3://overturemaps-us-west-2/release/{r}/theme=buildings/type=building/*') where bbox.xmin>{W} and bbox.xmax<{E} and bbox.ymin>{S} and bbox.ymax<{N}").fetchall()
    g = a.out / "ground.npz"; zat = lambda p: 0.0
    if g.exists():   # stand on the terrain when "terrain" was run first
        G = np.load(g); Z, x0, y0, st = G["z"], float(G["x0"]), float(G["y0"]), float(G["step"]); zat = lambda p: float(Z[int(np.clip((p[1] - y0) / st, 0, Z.shape[0] - 1)), int(np.clip((p[0] - x0) / st, 0, Z.shape[1] - 1))])
    M, B, known = Mesh(), [], 0
    for js, h, fl, name in rows:
        j = json.loads(js)
        for P in ([j["coordinates"]] if j["type"] == "Polygon" else j["coordinates"]):
            q = np.array(P[0])[:-1, :2]
            if len(q) < 3: continue
            u, v = F.xy(q[:, 1], q[:, 0]); q = np.c_[u, v]; ar = (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum() / 2
            if ar < 0: q = q[::-1]
            how = "height" if h else "floors" if fl else "assumed"; z = float(h) if h else fl * 3.3 + 1 if fl else 7.0; known += how != "assumed"; b = zat(q.mean(0)); n = len(q); k = np.arange(n); k2 = (k + 1) % n
            M.add(np.r_[np.c_[q, np.full(n, b - 2)], np.c_[q, np.full(n, b + z)]], np.r_[np.c_[k, k2, k2 + n], np.c_[k, k2 + n, k + n]], cls=0, bld=len(B)); V, t = tri([np.c_[q, np.full(n, b + z)]]); M.add(V, t, cls=1, bld=len(B))
            B.append({"id": len(B), "name": name, "height": round(z, 1), "height_from": how, "ground": round(b, 1), "footprint": q.round(2).tolist()})
    if not B: sys.exit("no buildings found")
    np.savez(a.out / "city.npz", **M.arrays()); json.dump(B, open(a.out / "buildings.json", "w"), ensure_ascii=False); print(len(B), "buildings,", known, "with a mapped height or number of floors; the others are assumed to be 7 m high")


def models(a):
    def inside(p, ring):
        r = False
        for (x1, y1, *_), (x2, y2, *_) in zip(ring, ring[1:]):
            if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1: r = not r
        return r
    n = 0
    if 17 < a.lat < 72 and a.lon < -64:
        for f in json.loads(get("https://raw.githubusercontent.com/hobuinc/usgs-lidar/master/boundaries/resources.geojson"))["features"]:
            g = f["geometry"]; P = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
            if any(inside((a.lon, a.lat), p[0]) for p in P): n += 1; print("USGS lidar:", f["properties"]["name"], f["properties"].get("count"), "points", f["properties"].get("url"))
    if 20 < a.lat < 46 and 122 < a.lon < 154:
        p = a.lat * 1.5; u = a.lon - 100; q, v = (p % 1) * 8, (u % 1) * 8; mesh = f"{int(p)}{int(u)}{int(q)}{int(v)}{int(q % 1 * 10)}{int(v % 1 * 10)}"
        for x in json.loads(get("https://api.plateauview.mlit.go.jp/datacatalog/citygml/m:" + mesh)).get("cities", []):
            n += 1; print("PLATEAU:", x["cityName"], "tile", mesh, "buildings up to LOD", max([f["maxLod"] for f in x["files"].get("bldg", [])], default="-"), x["url"])
    if not n: print("nothing found here; use the command \"buildings\", which works worldwide")


def photos(a):
    M = {}; clean = lambda e, k: re.sub("<[^>]+>", "", str(e.get(k, {}).get("value", ""))).strip()[:120]
    for s in a.query:
        u = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search", "gsrsearch": "filetype:bitmap " + s, "gsrnamespace": 6, "gsrlimit": a.limit,
                           "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 1280})
        for k in range(6):   # the search is sometimes too busy and says so in a normal answer
            d = json.loads(get(u))
            if "error" not in d: break
            time.sleep(3 + 2 * k)
        else: print(f"no answer for {s!r}:", d["error"]["info"]); continue
        for p in sorted(d.get("query", {}).get("pages", {}).values(), key=lambda p: p["index"]):
            i = p["imageinfo"][0]; e = i["extmetadata"]
            if i["width"] >= 1200 and p["title"] not in M: M[p["title"]] = {"title": p["title"][5:], "author": clean(e, "Artist"), "licence": clean(e, "LicenseShortName"), "date": clean(e, "DateTimeOriginal")[:20], "source": i["descriptionurl"], "url": i.get("thumburl") or i["url"]}
        time.sleep(.5)
    L = []
    for m in M.values():
        try: data = get(m.pop("url"))
        except Exception as e: print("skipped", m["title"], e); continue
        m = {"file": f"{len(L):02d}.jpg", **m}; (a.out / m["file"]).write_bytes(data); L.append(m); print(m["file"], m["licence"], "|", m["title"]); time.sleep(.3)
    json.dump(L, open(a.out / "list.json", "w"), indent=1, ensure_ascii=False); print(len(L), "photos")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest="command", required=True)
    s.add_parser("place").add_argument("name")
    for name, radius in (("map", 1000), ("terrain", 1000), ("aerial", 5000), ("buildings", 1000), ("models", None)):
        x = s.add_parser(name); x.add_argument("lat", type=float); x.add_argument("lon", type=float)
        if radius: x.add_argument("out", type=Path); x.add_argument("--radius", type=float, default=radius)
        if name == "terrain": x.add_argument("--step", type=float, default=5)
    x = s.add_parser("photos"); x.add_argument("out", type=Path); x.add_argument("query", nargs="+"); x.add_argument("--limit", type=int, default=10)
    argv = sys.argv[1:]; a = p.parse_args(argv)
    if hasattr(a, "out"): a.out.mkdir(parents=True, exist_ok=True)
    {"place": place, "map": map_, "terrain": terrain, "aerial": aerial, "buildings": buildings, "models": models, "photos": photos}[a.command](a)
