"""Sensitivity to further station movement with the C board and battery plan fixed.
No dock bolts or outer shell. Intent is to isolate constraints on repackaging.
"""
from crosscheck import *
import json
def run():
 rows=tracks()[:1]
 leg=load('leg')
 frame={n:m for n,m in load('frame').items() if 'PCB' in n or n.startswith(('BAT_','F19_'))}
 groups={n:x.get('anim',x['group']) for n,x in read(E/'leg-meta.json').items()}
 result={}
 for k in ('FR','RR'):
    mats=world(k,rows)
    placed={n:m.transform(mats[groups[n]][0]) for n,m in leg.items()}
    b=np.array([m.bounding_box() for m in frame.values()])
    data=[]
    for dx,dy in [(0,0)]+[(q,0) for q in (1,2,3,4,5,6)]+[(0,q) for q in (1,2,3,4,5,6)]:
        best=10.;pair=None;hits={}
        for name,m in placed.items():
            obj=m.translate([dx*(1 if k=='RR' else -1),dy,0])
            a=np.array(obj.bounding_box())
            low=np.maximum(0,np.maximum(b[:,:3]-a[3:],a[:3]-b[:,3:]))
            for i in np.flatnonzero(np.linalg.norm(low,axis=1)<=best):
                fname=list(frame)[i];f=frame[fname]
                gap=obj.min_gap(f,max(best,.1))
                if gap<best:best=gap;pair=[name,fname]
                if gap<=1e-5:
                    vol=(obj^f).volume()
                    if vol>.001:hits[name+' / '+fname]=round(vol,6)
        data.append(dict(dx=dx,dy=dy,gap=round(best,5),closest=pair,overlaps=hits))
        print(k,dx,dy,round(best,4),pair,hits,flush=True)
    result[k]=data
 (E/'limits-C.json').write_text(json.dumps(dict(stations={k:t[0].tolist() for k,t in STATIONS.items()},scope='Neutral, same PCB/keel/battery and same assembly axes. Cases shift only the right leg further inboard along X or Y (mm). Collisions in cubic mm. Chassis attachments intentionally excluded.',cases=result),indent=1),'utf8')
if __name__=='__main__':run()
