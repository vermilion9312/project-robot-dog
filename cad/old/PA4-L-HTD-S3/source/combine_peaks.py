"""Form a certificate only when every requested joint triple has an exact corresponding intersection test on this mesh."""
from load_math import OUT,read,digest
from cad import dump
import shutil
from collections import Counter

def merge():
    src=OUT/'peak-leg.json'
    prior=OUT/'prior-peak-leg.json'
    if not prior.exists():
        assert read(src)['loads_sha256']==read(OUT/'prior-peak-body.json')['loads_sha256']
        shutil.copy2(src,prior)
    a=read(prior);b=read(OUT/'peak-extra-report.json')
    mesh=digest(OUT/'mesh.json')
    assert a['mesh_sha256']==b['mesh_sha256']==mesh
    assert not a['remaining'] and not b['remaining']
    assert b['loads_sha256']==digest(OUT/'loads.json')
    final=read(OUT/'peak-body.json')
    assert b['peak_angles_deg']==final['peak_angles_deg']
    needed=set(tuple(v) for qs in b['peak_angles_deg'].values() for v in qs.values())
    checked=set()
    proofs={}
    totals=Counter()
    for rec,scan in [(a,'peak-collision'),(b,'peak-extra-collision')]:
        p=OUT/(scan+'.json')
        x=read(p)
        assert mesh==x['snapshot_sha256'] and rec['samples']==len(x['angles_deg'])
        assert rec['tests']==x['boolean_tests']
        checked.update(tuple(q) for q in x['angles_deg'])
        totals.update(rec['tests'])
        proofs[scan]=dict(sha256=digest(p),samples=rec['samples'],coaxial=len(rec['coaxial_tessellation']))
    assert needed<=checked
    b.update(samples=len(needed),tests=dict(totals),checked_unique=len(checked),matched_exactly=True,proofs=proofs)
    dump('evidence/peak-leg.json',b)
    print(len(needed),'unique joint triples matched, total checked',len(checked))
if __name__=='__main__':merge()
