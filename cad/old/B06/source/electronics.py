"""B06 electronics in world mm. +X nose, +Y robot left, board origin at its centre.
Use add_electronics(m) before m.finish(). PnP values are saved alongside the assembly.
PCB masks, solder and contacts are simplified for installation and harness planning.
"""
from cad import read,rect,ring,IV,BK,MET,AL,AU
PCB_GREEN='#155846'
PCB_GHOST='#597483'
PASSIVE='#c29e74'
# key, centre X, centre Y, size X, size Y, bottom Z, half pitches X/Y
BOARDS=[('Main',0,0,75,90,4,32.5,35),('Head',82,0,60,56,4,25,23),('Power',-176,0,60,70,21,25,30)]
J_FUNCTION=['왼쪽 앞 PWM','오른쪽 앞 PWM','왼쪽 뒤 PWM','오른쪽 뒤 PWM','왼쪽 앞 피드백','오른쪽 앞 피드백','왼쪽 뒤 피드백','오른쪽 뒤 피드백','헤드 UART','로직 전원과 감지','SWD 디버그']
IC={'U1':(7.,7.,1.5),'U2':(2.9,1.6,1.15),'U3':(9.7,4.4,1.2),'U4':(15.4,7.5,2.6),'U5':(4.,4.,.95),'Y1':(11.5,4.8,3.7),'SW1':(3.9,3.,1.15)}
def mounts(board):
    tag,x,y,w,h,z,a,b=board
    xs=(-201,-158) if tag=='Power' else (x-a,x+a)
    return [(u,y+j*b) for u in xs for j in (-1,1)]

def add_electronics(m):
    old=(m.group,m.stage);m.group='Base';m.stage=8
    source=read('evidence/electronics-pnp.json')
    assert [tuple(v) for v in source['mounts']]==mounts(BOARDS[0])
    assert abs(source['drill_mm']-3.2)<1e-4
    def part(n,label,col,ex=53):
        m.register(n,label,col,'pcb',(0,0,ex))
        return n
    for board in BOARDS:
        tag,x,y,w,h,z,_,_=board
        plate=part('PCB_'+tag,{'Main':'RobotDog Main · 실제 외곽 및 장착 홀','Head':'헤드 PCB · 가정 외곽 및 홀','Power':'전원 PCB · 가정 외곽 및 홀'}[tag],PCB_GREEN if tag=='Main' else PCB_GHOST,40)
        holes=mounts(board)
        m.shape(plate,'Z',z,z+1.6,rect((x,y),w,h),*[ring(b,1.60) for b in holes])
        for i,b in enumerate(holes,1):
            key=tag+str(i)
            m.tube('W_'+key,'M3 절연 와셔 6×3.2×0.8 · '+key,'washer',IV,'Z',b,z+1.6,z+2.4,3.,1.6,[0,0,63])
            m.screw(key,tag+' 기판 고정','Z',b,z+2.4,-1,8,washer=False,receiver='I_'+key)
    for row in source['components']:
        key=row['ref'];x,y,z=row['xyz'];rot=row['rot'];n='PCB_'+key
        if key[0]=='J':
            # Header mouth points outwards. Local u runs along the header row,
            # local v runs towards its mating plug. Tin comb is one visual indicator.
            count=row['pins'];width=(count-1)*2+5.9
            assert count==int(row['part'][1])
            dx,dy={0:(1,0),90:(0,1),180:(-1,0),270:(0,-1)}[rot]
            def xy(u,v):return x+v*dx-u*dy,y+v*dy+u*dx
            def box(a,b,width):
                return rect(xy(0,(a+b)*.5),b-a if dx else width,width if dx else b-a)
            part(n,key+' · '+J_FUNCTION[int(key[1:])-1]+' · '+str(count)+'P',IV)
            m.shape(n,'Z',z,z+5.5,box(-1.5,4.5,width))
            m.shape(n,'Z',z+.68,z+4.86,box(-.56,4.8,width-1.55),mode='cut')
            # The comb indicates pitch in a single solid. It is not an electrical model.
            pn=part(n+'_Pitch',key+' · 2 mm 단자 위치 표시',MET)
            outline=[xy(1-count-.26,-.56),xy(count-1+.26,-.56)]
            for u in reversed(range(1-count,count,2)):
                outline.extend([xy(u+.26,-.15),xy(u+.26,3.15),xy(u-.26,3.15),xy(u-.26,-.15)])
            del outline[2],outline[-1]
            m.shape(pn,'Z',z+2.05,z+2.55,outline)
        else:
            if key in IC: w,h,t=IC[key]
            else:w,h,t=(1.6,.8,.5 if key[0]=='R' else .8)
            if rot in (0,180):w,h=h,w
            color=MET if key=='Y1' else AL if key=='SW1' else PASSIVE if key.startswith('C') else AU if key=='D1' else BK
            part(n,key+' · '+row['part'],color)
            m.shape(n,'Z',z,z+t,rect((x,y),w,h,1.8 if key=='Y1' else .18 if key in IC else 0))
            if key=='SW1':
                b=part('PCB_Reset','리셋 버튼',BK)
                m.cyl(b,'Z',z+t,z+t+.89,(x,y),1.05)
            if key in ('U1','U3','U4','U5'):
                m.cyl(n,'Z',z+t-.15,z+t+.2,(x+w/2-.58,y+h/2-.58),.285,'cut')
    m.group,m.stage=old
    return m

