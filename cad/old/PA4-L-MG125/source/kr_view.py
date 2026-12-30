"""Compile the isolated two-vendor viewer. Keep the original Robot.html intact."""
from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parents[1]
E=D/'evidence'
K=E/'stock'
def read(p):return p.read_text('utf8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(x):return json.dumps(x,separators=(',',':'),ensure_ascii=False,allow_nan=False).replace('</','<\\/')
def get(p):return json.loads(read(p))
page=read(D/'Robot.html')
def sub(a,b,count=1):
 global page
 assert page.count(a)==count,(a[:64],page.count(a))
 page=page.replace(a,b)
def payload(folder):
 p=folder/'loads.json';t=get(p)
 for f,v in t['source'].items():assert sha(E/f)==v
 return js(t),sha(p)
old,_hash=payload(E)
aw,ah=payload(K)
ds,dh=payload(K/'KSSC-6676_KSSC-6678')
sub('const DATA=',"""const krD=new URLSearchParams(location.search).get('springs')==='KSSC';
const krPick=document.getElementById('krPick');
krPick.value=krD?'KSSC':'MISUMI';
const krLabels=()=>{const mobile=innerWidth<800;krPick.options[0].text=mobile?'미스미':'미스미 50 / 65';krPick.options[1].text=mobile?'KSSC':'KSSC 6676 / 78';};
krLabels();addEventListener('resize',krLabels);
krPick.onchange=()=>{const u=new URL(location.href);u.searchParams.set('springs',krPick.value);location.assign(u.href)};
const DATA=""")
sub('"loadData":'+old,'"loadData":(krD?'+ds+':'+aw+')')
sub('"loadSha256":"'+_hash+'"','"loadSha256":(krD?"'+dh+'":"'+ah+'")')
sub('<b>모터 토크 여유</b>','''<select aria-label="스프링 조합 선택" title="선택한 스프링의 카탈로그 사양으로 다시 엽니다" id="krPick" style="font:inherit;font-weight:700;color:#e5f2ee;background:#252d32;border:1px solid #465059;padding:4px;border-radius:5px;max-width:143px"><option value="MISUMI">미스미 50 / 65</option><option value="KSSC">KSSC 6676 / 78</option></select>''')
sub('PA4-L · MG996R × 12','PA4-L · MG996R × 12 · KR')
sub('MG996R 전신 조립 모델','국내 판매 스프링 · 모터 토크 시험')
sub("const baseNote='구속 토크의 '+round(rule,0)+'% 기준 · 연속 정격 미검증';","""const maxHK=Math.max(...current.map(f=>Math.max(...(f.hkLength||[0])))), usedHK=(maxHK+6-data.tension.L)/data.tension.xmax;
   const baseNote=!(usedHK>0)?'연속 정격 미검증':'연속 정격 미검증 · H–K 신장 '+round(100*usedHK,1)+'%'+(krD?' (허용치 대비)':usedHK>.7?' · 반복 권장 70% 초과':' (반복 권장 ≤70%)');""")

sub("Q('scope').dataset.alarm=String(!!worst.invalid);","""Q('scope').dataset.alarm=String(!!worst.invalid);
   Q('scope').textContent=(innerWidth<800?'토크 · ':'모터 토크 · ')+Q('scope').textContent;""")
sub("Q('springTitle').textContent=tension?'허벅지 · 크랭크':'벌림축 인장';","Q('springTitle').textContent=(tension?'H–K · ':'R · ')+s.code;")
sub("['중립 장력',s.preload+' N'],['가정한 강성',s.rate+' N/mm'],['외경 한계','10 mm']","['중립 장력',s.preload.toFixed(2)+' N'],['공칭 강성',s.rate+' N/mm'],['코일 외경',s.D+' mm']")
sub("+' 원통은 코일이 차지할 공간입니다. 길이는 핀 중심 간 거리이며 장력은 설계 추정값입니다.';", """+' 표시 길이는 핀 중심 간격입니다. Ø6 부싱을 포함한 길이에서 자유장 '+s.L+' mm를 빼고 초기장력 '+s.P+' N을 반영합니다. 원통은 기존 공간 한계입니다.';""")

sub("허벅지–크랭크 중립 장력별 최소 여유 N·m","허벅지–크랭크 스프링별 최소 여유 N·m</h3><p>선택한 R 스프링과 중량에서 H–K만 기존 가정(0.424 N/mm)과 실판매 규격으로 비교합니다.</p><h3>중립 장력")
sub('const ext=source.edge.extremeAxes',"""if(innerWidth<800&&!krD&&usedHK>.70){Q('scope').textContent='H–K 반복 권장치 초과';Q('scope').dataset.alarm='true'}
     const ext=source.edge.extremeAxes""")
sub('const methodology=','''const krSpec='<h3>국내 판매 스프링 · 한 다리</h3>'+header(['축','품번','자유장 mm','초기장력 N','강성 N/mm'],[data.spring,data.tension].map((s,i)=>'<tr><td>'+(i?'H–K':'R')+'</td><td>'+s.code+'</td><td>'+s.L+'</td><td>'+s.P+'</td><td>'+s.k+'</td></tr>').join(''))+'<p>두 축 모두 고리 안쪽 사이를 기준으로 핀 중심 간격에 6 mm를 더했습니다. 스프링 질량은 선재 치수로 추정했습니다. '+(krD?'허용 길이는 피로수명을 보증하지 않습니다.':'미스미는 잦은 사용 시 최대 허용 변형의 70% 이하를 권장합니다. 병렬 핀에 맞는 고리 방향을 발주 전에 확인하세요.')+'</p>';
 const methodology=krSpec+''')
(D/'Robot-KR.html').write_text(page,'utf8',newline='\n')
print(len(page),sha(D/'Robot-KR.html'))
