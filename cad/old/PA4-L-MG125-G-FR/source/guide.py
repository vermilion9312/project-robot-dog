from pathlib import Path
from html import escape
import json,hashlib,csv,re
D=Path(__file__).resolve().parents[1]
def get(p):return json.loads((D/p).read_bytes())
def seconds(r):
    return sum(int(a)*dict(d=86400,h=3600,m=60,s=1)[b] for a,b in re.findall(r'(\d+)([dhms])',r['estimated_time']))
def fmt(t):
    t+=30
    return f'{t//3600}시간 {(t//60)%60:02}분' if t>=3600 else f'{t//60}분'
def link(ref,txt,cls=''):
    return '<a class="'+cls+'" href="'+ref+'"'+(' download' if ref.endswith(('.gcode','.3mf','.csv','.json','.stl')) else '')+'>'+txt+'</a>'
def gfile(pid):return next((D/'Gcode').glob(pid+'*.gcode')).relative_to(D).as_posix()
data=get("checks/parts.json")
pids=list(data['plates'])
regs={pid:get("slices/"+pid+".json") for pid in pids}
assert len(pids)==6 and len(data['parts'])==25
mass=sum(r['filament_g']for r in list(regs.values())[:5])
net=sum(r['net_g']for r in regs.values())
dur=sum(seconds(r)for r in list(regs.values())[:5])
titles=['모터 받침','피니언과 섹터','다리와 지지 암','로커와 링크','덮개와 장식','발바닥 패드']
tags=['P01 · P02 · P03','R · H · K 각 한 쌍','P04 · P05 · P06 · P14 · P15','P07 · P08 · P16','P09 · P11 · P12 · P13 · P17 · P20 · P21','P19 · TPU 95A']
explain=['받침 두 세트에 MG996R 3개를 끼워 보는 데 필요한 판입니다.','금속 혼을 고정한 뒤 기어를 결합합니다. R·H·K의 작은 기어는 모두 20T이지만 외경과 피치가 다릅니다.','두 받침을 연결할 때 P04와 FR02의 R 섹터, 피벗 부품과 베어링이 함께 필요합니다.','로커와 링크는 벽 5줄과 채움 30%를 사용합니다.','혼과 기어를 확인한 뒤 가드와 외장을 닫습니다. 캡과 인레이는 마지막에 붙입니다.','모터 장착 시험에는 필요 없습니다. 실제 TPU 재질에 맞춰 3MF를 직접 슬라이스하세요.']
f=regs['FR01']
svg=(D/'plates/FR01.svg').read_text()
paths=re.findall(r'<path fill="#[^\n]*?</path>',svg)
assert len(paths)==3
fig="""<svg viewBox="34 41 230 218" role="img" aria-label="FR01 출력 배치. 위 왼쪽에 P03, 위 오른쪽에 P02, 아래에 P01">
<defs><pattern id="dots" x="0" y="0" width="10" height="10" patternUnits="userSpaceOnUse"><circle cx="5" cy="5" r=".45" fill="#c8c9c4"/></pattern></defs><rect width="300" height="300" fill="url(#dots)"/>
<g transform="rotate(-90 150 150)">"""+''.join(re.sub(r'fill="#[0-9a-fA-F]+"',f'fill="{color}"',path)for path,color in zip(paths,['#354553','#006962','#d73a35']))+"""</g>
<g font-size="7.5" font-weight="bold" text-anchor="middle" font-family="Malgun Gothic, sans-serif">
<text x="72" y="59" fill="#ad2f26">P03 지지대</text><text x="169" y="59" fill="#006962">P02 허벅지 · 무릎</text><text x="161" y="246" fill="#354553">P01 벌림축</text></g>
<path stroke="#a92d26" d="M78 64v15"/><path stroke="#006962" d="M163 64v15"/><path stroke="#354553" d="M163 227v10"/></svg>"""
(D/'views/FR01-map.svg').write_text(fig.replace('<svg ','<svg xmlns="http://www.w3.org/2000/svg" '),encoding='utf8')
rows=[]
with (D/'Parts-FR.csv').open('w',newline='',encoding='utf-8-sig') as fp:
    w=csv.writer(fp)
    w.writerow(['출력판','배치 번호','부품 ID','명칭','수량','소재','부품 질량 추정 g','STL','위쪽 축','크기 X mm','Y mm','Z mm'])
    for j,pid in enumerate(pids):
        r=regs[pid];p=data['plates'][pid]
        files=link(p['file'],'3MF')+link(p['preview'],'배치')+link('profiles/MG125-G-'+pid+'.json','공정')
        if j<5:files+=link(gfile(pid),'G-code')+link('views/'+pid+'-layers.png','층별 경로')
        parts=''
        for b in p['items']:
            n=b['id'];q=data['parts'][n]
            assert q['plate']==pid
            axis=('+' if q['axis'][1]==1 else '−')+q['axis'][0]
            w.writerow([pid,q['index'],n,q['name'],1,q['material'],r['per_part_g'][n],q['file'],axis,*q['size_mm']])
            parts+=f'<li>{q["index"]:02}　'+link(q['file'],n+'　'+q['name'])+'</li>'
        rows.append(f"""<details><summary><span class="pid">{pid}</span><span><b>{titles[j]}</b><small>{tags[j]}</small></span><span class="qty">{r['filament_g']:.2f} g<small>{fmt(seconds(r))}</small></span></summary><div class="in"><p>{explain[j]}</p><div class="files">{files}</div><p>{p['material']}　·　벽 {p['preset'][0]}줄　·　상하 각 {p['preset'][1]}층　·　채움 {p['preset'][2]}%　·　자동 지지대{'　·　브림 4 mm' if pid in ('FR01','FR04') else ''}</p><ol>{parts}</ol></div></details>""")
h="""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>MG125-G　오른쪽 앞다리 출력 안내</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f7f6f1;color:#202932;font:15px/1.65 "Malgun Gothic",sans-serif;word-break:keep-all}main,header>div{max-width:1120px;margin:auto;padding:0 30px}header{background:#191d21;color:#fff}header>div,nav,.files{display:flex;gap:12px;align-items:center;flex-wrap:wrap}header>div{min-height:62px}header b{font:italic 900 20px Arial}header b:before{content:"";display:inline-block;background:#f33d33;width:7px;height:16px;transform:skew(-17deg);margin-right:9px}header span{font:13px monospace;color:#d1d7dd}header a{margin-left:auto;color:#fff}
a{color:#09635e;font-weight:bold;text-underline-offset:4px}h1,h2,h3,p{margin:0 0 12px}h1{font-size:clamp(26px,3.2vw,39px);letter-spacing:-1.8px;line-height:1.35}h2{font-size:22px;letter-spacing:-.6px}p{color:#4b5861}figure{margin:0;padding:0 20px 10px;background:#efeee9;border-radius:16px;text-align:center}figcaption{color:#5f6971;font-size:12px}svg{display:block;width:100%;max-height:388px}section{padding:28px 0;border-bottom:1px solid #dadbd7}.hero{display:grid;gap:4%;grid-template-columns:54% 42%;align-items:center;padding:34px 0}.eyebrow,.pid{font:bold 14px monospace;letter-spacing:.07em;color:#b42624}.eyebrow{margin-bottom:12px}
nav a,.files a{padding:10px 14px;text-decoration:none;border:1px solid #cdd2cf;border-radius:7px;background:white;color:#202932}nav .red{background:#be2925;color:white;border-color:#be2925}a:hover{opacity:.8}.files a{padding:6px 11px;font-size:14px}.stat{display:flex;gap:9%;padding:6px 0 20px;font-weight:bold;font-size:20px}small{display:block;color:#54616c;font-size:13px;font-weight:400}.note{margin-top:14px;font-size:13px}.test{display:grid;grid-template-columns:1fr 1fr 1fr;gap:24px}.test b{display:block;margin-bottom:6px;font-size:16px}.test p{font-size:14px}details{border-top:1px solid #dbddd9}summary{cursor:pointer;display:grid;grid-template-columns:68px 1fr 110px 20px;gap:8px;align-items:center;padding:14px 6px}summary .qty{text-align:right}summary:after{content:"+";font-size:22px;text-align:right}details[open] summary:after{content:"−"}.in{margin:0 0 14px;background:white;border-radius:10px;padding:18px}ol{padding:0;list-style:none;font-size:14px}ol a{overflow-wrap:anywhere}.files{margin:12px 0}footer{padding:20px 0 42px;font-size:13px}img{width:100%;border-radius:10px;margin-top:10px}strong{color:#202932}
@media(max-width:730px){main,header>div{padding:0 15px}.hero,.test{display:block}.hero{padding:24px 0}.eyebrow{font-size:12px}.stat{font-size:17px;gap:6%}figure{padding:0 6px 10px}svg{max-height:284px}summary{grid-template-columns:48px 1fr 64px 14px;font-size:14px}small{font-size:12px}header>div{gap:9px}header a{font-size:13px}header span{font-size:11px}nav,.files{gap:7px}nav a{padding:9px 10px;font-size:14px}.test p{margin-bottom:16px}h2{font-size:20px}.in{padding:10px;font-size:14px}}
</style>
<header><div><b>KANGAL</b><span>PA4-L / MG125-G</span><a href="Motor-Fit.html">3D 조립 안내 ↗</a></div></header><main>"""
h+=f"""<section class="hero"><div><div class="eyebrow">FR01　/　오른쪽 앞다리</div><h1>MG996R 모터 장착 시험</h1>
<p>받침 세 개를 한 판에 출력합니다. P01과 P03에 벌림 모터를, P02에 허벅지와 무릎 모터를 끼워 봅니다. 이 단계에서는 두 받침을 따로 조립합니다.</p>
<div class="stat"><span>{f['filament_g']:.2f} g<small>지지재 포함</small></span><span>{fmt(seconds(f))}<small>예상 시간</small></span><span>{f['layers']}층<small>0.20 mm</small></span></div>
<p><strong>기본형 Creality K1 Max · 노즐 0.4 mm</strong><br>Hyper PLA 1.75 mm · High Temp Plate · 220 / 50 °C</p>
<nav>{link(gfile('FR01'),'FR01 G-code','red')}{link('plates/FR01.3mf','FR01 3MF')}{link('Motor-Fit.html','3D 조립 순서 ↗')}</nav>
<p class="note">장비와 소재가 위 조건과 같을 때만 G-code를 사용하세요. 3MF는 형상과 배치만 포함합니다. 다시 슬라이스할 때는 <a href="profiles/MG125-G-FR01.json">FR01 공정</a>을 적용하고 배율 100%를 유지하세요.</p></div>
<figure>{fig}<figcaption>FR01 G-code의 배치　·　위에서 본 모습　·　아래가 베드 앞쪽</figcaption></figure></section>
<section><h2>전원을 끄고 가조립하세요</h2>
<div class="test"><div><b>01　준비물</b><p>혼을 뺀 MG996R 3개, M3×10 둥근머리 볼트 12개, 일반 M3 너트 12개, P03용 M3×8 볼트 2개와 M3×0.5 바닥 탭을 준비합니다.</p></div>
<div><b>02　받침 정리</b><p>식힌 뒤 브림과 지지재를 제거합니다. 모터 창, 관통 구멍과 너트 홈을 비웁니다. P03 아래 Ø2.5 mm 두 곳에만 먼저 탭을 냅니다. P02의 위쪽 두 곳은 덮개 조립용입니다.</p></div>
<div><b>03　모터 장착</b><p>벌림축은 P01에 모터를 끼우고 P03을 붙인 다음 금속 혼을 답니다. P02는 두 출력축이 위쪽에 오게 끼웁니다. 케이스가 들뜨거나 배선이 눌리면 조이지 마세요.</p></div></div>
<div class="files">{link('ASSEMBLY-FR.md','가조립 안내')}{link('BOM-FR.csv','조립 부품표')}{link('Parts-FR.csv','STL 목록')}{link('views/FR01-layers.png','압출 경로 확대')}</div>
<a href="views/FR01-layers.png"><img src="views/FR01-layers.png" alt="첫 층, 32층, 91층과 마지막 층의 실제 부품과 지지재 경로"></a></section>
<section><h2>오른쪽 앞다리 한 세트</h2>
<p>FR01~FR05를 각 한 번씩 출력하면 PLA 부품 24개입니다. FR01을 먼저 출력했다면 FR02부터 이어서 진행하세요. 발 패드 FR06은 TPU 95A 전용으로 분리했습니다.</p>
<p><strong>PLA 다섯 판 합계　{mass:.2f} g · {fmt(dur)}</strong>　/　TPU 패드 포함 순질량 추정 {net:.2f} g</p>
{''.join(rows)}</section>
<footer><p>Creality Print 7.3.2.6412 기준입니다. 장비 전송, 실제 출력·조립 및 하중 시험은 하지 않았습니다. 표시한 시간에는 판 교체와 후처리가 포함되지 않습니다. 배치도는 원본 3MF 기준이므로 슬라이서가 회전한 G-code의 방향은 층별 경로에서 확인하세요.</p><a href="README.md">검사 범위와 출력 설정 ↗</a></footer></main></html>"""
(D/'START.html').write_text(h,encoding='utf8')
print(mass,net,dur,fmt(dur))
