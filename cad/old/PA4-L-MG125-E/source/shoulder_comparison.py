"""Side-by-side neutral views, directly from motor boxes and sectioned SolidCraft parts."""
from pathlib import Path
import json
D=Path(__file__).resolve().parents[1]
old,new=json.loads((D/'evidence/compare.json').read_text('utf8'))[1:]
s=['''<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="920" viewBox="0 0 1500 920" xml:lang="ko" role="img" aria-labelledby="tt dd">
<title id="tt">오른쪽 어깨 모터 배치와 감속기 변경</title>
<desc id="dd">같은 축척의 D와 E 설계. 흰색 작은 원은 피니언, 가운데 원은 허벅지 출력축 받침이다.</desc>
<style>text{font-family:"Malgun Gothic","Noto Sans CJK KR",sans-serif;fill:#172a37;font-weight:700} .dim{font-family:Arial,sans-serif;font-weight:bold;fill:#c43237}.hint{font-weight:400;fill:#637786}</style>
<rect width="1500" height="920" fill="#f3f5f6"/>
<rect width="1500" height="78" fill="#16232d"/>
<text x="42" y="51" font-size="32" style="fill:white">PA4-L　 /　오른쪽 어깨</text>
<text x="1458" y="49" text-anchor="end" font-size="21" style="fill:#d7e3e9">중립 측면　·　동일 축척　·　mm</text>''']
def label(x,y,sz,title,extra=''):
 s.append(f'<text x="{x}" y="{y}" font-size="{sz}" text-anchor="middle" {extra}>{title}</text>')
def add(x):
 s.append(x)
for v,cx,name,subtitle in [(old,385,'D　외접','H 50.8 mm'),(new,1115,'E　내접','H 28.4 mm')]:
 add(f'<rect x="{cx-350}" y="100" width="700" height="790" rx="24" fill="white" stroke="#d9e1e7"/>')
 label(cx-236,147,28,name)
 label(cx+180,147,21,'몸통 길이 '+f"{v['dimensions'][0]:.1f} mm",'class="hint"')
 u=3.72
 x1=cx+u*(v['side'][2][2]+v['side'][2][4]);x2=cx+u*v['side'][5][2]
 def base(cy,muted=False):
    add(f'<g transform="translate({cx} {cy}) scale({u})">')
    add('<path d="M-77 0H76" stroke="#b8c5cf" stroke-width=".35" stroke-dasharray="2 2"/>')
    for k,t,x,y,w,h in v['side']:
        fill=('#c7d1da' if t!='Servo' else '#e4eaee') if muted else ('#a2b7c3'if t!='Servo'else '#324757')
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="1" fill="{fill}" stroke="#879da9" stroke-width=".25"/>')
    if not muted:
        for i,(x,y) in enumerate(v['centers']):
            add(f'<circle cx="{x}" cy="{-y}" r="4.25" fill="#e7eff2"/><circle cx="{x}" cy="{-y}" r="1.7" fill="#243846"/>')
            label(x,20-y,5.4,'HK'[i],'style="fill:white"')
        add('<circle r="6.55" stroke="#b22e39" fill="#fff3ed" stroke-width=".65"/><circle r="1.71" fill="#b22e39"/>')
    else:
        for k,color in [('HSector','#c9353f'),('KSector','#148173'),('HPinion','#314556'),('KPinion','#314556')]:
            add(f'<path d="{v["gears"][k]}" fill-rule="evenodd" fill="{color}"/>')
        for i,x in enumerate([0,43]):
            add(f'<circle cx="{x}" r="4.7" fill="#fff"/>')
            label(x,1.5,4.6,'HK'[i])
    add('</g>')
 base(373)
 add(f'<path d="M{x1} 183V258 M{x2} 183V258 M{x1} 192H{x2}" stroke="#ba373c" stroke-width="1.7"/><path d="M{x1} 192l10 -4v8z M{x2} 192l-10 -4v8z" fill="#ba373c"/>')
 label((x1+x2)/2,177,27,f"{v['case_gap']:.1f}",'class="dim"')
 label(cx,467,22,'케이스 사이 '+f"{v['case_gap']:.1f} mm　 /　두 모터 전후 길이 {v['shoulder_span']:.1f} mm")
 add(f'<path d="M{cx-318} 493h636" stroke="#dae1e7" stroke-width="2"/>')
 base(693,True)
 label(cx+204,799,21,'허벅지 감속기','class="hint"')
 label(cx+204,831,27,subtitle)
 label(cx+204,863,22,'입력 / 출력 '+('−3.6' if v is old else '+3.6'),'class="hint"')
add('</svg>')
(D/'Shoulder.svg').write_text('\n'.join(s),'utf8')
