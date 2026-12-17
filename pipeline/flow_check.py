import numpy as np, rasterio, math
from rasterio.warp import transform, reproject, Resampling
from rasterio.windows import from_bounds
LAT0, LON0 = 16.912144535, 120.4627941274
B="https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/51/Q/TU/2026/4/S2C_51QTU_20260429_0_L2A/"
g=rasterio.open(B+"B03.tif"); n=rasterio.open(B+"B08.tif")
# window: lon 120.38..120.56 (approx 19 km), lat 16.86..16.97
lo0,lo1,la0,la1=120.38,120.56,16.86,16.97
xs,ys=transform('EPSG:4326',g.crs,[lo0,lo1],[la0,la1])
w=from_bounds(min(xs),min(ys),max(xs),max(ys),g.transform)
G=g.read(1,window=w).astype(float); Nn=n.read(1,window=w).astype(float)
nd=(G-Nn)/(G+Nn+1e-6)
tw=g.window_transform(w)
dem=rasterio.open('work/dem.tif')
D=np.zeros_like(nd); reproject(dem.read(1),D,src_transform=dem.transform,src_crs=dem.crs,dst_transform=tw,dst_crs=g.crs,resampling=Resampling.bilinear)
rows,cols=np.nonzero(nd>0.1)
ex,ny=rasterio.transform.xy(tw,rows,cols); lon,lat=transform(g.crs,'EPSG:4326',ex,ny)
lon=np.array(lon);lat=np.array(lat);h=D[rows,cols]
print("water px",len(lon))
for a in np.arange(lo0,lo1,0.015):
    m=(lon>=a)&(lon<a+0.015)
    if m.sum()>30: print(f"lon {a:.3f}-{a+0.015:.3f}: water px {m.sum():5d}, mean lat {lat[m].mean():.4f}, DEM water median {np.median(h[m]):.1f} m, p10 {np.percentile(h[m],10):.1f}")
# local flow direction near bridge: PCA of water pixels within 1.5km
dx=(lon-LON0)*111320*math.cos(math.radians(LAT0)); dy=(lat-LAT0)*110570
m=np.hypot(dx,dy)<1500
P=np.c_[dx[m],dy[m]]; P-=P.mean(0); u,s,vt=np.linalg.svd(P,full_matrices=False); v=vt[0]
az=(math.degrees(math.atan2(v[0],v[1])))%180
print("local channel axis azimuth (deg, mod 180): %.1f ; angle to bridge axis 152.3: %.1f"%(az, abs(((az-152.3+90)%180)-90)))
# which side of the bridge axis is downstream: compare water-DEM median on each side within 3 km
t=math.radians(152.3); r=math.radians(152.3+90)
side=dx*math.sin(r)+dy*math.cos(r)   # + = right of A->B = WSW
along=dx*math.sin(t)+dy*math.cos(t)
mm=(abs(along)<400)
for lo_,hi_ in ((-4000,-1000),(-1000,-200),(200,1000),(1000,4000)):
    k=mm&(side>lo_)&(side<hi_)
    if k.sum()>10: print(f"side {lo_:+5d}..{hi_:+5d} m (+=WSW): n={k.sum()}, DEM median {np.median(h[k]):.1f}")
