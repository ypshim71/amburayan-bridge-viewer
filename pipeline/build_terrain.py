"""Terrain patch from Copernicus GLO-30 DSM aligned to the bridge model coordinates.
Model axes: X = distance from STA 0+467.200 along bridge, Y = elevation, Z = transverse (+ right toward A2).
Placement (ion, user-confirmed 2026-12-17): centre (X=267.5) at 16.912144535N 120.4627941274E, axis azimuth 152.3 deg.
"""
import os, sys, json, math
import numpy as np, rasterio, trimesh
DEM, OUT = sys.argv[1], sys.argv[2]
LAT0, LON0 = 16.912144535, 120.4627941274
AZ = float(os.environ.get("BRIDGE_AZ", "152.3"))  # A=north (Tagudin) per drawing north arrow + terrain check 2026-12-17
XC = 267.5
STEP = 20.0
XS = np.arange(XC - 600, XC + 600 + 0.1, STEP)
ZS = np.arange(-400, 400 + 0.1, STEP)
# WGS84 local scale
a, e2 = 6378137.0, 6.69437999014e-3
phi = math.radians(LAT0)
M = a * (1 - e2) / (1 - e2 * math.sin(phi) ** 2) ** 1.5
Nr = a / math.sqrt(1 - e2 * math.sin(phi) ** 2)
def to_ll(x, z):
    al = x - XC
    t, r = math.radians(AZ), math.radians(AZ + 90)
    E = al * np.sin(t) + z * np.sin(r)
    N = al * np.cos(t) + z * np.cos(r)
    return LAT0 + np.degrees(N / M), LON0 + np.degrees(E / (Nr * math.cos(phi)))
src = rasterio.open(DEM)
band = src.read(1).astype(float)
def sample(lat, lon):
    col, row = ~src.transform * (lon, lat)
    col -= 0.5; row -= 0.5
    c0, r0 = np.floor(col).astype(int), np.floor(row).astype(int)
    fc, fr = col - c0, row - r0
    g = lambda r, c: band[r, c]
    return (g(r0, c0) * (1 - fc) * (1 - fr) + g(r0, c0 + 1) * fc * (1 - fr)
            + g(r0 + 1, c0) * (1 - fc) * fr + g(r0 + 1, c0 + 1) * fc * fr)
X, Z = np.meshgrid(XS, ZS, indexing="ij")
lat, lon = to_ll(X, Z)
H = sample(lat, lon)
# drawing ground proxy: footing top EL at 11 supports
sup = [("A1", 0.0 + 1.3, 29.995)] + [(f"P{i}", 53.5 * i, el) for i, el in enumerate(
    [23.953, 21.979, 18.761, 19.165, 22.337, 24.707, 22.645, 18.300, 21.116], 1)] + [("A2", 535 - 1.3, 30.201)]
rows = []
for n, x, el in sup:
    la, lo = to_ll(np.array(x), np.array(0.0))
    d = float(sample(la, lo))
    rows.append({"support": n, "x": x, "station": f"{467.2 + x:.3f}", "drawing_footing_top": el, "dem_raw": round(d, 2), "diff": round(el - d, 2)})
shift = float(np.mean([r["diff"] for r in rows]))
for r in rows:
    r["dem_shifted"] = round(r["dem_raw"] + shift, 2); r["residual"] = round(r["drawing_footing_top"] - r["dem_shifted"], 2)
Hs = H + shift
# contours (1 m) via matplotlib
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
levels = np.arange(math.floor(Hs.min()), math.ceil(Hs.max()) + 1, 1.0)
cs = plt.contour(X, Z, Hs, levels=levels)
contours = []
for lev, segs in zip(cs.levels, cs.allsegs):
    for s in segs:
        if len(s) >= 2:
            contours.append({"h": float(lev), "major": int(lev) % 5 == 0, "xz": np.round(s, 2).ravel().tolist()})
data = {"source": "Copernicus GLO-30 DSM (EGM2008), N16E120 tile", "placement": {"lat": LAT0, "lon": LON0, "axis_az": AZ, "centre_x": XC},
        "shift_m": round(shift, 3), "nx": len(XS), "nz": len(ZS), "x0": float(XS[0]), "z0": float(ZS[0]), "step": STEP,
        "h": np.round(Hs, 2).ravel().tolist(), "hmin": float(Hs.min()), "hmax": float(Hs.max()), "supports": rows, "contours": contours}
json.dump(data, open(OUT + "/terrain.json", "w"), separators=(",", ":"))
# GLB of the terrain surface with elevation colours
nx, nz = len(XS), len(ZS)
V = np.c_[X.ravel(), Hs.ravel(), Z.ravel()]
F = []
for i in range(nx - 1):
    for j in range(nz - 1):
        a0 = i * nz + j; b0 = a0 + nz
        F += [[a0, a0 + 1, b0 + 1], [a0, b0 + 1, b0]]
t = (Hs.ravel() - Hs.min()) / (Hs.max() - Hs.min())
lo_c, hi_c = np.array([46, 139, 134]), np.array([196, 160, 98])
C = (lo_c[None] * (1 - t[:, None]) + hi_c[None] * t[:, None]).astype(np.uint8)
m = trimesh.Trimesh(V, np.array(F), vertex_colors=np.c_[C, np.full(len(C), 255)], process=False)
if m.face_normals[:, 1].mean() < 0: m.invert()
m.export(OUT + "/amburayan_terrain_v1.glb")
print(json.dumps({"shift": shift, "hmin": Hs.min(), "hmax": Hs.max(), "rows": rows}, indent=1))
