from pathlib import Path
import json
D=Path(__file__).resolve().parents[1]
def read(s):return json.loads((D/s).read_bytes())
p=read('checks/map.json');o=read('checks/overrides.json')
assert len(o)==len(p)==24
z={}
for k,v in p.items():
    a=o[k]
    z[v['name']]={'t':v['title'],'x':v['x']/18,'y':v['y']/18,'data':f"벽 {a['wall_loops']}줄 · 상하 각 {a['top_shell_layers']}층 · 채움 {a['sparse_infill_density']}"}
h="""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>MG125-G　오른쪽 앞다리 한 판</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f7f6f2;color:#202932;font:15px/1.65 "Malgun Gothic",sans-serif;word-break:keep-all}
header{background:#171d21;color:white}header>div,main{max-width:1190px;padding:0 34px;margin:auto}header>div{display:flex;gap:16px;align-items:center;height:60px}header b{font:italic 900 21px Arial}header b:before{content:"";display:inline-block;background:#f33d33;width:7px;height:16px;transform:skew(-17deg);margin-right:9px}header span{font:13px monospace}header a{margin-left:auto;color:white}a{color:#006a5f;font-weight:bold;text-underline-offset:4px}h1,h2,p{margin:0 0 14px}h1{line-height:1.27;letter-spacing:-1.8px;font-size:clamp(26px,3vw,39px)}p{color:#495760}.red{color:#b22e22;font:bold 14px monospace;letter-spacing:.06em;margin-bottom:14px}.flex{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.hero{display:grid;grid-template-columns:46% 49%;gap:5%;padding:34px 0;align-items:center}.numbers{display:flex;gap:10%;font-weight:bold;font-size:21px;font-variant-numeric:tabular-nums;margin:18px 0}small{display:block;font-size:13px;color:#53616c;font-weight:400}nav a{background:white;color:#152936;border:1px solid #cdd4d1;padding:11px 18px;border-radius:7px;text-decoration:none}nav a:first-child{background:#b53226;border-color:#b53226;color:white}nav{margin-bottom:16px}figure{margin:0}#map{display:block;width:100%;border-radius:6px}#box{position:relative;margin:0}button.pin{position:absolute;transform:translate(-50%,-50%);border:0;width:6%;height:5%;background:transparent;cursor:pointer;border-radius:5px}button.pin[aria-pressed=true]{outline:3px solid #ef5938;box-shadow:0 0 0 5px #fff9}#card{padding:12px 15px;background:white;border-left:4px solid #af3226;margin:22px 0 14px;border-radius:3px}#card b{font-size:17px}#card small{margin-top:4px}section{border-bottom:1px solid #d6dad9;padding:26px 0}h2{font-size:22px}figcaption{display:flex;justify-content:space-between;margin-top:6px;font-size:12px;color:#4c5d66}.sub{font-size:13px;margin-bottom:0}summary{cursor:pointer;font-weight:bold}#test{width:100%;max-width:520px;display:block;margin:10px auto}.info{margin-top:18px;display:grid;grid-template-columns:1fr 1fr;gap:5%}footer{font-size:13px;color:#536471;padding:20px 0 36px}strong{color:#1a2731}
@media(max-width:760px){header>div,main{padding:0 16px}.hero,.info{display:block}.hero{padding:22px 0}figure{margin-top:20px}nav a{padding:9px 13px;font-size:14px}header span{font-size:11px}header a{font-size:13px}header>div{gap:10px}.numbers{font-size:18px;gap:6%}#card{margin-top:16px}figcaption{font-size:11px}}
</style>
<header><div><b>KANGAL</b><span>PA4-L / MG125-G</span><a href="Motor-Fit.html">3D 조립 순서 ↗</a></div></header>
<main><section class="hero"><div><div class="red">FR　/　MG996R × 3</div><h1>오른쪽 앞다리 한 판</h1>
<p>PLA 부품 24개를 한 번에 출력합니다. TPU 발바닥 P19는 제외했습니다. 배치도의 색은 부품 구분용이며, 실제로는 장착한 필라멘트 한 색으로 출력됩니다.</p>
<div class="numbers"><div>154.06 g<small>지지재 포함</small></div><div>11시간 10분<small>예상 소요 시간</small></div><div>311층<small>0.20 mm</small></div></div>
<p><strong>기본형 Creality K1 Max · 0.4 mm 노즐</strong><br>Hyper PLA 1.75 mm · High Temp Plate · 220 / 50 °C</p>
<nav class="flex"><a href="MG125-G-FR-24_K1Max_04_HyperPLA_HT.gcode" download>G-code 받기</a><a href="MG125-G-FR-24-K1.3mf" download>Creality Print 3MF</a></nav>
<p class="sub">위 장비와 소재가 일치할 때 G-code를 사용하세요. 다시 슬라이스할 때는 3MF를 프로젝트로 열어 부품별 설정을 유지하세요. 배율은 100%이며 자동 재배치는 필요 없습니다.</p>
<div id="card" aria-live="polite"></div>
<p class="sub">배치도의 번호를 선택하면 부품 이름과 설정이 표시됩니다. H72·R60·K48은 섹터 기어의 환산 잇수입니다.</p></div>
<figure><div id="box"><img id="map" src="views/Plate.png" alt="K1 Max 한 판에 배치된 오른쪽 앞다리 부품 24개"></div>
<figcaption><span>위에서 본 모습 · 아래가 베드 앞쪽</span><a href="views/Plate.png">배치도 확대 ↗</a></figcaption></figure></section>
<section><h2>모터를 끼우기 전에</h2>
<div class="info"><p><strong>01　지지재 제거</strong><br>충분히 식힌 뒤 P01·P02·P03의 모터 창과 장착 구멍, 너트 홈을 정리합니다. P03 아래 두 곳에 M3×0.5 탭을 냅니다. P02 위 두 곳은 덮개를 조립할 때 가공합니다.</p>
<p><strong>02　장착 순서</strong><br>혼과 전원을 분리한 상태에서 시작합니다. 벌림 모터를 P01에 넣고 P03을 먼저 붙인 뒤 금속 혼을 답니다. P02에는 허벅지와 무릎 모터를 출력축이 위쪽에 오도록 넣습니다.</p></div>
<div class="flex"><a href="Motor-Fit.html">3D 조립 순서</a>　<a href="ASSEMBLY-FR.md">조립 안내</a>　<a href="BOM-FR.csv" download>부품표</a>　<a href="PIVOTS.md">베어링과 축</a></div></section>
<section><details><summary>첫 층과 중간층 압출 경로 보기</summary><p>진한 청록색은 부품, 주황색은 지지재와 브림입니다.</p>
<div class="flex" id="buttons"></div><img id="test" src="views/Layer-1.png" alt="슬라이싱한 압출 경로"></details></section>
<footer>Creality Print 7.3.2.6412에서 슬라이스했습니다. 24개가 모두 첫 층에서 시작하는지 확인했습니다. 장비 전송, 실물 출력과 조립 시험은 하지 않았습니다.</footer></main>
<script>
const parts=PARTS_DATA, q=id=>document.getElementById(id);
for(const [k,p] of Object.entries(parts)){
 const b=document.createElement('button');b.className='pin';b.title=k+' · '+p.t;b.setAttribute('aria-label',b.title);b.style.top=p.y+'%';b.style.left=p.x+'%';
 b.onclick=()=>{document.querySelectorAll('.pin').forEach(s=>s.setAttribute('aria-pressed',s===b));q('card').innerHTML='<b>'+k+'　'+p.t+'</b><small>'+p.data+'</small>'};q('box').appendChild(b);if(k==='P01')b.click()
}
for(let i of [1,12,35,85,210,311]){let a=document.createElement('a');a.href='views/Layer-'+i+'.png';a.textContent=i+'층';a.onclick=e=>{e.preventDefault();q('test').src=a.href};q('buttons').appendChild(a)}
</script></html>"""
(D/'START.html').write_text(h.replace('PARTS_DATA',json.dumps(z,ensure_ascii=False)),encoding='utf8')
