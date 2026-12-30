"""Aligned-shoulder comparison drawn from E and F case, ear and pinion dimensions.

When compare.json is available, also show the matching measured reducer profiles.
The dimensional sketch alone can be built before the full-assembly study.
"""
from pathlib import Path
import math, json
from html import escape
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence'
Z=math.sqrt(31.**2-17.5**2)

def entries():
    measured=OUT/'compare.json'
    if measured.exists():
        a,b=json.loads(measured.read_text('utf8'))[-2:]
        assert a['model'].endswith('-E') and b['model'].endswith('-F')
    else:
        a=json.loads((ROOT.parent/'old/PA4-L-MG125-E/evidence/compare.json').read_text('utf8'))[-1]
        b=dict(centers=[[-17.5,Z],[17.5,Z]],side=[],case_gap=15.,shoulder_span=55.)
        for k,t,x,y,w,h in a['side']:
            b['side'].append([k,t,x,y+a['centers']['HK'.index(k)][1]-Z,w,h])
    for k in [0,1]:
        assert abs(b['centers'][k][1]-Z)<1e-5
        assert abs(-b['side'][3*k][3]-Z-16.55)<.001
        assert abs(-b['side'][3*k+2][3]-Z-10)<.001
    return a,b

def build(a,b):
    panel='gears' in b and 'gears' in a
    height=1100 if panel else 736
    dark='#182d3b';mid='#526c7e';red='#b82e3e';green='#087767';white='#ffffff';line='#d8e2e7'
    out=[]
    add=out.append
    add(f'<svg xmlns="http://www.w3.org/2000/svg" width="1520" height="{height}" viewBox="0 0 1520 {height}" role="img" aria-labelledby="title descr" xml:lang="ko">')
    add('<title id="title">PA4-L 오른쪽 어깨 높이 비교</title><desc id="descr">E안의 두 모터 높이 차이는 5.26 mm이고 F안은 피니언 중심과 케이스, 장착 귀의 높이가 각각 일치한다.</desc>')
    def label(x,y,text,size=22,fill=dark,anchor='middle',weight=700):
        add(f'<text x="{x}" y="{y}" font-family="Malgun Gothic, sans-serif" text-anchor="{anchor}" fill="{fill}" font-weight="{weight}" font-size="{size}">{escape(text)}</text>')
    def box(x,y,w,h,fill,r=0,stroke='none'):
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
    def seg(x,y,x1,y1,c,w=2,dash=0):
        add(f'<line x1="{x}" y1="{y}" x2="{x1}" y2="{y1}" stroke="{c}" stroke-width="{w}" stroke-dasharray="{dash or "none"}"/>')
    def dot(x,y,r,c):
        add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')
    box(0,0,1520,height,'#eff3f5')
    box(0,0,1520,93,dark)
    label(44,60,'PA4-L   /   오른쪽 어깨 모터 정렬',33,white,'start')
    label(1475,58,'중립 측면   ·   동일 축척   ·   단위 mm',21,'#dae7eb','end')
    for idx,d in enumerate([a,b]):
        cx=387+746*idx
        accent=green if idx else red
        zH,zK=(c[1] for c in d['centers'])
        delta=abs(zH-zK)
        assert abs(d['case_gap']-15)<.0001 and abs(d['shoulder_span']-55)<.001
        box(cx-358,117,716,height-150,white,22,line)
        box(cx-332,143,62,44,'#e3f4ee' if idx else '#f7eaed',11)
        label(cx-301,175,'EF'[idx],28,accent)
        label(cx-250,174,'수평 정렬' if idx else '이전 배치',25,dark,'start')
        label(cx+325,174,f'높이 차이 {delta:.2f}',25,accent,'end')
        seg(cx-330,207,cx+330,207,line)
        # Neutral output axis is the common reference in both panels.
        u=6.5;y0=537
        seg(cx-328,y0,cx+328,y0,'#9db0bd',2,7)
        label(cx-312,y0-9,'Z 0',18,mid,'start')
        for k,t,x,y,w,h in d['side']:
            fill=('#304a60' if k=='H' else '#147d72') if t=='Servo' else ('#b2c5d2' if k=='H' else '#a1ccc2')
            box(cx+x*u,y0+y*u,w*u,h*u,fill,6)
        # Output support occupies the centre of the 15 mm space.
        dot(cx,y0,6.55*u,'#8da3b0');dot(cx,y0,6.55*u-2.5,'#edf3f4')
        dot(cx,y0,1.71*u,dark)
        for j,(x,z) in enumerate(d['centers']):
            px=cx+x*u;py=y0-u*z
            edge=cx+(1 if j else -1)*307
            top=y0+d['side'][j*3][3]*u
            if idx==0:
                seg(edge,py,px,py,accent,2.5,6)
                seg(cx+(x-14)*u,top,cx+(x+14)*u,top,accent,2.5)
            elif j==0:
                seg(cx-307,py,cx+307,py,accent,2.5,6)
                seg(cx-207,top,cx+207,top,accent,2.5)
            x1=px-u*10; x2=px+u*10
            seg(x1 if idx or j==0 else px,py,x2 if idx or j else px,py,'#ddf0f0',2.5,6)
            dot(px,py,25,white);dot(px,py,10,accent)
            label(px,py+92,'H' if j==0 else 'K',27,white)
            label(edge,py-12,f'{z:.2f}',22,accent,'end' if j else 'start')
        # The barrel ends are parallel to the ear planes.
        for j,t in enumerate(['케이스 상단','장착 귀 상단']):
            v=[-d['side'][3*i+(2 if j==0 else 0)][3] for i in (0,1)]
            text=f'{t}   {v[0]:.2f}' if idx else f'{t}   {v[0]:.2f} / {v[1]:.2f}'
            label(cx+(-165 if j==0 else 165),677,text,19,mid)
        if panel:
            seg(cx-330,703,cx+330,703,line)
            # Both panels retain the same reducer scale and projection.
            x0=cx-111; y1=891; scale=3.18
            seg(cx-320,y1,cx+85,y1,'#afbec9',2,5)
            seg(x0-17.5*scale,y1-scale*zH,x0+17.5*scale,y1-scale*zK,'#afbec9',1.5,5)
            for n,c in [('HSector','#c13542'),('KSector',green),('HPinion','#32495a'),('KPinion','#32495a')]:
                add(f'<path d="{d["gears"][n]}" transform="translate({x0} {y1}) scale({scale})" fill-rule="evenodd" fill="{c}"/>')
            for j,c in enumerate([red,green]):
                x=x0+43*j*scale
                dot(x,y1,14,white);label(x,y1+6,'HK'[j],16,c)
            label(cx+115,804,'감속기 중심거리',22,mid,'start')
            for j,c in enumerate([red,green]):
                pitch=math.dist(d['centers'][j],[43*j,0.])
                label(cx+115,871+j*56,f'{"HK"[j]}    {pitch:.2f}',29,c,'start')
            label(cx+115,990,'전후 간격 35.00',19,mid,'start',400)
    add('</svg>')
    (ROOT/'Shoulder.svg').write_text('\n'.join(out),'utf8')
if __name__=='__main__':build(*entries())
