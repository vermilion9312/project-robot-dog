from pathlib import Path
import json,csv,hashlib
import numpy as np
d=Path(__file__).resolve().parents[1]
def sheet(path):
    with path.open(encoding="utf-8-sig") as f:return list(csv.DictReader(f))
w=sheet(d/'Walk.csv')
load=sheet(d/'evidence/torque-cycle.csv')
assert len(w)==481 and len(load)==480
assert all(abs(float(a['t_s'])-float(b['t_s']))<1e-8 for a,b in zip(w,load))
rows=[]
for leg in ('FR','FL','RR','RL'):
    for axis in 'RHK':
        k=leg+'_'+axis
        q=np.array([float(row[k+'_deg']) for row in w])
        assert abs(q[0]-q[-1])<1e-6
        rate=np.abs(np.roll(q[:-1],-1)-np.roll(q[:-1],1))/.04
        torque=np.abs([float(row[k+'_Nm']) for row in load])
        pct=1.1*torque/(1.0787315*(1-rate/400))
        i=int(np.argmax(pct))
        rows.append(dict(servo=k,peak_speed_deg_s=float(rate.max()),peak_Nm=float(torque.max()),max_speed_adjusted_ratio=float(pct[i]),at_s=i*.02,torque_Nm=float(torque[i]),speed_deg_s=float(rate[i])))
advice=dict(note="At 6 V only. Linear screening between manufacturer no-load and stall endpoints, not a continuous rating. Includes 10% assumed loss. torque-cycle.csv nominal transfer, no contact offsets.",volt=6,no_load_deg_s=400,stall_Nm=1.0787315,screen=rows)
(d/'evidence/motor-screen.json').write_text(json.dumps(advice,indent=1),encoding='utf8')
print(max(rows,key=lambda r:r['max_speed_adjusted_ratio']))
prev=d.parent/'B05-PA4-L'
old={r['id']:r for r in json.loads((prev/'parts.json').read_text('utf8'))}
count=changed=0
with (d/'print/changes.csv').open('w',encoding='utf-8-sig',newline='') as f:
    table=csv.writer(f)
    table.writerow(['모델 ID','이름','수량','PA4-L과 비교','품목당 예상 g','원본 위치'])
    for row in json.loads((d/'parts.json').read_text('utf8')):
        k=row['id']
        same=(d/'print'/row['file']).read_bytes()==(prev/'print'/old[k]['file']).read_bytes()
        mass=3.32 if 'P19_' in k else row['volume']*(.000835 if k.startswith('F') else .000840)
        count+=row['quantity']
        if not same:changed+=row['quantity']
        table.writerow([k,row['name'],row['quantity'],'동일' if same else '교체',round(mass,2),row['file']])
assert count==101
print('changed',changed,'same',count-changed)
