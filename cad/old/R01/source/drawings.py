"""Standalone metric reference sheets for bought stock and jig interface."""
from cad import D
def line(x,y,a,b,sty='ext'):
    return f'<path d="M{x} {y} L{a} {b}" class="{sty}"/>'
def txt(x,y,t,cls='label',align='start'):
    return f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{align}">{t}</text>'
def sheet():
    out=['''<svg width="1200" height="872" viewBox="0 0 1200 872" xmlns="http://www.w3.org/2000/svg">
    <title>R01 · 베어링 내륜용 슬리브와 칼라 가공 참조도</title>
    <defs><pattern id="h" patternUnits="userSpaceOnUse" width="8" height="8"><rect width="8" height="8" fill="#fff1d5"/><path d="M0 8L8 0" stroke="#b07019"/></pattern>
    <marker id="a" viewBox="0 0 10 8" refX="9" refY="4" markerWidth="8" markerHeight="7" orient="auto-start-reverse"><path fill="#c44414" d="M0 0 L10 4 L0 8Z"/></marker></defs>
    <style>text{font-family:'Malgun Gothic',sans-serif;font-size:19px;fill:#1a2f40}.big{font-size:32px;font-weight:bold}.key{fill:#f57230;font-size:19px;font-weight:bold}.h2{font-weight:bold;font-size:23px}
    .label{fill:#ad3c14;font-weight:bold}.note{fill:#3d5468;font-size:18px}.dim{stroke:#c44414;stroke-width:1.3;marker-start:url(#a);marker-end:url(#a)}.ext{stroke:#8598a7;stroke-width:1}.axis{stroke:#527c8c;stroke-dasharray:20 4 2 4;stroke-width:1;fill:none}.part{fill:url(#h);stroke:#243b48;stroke-width:2}</style>
    <rect width="1200" height="872" fill="#f1f5f7"/>''']
    out.extend([txt(40,51,'R01    /    625ZZ 내륜용 황동 가공품','big'),txt(1150,51,'RF    ·    mm    /    01','key','end')])
    for x,key,title,L,od,inside,lt,dt,it in [(32,'A','슬리브',4.90,4.98,3.16,'4.90 ±0.02','Ø4.98  +0 / −0.01','Ø3.16  +0.05 / 0'),(615,'B','내륜 칼라',1.5,6,3.2,'1.50 ±0.03','Ø6.00  +0 / −0.05','Ø3.2  +0.1 / 0')]:
        out.extend([f'<rect x="{x}" y="83" width="553" height="495" rx="15" fill="white"/>',txt(x+22,127,key,'key'),txt(x+62,127,title+'    × 3','h2'),txt(x+521,127,'관통 · 동심','note','end')])
        y=329;cx=x+176;k=40;r=od*k/2;i=inside*k/2;w=L*k;l=cx-w/2;rr=l+w
        for top in [y-r,y+i]:
            out.append(f'<rect x="{l}" y="{top}" width="{w}" height="{r-i}" class="part"/>')
        out.extend([line(l-32,y,rr+35,y,'axis'),line(l,y-r,l,171),line(rr,y-r,rr,171),line(l,180,rr,180,'dim'),txt(cx,165,lt,'label','middle')])
        for value,radius,xx in [(dt,r,l-36),(it,i,rr+36)]:
            xx0=l if xx<l else rr
            out.extend([line(xx0,y-radius,xx,y-radius),line(xx0,y+radius,xx,y+radius),line(xx,y-radius,xx,y+radius,'dim')])
            px=xx-8 if xx<l else xx+22
            out.append(f'<text class="label" transform="translate({px} {y}) rotate(-90)" text-anchor="middle">{value}</text>')
        q=x+429
        out.extend([f'<circle cx="{q}" cy="{y}" r="{r*.76}" class="part"/><circle cx="{q}" cy="{y}" r="{i*.76}" fill="white" stroke="#243b48" stroke-width="2"/>',line(q-106,y,q+106,y,'axis'),line(q,y-108,q,y+108,'axis'),txt(cx,496,'축 단면','note','middle'),txt(q,496,'끝면','note','middle'),txt(x+25,549,'내륜 폭보다 짧게 가공합니다.' if key=='A' else '접촉면이 실드에 닿지 않게 합니다.','h2')])
    for j,t in enumerate(['가공 전  ·  실물 625ZZ와 M3 볼트를 함께 전달하고, 치수와 공차의 제작 가능 여부를 확인하세요.',
        'A  ·  내륜에 손으로 들어가는지 확인하세요. 내륜 폭보다 0.05–0.15 짧아야 볼트가 내륜을 잡습니다.',
        'B  ·  평행한 양 끝면이 내륜과 하우징을 받칩니다. 와셔 외경 7도 실드에 닿으면 조립을 중단하세요.',
        '검사  ·  끝면 평행도 0.02 이내, 외경 기준 내경 흔들림 0.05 이내를 목표로 합니다. 날카로운 버만 제거하세요.',
        '발주 전 검토용 공차입니다. 조립 후 손으로 돌려 걸림과 축방향 유격을 확인하세요. 그림은 실척이 아닙니다.']):
        out.append(txt(44,631+45*j,t,'h2' if j==0 else 'note'))
    (D/'Turned.svg').write_text(''.join(out)+'</svg>','utf8')
if __name__=='__main__':sheet()
