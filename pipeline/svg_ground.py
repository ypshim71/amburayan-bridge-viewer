import re, sys, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
def segs(p,col):
    s=open(f'work/gd/s{p}.svg').read(); out=[]
    for m in re.finditer(r'<path[^>]*stroke="rgb\('+re.escape(col)+r'[^"]*"[^>]*d="([^"]+)"[^>]*transform="matrix\(([^)]+)\)"',s):
        d,mt=m.groups(); a,b,c,dd,e,f=map(float,mt.split(','))
        pts=[tuple(map(float,q)) for q in re.findall(r'([-\d.]+) ([-\d.]+)',d)]
        out.append([(a*x+c*y+e, b*x+dd*y+f) for x,y in pts])
    return out
if __name__=='__main__':
    fig,ax=plt.subplots(3,1,figsize=(16,24))
    for k,p in enumerate((13,14,15)):
        for col,cc in (('68.75%','r'),('78.514099%','b')):
            for sg in segs(p,col):
                xs,ys=zip(*sg); ax[k].plot(xs,ys,cc,lw=0.4)
        ax[k].invert_yaxis(); ax[k].set_aspect('equal')
    plt.savefig('work/gd/gray.png',dpi=60)
