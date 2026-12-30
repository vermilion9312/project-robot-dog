"""Build the local, offline FR01 fit guide directly from the G neutral CAD."""
from pathlib import Path
import sys, base64, gzip, json, hashlib
sys.dont_write_bytecode=True
from platecore import chunks
from motor_fit_page import HTML
root=Path(__file__).resolve().parents[1]
base=root.parent/'PA4-L-MG125-G'
vendor=base/'viewer/vendor'
cad=base/'evidence/leg.json'
parts={'P01_Dock','P02_Cradle','P03_Flank','B_Flank1','B_Flank2','R_Neck','R_Horn','R_OEM'}
for a in 'RHK':
    parts.update(a+'_'+k for k in ['Servo','Ear1','Ear2','Boss','Spline'])
    parts.update(f'{k}_{a}Ear{i}' for k in 'BN' for i in range(1,5))
payload=bytearray()
data={}
for name,v,f in chunks(cad,parts):
    assert f.min()>=0 and f.max()<len(v)
    data[name]=[len(payload),v.size,f.size]
    payload.extend(v.astype('<f4').tobytes())
    payload.extend(f.astype('<u4').tobytes())
assert set(data)==parts
with cad.open('rb') as s:sha=hashlib.file_digest(s,'sha256').hexdigest()
s=HTML.replace('@@LICENSE@@',(vendor/'LICENSE').read_text('utf8')).replace('@@THREE@@',(vendor/'three.min.js').read_text('utf8'))
s=s.replace('@@TABLE@@',json.dumps(data)).replace('@@SHA@@',sha)
s=s.replace('@@MESH@@',base64.b64encode(gzip.compress(payload,compresslevel=6,mtime=0)).decode('ascii'))
assert '@@' not in s
(root/'Motor-Fit.html').write_text(s,'utf8')
print(len(data),'solids',sum(v[2]//3 for v in data.values()),'triangles',len(s),'bytes')
