"""Check that collision inputs match the final walking, sitting and low-crawl samples."""
from pathlib import Path
from load_math import OUT, digest,read
from check import check_corners
from kin import sample
import json
def audit():
    moves=read(OUT/'routines.json')
    paths=read(OUT/'torque-paths.json')
    notes=read(OUT/'gait-report.json')
    assert notes['path_sha256']=={k:digest(OUT/k)for k in ['routines.json','torque-paths.json']}
    body=read(OUT/'body-fit.json')
    unit=read(OUT/'collision.json')
    angles=body['angles']
    for i,t in enumerate([[0,0,0],sample(16)]+check_corners()):
        assert all(list(v)==list(t) for v in angles[i].values())
    sample_indices={'walk':list(range(0,96,12)),'sit':[32,64],
                    'crawl':[0,5,12,18,24,31,36,44,48,53,60,68,72,79,84,92]}
    used={'walk':paths['walk'],'sit':paths['sit'],'crawl':moves['crawl']['frames']}
    selected=[used[k][i]['q'] for k,jj in sample_indices.items() for i in jj]
    assert angles[10:]==selected
    assert [a['FR'] for a in angles]==unit['angles_deg']
    assert len(angles)==36 and len(used['crawl'])==97
    out=dict(mesh=digest(OUT/'mesh.json'),inputs=notes['path_sha256'],indices=sample_indices,
        checked_files={f:digest(OUT/f) for f in ['leg-fit.json','body-fit.json','collision.json']},
        samples=len(angles),exact_joint_match=True,
        note='The full routine file also includes the revised turns. No turn is used in this 36-sample set. Peak tests include both final turns.')
    (OUT/'sample-recheck.json').write_text(json.dumps(out,indent=1),'utf8')
    print(out['samples'],'matching joint vectors')
if __name__=='__main__': audit()
