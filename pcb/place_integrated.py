"""Apply the MG125-J placement to a synchronized EasyEDA work copy, without routing."""
from integrate import ROOT,OUT,OLD,MM,read,write,get,attr,collect,docid,rec,tick,update,uid,stamp
from layout import parts,bodies,verify
from board_dxf import board,keepouts,neck
import sys,math,shutil,json,zipfile
from shapely.geometry import box,Point,LineString
from shapely.strtree import STRtree

check=verify()
if check:raise ValueError(check)
allowed=board.buffer(-.48).difference(neck)
obs=[*bodies.values(),*(Point(x,y).buffer(rad) for x,y,rad in keepouts)]
tree=STRtree(obs)
labels=[];lines=[];taken=[]
def rectangle(s,x,y,h,a):
    w,h1=(.815*len(s)+.1)*h+.12,1.18*h+.1
    if a%180:w,h1=h1,w
    return box(x-w/2,y-h1/2,x+w/2,y+h1/2)
def ok(b):
    if not allowed.covers(b) or tree.query(b,predicate='intersects').size:return False
    return not any(o.intersects(b) for o in taken)
def put(text,x,y,h,role='legend',ref=None,pin=None,a=0):
    x=round(x,3);y=round(y,3)
    b=rectangle(text,x,y,h,a)
    if not ok(b):
        print('Collision',ref,text,x,y,[k for k,s in bodies.items() if s.intersects(b)],[l['text'] for o,l in zip(taken,labels) if o.intersects(b)])
        return False
    labels.append(dict(text=text,x=x,y=y,h=h,role=role,ref=ref,pin=pin,a=a))
    taken.append(b.buffer(.105))
    return True
def group(r,s,x,y,h=.92):
    return put(r+' '+s,x,y,h,'group',r)
def pin(r,n,s,x,y,h=.9,a=0):
    return put(str(n)+' '+s,x,y,h,'pin',r,n,a)
leg=['FL','FR','RL','RR']
motors=['HAA','HFE','KFE']
import direct_schematic
for i,q in enumerate(direct_schematic.servos):
    r=q['ref'];p=parts[r];left=p['a']==90
    group(r,p['value'],11.45 if left else 78.55,p['y']+(6.13 if i in (0,3) else -6.13),.87)
    for j,name in enumerate(['GND','+6V','PWM','FB']):
        pin(r,j+1,name,10.22 if left else 79.78,p['y']+(2.5*j-3.75)*(1 if left else -1),.85)
for i,name in [(9,'XIAO'),(12,'OLED L'),(13,'OLED R'),(14,'TOF L'),(15,'TOF C'),(16,'TOF R')]:
    r=f'J{i}';p=parts[r];x,y=p['x'],p['y']
    group(r,name,x,1.25 if y<10 else 13.03,.92)
    signals=['5V','GND','TX1','RX1','SDA','SCL'] if i==9 else (
        ['GND','3V3','SCL','SDA'] if i<14 else ['3V3','GND','SCL','SDA','NC','NC'])
    for j,s in enumerate(signals):
        pin(r,j+1,s,x+1.25*(len(signals)-1-2*j),y+(5.14 if i in (12,13) else 5.55),.78 if i in (12,13) else .86,90)
group('J11','STDC14',65,25.95,.97)
for i,s in enumerate(['NC','NC','3V3','SWDIO','GND','SWCLK','GND','SWO','NC','NC','NC','NRST','RX2','TX2']):
    pin('J11',i+1,s,58 if i%2==0 else 72,32-3.81+1.27*(i//2),.78)
group('J20','3S IN',73.6,146.1,.98)
pin('J20',1,'+VB',75.95,149.10,.91)
pin('J20',2,'GND',70.5,141.9,.91)
# The open shunt leaves BOOT0 low. Keep the mode legend visible with the cap fitted.
group('JP1','BOOT0',19.7,46.9,1.0)
pin('JP1',1,'BOOT0',23.70,50.13,.80)
pin('JP1',2,'3V3',23.04,52.67,.80)
put('OPEN: RUN',19.7,56.02,1.0,'legend','JP1')
put('SHORT: BOOT',19.7,57.97,1.0,'legend','JP1')
put('ROBOTDOG',45,115,1.2,'title')
put('J V0.9.1 4L',45,117.5,.9,'title')
put('FRONT',25.2,2,.85)
put('RESET',20.2,60.65,.91)
put('5V',18,81.5,.97)
put('HAA  ABDUCTION',70.45,85.25,.92)
put('HFE  HIP FLEX',70.45,87.6,.92)
put('KFE  KNEE FLEX',70.45,89.95,.92)
put('12 AXIS  /  3S',45,120,.8)
put('3S FUSED INPUT',45,148,.95)
if len([l for l in labels if l['role']=='group'])!=21 or len([l for l in labels if l['role']=='pin'])!=98:
    raise ValueError('Check connector silk')
# Signal abbreviations on each connector can be read without the HTML viewer.
# Reserve both edges of every connector before fitting nearby component IDs.
def reference(r):
    p=parts[r];x,y=p['x'],p['y']
    l,t,u,b=bodies[r].bounds
    for h in ([.96,.85] if r[0]=='U' else [.8,.74]):
        w=(.815*len(r)+.1)*h+.12
        options=[(x,t-.86,0),(x,b+.86,0),(l-w/2-.24,y,0),(u+w/2+.24,y,0),
                 (l-.85,y,90),(u+.85,y,90),(x,t-w/2-.25,90),(x,b+w/2+.25,90)]
        for offset in (.65,-.65,1.25,-1.25,1.85,-1.85):
            options.extend([(x+offset,t-.86,0),(x+offset,b+.86,0),(l-.85,y+offset,90),(u+.85,y+offset,90)])
        for a,c,angle in options:
            if ok(rectangle(r,a,c,h,angle)):
                return put(r,a,c,h,'ref',r,a=angle)
    return False
hidden=[]
for r in sorted(parts,key=lambda x:(x[0] not in 'UQDFYL',x[0]!='U',len(x),x)):
    if r[0]=='J':continue
    if not reference(r):hidden.append(r)
print(len(labels),'silk labels. Reference IDs hidden in dense areas:',len(hidden),hidden)
def export(target,src):
    dest=ROOT/'automation'/target
    base=dest/'RobotDog_Main'
    shutil.copytree(ROOT/'automation'/src/'RobotDog_Main',base)
    f=base/'pcb/PCB1.epcb2'
    docs=read(f);d=docs[-1]
    refs={v['parentId']:v['value'] for h,v in collect(d,'ATTR') if v.get('key')=='Designator'}
    assert set(refs.values())==set(parts) and len(refs)==len(parts)
    for h,v in collect(d,'COMPONENT'):
        part=parts[refs[h['id']]]
        v.update(x=round(part['x']/MM,5),y=round(-part['y']/MM,5),angle=part['a'],layerId=1)
    seen={l['ref']:l for l in labels if l['role'] in ('ref','group')}
    for h,v in collect(d,'ATTR'):
        if v['key']!='Designator':continue
        ref=v['value'];l=seen.get(ref,parts[ref])
        v.update(x=l['x']/MM,y=-l['y']/MM,angle=l.get('a',0),layerId=3,origin='CENTER_MIDDLE',fontFamily='default',
                 fontSize=l.get('h',.8)/MM if ref in seen else .8/MM,strokeWidth=.135/MM,
                 keyVisible=False,valueVisible=l.get('role')=='ref',mirror=False,locked=False)
    with zipfile.ZipFile(OLD/'RobotDog_Main_EasyEDA_Pro.zip') as z:
        orig=dest/'silk-template.epcb2';orig.write_bytes(z.read('RobotDog_Main/pcb/PCB1.epcb2'))
    led=get(read(orig)[-1],'STRING')
    for i,l in enumerate(labels):
        if l['role']=='ref':continue
        s=dict(led,text=l['text'],x=l['x']/MM,y=-l['y']/MM,angle=l['a'],fontSize=l['h']/MM,
               strokeWidth=(.135 if l['h']<.9 else .15)/MM,layerId=3,locked=False,zIndex=900+i)
        d.append(rec('STRING',uid('text'+str(i)),s))
    update(d);tick(d);write(f,docs)
    project=base/'RobotDog_Main.eprj3'
    meta=json.loads(project.read_text(encoding='utf8'))
    meta['profile']['pcbs'][docid(d)].update(version=str(stamp),updateTime=stamp)
    project.write_bytes(json.dumps(meta,ensure_ascii=False,indent=2).encode())
    (OUT/'silk.json').write_bytes(json.dumps(dict(labels=labels,lines=lines,hidden_refs=hidden),indent=2).encode())
if __name__=='__main__' and len(sys.argv)==3:export(sys.argv[2],sys.argv[1])
