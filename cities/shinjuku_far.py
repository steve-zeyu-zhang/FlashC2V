"""The rest of the PLATEAU wards around Shinjuku as plain blocks (LOD1)."""
import sys, re, io, zipfile, os, numpy as np
from pathlib import Path
from lxml import etree
sys.path.insert(0, str(Path(__file__).parent)); from city_common import *
A = Path(__file__).resolve().parents[1] / "scenes/shinjuku"; F = Frame(35.6896, 139.6950); M = Mesh(); seen = {"533945" + m for m in ("14", "15", "16", "24", "25", "26", "34", "35", "36")}; done = set(); nb = 0
from concurrent.futures import ProcessPoolExecutor
def one(a):
    f, n = a; z = zipfile.ZipFile(f); root = etree.parse(io.BytesIO(z.read(n)), etree.XMLParser(huge_tree=True)).getroot(); out = []; inner = re.search(r"/(\d{8})_", n).group(1) in seen
    for b in root.iter("{*}Building"):
        e = b.find("{*}lod1Solid"); 
        if e is None: continue
        for r in e.iter("{http://www.opengis.net/gml}LinearRing"):
            p = np.array(r.find("{*}posList").text.split(), "f8").reshape(-1, 3); x, y = F.xy(p[:, 0], p[:, 1]); q = np.c_[x, y, p[:, 2]][:-1]
            if inner and -1500 < x[0] < 1700 and -1400 < y[0] < 1500: break
            if len(q) < 3: continue
            P, t = tri([q]); zz = q[:, 2]
            if len(t) and not (zz.max() - zz.min() < .01 and np.allclose(zz, 0, atol=.01)): out.append((P, t, int(zz.max() - zz.min() < .01)))
    return n, out
jobs = []
for f in sorted((A / "zip").glob("*.zip")):
    for n in zipfile.ZipFile(f).namelist():
        m = re.search(r"udx/bldg/(\d{8})_bldg", n)
        if m and n.endswith(".gml") and m.group(1) not in done: done.add(m.group(1)); jobs.append((str(f), n))
with ProcessPoolExecutor(16) as ex:
    for n, o in ex.map(one, jobs):
        for P, t, c in o: M.add(P, t, cls=c)
        print(n.rsplit("/", 1)[-1], len(o), M.n, flush=True)
D = M.arrays(); np.savez(A / "data/far_city.npz", V=D["V"], T=D["T"], cls=D["cls"]); print("far city", D["V"].shape, D["T"].shape, D["V"].min(0), D["V"].max(0)); print("done")
