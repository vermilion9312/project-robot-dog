"""Read-only consistency and scope checks for the D CAD and offline review pages."""
from pathlib import Path
import hashlib,sys,json,re
D=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(D/'viewer'))
from assemble import get,arrangement,js
E=D/'evidence'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def verify(items):
    for path,digest in items.items():
        f=(D/path) if (D/path).exists() else (E/path)
        assert sha(f)==digest,f
for f in ['native/full-build','frame-audit','native/cross-check','inboard']:
    verify(get(E/(f+'.json'))['sha256'])
verify(get(E/'link-loads.json')['source'])
verify(get(E/'mass-method.json')['geometry'])
v=D/'viewer'
key=[sha(E/f) for f in ('leg.json','leg-meta.json','frame.json','frame-meta.json')]
expected=hashlib.sha256(js(key+[sha(v/'pack.py'),sha(v/'mobile.py'),arrangement()]).encode()).hexdigest()
pack=get(v/'.cache/geometry.json')
assert expected==pack['key']
qa=get(v/'qa.json')
assert qa['sha256']==sha(D/'Robot.html')
assert len(qa['motions'])==33 and len(qa['sections'])==15
assert qa['solids']==1114==len(get(E/'native/full-native.json'))
assert len(get(E/'audit-all.json')['poses'])==231
audit=get(E/'audit-all.json')
kinds=get(E/'leg-meta.json')
assert len(audit['intersections'])==15 and not audit['split']
assert not [p for p in audit['intersections'] if any(kinds[n]['category']=='print' for n in p.split(' / '))]
for part in ('leg','frame'):
    geo=get(E/(part+'-inspect.json'))
    assert all(body['closed'] for body in geo['bodies'])
    assert not any(f.get('error') or f.get('warning') for f in geo['timeline'])
for p in list(D.glob('*.md'))+[v/'README.md']:
    for a in re.findall(r'\]\((.*?)\)',p.read_text('utf8')):
        if not a.startswith('http'):assert (p.parent/a.split('#')[0]).exists(),(p,a)
forbidden=('.stl','.amf','.3mf','.gcode','.gx','.gco','.bgcode','.obj','.gcode.gz')
assert not [p for p in D.rglob('*') if p.name.lower().endswith(forbidden)]
print('Verified CAD, HTML, measured data, internal links and scope.')
