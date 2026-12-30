"""Check the B05 build files and calculate per-color consumption from retained Creality reports."""
import csv,json,hashlib,re
from collections import Counter,defaultdict
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=root/'print';out=src/'body'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def duration(s):
    d,rem=divmod(s,3600)
    return f'{d}:{rem//60:02}:{rem%60:02}'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
c=read(src/'catalog.json')
assert c['revision']=='B05-P'
profiles={'Hyper PLA':'Hyper PLA','TPU 95A':'Generic TPU'}
plates=[];totals=defaultdict(Counter);material=defaultdict(Counter)
def fmt(stats):
    d=dict(stats)
    d['time']=duration(d['seconds'])
    d['grams']=d.pop('centigrams')/100
    return d
for p in c['plates']:
    i=p['id'];t=p['material'];m=profiles[t]
    assert digest(src/p['file'])==p['sha256'] and digest(src/p['model3mf'])==p['sha256_3mf']
    for k in ('preview','supportPreview'):assert (src/p[k]).exists(),p[k]
    r=read(out/'estimates'/(i+'.json'))
    assert r['components']==p['quantity'] and r['sha256']==p['sha256']
    assert r['estimate_only'] and r['printer']=='Creality K1 Max 0.4 nozzle'
    assert r['material']==m+' @'+r['printer'] and r['process']=='0.20mm Standard @'+r['printer']
    assert r['walls']==4 and r['infill_percent']==20 and r['support']==bool(p['manualSupport'])
    assert max(abs(x-y) for x,y in zip(r['size_mm'],p['dimensions']))<.01
    assert re.fullmatch(r'(?:\d+[dhms] *)+',r['time'])
    s=sum(int(x)*dict(d=86400,h=3600,m=60,s=1)[u] for x,u in re.findall(r'(\d+)([dhms])',r['time']))
    g=round(r['filament_g']*100);n=p['repeat']
    q=Counter(centigrams=g*n,seconds=s*n,parts=n*p['quantity'],runs=n,plates=1)
    totals[(t,p['colorName'])].update(q);material[t].update(q)
    plates.append(dict(id=i,name=p['name'],color=p['colorName'],material=t,support=r['support'],one_g=g/100,one_time=duration(s),one_seconds=s,items=[x['id'] for x in p['items']],**fmt(q)))
allq=sum(material.values(),Counter())
assert allq['runs']==31 and allq['parts']==103 and allq['plates']==19
groups=[dict(material=t,color=k,**fmt(q)) for (t,k),q in totals.items()]
obj=dict(revision='B05-P',scope='31 body plate runs only. No gauges, brims, failed runs or purchased parts.',estimate_only=True,materials={k:fmt(q) for k,q in material.items()},colors=groups,total=fmt(allq),plates=plates)
print({k:v for k,v in obj.items() if k!='plates'})
(out/'summary.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2),'utf8')
with (out/'estimate.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f)
    w.writerow(['출력판','이름','소재','색상','자동 지지재 추산','판당 g','판당 시:분:초','출력 횟수','총 부품 수','소계 g','소계 시:분:초','소계 초','부품 ID','3MF 경로'])
    for q in plates:
        w.writerow([q['id'],q['name'],q['material'],q['color'],'켜짐' if q['support'] else '꺼짐',q['one_g'],q['one_time'],q['runs'],q['parts'],q['grams'],q['time'],q['seconds'],' '.join(q['items']),'../plates/'+q['id']+'.3mf'])
    w.writerow(['합계','','','','','','',allq['runs'],allq['parts'],obj['total']['grams'],obj['total']['time'],allq['seconds'],'',''])
a=obj['materials']['Hyper PLA'];b=obj['materials']['TPU 95A'];total=obj['total']
rows=[f"| {x['material']} | {x['color']} | {x['runs']} | {x['grams']:,.2f} | {x['time']} |" for x in sorted(groups,key=lambda x:-x['grams'])]
rows.append(f"| **전신** | **모든 색상** | **{total['runs']}** | **{total['grams']:,.2f}** | **{total['time']}** |")
rr=[]
for q in plates:
    k=q['id'];ss='켜짐' if q['support'] else '꺼짐'
    rr.append(f"| [{k}](../plates/{k}.3mf) / [STL](../plates/{k}.stl) | {q['material']} · {q['color']} | {q['runs']} | {q['one_g']:.2f} | {q['one_time']} | {q['grams']:.2f} | [{ss}](../plates/{k}-support.svg) | [기록](estimates/{k}.json) |")
doc=f"""# B05-P 한 대 · K1 Max 출력량

**PLA {a['grams']:,.2f} g과 TPU {b['grams']:.2f} g**이 필요할 것으로 추정했다. 전신 출력물 103개를 19개 판에 배치해 31회 만드는 조건이다. 프린터 한 대의 동작 시간은 약 {total['seconds']/3600:.1f}시간이다. 시험편, 실패분, 소재 교체, 베드 냉각과 후처리는 제외했다.

[판별 CSV](estimate.csv) · [전체 수치](summary.json) · [출력 순서](../checklist.csv) · [개별 부품 폴더](../parts/)

## 색상별 수량

| 소재 | 색상 | 횟수 | 총 g | 시간 시:분:초 |
|---|---|---:|---:|---:|
{chr(10).join(rows)}

색상을 줄이면 소량만 쓰는 아이보리나 실버를 다른 PLA로 출력할 수 있다. 여분과 시험편까지 필요한 경우 구매량을 넉넉하게 잡는다. 발바닥 4개는 TPU 95A다.

## 판별 파일과 추정치

3MF와 STL 중 한 종류만 100% 배율로 불러온다. 오른쪽 R과 왼쪽 L은 각각 앞뒤에 한 세트씩 필요하다. C는 몸통이다. 먼저 R01~07을 한 번씩 출력해 오른쪽 앞다리를 맞춰 본다. 자동 지지재 항목은 이번 계산에 사용한 조건이며 링크를 누르면 하향면을 볼 수 있다.

| 형상 | 소재 · 색상 | 횟수 | 1회 g | 1회 시:분:초 | 총 g | 자동 지지재 | 슬라이스 |
|---|---|---:|---:|---:|---:|---|---|
{chr(10).join(rr)}

## 슬라이서에서 확인할 곳

- 설치된 Creality Print 7 계열의 Creality K1 Max 0.4 mm, High Temp Plate를 사용했다. 양쪽 재료 모두 층 높이 0.20 mm, 벽 4줄, 위아래 각 5층, 채움 20%, 브림 없음으로 계산했다. PLA는 Hyper PLA 프로필, 발바닥은 별도 Generic TPU 프로필로 슬라이스했다. 실제 TPU 95A 제품의 적정 온도와 유량은 제품 사양을 따른다.
- **R03·L03의 P11 아래**에서 높이 4.90 mm의 분리된 첫 면을 지지해야 한다. C03 리브, C04·C05 아치, C06 범퍼 날개와 내부, C07 브리지의 안쪽도 실제 지지 경로와 제거 가능성을 확인한다.
- P08은 평평한 면을 베드에 두고 두 자리가 동시에 맞는지 본다. 베드 접착이 부족하면 바깥 브림을 추가한다. 브림이나 지지재를 바꾸면 사용량과 시간도 달라진다.
- PLA와 TPU 모두 설치된 슬라이서의 출력량 추정을 사용했다. 3MF와 STL은 형상 및 배치 파일이다. 본체용 G-code를 배포하거나 장비를 가동하지 않았다. 각 판의 크기, 물체 수와 입력 해시를 확인했으며 실제 맞춤과 지지재 적합성은 실물에서 확인해야 한다.
"""
(out/'README.md').write_text(doc,'utf8')
