"""Sentinel-2 L2A true-colour texture for the terrain patch (model coords, see build_terrain.py)."""
import sys, json, math, numpy as np, rasterio, trimesh
from rasterio.windows import from_bounds
from rasterio.warp import transform
from scipy.ndimage import map_coordinates
from PIL import Image
SCENE, TERRAIN, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
url = f"/vsicurl/https://sentinel-cogs.s3.us-west-2.amazonaws.com/{SCENE}TCI.tif"
d = json.load(open(TERRAIN))
LAT0, LON0, AZ, XC = d["placement"]["lat"], d["placement"]["lon"], d["placement"]["axis_az"], d["placement"]["centre_x"]
a, e2 = 6378137.0, 6.69437999014e-3; phi = math.radians(LAT0)
M = a*(1-e2)/(1-e2*math.sin(phi)**2)**1.5; Nr = a/math.sqrt(1-e2*math.sin(phi)**2)
def to_ll(x, z):
    al = x - XC; t, r = math.radians(AZ), math.radians(AZ+90)
    E = al*np.sin(t)+z*np.sin(r); N = al*np.cos(t)+z*np.cos(r)
    return LAT0+np.degrees(N/M), LON0+np.degrees(E/(Nr*math.cos(phi)))
PX = 5.0  # 2x upsampling of 10 m
W = (d["nx"]-1)*d["step"]; H = (d["nz"]-1)*d["step"]
nu, nv = int(W/PX), int(H/PX)
xs = d["x0"] + (np.arange(nu)+0.5)*PX; zs = d["z0"] + (np.arange(nv)+0.5)*PX
X, Z = np.meshgrid(xs, zs)            # rows = z, cols = x
lat, lon = to_ll(X, Z)
ex, ny = transform("EPSG:4326", "EPSG:32651", lon.ravel().tolist(), lat.ravel().tolist())
ex, ny = np.array(ex), np.array(ny)
with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
    with rasterio.open(url) as s:
        win = from_bounds(ex.min()-100, ny.min()-100, ex.max()+100, ny.max()+100, s.transform).round_offsets().round_lengths()
        img = s.read(window=win).astype(float); tf = s.window_transform(win)
col, row = ~tf * (ex, ny)
rgb = np.stack([map_coordinates(img[b], [row-0.5, col-0.5], order=3, mode="nearest") for b in range(3)], -1).reshape(nv, nu, 3)
lo, hi = np.percentile(rgb, 1), np.percentile(rgb, 99)
rgb = np.clip((rgb-lo)/(hi-lo), 0, 1) ** 0.9
im = Image.fromarray((rgb*255).astype(np.uint8))   # row 0 = z0 side, col 0 = x0 side
im.save(OUT + "/terrain_s2.jpg", quality=90)
# textured terrain GLB
nx, nz, st = d["nx"], d["nz"], d["step"]
hgt = np.array(d["h"]).reshape(nx, nz)
gx, gz = np.meshgrid(d["x0"]+np.arange(nx)*st, d["z0"]+np.arange(nz)*st, indexing="ij")
V = np.c_[gx.ravel(), hgt.ravel(), gz.ravel()]
uv = np.c_[(gx.ravel()-d["x0"])/W, 1-(gz.ravel()-d["z0"])/H]  # glTF: v=0 is top row of image
F = []
for i in range(nx-1):
    for j in range(nz-1):
        a0 = i*nz+j; b0 = a0+nz
        F += [[a0, a0+1, b0+1], [a0, b0+1, b0]]
m = trimesh.Trimesh(V, np.array(F), process=False,
                    visual=trimesh.visual.TextureVisuals(uv=uv, image=im))
if m.face_normals[:, 1].mean() < 0: m.invert()
m.export(OUT + "/amburayan_terrain_v2_s2.glb")
print(nu, nv, SCENE)
