"""Mechanical envelope study for a shorter waist. No writes to actual CAD or motion data."""
from crosscheck import *
import json
from pathlib import Path
def motion_clearance():
    rows=tracks()
    g={n:x.get('anim',x['group']) for n,x in read(E/'leg-meta.json').items()}
    leg=load('leg');frame=load('frame')
    # Keep all outer sensors with their bumpers. Only evaluate central electric payload, battery, keel and fasteners.
    mlist=[]
    for n,m in frame.items():
        if n.startswith(('PCB_', 'BAT_', 'F19_')) or 'PCB' in n:
            if n.startswith(('PCB_OLED','PCB_ToF','PCB_Range','PCB_Pixels','PCB_Barrel','PCB_Rim','PCB_Lens','PCB_Pupil','PCB_Camera')):continue
            ctr=(m.bounding_box()[0]+m.bounding_box()[3])*.5
            typ='power' if ctr<-55 else 'head' if ctr>55 else 'main' if ('PCB' in n) else 'keel' if n.startswith('F19_') else 'battery'
            mlist.append((n,m,typ))
    cases=[]
    for dx,dy,main in [(12,6,4),(12,8,4),(14,6,6),(12,6,0)]:
        for k in STATIONS:
            off=STATIONS[k][0]
            off[0]=(124.-dx)*(1 if k[0]=='F' else -1)
            off[1]=(18.-dy)*(-1 if k[1]=='R' else 1)
        shift={'head':-dx,'power':dx,'battery':0,'keel':0,'main':main}
        payload={}
        for n,m,ty in mlist:
            # New mounting holes for the two narrow boards at unchanged absolute X in each module.
            sy=0.
            if main and ty in ('head','power') and not n.startswith('PCB_'):
                sy=-np.sign(m.bounding_box()[1])*dy
            sx=shift[ty]
            if main and ty=='main' and not n.startswith('PCB_') and m.bounding_box()[0]>0:
                sx=35.-29.
                sy=-np.sign(m.bounding_box()[1])*26.5
            payload[n]=m.translate([sx,sy,0.])
        mods=[Module(k,leg,g,world(k,rows)) for k in STATIONS]
        p=Module('frame',payload,{n:'Base' for n in payload},{'Base':np.eye(4)[None,:3,:]})
        # Conservative lower bound on separation across ALL sampled frames and ALL subpart pairs.
        gaps={}
        for a,b in combinations([*mods,p],2):
           sq=np.linalg.norm(np.maximum(0,np.maximum(a.low[:,None]-b.high[None,:],b.low[None,:]-a.high[:,None])),axis=2)
           if b==p:
             for group in shift:
               ind=[i for i,(_,_,typ) in enumerate(mlist) if typ==group]
               ix,jx=np.unravel_index(sq[:,ind].argmin(),sq[:,ind].shape); j=ind[jx]
               gaps[a.key+'-'+group]=(round(sq[ix,j],4),a.names[ix],p.names[j])
           else:
             i,j=np.unravel_index(sq.argmin(),sq.shape)
             gaps[a.key+'-'+b.key]=(round(sq[i,j],4),a.names[i],b.names[j])
        def overlap(a,b):
           d=pairs(a,b,rows) if main else pairs(Module(a.key,leg,g,world(a.key,rows[:1])),b,rows[:1])
           return list(d['intersections'])[:25]
        hits={a.key+'-'+b.key:overlap(a,b) for a,b in combinations([*mods,p],2)
            if any(pair.startswith(a.key+'-') and (b==p or pair==a.key+'-'+b.key) and gap[0]==0 for pair,gap in gaps.items())}
        report=dict(samples=(len(rows) if main else 1),dx=dx,dy=dy,main=main,gaps=gaps,intersections=hits)
        cases.append(report)
        print(dx,dy,main,sorted(gaps.items(),key=lambda v:v[1][0])[:6],hits,flush=True)
        (E/'compact-clearance.json').write_text(json.dumps(dict(keyframes=len(rows),payload=[n for n in payload],cases=cases),indent=1))
        del mods,p
if __name__=='__main__':motion_clearance()
