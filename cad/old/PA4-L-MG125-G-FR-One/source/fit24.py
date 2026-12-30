from outlines import *
from scipy.signal import fftconvolve
from functools import lru_cache
import random,itertools
S=get()
def short(k):return k.split('_')[0] if k.startswith('P') else k[2:]
long={short(k):k for k in S}
angles=dict(zip(map(short,keys),[0,30.55,0,-31.82,0,3.57,0,-90,90,80,-31.31,64.26,84.49,27.90,34.21,0,-35.37,-64.83,0,21.93,-70.91,-90,0,0]))
seq='P17 P02 P01 P06 P05 HSector P08 P11 P13 P07 RSector KSector P04 P09 P03 P12 P14 P15 P16 HPinion KPinion RPinion P20 P21'.split()
L=281
@lru_cache(None)
def block(n,r,pad):
    poly=place(S[long[n]],r)
    b=poly.buffer(pad,quad_segs=5)
    x,y=poly.bounds[2:]
    ar=sh.contains_xy(b,np.arange(0,x+2*pad+1)-pad,(np.arange(0,y+2*pad+1)-pad)[:,None])
    return poly,ar.astype(np.float32),x,y
def run(seed,sep=6.7):
    occ=np.zeros((L,L),dtype=np.float32)
    use=[]
    score0=0
    rg=random.Random(seed)
    order=sorted(seq,key=lambda n:seq.index(n)+rg.random()*(4 if seed>0 else 0))
    off=np.zeros(2)
    c=1+rg.random()*.3
    for i,n in enumerate(order):
        opt=[]
        pad=sep/2+(.9 if n in ('P01','P02','P03','P07') else .35)
        for angle in [0,90,180,270] if n not in ('HPinion','RPinion','KPinion','P14','P20','P21') else [0]:
            r=angle+angles[n]
            poly,ar,w,h=block(n,r,pad)
            cost=fftconvolve(occ,ar[::-1,::-1],mode='valid')
            y,x=np.nonzero(cost<.3)
            if not len(x):continue
            mx=x+w+2*pad;my=y+h+2*pad
            score=my*13+c*mx+.08*x-.04*w if seed%3==0 else (my*1.3+mx+np.maximum(my,mx)*4+.2*(x+y)) if seed%3==1 else (mx*10+my*c+.05*y)
            ix=score.argmin()
            opt.append((score[ix],rg.random(),n,r,x[ix],y[ix],pad,w,h))
        if not opt:break
        sc,_,n,r,x,y,pad,w,h=min(opt)
        poly,ar,w,h=block(n,r,pad)
        occ[y:y+ar.shape[0],x:x+ar.shape[1]]+=ar
        use.append((n,r,float(x+pad),float(y+pad),w,h))
    print(seed,sep,len(use),'missing',set(seq)-{q[0]for q in use},flush=True)
    if len(use)<24:return
    dx=(300-max(x+w for n,r,x,y,w,h in use)-min(x for n,r,x,y,w,h in use))/2
    dy=(300-max(y+h for n,r,x,y,w,h in use)-min(y for n,r,x,y,w,h in use))/2
    ans=[dict(id=long[n],x=x+dx,y=y+dy,rotation=r)for n,r,x,y,w,h in use]
    polys=[place(S[t['id']],t['rotation'],t['x'],t['y']) for t in ans]
    gap=min(a.distance(b)for a,b in itertools.combinations(polys,2))
    print('gap',gap,sh.total_bounds(polys),flush=True)
    store(D/'checks'/f'pack{seed}.json',ans)
    return gap
if __name__=='__main__':
 for seed in range(15):
    g=run(seed,6.8 if seed<6 else 5.9)
    if g and g>=6.5:break
