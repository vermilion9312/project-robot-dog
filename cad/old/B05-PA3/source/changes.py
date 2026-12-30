"""Compare actual manufactured parts and hardware against the previous flat base."""
from release_a import data,digest,readcsv
from pathlib import Path
import json
from collections import Counter

def rows(root):
    return {r['id']:r for r in data(root/'parts.json')}
now=Path('.')
previous=Path('../B05-PA')
before=rows(previous)
after=rows(now)
delta=dict(reprint=[],removed=sorted(before.keys()-after.keys()),same=[],details={})
for n,r in after.items():
    old=before.get(n)
    newsha=digest(now/'print'/r['file'])
    oldsha=digest(previous/'print'/old['file']) if old else None
    if oldsha==newsha:delta['same'].append(n)
    else:
        delta['reprint'].append(n)
        delta['details'][n]=dict(quantity=r['quantity'],mm3=r['volume'],old_mm3=old['volume'] if old else 0,sha256=newsha,was=oldsha)
assert len(after)==57 and len(before)==61 and len(delta['removed'])==4
delta['pieces']=sum(after[n]['quantity'] for n in delta['reprint'])
print('reprints',delta['pieces'],delta['reprint'])
print('removed',delta['removed'])
assert set(x[2:5] for x in delta['removed'])=={'P23','P24'}
Path('evidence/changes.json').write_text(json.dumps(delta,indent=2),'utf8')
hardware=[]
for r in readcsv('BOM.csv'):
    if r[0].startswith('B_*') or r[0]=='W_NAxle':
        hardware.append('| '+' | '.join(r[1:])+' |')
table=['| '+n+' | '+after[n]['name']+' | '+str(after[n]['quantity'])+' |' for n in sorted(delta['reprint'])]
Path('print/changes.md').write_text(f"""# B05-PA3 · 평바닥 개정 2에서 바뀐 부분

기존 출력물 중 {len(delta['same'])}종의 STL은 동일하다. 이 표의 {len(table)}종을 총 {delta['pieces']}개 출력한다. 구형 P23·24 컵은 좌우 두 세트씩 모두 제외한다. PCB와 서보 설치 기준, 109 mm 링크 축 간격 및 바닥판은 유지했다.

## 교체 출력물

| STL 이름 | 기능 | 수량 |
|---|---|---:|
"""+'\n'.join(table)+"""

## 개정 3의 전체 체결 수량

아래 수량에는 재사용하는 체결품도 들어 있다. 각 볼트와 와셔 위치는 [체결 목록](../evidence/bolts.csv)에서 확인한다.

| 종류 | 수량 | 사양 mm | 적용 |
|---|---:|---|---|
"""+'\n'.join(hardware)+"""

Ø7 × 0.5 와셔는 무릎 바깥 4개를 빼고 사용한다. 각 무릎에는 Ø3 × 6 × 0.2 심을 머리 쪽에 한 개씩 쓴다. 허벅지 혼의 피치원과 나사 물림은 유지했고 P20과 P21은 외장면 안으로 들어가는 탈착형 캡이다. [단면 비교](../FlushSection.png)와 [시험 조립](Fit.md)을 먼저 확인한다.
""",'utf8')
