"""Check clearance of rigid ankle and fastener above the TPU at every ground pose."""
from check import lean_snapshot, digest, make
from loads import ROOT,OUT,inputs,rot,KEYS,stations,save,read,fk
from itertools import combinations
import numpy as np,sys
def run(draft=False):
    total='segments/S3Check.json' if draft else 'mesh.json'
    names=['P06_Shin','P19_Sole','W_Toe','I_Toe','B_Toe','P13_Inlay']
    items={n:(v,f) for n,v,f in lean_snapshot(OUT/total) if n in names}
    if draft:assert len(items)==5
    else:assert len(items)==6
    items3={n:make(v,f) for n,(v,f) in items.items()}
    for n,shape in items3.items():
        print(n,shape.volume(),len(shape.decompose()),flush=True)
        assert len([x for x in shape.decompose() if x.volume()>.001])==1
    hits=[]
    for a,b in combinations(items,2):
        v=(items3[a]^items3[b]).volume()
        if v>.001:hits.append([a,b,v])
    print('Hits',hits,flush=True)
    assert not hits
    # Convex hull suffices for a minimum height on a plane. Keep actual vertices
    # of all hard parts that can touch before the pad when rolled outward.
    from scipy.spatial import ConvexHull
    from load_math import transforms
    from load_spring import sample_spring
    def compact(v):return v[ConvexHull(v).vertices]
    metal=compact(np.concatenate([v for n,(v,f) in items.items() if n in ('I_Toe','W_Toe','B_Toe')]))
    hard=compact(np.concatenate([v for n,(v,f) in items.items() if n not in ('P19_Sole',)]))
    pad=compact(items['P19_Sole'][0])
    bymode={}
    for mode,jig,seq in inputs():
        if jig:continue
        g=[]
        for i,f in enumerate(seq):
            r=rot(f.get('pitch_deg',0.))@rot(f.get('roll_deg',0.),True)
            for k in f['contacts']:
                u=(r[2]*stations[k][1])@fk(f['q'][k])['Shin'][:,:3]
                z=min(pad@u)
                h=min(hard@u);m=min(metal@u)
                g.append((float(h-z),float(m-z),k,i))
        bymode[mode]=dict(hard=min(g)[0],leg=min(g)[2],at=min(g)[3],metal=min(x[1] for x in g),contacts=len(g))
    report=dict(mesh=digest(OUT/total),modes=bymode,minHard=min(x['hard'] for x in bymode.values()),minMetal=min(x['metal'] for x in bymode.values()),analysed=sum(x['contacts'] for x in bymode.values()))
    print('Ground',report['minHard'],report['minMetal'],report['analysed'])
    save(OUT/('landing-trial.json' if draft else 'landing.json'),report)
    assert report['minHard']>0.
if __name__=='__main__':run('trial' in sys.argv)
