"""Create the v0.5 loose EasyEDA project from the archived v0.4, offline only.
Run into a staging directory, never overwrite a live editor session.
All lengths below are mm. Board points use top-view +Y down.
"""
from pathlib import Path
import json, math, re, shutil, time
from hashlib import sha256

ROOT=Path(__file__).resolve().parent
OLD=ROOT/'old/v0.4-JST'
BASE=OLD/'RobotDog_Main'
STAMP=int(time.time()*1000)
CODES={4:'C185198',5:'C293436',6:'C185191'}
def mil(x): return round(x/.0254,5)
def fmt(obj):return json.dumps(obj,ensure_ascii=False,separators=(',',':'))
def load(f):
    docs=[]
    for line in f.read_text(encoding='utf8').splitlines():
        if not line:continue
        head, body=line.split('||',1)
        h=json.loads(head)
        b=json.loads(body.rstrip('|')) if body.rstrip('|') else None
        if h['type']=='DOCHEAD':docs.append([])
        docs[-1].append((h,b))
    return docs
def dump(f,docs):
    f.write_text('|\n'.join(fmt(h)+'||'+(fmt(b) if b is not None else '') for d in docs for h,b in d),encoding='utf8',newline='\n')

EMBEDDED=json.loads((ROOT/'automation/molex-embedded.json').read_text(encoding='utf8'))
def info(n):
    docs=EMBEDDED[CODES[n]]
    return (docs['DEVICE'][1][1]['title'],docs['FOOTPRINT'][1][1]['title'],
            *(docs[t][0][1]['uuid'] for t in ('DEVICE','SYMBOL','FOOTPRINT')))
def count(ref):
    i=int(ref[1:])
    return 4 if i<=4 else 6 if i in (9,10) else 5
def center(ref):
    i=int(ref[1:])
    if i>8:return {9:(45,3.8,0),10:(45,71.4,180),11:(64,3.8,0)}[i]
    return (4.6 if i%2 else 85.4,{1:16,2:16,3:46,4:46,5:31,6:31,7:61,8:61}[i],90 if i%2 else 270)
def pin(ref,i):
    x,y,a=center(ref)
    dx=(count(ref)+1-2*i)*1.25
    return (x+round(math.cos(math.radians(a)))*dx,y-round(math.sin(math.radians(a)))*dx)

def catalog():
    ids={}; tabs={}; pads={}
    for d in load(BASE/'pcb/PCB1.epcb2'):
        m=re.search(r'S([456])B-PH',d[1][1].get('title',''))
        if not m:continue
        n=int(m[1]);kind=d[0][1]['docType']
        ids[d[0][1]['uuid']]=(kind,n,info(n)[{'DEVICE':2,'SYMBOL':3,'FOOTPRINT':4}[kind]])
        if kind=='SYMBOL':
            tabs[n]={b['parentId'] for t,b in d if b and b.get('key')=='Pin Number' and int(b['value'])>n}
        if kind=='FOOTPRINT':
            pads[n]={t['id'] for t,b in d if t['type']=='PAD' and int(b['num'])<=n}
    assert len(ids)==9
    return ids,tabs,pads
IDS,TABS,PADS=catalog()

SOURCES=json.loads((ROOT/'automation/catalog-source.result.json').read_text(encoding='utf8'))['value']
def records(n,kind):
    for row in SOURCES[CODES[n]][kind].splitlines():
        head,body=row.split('||',1)
        h=json.loads(head)
        h.pop('client',None)
        if h['type']!='DOCHEAD':yield h,json.loads(body.rstrip('|'))
def library(doc):
    kind,n,newid=IDS[doc[0][1]['uuid']]
    mp,fp,*_=info(n)
    doc[:2]=EMBEDDED[CODES[n]][kind]
    if kind=='DEVICE':return doc
    meta=doc[1][1]
    if kind=='FOOTPRINT':
        # Keep the native part name while documenting the locally corrected land pattern.
        meta['description']='RobotDog v0.5 | Molex 52670001-SD | P2.50 mm | finished PTH 0.85 mm'
        doc[0][1].update(version=str(STAMP),updateTime=STAMP)
    if kind=='SYMBOL':
        # Normalize the catalog symbol origin to existing wire end points.
        dx,dy={4:(5,5),5:(0,0),6:(-20,-5)}[n]
        kept=doc[:2]
        for h,b in records(n,'sym'):
            if h['type'] not in ('ELE_PLACEHOLDER','PART'):b['yAxisDirection']='up'
            for field in ['centerX','dotX1','dotX2','x']:
                if b.get(field) is not None:b[field]+=dx
            for field in ['centerY','dotY1','dotY2','y']:
                if b.get(field) is not None:b[field]=dy-b[field]
            if 'BBOX' in b:b['BBOX']=[v+shift for v,shift in zip(b['BBOX'],[dx,dy]*2)]
            kept.append((h,b))
        return kept
    # Molex 52670001-SD, sheet 1: circuit 1 to right, top view, +Y up.
    meta['tags']=['CONN-TH']
    copper={int(p['num']):p for h,p in records(n,'fp') if h['type']=='PAD'}
    kept=[]
    for h,b in doc:
        t=h['type']
        if t in ('ELE_PLACEHOLDER','FILL','POLY','LINE','STRING','REGION','ARC','CIRCLE'):continue
        if t=='ATTR':
            if b['key'] not in ('Footprint','Designator'):continue
            b['value']=fp if b['key']=='Footprint' else 'CN?'
        if t=='PAD':
            i=int(b['num'])
            if i>n:continue
            b=copper[i].copy()
            shape=dict(padType='RECT' if i==1 else 'ELLIPSE',width=mil(1.70),height=mil(1.70))
            if i==1:shape['radius']=0
            b.update(centerX=mil((n+1-2*i)*1.25),centerY=0,padAngle=0,layerId=12,plated=True,defaultPad=shape,
                hole=dict(holeType='ROUND',width=mil(.85),height=mil(.85),cornerRadius=0),padOffsetX=0,padOffsetY=0,relativeAngle=0,
                topSolderExpansion=None,bottomSolderExpansion=None,topPasteExpansion=None,bottomPasteExpansion=None)
        kept.append((h,b))
    half=1.25*(n-1)+2.45
    # Outline and chamfer by pin 1. Thin extra line marks the polarized wall.
    for k,(layer,points) in enumerate([
        (48,[(-half,-3.1),(half,-3.1),(half,1.8),(-half,1.8),(-half,-3.1)]),
        (3,[(-half,-3.1),(half,-3.1),(half,1.05),(half-.75,1.8),(-half,1.8),(-half,-3.1)]),
        (3,[(half-2.65,-1.9),(half-2.25,-1.9),(half-2.45,-1.45),(half-2.65,-1.9)]),
        (3,[(-half+.5,-2.7),(half-.5,-2.7)])]):
        path=[mil(i) for pt in points for i in pt];path.insert(2,'L')
        kept.append((dict(type='POLY',ticket=130+k,id=f'outline{k}'),dict(groupId=0,netName='',layerId=layer,width=mil(.15 if layer==3 else .05),path=path,locked=False,zIndex=130+k,polyType='NORMAL')))
    return kept

def route(rows):
    """Retain critical routing, fan out THT pins, and take PWM03..05 north of J9/J11."""

    maxid=max(h['ticket'] for h,b in rows)
    def line(net,*path,w=.2,layer=1):
        nonlocal maxid
        for a,b in zip(path,path[1:]):
            if math.dist(a,b)<.0001:continue
            maxid+=1
            ID=sha256(f'5267/{net}/{layer}/{a}/{b}'.encode()).hexdigest()[:16]
            rows.append((dict(type='LINE',ticket=maxid,id=ID),dict(partitionId='',groupId=0,netName=net,layerId=layer,
              startX=mil(a[0]),startY=mil(-a[1]),endX=mil(b[0]),endY=mil(-b[1]),width=mil(w),locked=True,zIndex=-1)))
    def remove(h,b):
        if not b:return False
        n=b.get('netName','')
        if h['type']=='VIA' and n=='GND':
            x,y=b['centerX']*.0254,-b['centerY']*.0254
            if 35<x<76 and y<4 or 36<x<54 and y>70 or 38<x<40 and abs(y-69)<.1 or math.dist((x,y),(75,9))<.02:return True
        if h['type']!='LINE' or b['layerId']!=1:return False
        x,y,u,v=[b[k]*s*.0254 for k,s in [('startX',1),('startY',-1),('endX',1),('endY',-1)]]
        if n in ('PWM_03','PWM_04','PWM_05') and min(y,v)<6.1:return True
        if n=='PWM_07' and min(x,u)<6.8:return True
        if n=='PWM_09' and max(x,u)>83:return True
        if n=='LOGIC_5V' and max(y,v)>69 and min(x,u)<41:return True
        if n=='FB_08' and max(x,u)<8.5:return True
        if n=='NRST' and min(x,u)>59.75 and max(y,v)<8.5:return True
        return False
    rows[:]=[(h,b) for h,b in rows if not remove(h,b)]
    for i,(net,pt,end,xl,xr,yt) in enumerate([
         ('PWM_03',(31.3,14.05),(79.3,17),34.6,74,2.10),
         ('PWM_04',(30.55,14.2),(77.9,15),33.9,74.7,1.55),
         ('PWM_05',(29.75,14.35),(76.5,13),33.2,75.4,1.0)]):
        # Diagonal approach from each original pair of anchors.
        yl=pt[1]-(xl-pt[0]);yr=end[1]-(end[0]-xr)
        line(net,pt,(xl,yl),(xl,6-i*.36),(xl+6-i*.36-yt,yt),(xr-6+i*.36+yt,yt),(xr,6-i*.36),(xr,yr),end)
    line('PWM_07',pin('J3',3),(2.9,47.25),(2.1,46.45),(2.1,35.4),(2.75,34.75),(5.8,34.75),(6.7,33.85),(6.85,33.85))
    line('PWM_09',pin('J4',2),(87.1,47.25),(87.9,46.45),(87.9,41.8),(86.95,40.85),(82.15,40.85),(77.1,35.8))
    line('LOGIC_5V',pin('J10',1),(38.75,72.35),(39.7,73.3),(52.25,73.3),(56.05,69.5),(73,69.5),w=1)
    line('FB_08',pin('J7',5),(5.0,66),(6,65))
    line('NRST',pin('J11',5),(59,5.65),(59.8,6.45))
    parts=json.loads((OLD/'automation/pcb/geometry.json').read_text(encoding='utf8'))['parts']
    for part in parts:
        ref=part['ref']
        if not ref.startswith('J'):continue
        for p in part['pads']:
            if not p['net']:continue
            i=int(p['num']); net=p['net']; start=pin(ref,i); end=(p['x']*.0254,-p['y']*.0254)
            if net in ('PWM_07','PWM_09','FB_08','NRST'):continue
            width={'MAIN_3V3':.5 if ref!='J11' else .3,'LOGIC_5V':1,'GND':.4}.get(net,.2)
            x,y=start;u,v=end
            # Center the pitch transition in the free space between the rows.
            if int(ref[1:])<=8:
                dx=math.copysign(abs(v-y),u-x)
                line(net,start,((x+u-dx)/2,y),((x+u+dx)/2,v),end,w=width)
            elif ref=='J10' and i==1:
                line(net,start,(38.75,69.25),(40,68),end,w=1)
            else:
                dy=math.copysign(abs(u-x),v-y)
                line(net,start,(x,(y+v-dy)/2),(u,(y+v+dy)/2),end,w=width)

def main():
    dest=ROOT/'automation/converted/RobotDog_Main'
    if dest.exists():raise SystemExit('Staging directory already exists. Keep or archive it before conversion.')
    shutil.copytree(BASE,dest)
    proj=dest/'RobotDog_Main.eprj3'
    profile=json.loads(proj.read_text(encoding='utf8'))
    for f in [*dest.glob('sch/Main/*.esch2'),dest/'pcb/PCB1.epcb2']:
        docs=load(f)
        for k,d in enumerate(docs):
            if d[0][1]['uuid'] in IDS:docs[k]=library(d)
        docs[-1]=change(docs[-1])
        docs[-1][0][1].update(version=str(STAMP),updateTime=STAMP)
        profile['profile']['pcbs' if f.suffix=='.epcb2' else 'sheets'][docs[-1][0][1]['uuid']].update(version=str(STAMP),updateTime=STAMP)
        dump(f,docs)
        assert not re.search('B-PH-SM4|C265102|C265104|C265405|JST footprint',f.read_text(encoding='utf8'))
        print(f.name,'done')
    proj.write_text(json.dumps(profile,ensure_ascii=False,indent=2),encoding='utf8')

def change(doc):
    refs={b['parentId']:b['value'] for h,b in doc if h['type']=='ATTR' and b and b.get('key')=='Designator' and re.fullmatch('J[0-9]+',b.get('value') or '')}
    board=doc[0][1]['docType']=='PCB'
    kept=[]
    for h,b in doc:
        t=h['type'];i=h.get('id')
        if not b:
            if t in ('VIA','LINE','POURED'):continue
            kept.append((h,b));continue
        if t=='POURED':continue
        if t=='PAD_NET':
            _,cid,num,pid=json.loads(i)
            if cid in refs and int(num)>count(refs[cid]):
                assert not b['padNet']
                continue
        if t=='ATTR':
            parent=b.get('parentId','') or ''
            cid,_,pinid=parent.partition('-')
            if cid in refs:
                n=count(refs[cid])
                if pinid in TABS[n] or b.get('key')=='Supplementary Features':continue
                if b.get('key') in ('Device','Symbol','Footprint') and b.get('value') in IDS:b['value']=IDS[b['value']][2]
                if board and b.get('key')=='Designator':
                    x,y,a=center(refs[cid]);x,y={0:(x,8.3),180:(x+10.6,71.55),90:(9.55,y),270:(80.45,y)}[a]
                    b.update(x=mil(x),y=mil(-y),angle=0)
            if b.get('value')=='v0.3':b['value']='v0.5'
        if t=='COMPONENT' and i in refs:
            ref=refs[i];n=count(ref)
            mp,fp,deviceid,symid,fpid=info(n)
            if board:
                x,y,a=center(ref)
                b.update(x=mil(x),y=mil(-y),angle=a)
                b['attrs']['DeviceName']=fmt({'name':mp,'source':'','uuid':deviceid})
                b['pinSwapInfo']={key:v for key,v in b['pinSwapInfo'].items() if key[len(i):] in PADS[n]}
            else:b['partId']=mp+'.1'
        if t=='TEXT':
            b['value']=b['value'].replace('All PH mounting tabs: NC mechanical pads. Match pin 1 to the board silkscreen.','Molex 5267 / 2.50 mm vertical THT. Match pin 1 to the square pad.').replace('native JST footprint','Molex 5267 footprint')
            for n in CODES:b['value']=b['value'].replace(f'PH{n}',f'5267-0{n}A')
        if t=='STRING':b['text']=b['text'].replace('REV 0.4','REV 0.5')
        kept.append((h,b))
    if board:
        assert len(refs)==11
        route(kept)
    return kept

if __name__=='__main__':main()
