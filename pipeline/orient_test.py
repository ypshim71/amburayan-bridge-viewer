import math, numpy as np, rasterio
from rasterio.warp import transform
LAT0, LON0 = 16.912144535, 120.4627941274
a,e2=6378137.0,6.69437999014e-3;phi=math.radians(LAT0)
M=a*(1-e2)/(1-e2*math.sin(phi)**2)**1.5;N=a/math.sqrt(1-e2*math.sin(phi)**2)
def ll(x,z,az):
    t,r=math.radians(az),math.radians(az+90); al=x-267.5
    dN=al*math.cos(t)+z*math.cos(r); dE=al*math.sin(t)+z*math.sin(r)
    return LAT0+math.degrees(dN/M), LON0+math.degrees(dE/(N*math.cos(phi)))
sup_x=np.array([1.3,53.5,107,160.5,214,267.5,321,374.5,428,481.5,533.7])
ftop=np.array([29.995,23.953,21.979,18.761,19.165,22.337,24.707,22.645,18.3,21.116,30.201])
dem=rasterio.open('work/dem.tif')
B="https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/51/Q/TU/2026/4/S2C_51QTU_20260429_0_L2A/"
g=rasterio.open(B+"B03.tif"); n=rasterio.open(B+"B08.tif")
xs=np.arange(-20,556,5.0)
res={}
for name,az in (("A south (332.3, now)",332.3),("A north (152.3, before)",152.3)):
    zs=[-10,-5,0,5,10]
    D=[];W=[]
    for x in xs:
        pts=[ll(x,z,az) for z in zs]
        D.append(np.mean([v[0] for v in dem.sample([(p[1],p[0]) for p in pts])]))
        ex,ny=transform('EPSG:4326',g.crs,[p[1] for p in pts],[p[0] for p in pts])
        gv=np.array([v[0] for v in g.sample(list(zip(ex,ny)))],float); nv=np.array([v[0] for v in n.sample(list(zip(ex,ny)))],float)
        W.append(np.mean((gv-nv)/(gv+nv+1e-6)))
    D=np.array(D);W=np.array(W)
    ds=np.interp(sup_x,xs,D)
    res[name]=(D,W)
    print(name,"corr(DEM, footing tops)=%.2f"%np.corrcoef(ds,ftop)[0,1],
          "| water(NDWI>0) at x:",[int(x) for x,w in zip(xs,W) if w>0][:40])
    print("   DEM at supports:",np.round(ds,1))
print()
for name,(D,W) in res.items():
    ds=np.interp(sup_x,xs,D)
    wet=xs[W>0]
    spans=[];s=None
    for x in xs:
        if x in wet and s is None:s=x
        if x not in wet and s is not None:spans.append((int(s),int(x-5)));s=None
    if s is not None: spans.append((int(s),int(xs[-1])))
    print(name,"interior corr=%.2f"%np.corrcoef(ds[1:-1],ftop[1:-1])[0,1],"water spans:",spans)
print()
P=np.load('work/gd/ground.npy')
gx=np.arange(0,535,5.0); gd=np.array([P[(P[:,0]>=x-5)&(P[:,0]<x+5),1].mean() if ((P[:,0]>=x-5)&(P[:,0]<x+5)).any() else np.nan for x in gx])
ok=~np.isnan(gd)
for name,(D,W) in res.items():
    dd=np.interp(gx,xs,D)[ok]; g=gd[ok]; sh=(g-dd).mean(); rms=np.sqrt(((g-dd-sh)**2).mean())
    print(f"{name}: corr={np.corrcoef(g,dd)[0,1]:.2f}  shift={sh:+.2f} m  RMS after shift={rms:.2f} m")
    for x in (0,50,100,150,200,250,300,350,400,450,500,530):
        i=np.argmin(abs(gx-x)); print(f"   x{x}: drawing {gd[i]:.1f}  DEM+shift {np.interp(x,xs,D)+sh:.1f}")
print()
m=(gx>=30)&(gx<=505)&ok
for name,(D,W) in res.items():
    dd=np.interp(gx[m],xs,D); g=gd[m]; sh=(g-dd).mean()
    print(f"{name} interior x30-505: corr={np.corrcoef(g,dd)[0,1]:.2f} RMS={np.sqrt(((g-dd-sh)**2).mean()):.2f} n={m.sum()}")
