"""Create bolt schedules from current geometry and the 31 assembly groups."""
from pathlib import Path
from collections import Counter
import csv,json,os
D=Path(__file__).resolve().parents[1]
E=D/'evidence'
P=D.parent/(D.name+'-FR-One')
G=D.parent/'old/PA4-L-MG125-G-FR-One'
def read(k):return json.loads((E/(k+'.json')).read_bytes())
def write_csv(p,rows):
 with p.open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f,quoting=csv.QUOTE_ALL).writerows(rows)
steps=read('assembly-steps')
seq={k:i+1 for i,s in enumerate(steps) for k in s['parts']}
assert len(seq)==914
parts=read('leg-meta')
frame=read('frame-meta')
old=list(csv.reader((G/'BOM-FR.csv').read_text(encoding='utf-8-sig').splitlines()))
used=[]
r=[]
for i,a in enumerate(old[1:],1):
 if '너트' in a[2]:continue
 ids=a[7].split()
 used.extend(ids)
 st=sorted(set(seq['FR_'+k] for k in ids))
 a[0]=' · '.join(f'{v:02}' for v in st)
 if 'M3×30' in a[3]:
    a[3]=a[3].replace('M3×30','M3×16')
    a[6]='U · P07 깊이 12 mm / 물림 9 mm'
 if '너트' in a[6]:
    a[6]=('H' if 'HDisc' in ids[0] else 'K')+' 섹터에 M2×0.4 직접 가공'
 if a[2] in parts:a[6]=parts[a[2]]['name']
 if a[2]=='P19_Sole':a[6]='별도 TPU 부품 · 한 판에 포함되지 않음'
 if 'B_LAxle' in ids:a[6]='B · L. P06 L 입구의 Ø4 단차 2 mm는 유지'
 r.append(a)
assert Counter(used)==Counter(parts.keys())
write_csv(P/'BOM-FR.csv',[old[0]]+sorted(r,key=lambda a:int(a[0].split()[0])))
sel={'FR_'+n for n in used}
fast=Counter()
def add(group,b,key):
    assert key in seq
    info=b['head_type']
    size=('M2' if 'M2' in info else 'M3')+'×'+str(b['length'])
    type_='저두 Ø3.8 × 1.05' if size.startswith('M2') else 'ISO 7380-1'
    fast[size,group,type_]+=1
for n in ('leg','frame'):
    f=read(n+'-fasteners')
    assert not f['nuts']
    for b in f['bolts']:
        if n=='leg': add('다리',b,'FR_'+b['id'])
        else:add('몸통',b,b['id'])
rows=[['구분','품목','규격','한 다리','몸통 및 장착용','전신 합계','비고']]
for size,head in sorted(set((x,z)for x,y,z in fast),key=lambda p:(p[0][:2],int(p[0][3:]))):
 a,b=fast[size,'다리',head],fast[size,'몸통',head]
 rows.append(['나사','둥근머리 볼트',size,a,b,4*a+b,head])
assert sum(x[5]for x in rows[1:])==276
rows.extend([['나사','혼 전용 나사','서보 동봉 규격',3,0,12,'혼 중앙'],['공구','M2 손탭','M2×0.4',8,0,32,'가공 위치 수 · Ø1.60'],['공구','M3 손탭','M3×0.5',38,44,196,'가공 위치 수 · Ø2.50, 몸통 연결부 16곳은 다리에 포함']])
for a in r:
 if '볼트' in a[2] or '중앙 고정나사' in a[2]:continue
 rows.append([a[1],a[2],a[3],int(a[4]),0,4*int(a[4]),a[6]])
for k,v in sorted(frame.items()):
 if k.startswith('F'):rows.append(['출력' if k!='F09_Optic' else '필름',k,'PLA' if k!='F09_Optic' else 'PVC 0.30 mm',0,1,1,v['name']])
cnt=sum(k.startswith('W_')for k in frame)
rows.append(['체결품','몸통용 평와셔','M3 · 3.2×7×0.5',0,cnt,cnt,'하부 32 · 상부 8'])
for n,q,d in [('PCB_Main',1,'75×90'),('PCB_Head',1,'60×56'),('PCB_Power',1,'70×60'),('PCB_OLED_R',2,'28×27'),('PCB_ToF_R',3,'VL53L1X'),('PCB_Camera',1,'25×25'),('BAT_Pack',1,'3S 79×33×26'),('BAT_Strap',1,'폭 15')]:
 rows.append(['탑재 가정',n,d,0,q,q,frame[n]['name']])
write_csv(D/'BOM.csv',rows)
print('BOM',len(rows),len(r),rows[1:10])
guide="""# PA4-L MG125-H 조립 순서

[3D 조립 순서](Robot.html#assembly) · [손탭 위치와 깊이](Taps.html) · [전신 부품표](BOM.csv) · [오른쪽 앞다리 한 판](../PA4-L-MG125-H-FR-One/START.html)

## 조립 전 확인

- 위치제어형 MG996R 3개를 한 세트로 쓴다. 금속 혼은 25T, Ø20×2.5 mm, PCD 14 mm의 M3 나사산 네 곳과 전용 중앙 나사를 전제로 한다. 귀 안착면에서 혼 외측까지 18.1 mm인지 실측한다.
- 오른쪽 앞다리 기준 +X는 전방, +Y는 왼쪽, +Z는 위쪽이다. 앞뒤 모듈 기준점 X는 ±112 mm, 좌우는 Y ±10 mm다. R은 벌림, H는 허벅지, K는 무릎 구동축이다.
- R·H·K 피니언은 모두 20T다. 출력 대비 입력 회전비는 R −3, H +3.6, K −2.4다. 실제 PWM 중립과 양 끝 명령은 한 대씩 측정한다.
- [관통부 서포트 제거 그림](../PA4-L-MG125-H-FR-One/views/Support-Cleanup.png)을 본 뒤 출력물에 직접 절삭 탭을 낸다. HEar와 KEar 각 네 곳 및 BAxle은 뒤쪽으로 접근하기 편하다. 막힌 구멍은 깊이를 실측하고 짧은 선단의 바닥용 탭으로 마무리한다. 칩이 남았거나 나사 끝이 바닥에 닿는 상태에서 조이지 않는다.
- 손으로 조이고 유격, 발열 및 층간 갈라짐을 확인한다. PLA 나사산의 뽑힘 강도, 장기 변형과 반복 체결 수명은 실물 시험 전이다. 금속 체결용 조임 토크를 그대로 적용하지 않는다.
- [스프링 핀 단면](Spring-Mount.svg) · [실측 장력 입력](Spring-Test.html) · [토크와 동작](TORQUE.md)

"""
for i,s in enumerate(steps,1):
 guide+=f"## {i:02}　{s['title']}\n\n"
 if s.get('hardware'):guide+='**'+s['hardware']+'**\n\n'
 guide+=s['text']+' '+s.get('note','')+'\n\n'
(D/'ASSEMBLY.md').write_text(guide,encoding='utf8')
