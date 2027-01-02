"""Create bolt schedules from current geometry and the 31 assembly groups."""
from pathlib import Path
from collections import Counter
import csv,json,os
D=Path(__file__).resolve().parents[1]
E=D/'evidence'
G=D.parent/'old/PA4-L-MG125-H-FR-One'
if not G.is_dir():G=D.parent/G.name
def read(k):return json.loads((E/(k+'.json')).read_bytes())
def write_csv(p,rows):
 with p.open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f,quoting=csv.QUOTE_ALL).writerows(rows)
steps=read('assembly-steps')
seq={k:i+1 for i,s in enumerate(steps) for k in s['parts']}
assert len(steps)==31 and sum(len(s['parts']) for s in steps)==len(seq)
parts=read('leg-meta')
frame=read('frame-meta')
assert seq.keys()==frame.keys()|{k+'_'+n for k in ('FR','FL','RR','RL') for n in parts}
assert {k for k in seq if k.startswith('B_Optic')}=={f'B_Optic{i}' for i in range(1,7)}
old=list(csv.reader((G/'BOM-FR.csv').read_text(encoding='utf-8-sig').splitlines()))
used=[]
r=[]
for i,a in enumerate(old[1:],1):
 ids=a[7].split()
 used.extend(ids)
 if '볼트' in a[2]:continue
 if a[2] in parts:a[6]=parts[a[2]]['name']
 if a[2]=='P19_Sole':a[6]='별도 TPU 접지 패드'
 r.append(a)
assert Counter(used)==Counter(n for n in parts if not n.startswith('I_'))
fast=Counter()
def add(group,b,key):
    assert key in seq
    info=b['head_type']
    assert info=='ISO 7380-1' and b['length'] in (8,14,16,20)
    fast['M3×'+str(b['length']),group,info]+=1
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
assert sum(x[5]for x in rows[1:])==278
assert [x[5]for x in rows[1:]]==[186,44,28,20]
rows.extend([['나사','혼 전용 나사','서보 동봉 규격',3,0,12,'혼 중앙. 일반 볼트와 별도'],['체결품','열압입 황동 인서트','M3×5×4.2',4,24,40,'상부 외경 3.7 · Ø4 깊이 6 · 끝 Ø3.4 여유'],['가공 위치','M3 손탭','M3×0.5',42,22,190,'Ø2.50 밑구멍. F07 뒤 6곳과 통합 기판 받침 8곳 포함. 금속 혼 48곳은 나사산이 있는 구매품']])
for a in r:
 if '볼트' in a[2] or '중앙 고정나사' in a[2]:continue
 rows.append([a[1],a[2],a[3],int(a[4]),0,4*int(a[4]),a[6]])
for k,v in sorted(frame.items()):
 if k.startswith('F'):rows.append(['출력' if k!='F09_Optic' else '필름',k,'PLA' if k!='F09_Optic' else 'PVC 0.30 mm',0,1,1,v['name']])
cnt=sum(k.startswith('W_')for k in frame)
rows.append(['체결품','몸통용 평와셔','M3 · 3.2×7×0.5',0,cnt,cnt,'하부 32 · 상부 8'])
assert seq['PCB_Unified']==26 and sum(k.startswith('B_PCB') and v==26 for k,v in seq.items())==8
rows.append(['통합 기판','PCB_Unified','168×90×1.6 mm',0,1,1,'제어·PWM·헤드 인터페이스·전원 통합. Ø3.56 8곳, Ø13 2곳. PCB-168x90.dxf 참조'])
for n,q,d in [('BAT_Pack',1,'3S 79×33×26'),('BAT_Strap',1,'폭 15')]:
 rows.append(['탑재 가정',n,d,0,q,q,frame[n]['name']])
for key,ids,spec,note in [
    ('PCB_Camera',['PCB_Camera'],'Seeed Studio XIAO ESP32S3 Sense · 113991115','카메라 포함 · 핀 헤더 없이 장착 · USB 위쪽'),
    ('PCB_OLED_L/R',['PCB_OLED_L','PCB_OLED_R'],'청색 I²C OLED 4핀 · 26.5×27.7 mm','핀열 위쪽 · 유리 25.7×19.1 mm · 하단 FPC 홈'),
    ('PCB_ToF_L/F/R',['PCB_ToF_L','PCB_ToF_F','PCB_ToF_R'],'검정 VL53L1X 6핀 · 25×10 mm','VL53L0/1XV2 인쇄 · 양쪽 귀 · 핀열 아래쪽')]:
 assert all(seq[n]==24 for n in ids)
 rows.append(['헤드 모듈',key,spec,0,len(ids),len(ids),note])
write_csv(D/'BOM.csv',rows)
print('BOM',len(rows),len(r),rows[1:10])
guide="""# PA4-L MG125-J 조립 순서

[3D 조립 순서](Robot.html#assembly) · [손탭과 인서트 위치](Taps.html) · [전신 부품표](BOM.csv) · [헤드 장착 규격](HEAD.md) · [다리 가공 전](leg-pilot.sc) · [몸통 가공 전](frame-pilot.sc)

## 조립 전 확인

- 위치제어형 MG996R 3개를 한 세트로 쓴다. 금속 혼은 25T, Ø20×2.5 mm, PCD 14 mm의 M3 나사산 네 곳과 전용 중앙 나사를 전제로 한다. 귀 안착면에서 혼 외측까지 18.1 mm인지 실측한다.
- 오른쪽 앞다리 기준 +X는 전방, +Y는 왼쪽, +Z는 위쪽이다. 앞뒤 모듈 기준점 X는 ±112 mm, 좌우는 Y ±10 mm다. R은 벌림, H는 허벅지, K는 무릎 구동축이다.
- R·H·K 피니언은 모두 20T다. 출력 대비 입력 회전비는 R −3, H +3.6, K −2.4다. 실제 PWM 중립과 양 끝 명령은 한 대씩 측정한다.
- 황동 인서트는 P01 각 4개와 몸통 24개다. Ø4 깊이 6 mm에 길이 5 mm 인서트를 끝면에 맞게 열압입한다. 열이 식은 뒤 내부 M3 나사산과 Ø3.4 끝 여유를 확인한다. 사진에 없는 상부 띠 높이는 0.35 mm로 모델링했다. 재료와 실제 너링에 맞는 삽입 조건은 시험편에서 확인한다.
- 나머지 190곳에만 직접 손탭을 낸다. HEar와 KEar 각 네 곳 및 BAxle은 뒤쪽으로 접근하기 편하다. 막힌 구멍은 깊이를 실측하고 짧은 선단의 바닥용 탭으로 마무리한다. 칩이 남았거나 나사 끝이 바닥에 닿는 상태에서 조이지 않는다.
- 손으로 조이고 유격, 발열 및 층간 갈라짐을 확인한다. PLA 나사산의 뽑힘 강도, 장기 변형과 반복 체결 수명은 실물 시험 전이다. 금속 체결용 조임 토크를 그대로 적용하지 않는다.
- 피니언과 섹터를 천천히 돌려 긁힘과 볼트 머리 돌출을 확인한다. 특히 무릎 디스크 머리와 덮개의 설계 여유는 0.35 mm다. RLever의 M3×14 끝은 P04 관통부에서 안쪽 빈 공간으로 0.50 mm 나온다. 조립 후 간격이 없으면 구동하지 않는다.
- [스프링 핀 단면](Spring-Mount.svg) · [실측 장력 입력](Spring-Test.html) · [토크와 동작](TORQUE.md)

"""
for i,s in enumerate(steps,1):
 guide+=f"## {i:02}　{s['title']}\n\n"
 if s.get('hardware'):guide+='**'+s['hardware']+'**\n\n'
 guide+=(s['text']+' '+s.get('note','')).rstrip()+'\n\n'
 if i==24:
  guide+="""[장착면과 분해도 열기](Robot.html#assembly/24) · [F07 손탭 위치](Robot.html#taps=Optic1) · [모듈 치수와 배선](HEAD.md)

| 구역 | 모듈과 장착 방향 | 고정판 | 볼트 위치 |
|---|---|---|---|
| 로봇 오른쪽 | OLED 핀열 위, VL53L1X 핀열 아래 | F20_Eye_R | Optic1·2 |
| 중앙 | XIAO ESP32S3 Sense USB 위, VL53L1X 핀열 아래 | F21_Centre | Optic3·4 |
| 로봇 왼쪽 | OLED 핀열 위, VL53L1X 핀열 아래 | F20_Eye_L | Optic5·6 |

사진에 맞춘 기판 치수는 설계 기준입니다. 조립 전에 다음 두 곳을 실측합니다.

- **OLED**는 청색 I²C 4핀 기판 26.5×27.7 mm, 유리 높이 19.1 mm 기준입니다. 아래 홈으로 돌아가는 플렉스 케이블(FPC)이 고정판과 받침 사이에 끼지 않아야 합니다.
- **거리 센서**는 검정 6핀 기판 25×10 mm 기준입니다. 양쪽 귀의 구멍은 Ø3 mm, 중심 간격은 20 mm로 가정했습니다. F07 돌기에 맞춘 뒤 고정판이 두 귀만 누르고 송수광부가 창 안에 들어오는지 확인합니다. 기판의 `VL53L0/1XV2` 인쇄만으로 센서 종류를 판별할 수 없으므로 실제 장착 칩이 VL53L1X인지 확인합니다.

F07의 여섯 곳은 뒤에서 전방(+X)으로 가공합니다. Ø2.50 mm 밑구멍의 깊이는 7.60 mm이고 M3×8 볼트가 머리 아래 고정판 1.60 mm를 지나 6.40 mm 물립니다. F09는 0.30 mm 흑투명 필름입니다. Ø22.8 mm 구멍을 카메라 축에 맞추고 OLED 밝기와 거리 센서의 시야를 현물에서 확인합니다.

"""
 if i==26:
  guide+="""[기판 장착 보기](Robot.html#assembly/26) · [외곽과 구멍 DXF](PCB-168x90.dxf) · [치수와 높이 구역](PCB-168x90.svg) · [받침 손탭 위치](Robot.html#taps=PCBMain1)

DXF를 mm 단위로 1:1로 불러옵니다. 기판 윗면에서 본 후단 중앙이 원점이며 +X는 전방, +Y는 로봇 왼쪽입니다. 몸통 좌표에서 이 원점은 기판 윗면 기준 (−34, 0, 5.6) mm입니다. 양쪽 긴 변의 홈은 각각 폭 6 mm, 깊이 18 mm이고 안쪽 두 모서리는 R1입니다.

PCBMain1·2는 F02, PCBMain3·4와 PCBHead1~4는 F01에 있습니다. 받침의 Ø2.50 밑구멍은 깊이 9 mm이며 M3×8 볼트가 기판을 지나 6.4 mm 물립니다. 기판의 볼트 머리와 받침이 닿는 면에는 부품을 두지 않습니다.

"""
(D/'ASSEMBLY.md').write_text(guide.rstrip()+'\n',encoding='utf8')
