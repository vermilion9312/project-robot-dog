"""Screen fixed electronics against one moving station. Coordinates and lengths in mm.
Secondary experiment independent of shell/dock fasteners. No source pose is changed.
"""
from crosscheck import *
import json
def run():
    rows=tracks()
    leg=load("leg")
    frame={n:m for n,m in load("frame").items() if 'PCB' in n or n.startswith(('BAT_','F19_'))}
    groups={n:x.get('anim',x['group']) for n,x in read(E/'leg-meta.json').items()}
    names=list(frame)
    b=np.array([m.bounding_box() for m in frame.values()])
    out={}
    for k,(off,sign) in STATIONS.items():
        mats=world(k,rows)
        a=Module(k,leg,groups,mats)
        for ax in range(2):
            direction=-np.sign(off[ax])
            side=np.eye(3)[ax]*direction
            stop=[3.2,3.99][ax] if k[0]=='F' else [2.27,2.16][ax]
            lo=a.low[:,None,:]+np.minimum(0.,side*stop)
            hi=a.high[:,None,:]+np.maximum(0.,side*stop)
            ii,jj=np.where((np.minimum(hi,b[None,:,3:])-np.maximum(lo,b[None,:,:3])).min(axis=2)>1.e-7)
            tasks=[]
            for i,j in zip(ii,jj):
                n=a.names[i]
                m=names[j]
                low=np.maximum(0.,(b[j,ax]-a.hi[i,:,ax]) if direction>0 else (a.lo[i,:,ax]-b[j,ax+3]))
                overlap=np.minimum(a.hi[i]+np.maximum(0.,side*stop),b[j,3:])-np.maximum(a.lo[i]+np.minimum(0.,side*stop),b[j,:3])
                active=np.flatnonzero((low<=stop)&(overlap.min(1)>1.e-7))
                if not len(active):continue
                tx=mats[groups[n]]
                _,sel=np.unique(tx[active].round(9).reshape(len(active),12),axis=0,return_index=True)
                ix=active[sel]
                tasks.append((float(low[ix].min()),n,m,ix,low[ix],tx))
            tasks.sort(key=lambda t:t[0])
            best=stop;hit=None;eps=0.0001
            for d,n,m,ix,limits,tx in tasks:
                if d>=best-eps:continue
                r=np.array([rows[i][2][k][0] for i in ix])
                order=np.argsort(r)
                for j in dict.fromkeys([int(order[0]),int(order[-1]),int(np.argmin(abs(r)))]+order.tolist()):
                    if limits[j]>=best-eps:continue
                    f=int(ix[j]);body=leg[n].transform(tx[f])
                    s=max(0.,float(limits[j])-eps)
                    # Any translation less than the current surface gap is collision-free.
                    for it in range(120):
                        if s>=best-eps:break
                        gap=body.translate(side*s).min_gap(frame[m],min(1.2,best-s+.01))
                        if gap<eps:
                            test=(body.translate(side*(s+.015))^frame[m]).volume()
                            best=s
                            hit=dict(pair=[n,m],mode=rows[f][0],index=rows[f][1],roll_deg=float(r[j]),first_mm=round(s,5),penetration_at_plus_015_mm3=round(test,7))
                            break
                        s+=gap
                    else:raise RuntimeError((k,n,m,it,s))
            assert hit is not None,(k,ax)
            out[k+'_'+'XY'[ax]]=hit
            print(k,ax,hit,flush=True)
        del a,mats
    data=dict(scope="Each station moved independently toward the longitudinal or lateral centre. Fixed electronics, battery and F19 only. No mounting interfaces, harnesses, shell or pairwise station movement. Near contact at 1e-4 mm, from rigid display meshes, all stored keyframes.",frames=len(rows),first=out,sha256={p:digest(E/p) for p in ('leg.json','frame.json','poses.json','leg-meta.json')})
    (E/'inboard.json').write_text(json.dumps(data,indent=2),'utf8')
if __name__=='__main__':run()
