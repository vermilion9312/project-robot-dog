"""CAD estimate only. Compare like-for-like volumes with the previous C assembly."""
from pathlib import Path
from hashlib import sha256
import json
D=Path(__file__).resolve().parents[1]
prev=D.parent/'PA4-L-MG125-C'/'evidence'
e=D/'evidence'
def read(p):return json.loads(p.read_text('utf8'))
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),'utf8')
linked={'P07_Rocker','P08_Link109','P16_Coupler'}
report={}
def solid_info(d,unit):
    return {obj['name']:obj['volume_mm3'] for obj in read(d/(unit+'-inspect.json'))['bodies']}
for ident,unit in [('leg','leg'),('left','leg'),('frame','frame')]:
    old=solid_info(prev,unit);new=solid_info(e,unit)
    m=read(prev/(ident+'-grams.json'))
    report[ident]={}
    for n in m:
        g=m[n]
        scale=1.24 if n in linked else g*1000./old[n]
        now=round(new[n]*scale*.001,6)
        report[ident][n]=dict(old_mm3=old[n],new_mm3=new[n],C_g=g,density_g_cc=scale,estimated_g=now)
    masses={k:v['estimated_g'] for k,v in report[ident].items()}
    save(e/(ident+'-grams.json'),masses)
    print(ident,round(sum(m.values()),4),'->',round(sum(masses.values()),4))
save(e/'mass-method.json',dict(method="D native volumes multiplied by effective C mass/volume for corresponding component. P07 P08 P16 estimated as full-density PLA at 1.24 g/cm3. No D print-process data used.",report=report,geometry={f:sha256((e/f).read_bytes()).hexdigest() for f in ('leg-inspect.json','frame-inspect.json')}))
