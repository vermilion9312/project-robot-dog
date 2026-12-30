"""Freeze the original MG125-M benchmark, without copying its CAD or path data."""
from pathlib import Path
import json, csv, hashlib

BASE=Path(__file__).resolve().parents[3]/'old/PA4-L-MG125-M'/'evidence'
FILE=Path(__file__).with_name('reference.json')

def read(p=FILE):
    return json.loads(p.read_text('utf-8-sig'))

def capture():
    mass=read(BASE/'loads-validation.json')
    gait=read(BASE/'gait-report.json')
    modes={}
    with (BASE/'torque.csv').open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            name=row['ID']
            m=gait['motions'].get(name,{})
            modes[name]={key:m[key] for key in ('seconds','cycles','travel_mm','yaw_travel_deg','samples','footfall') if key in m}
            for k,v in [('extremeGap','반력 분배 극단 여유 N·m'),('extreme105Gap','극단 편중과 반력 105% 여유 N·m'),
                        ('support','모서리 최소 지지 여유 mm'),('screen','동적 모사 균등 분배 가정 N·m')]:
                if row[v]:modes[name][k]=float(row[v])
    ref=dict(version=BASE.parent.name,sha256={k:hashlib.sha256((BASE/k).read_bytes()).hexdigest()
             for k in ['loads-validation.json','torque.csv','gait-report.json']},
             kg=mass['kg'],minSupportMm=mass['minSupportMm'],minExtremeMarginNm=mass['minExtremeMarginNm'],
             minExtreme105MarginNm=mass['minExtreme105MarginNm'],modes=modes)
    FILE.write_text(json.dumps(ref,indent=2,ensure_ascii=False),'utf8')

if __name__=='__main__':
    capture()
