"""Front elevation of the two selected modules. Not a manufacturing template."""
from cad import D
from nose import EAR, TOF, TOF_BACK, TOF_PINS, PIN4, PIN6, VISOR_Z, OLED_PINS, OLED_GLASS_H, OLED_GLASS_W

def draw(sheets):
    # Keep schematic colors separate from optical material colors used in CAD.
    ink,blue,orange='#162c3e','#006778','#b04324'
    result=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 817" role="img" aria-labelledby="t d">',
        '<title id="t">헤드 모듈 실측 가이드</title><desc id="d">앞에서 본 OLED와 거리 센서의 방향, 제공 치수와 실측할 구멍의 위치를 표시합니다. 두 그림의 축척은 다릅니다.</desc>',
        '<style>text{font-family:"Malgun Gothic",sans-serif;font-weight:600}</style>',
        '<rect width="1400" height="817" fill="#fafaf8"/>']
    add=result.append
    def caption(x,y,s,size=21,color=ink,align='middle'):
        add(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" fill="{color}">{s}</text>')
    def line(x,y,u,v,color=ink,w=1.5):
        add(f'<path d="M{x} {y} L{u} {v}" fill="none" stroke="{color}" stroke-width="{w}"/>')
    def dim(a,b,c,d,s,clr=blue,vertical=False):
        for t in (a,b):
            f=6 if c>d else -6
            if vertical:
                line(d,t,c+f,t,clr)
                line(c-5,t+5,c+5,t-5,clr,2.8)
            else:
                line(t,d,t,c+f,clr)
                line(t-5,c+5,t+5,c-5,clr,2.8)
        if vertical:
            line(c,a,c,b,clr)
            add(f'<g transform="translate({c-13 if c<d else c+29} {(a+b)/2}) rotate(-90)">')
            caption(0,0,s,23,clr)
            add('</g>')
        else:
            line(a,c,b,c,clr)
            caption((a+b)/2,c-10,s,23,clr)
    def ring(x,y,ro,ri):
        for radius,col in [(ro,'#d4ac67'),(ri,'#fafaf8')]:
            add(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{col}"/>')
    def plate(name,s,x,y,cy,color):
        obj=sheets[name]
        y0=(obj.bounding_box()[0]+obj.bounding_box()[3])/2.
        d=''
        for profile in obj.project().simplify(.025).to_polygons():
            d+='M'+' '.join(f'{x+s*(u-y0):.2f},{y-s*(v-cy):.2f}' for u,v in profile)+'Z'
        add(f'<path d="{d}" fill="{color}" stroke="#183444" stroke-width="1.6" fill-rule="evenodd"/>')
    caption(48,57,'헤드 모듈 실측 가이드',32,ink,'start')
    caption(706,54,'사진에 표시된 치수',20,blue)
    caption(970,54,'추정 치수 · 실측 필요',20,orange)
    caption(1352,54,'앞면 기준     /     mm',19,ink,'end')
    line(48,84,1352,84,'#a4b1b9')
    line(665,111,665,774,'#bfcacf')
    caption(334,141,'OLED     /     4핀을 위로',25)
    x,y,k=334.,433.,14.
    w,h=26.5*k,27.7*k
    a,b=x-w/2,x+w/2
    c,d=y-h/2,y+h/2
    dim(a,b,212,c-5,'26.5')
    dim(c,d,a-36,a-5,'27.7',vertical=True)
    plate('PCB_OLED_L',k,x,y,VISOR_Z,'#16578b')
    for j in [-1,1]:
        for t in [-1,1]:ring(x+j*10.5*k,y+t*11.1*k,22.,1.20*k)
    for i,t in enumerate(PIN4):
        u=x+2.54*t*k
        ring(u,y-(OLED_PINS-VISOR_Z)*k,7.7,5.0)
        caption(u,c+47,['GND','VCC','SCL','SDA'][i],12,'white')
    add(f'<rect x="{x-5.35*k}" y="{y+8*k}" width="{10.7*k}" height="{3.98*k}" rx="2" fill="#ba7527"/>')
    add(f'<rect x="{x-4.75*k}" y="{y+8*k}" width="{9.5*k}" height="{3.98*k}" fill="#242830"/>')
    a1=y-OLED_GLASS_H*k/2
    add(f'<rect x="{x-OLED_GLASS_W*k/2}" y="{a1}" width="{OLED_GLASS_W*k}" height="{k*OLED_GLASS_H}" rx="4" fill="#14202c" stroke="#cadde8" stroke-width="1.5"/>')
    add('<path d="M159 304 H506 L159 524Z" fill="#253343"/>')
    add('<path d="M221 412L264 424 M404 424L447 412" fill="none" stroke="#e3f4ff" stroke-width="10" stroke-linecap="round"/>')
    dim(a1,y+OLED_GLASS_H*k/2,b+36,b+5,'19.1',vertical=True)
    caption(334,679,'핀 간격 2.54',21,blue)
    caption(334,723,'하단 홈 13.5 × 2.8   ·   케이블 폭 10.7',20,orange)
    caption(334,762,'모서리 네 구멍은 볼트 없이 가장자리로 지지',18)
    caption(1025,141,'VL53L1X     /     6핀을 아래로',25)
    x,y,k=1025.,422.,20.
    dim(775,1275,212,y-58,'25')
    dim(x-EAR*k,x+EAR*k,280,y-55,'구멍 중심 간격 20',orange)
    dim(y-100,y+100,1323,1194,'10',vertical=True)
    plate('PCB_ToF_F',k,x,y,TOF,'#202832')
    for t in (-1,1):ring(x+EAR*k*t,y,40.,30.)
    for i,t in enumerate(PIN6):
        u=x+t*2.54*k
        ring(u,y+(TOF-TOF_PINS)*k,16.,10.2)
        caption(u,464,['VIN','GND','SCL','SDA','GPIO1','XSHUT'][i],13,'white')
    add('<rect x="976" y="357" width="98" height="50" rx="4" fill="#111820" stroke="#ccd9dc" stroke-width="2"/>')
    add('<circle cx="994" cy="381" r="8" fill="#383e3b"/><circle cx="1054" cy="381" r="5" fill="#383e3b"/>')
    line(1225,457,1225,586,orange)
    line(1225,586,1135,586,orange)
    caption(1124,593,'귀 구멍 Ø3.0',21,orange,'end')
    caption(1025,674,'보드 두께 1.60   ·   뒷면 부품 높이 1.70',20,orange)
    caption(1025,722,'센서 중심은 기판 중심보다 2.0 위',20,orange)
    caption(1025,762,'VL53L0/1XV2 공용 표기이므로 센서 종류는 별도 확인',18)
    add('</svg>')
    (D/'Head-Fit.svg').write_text('\n'.join(result),'utf8')
