import sys, numpy as np
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svg_ground import segs
PIER_CAP=[23.953,21.979,18.761,19.165,22.337,24.707,22.645,18.300,21.116]; PIER_H=[10.5,13.0,16.8,16.5,13.5,11.0,13.0,16.8,13.5]
sheets={13:[1,2,3],14:[4,5,6],15:[7,8,9]}
allpts=[]
for p,piers in sheets.items():
    S=segs(p,'68.75%')
    vert=[s for s in S if len(s)==2 and abs(s[0][0]-s[1][0])<0.3 and 560<min(s[0][1],s[1][1])<720 and max(s[0][1],s[1][1])<775]
    xs=np.array([s[0][0] for s in vert]); 
    # cluster x into piers
    xs_sorted=np.sort(np.unique(np.round(xs)))
    groups=[];cur=[xs_sorted[0]]
    for x in xs_sorted[1:]:
        if x-cur[-1]<15: cur.append(x)
        else: groups.append(cur);cur=[x]
    groups.append(cur)
    bars=[]
    for g in groups:
        sel=[s for s in vert if g[0]-1<=s[0][0]<=g[-1]+1]
        ys=[y for s in sel for _,y in s]; bars.append((np.mean(g),min(ys),max(ys)))
    bars=[b for b in bars if b[2]-b[1]>40 and b[1]<680]
    print(p,[tuple(round(v,1) for v in b) for b in bars])
    assert len(bars)==len(piers),bars
    cx=np.array([b[0] for b in bars]); spacing=np.diff(cx).mean(); mx=53.5/spacing
    vs=np.mean([PIER_H[i-1]/(b[2]-b[1]) for b,i in zip(bars,piers)])
    # ground segments: non-vertical, between y 640 and 790
    G=[s for s in S if len(s)>=2 and all(640<y<790 for _,y in s) and abs(s[-1][0]-s[0][0])>abs(s[-1][1]-s[0][1])]
    for s in G:
        for xx,yy in s:
            # nearest bar for vertical reference
            k=np.argmin(abs(cx-xx)); b=bars[k]; i=piers[k]
            X=53.5*i+(xx-b[0])*mx
            EL=PIER_CAP[i-1]+(b[2]-yy)*vs
            allpts.append((X,EL))
    print(' mx %.3f vs %.3f'%(mx,vs))
P=np.array(sorted(allpts)); np.save('work/gd/ground.npy',P)
for x0 in range(0,540,25):
    m=(P[:,0]>=x0)&(P[:,0]<x0+25)
    if m.any(): print(x0, round(P[m,1].mean(),2))
