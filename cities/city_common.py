"""Shared helpers: local metres (x east, y north, z up), triangulation, texture atlas, one npz + atlases + buildings.json per scene."""
import json, math, numpy as np, mapbox_earcut as ec
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
class Frame:
    def __init__(s, lat0, lon0):
        a, e2 = 6378137.0, 0.00669438; p = math.radians(lat0); w = 1 - e2 * math.sin(p) ** 2; s.lat0, s.lon0 = lat0, lon0
        s.ky = a * (1 - e2) / w ** 1.5 * math.pi / 180; s.kx = a / math.sqrt(w) * math.cos(p) * math.pi / 180
    def xy(s, lat, lon): return (np.asarray(lon) - s.lon0) * s.kx, (np.asarray(lat) - s.lat0) * s.ky
def tri(rings):
    """indices of the triangles of a planar 3D polygon with holes; rings: list of (n,3)"""
    P = np.concatenate(rings); r = rings[0]; n = np.cross(r, np.roll(r, -1, 0)).sum(0)
    if not np.isfinite(n).all() or np.abs(n).max() < 1e-9: return P, np.zeros((0, 3), int)
    k = int(np.abs(n).argmax()); u, v = [(1, 2), (2, 0), (0, 1)][k]; q = P[:, [u, v]].astype("f8"); q -= q[0]
    t = np.asarray(ec.triangulate_float64(q, np.cumsum([len(x) for x in rings]).astype("u4"))).reshape(-1, 3).astype(int)
    if len(t):
        a = q[t]; area = ((a[:, 1] - a[:, 0])[:, 0] * (a[:, 2] - a[:, 0])[:, 1] - (a[:, 1] - a[:, 0])[:, 1] * (a[:, 2] - a[:, 0])[:, 0]).sum()
        if (area > 0) != (n[k] > 0): t = t[:, ::-1]
    return P, t
class Mesh:
    def __init__(s): s.V, s.U, s.T, s.X, s.C, s.B, s.n = [], [], [], [], [], [], 0
    def add(s, P, t, uv=None, tex=-1, cls=0, bld=-1):
        if not len(t): return
        s.V.append(P); s.U.append(np.zeros((len(P), 2)) if uv is None else uv); s.T.append(t + s.n); s.n += len(P)
        s.X.append(np.full(len(t), tex)); s.C.append(np.full(len(t), cls)); s.B.append(np.full(len(t), bld))
    def arrays(s): return dict(V=np.concatenate(s.V).astype("f4"), UV=np.concatenate(s.U).astype("f4"), T=np.concatenate(s.T).astype("i4"), tex=np.concatenate(s.X).astype("i4"), cls=np.concatenate(s.C).astype("u1"), bld=np.concatenate(s.B).astype("i4"))
def atlas(images, out, size=8192, scale=1.0, pad=2):
    """shelf-pack a list of loader functions; returns (atlas id, x0, y0, w, h) in pixels for each"""
    dims = []; 
    for f in images: w, h = f().size; dims.append((max(1, min(size - 2 * pad, round(w * scale))), max(1, min(size - 2 * pad, round(h * scale)))))
    order = sorted(range(len(dims)), key=lambda i: -dims[i][1]); R = [None] * len(dims); x = y = sh = 0; k = 0; sheets = [Image.new("RGB", (size, size), (128, 128, 128))]
    for i in order:
        w, h = dims[i]
        if x + w + 2 * pad > size: x, y, sh = 0, y + sh, 0
        if y + h + 2 * pad > size: k += 1; x = y = sh = 0; sheets.append(Image.new("RGB", (size, size), (128, 128, 128)))
        im = images[i]().convert("RGB").resize((w, h), Image.LANCZOS); a = np.pad(np.asarray(im), ((pad, pad), (pad, pad), (0, 0)), mode="edge"); sheets[k].paste(Image.fromarray(a), (x, y)); R[i] = (k, x + pad, y + pad, w, h); x += w + 2 * pad; sh = max(sh, h + 2 * pad)
    for j, s in enumerate(sheets): s.save(f"{out}/atlas_{j}.jpg", quality=93)
    print("atlases", len(sheets), flush=True); return R
