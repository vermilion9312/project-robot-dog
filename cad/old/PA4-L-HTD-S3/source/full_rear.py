"""Add two local reliefs above the rear deck for the mirrored HTD R housings."""
from cad import *
from zipfile import ZipFile
os.environ.setdefault('RAYON_NUM_THREADS','1')
def make():
    src=D.parent/'B05-PA4-L/rearFix.sc'
    out=OUT/'full-rear.sc'
    profile=OUT/'full-rear-mesh.json'
    m=CAD()
    for side,sign in [('Right',-1),('Left',1)]:
        i=len(m.cmds)
        m.shape('F02_Rear','Z',-21.55,-13.55,rect((-84,35.175*sign),20,2.35),mode='cut')
        m.cmds[i]['params']['name']='ClearanceSketch_'+side
        m.cmds[-1]['params']['name']='RearRelief_'+side
    m.c('document.inspect',measure=True)
    doc=sc(m.cmds,'--in',src,'--save',out)[-1]
    bad=[v for v in doc['timeline']if v.get('error') or v.get('warning')]
    assert not bad,bad
    assert all(v['wires_ok'] and v['status']=='solved' and not v['dof'] for v in doc['sketches'])
    old=read(D.parent/'B05-PA4-L/evidence/frame.json')
    b={x['name']:dict(box=x['bbox'],volume=x['volume_mm3'],closed=x['closed']) for x in doc['bodies']}
    assert all(x['closed'] and x['volume']>0 for x in b.values())
    x=b['F02_Rear']
    print('New rear',x,'removed mm3',old['F02_Rear']['volume']-x['volume'],flush=True)
    assert x['volume']<old['F02_Rear']['volume'] and x['box']==old['F02_Rear']['box']
    assert all(abs(v['volume']-old[n]['volume'])<.001 for n,v in b.items()if n!='F02_Rear')
    subprocess.run(['solidcraft-cli','export-snapshot',out,'--tolerance','.015','--out',profile],check=True)
    obj=json.loads(profile.read_bytes())
    outbody=[v for v in obj['bodies'] if v['name']=='F02_Rear']
    assert len(outbody)==1
    (OUT/'rear.json').write_text(json.dumps({'bodies':outbody},separators=(',',':')),'utf8')
    dump('evidence/rear-unit.json',{'F02_Rear':x})
    print('Rear snapshot and dimensions updated',flush=True)
if __name__=='__main__':make()
