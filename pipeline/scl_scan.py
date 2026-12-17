import sys, rasterio, numpy as np
from rasterio.windows import from_bounds
B="https://sentinel-cogs.s3.us-west-2.amazonaws.com/"
cx,cy=229733,1871573; bb=(cx-750,cy-750,cx+750,cy+750)
out=[]
for p in open(sys.argv[1]).read().split():
    sid=p.rstrip('/').split('/')[-1]
    try:
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'):
            with rasterio.open(f"/vsicurl/{B}{p}SCL.tif") as s:
                a=s.read(1,window=from_bounds(*bb,s.transform))
        bad=np.isin(a,[0,1,3,8,9,10]).mean()
        print(sid, round(float(bad),3), flush=True)
    except Exception as e: print(sid,'ERR',str(e)[:60], flush=True)
