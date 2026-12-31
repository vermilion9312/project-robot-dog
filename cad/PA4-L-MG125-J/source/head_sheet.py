"""Rear assembly sheet using orthographic silhouettes from the current F07 job."""
from cad import D, OUT, read
from crosscheck import bodies, CachedMesh
from nose import PLATES, PIN4, PIN6, TOF_PINS, OLED_PINS, TILES, TOF, TOF_BACK

def generate():
    stage=read('evidence/assembly-steps.json')[23]['parts']
    keep={k for k in stage if k.startswith(('PCB_ToF_','PCB_OLED_','PCB_Camera','PCB_CamUSB','F20_','F21_','F07_'))}
    sheets={}
    for raw in bodies(OUT/'frame.json'):
        n=raw['name']
        if n in keep:
            # Project to the YZ plane, looking in the direction of travel.
            m=CachedMesh(raw,'head').real().transform([[0,1,0,0],[0,0,1,0],[1,0,0,0]])
            sheets[n]=m
    assert set(sheets)==keep
    from head_fit import draw
    draw(sheets)
    W,H=1440,1100
    buf=['<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title desc" viewBox="0 0 1440 1100">',
         '<title id="title">PA4-L MG125-J · 헤드 장착도</title>',
         '<desc id="desc">로봇 안쪽에서 전방을 봅니다. 모듈 여섯 개를 먼저 넣고 적색 고정판 세 장을 안쪽에서 체결합니다.</desc>',
         '<style>text{font-family:"Malgun Gothic",sans-serif;fill:#182a39;font-size:21px;font-weight:600}.h{font-size:30px;font-weight:700}.a{fill:#af3528}.w{fill:white}.s{font-size:18px;font-weight:500}</style>',
         '<rect width="1440" height="1100" fill="#faf9f6"/>']
    out=buf.append
    def label(x,y,msg,style='',anchor='start'):
        out(f'<text x="{x}" y="{y}" class="{style}" text-anchor="{anchor}">{msg}</text>')
    def shape(obj,color,stroke,width=.21):
        s=''
        for p in obj.simplify(.045).to_polygons():
            s+='M'+' '.join(f'{u:.2f},{v:.2f}' for u,v in p)+'Z'
        out(f'<path d="{s}" fill-rule="evenodd" fill="{color}" stroke="{stroke}" stroke-width="{width}"/>')
    def dot(u,v,r,fill):
        out(f'<circle cx="{u}" cy="{v}" r="{r}" fill="{fill}"/>')
    label(48,49,'PA4-L   /   MG125-J      +      24', 'a')
    label(1392,49,'기체 안쪽에서 전방을 본 모습      ·      위쪽이 후드 방향', 's','end')
    out('<path d="M48 74H1392M48 564H1392" stroke="#bbc3c5" stroke-width="2"/>')
    for i,cy in enumerate((333,820)):
        label(48,cy-211,('01    여섯 기판을 앞 범퍼에 끼우기','02    세 고정판을 안쪽에서 조이기')[i],'h')
        label(1392,cy-211,('OLED 핀과 USB-C는 위로    /    거리 센서 핀은 아래로','M3×8 볼트 6개    /    숫자는 Optic 가공 번호')[i],'','end')
        out(f'<g transform="translate(720 {cy}) scale(-5.25 -5.25) translate(0 -12)">')
        bow=sheets['F07_Bow']
        shape(bow.project(),'#dfe4e6','#42596b',.38)
        shape(bow.slice(191.2),'#95a5ae','#607887')
        for n,m in sheets.items():
            if n.startswith('PCB_ToF_'):
                shape(m.project(),'#222b32','#0a3747')
                shape(m.slice(TOF_BACK-.25),'#3e4e56','#71808a',.14)
            elif n.startswith('PCB_'):
                shape(m.project(),('#b2c2cb' if n=='PCB_CamUSB' else '#145991' if 'OLED_' in n else '#126d66'),'#0a3747')
        for s in (-1,1):
            for j in PIN4:dot(53*s+j*2.54,OLED_PINS,.64,'#ffcc7b')
        for y,_ in TILES:
            for t in (-10,10):
                dot(y+t,TOF,2.,'#c58e50')
                dot(y+t,TOF,1.50,'#e3e7e6')
                dot(y+t,TOF,1.05,'#637481')
            for j in PIN6:dot(y+j*2.54,TOF_PINS,.64,'#ffcc7b')
        if i:
            for n,s,pp in PLATES:shape(sheets[n].project(),'#c44033','#8e2a1c',.24)
        for n,s,pp in PLATES:
            for u,v in pp:
                dot(u,v,2.85 if i else 1.25,'#182a39')
        out('</g>')
        if not i:
            for y,t in [(53,'OLED L'),(0,'XIAO'),(-53,'OLED R')]:
                label(720-5.25*y,cy-(34 if y else 2),t,'w','middle')
            for y,t in [(63,'L'),(0,'F'),(-63,'R')]:
                label(720-5.25*y,cy+102,'ToF '+t,'w s','middle')
        else:
            for j,(n,s,pp) in enumerate(PLATES):
                for k,(u,v) in enumerate(pp):
                    label(720-5.25*u,cy-5.25*(v-12)+7,str(2*j+k+1),'w','middle')
        label(84,cy-3,'왼쪽','','middle')
        label(84,cy+26,'L','s','middle')
        label(1356,cy-3,'오른쪽','','middle')
        label(1356,cy+26,'R','s','middle')
    for u,msg in [(53,'F20  ·  왼쪽'),(0,'F21  ·  중앙'),(-53,'F20  ·  오른쪽')]:
        label(720-5.25*u,1053,msg,'a','middle')
    out('</svg>')
    (D/'Head-Mount.svg').write_text('\n'.join(buf),'utf8')

if __name__=='__main__':generate()
