"""Build a new EasyEDA Pro work copy from the archived unrouted v0.6 project."""
from pathlib import Path
from copy import deepcopy as copy
from collections import defaultdict
import math,hashlib,time,re,json,zipfile,csv,sys
import head_block
ROOT=Path(__file__).resolve().parent
OLD=ROOT/'old/v0.6-90x75'
OUT=ROOT/'exports/pcb'
MM=.0254
stamp=int(time.time()*1000)
def uid(name):
    return hashlib.sha256(('robotdog-J-'+name).encode()).hexdigest()[:16]
def dump(v):
    return json.dumps(v,ensure_ascii=False,separators=(',',':'))
def read(p):
    docs=[]
    for line in p.read_text(encoding='utf8').splitlines():
        if not line:continue
        h,d=line.split('||',1)
        h=json.loads(h)
        if h['type']=='DOCHEAD':docs.append([])
        docs[-1].append([h,json.loads(d.rstrip('|')) if d.rstrip('|') else None])
    return docs
def write(p,docs):
    lines=[]
    for doc in docs:
        for h,d in doc:lines.append(dump(h)+'||'+(dump(d) if d is not None else ''))
    p.write_bytes('|\n'.join(lines).encode())
def rec(kind,ident,d):
    return [dict(type=kind,id=ident),d]
def tick(doc):
    for i,(h,d) in enumerate(doc):h['ticket']=i+1
    return doc
def get(doc,kind,field=None,value=None):
    return next(d for h,d in doc if h['type']==kind and d and (not field or d.get(field)==value))
def attr(doc,key):return get(doc,'ATTR','key',key)
def docid(doc):return doc[0][1]['uuid']
def title(doc):return doc[1][1]['title']
def update(doc):
    doc[0][1].update(version=str(stamp),updateTime=stamp)
def prototype(doc,name,kind):
    d=copy(doc[:2])
    d[0][1]['uuid']=uid(kind+name)
    update(d)
    d[1][1]=dict(title=name,source='',tags=[],description='RobotDog MG125-J · local library')
    return d
def geometry(pkg,ref):
    if pkg=='TSSOP24':
        return [(i+1,-2.9 if i<12 else 2.9,((i if i<12 else 23-i)-5.5)*.65,1.5,.35) for i in range(24)]
    if pkg in ('SOT23-5','SOT23-6','SOT23'):
        ns={'SOT23-5':[1,2,3,4,0,5],'SOT23-6':[1,2,3,4,5,6],'SOT23':[1,0,2,0,3,0]}[pkg]
        return [(n,(i-1 if i<3 else 4-i)*.95,1.25 if i<3 else -1.25,.6,1.1) for i,n in enumerate(ns) if n]
    if pkg.startswith('RPA'):return power.rpa_pads
    if pkg.startswith('TDSON'):return power.tdson_pads
    if pkg=='POWER2':
        # Large solder-through lands for lateral pigtails. No upright battery plug.
        return [(1,-3,0,4.9,5.1),(2,3,0,4.9,5.1)]
    if pkg.startswith('XAL'):
        w=1.58 if ref=='L5' else 1.78
        return [(i+1,sign*(1.47+w/2),0,w,6.5) for i,sign in enumerate((-1,1))]
    x,w,h={'C1210':(1.5,1.55,2.75),'R2512':(3.05,1.65,3.55),
        'F2410':(2.455,1.96,3.15),'SOD123':(1.65,1.05,1.25),'SMA':(2.05,1.55,1.95),
        'C0805':(1,1.05,1.5),'R0805':(1,1.05,1.5),'C1206':(1.5,1.35,1.9),
        'SOD323':(1.12,.75,.85)}[pkg]
    return [(1,-x,0,w,h),(2,x,0,w,h)]
def footprint(part):
    pkg,ref=part['pkg'],part['ref']
    existing={'R0603':'R0603','C0603':'C0603','5267-04A':'CONN-TH_22035045','5267-06A':'CONN-TH_6P-P2.50_22035065'}
    if pkg in existing:return libs['FOOTPRINT'][existing[pkg]]
    name='RD_'+pkg+('_10uH' if ref=='L5' and pkg.startswith('XAL') else '')
    doc=prototype(src[13],name,'foot')
    doc.extend(copy([(h,d) for h,d in src[13] if h['type'] in ('LAYER','ACTIVE_LAYER','CANVAS')]))
    pins=geometry(pkg,ref)
    xlim=ylim=0
    for num,x,y,w,h in pins:
        p=copy(get(src[13],'PAD'))
        p.update(centerX=round(x/MM,5),centerY=round(-y/MM,5),padOffsetX=0,padOffsetY=0,num=str(num),
                 zIndex=num,relativeAngle=0,defaultPad=dict(padType='RECT',width=round(w/MM,5),height=round(h/MM,5),radius=0))
        if pkg=='POWER2':
            p.update(layerId=12,hole=dict(holeType='ROUND',width=2.6/MM,height=2.6/MM,cornerRadius=0),plated=True)
        if pkg.startswith('RPA') and num==8 and hasattr(power,'rpa8_polygon'):
            pts=power.rpa8_polygon
            path=[pts[0][0]/MM,-pts[0][1]/MM,'L']
            for px,py in list(pts[1:])+[pts[0]]:path.extend([px/MM,-py/MM])
            p['defaultPad']=dict(padType='POLYGON',path=path)
        doc.append(rec('PAD',f'e{num}',p))
        xlim=max(xlim,abs(x)+w*.5);ylim=max(ylim,abs(y)+h*.5)
    u,v=(xlim+.23)/MM,(ylim+.23)/MM
    for i,path in enumerate(([-u,-v,'L',u,-v,u,v,-u,v,-u,-v],[-u+12,v,'L',-u,v,-u,v-12])):
        poly=copy(get(src[13],'POLY'))
        poly.update(layerId=48 if i==0 else 3,path=path,width=5,zIndex=51+i)
        doc.append(rec('POLY',f'e{51+i}',poly))
    for i,(key,value) in enumerate([('Footprint',name),('Designator',ref[0]+'?')]):
        doc.append(rec('ATTR',f'e{60+i}',dict(copy(attr(src[13],key)),value=value,zIndex=60+i)))
    return tick(doc)
def symbol(part):
    pkg=part['pkg']
    if pkg in ('R0603','R2512','R0805'):return src[1]
    if pkg.startswith('C') and len(part['nets'])==2:return src[2]
    size=len(part['nets'])
    name='RD_'+re.sub('[^a-zA-Z0-9_-]','_',part['mpn'])+'_'+str(size)
    t=src[10]
    doc=prototype(t,name,'symbol')
    doc[1][1]['docType']=2
    pid=name+'.1'
    doc.append(copy(t[2]))
    doc.append(rec('PART',pid,dict(title=pid,BBOX=[-65,-size*15,25,15])))
    for i,key in enumerate(['Symbol','Designator']):
        doc.append(rec('ATTR',f'e{i+1}',dict(copy(attr(t,key)),partId=pid,value=name if i==0 else part['ref'][0]+'?')))
    doc.append(rec('RECT','e3',dict(copy(get(t,'RECT')),partId=pid,dotX1=-55,dotY1=12,dotX2=25,dotY2=-size*15+3)))
    pnames=part.get('pins') or {
        'TSSOP24':'A0 A1 RESET_N SD0 SC0 SD1 SC1 SD2 SC2 SD3 SC3 GND SD4 SC4 SD5 SC5 SD6 SC6 SD7 SC7 A2 SCL SDA VCC',
        'RPA10':'EN FB AGND PG SS SW BOOT VIN PGND MODE','SOD123':'K A','SMA':'K A',
        'POWER2':'POS NEG','TDSON8':'S S S G D D D D D_EP',
    }.get(pkg,'').split()
    for name0,pins in [('LM74700','VCAP GND EN CATHODE GATE ANODE'),('TPS3700','OUTA GND INA+ INB- VDD OUTB'),
                       ('INA180','OUT GND IN+ IN- VS'),('TLV9001','OUT V- IN+ IN- V+')]:
        if part['mpn'].startswith(name0):pnames=pins.split()
    if part['mpn'].startswith('AP2112'):pnames=['IN','GND','EN','NC','OUT']
    if part['mpn'].startswith('TPS54302'):pnames=['GND','SW','VIN','FB','EN','BOOT']
    for i in range(size):
        num=4*i+5;pid0=f'e{num}';y=-i*15
        doc.append(rec('PIN',pid0,dict(copy(get(t,'PIN')),partId=pid,x=-65,y=y,zIndex=num)))
        for j,key in enumerate(['Pin Name','Pin Number','Pin Type'],1):
            value=[pnames[i] if len(pnames)==size else str(i+1),str(i+1),'Undefined'][j-1]
            d=dict(copy(attr(t,key)),parentId=pid0,partId=pid,x=[-49,-56,-65][j-1],y=y+[-4,1,0][j-1],
                   value=value,fontSize=8,zIndex=num+j)
            doc.append(rec('ATTR',f'e{num+j}',d))
    return tick(doc)
def make_lib(part):
    sym=symbol(part);fp=footprint(part)
    name=part['mpn']
    dev=prototype(src[27],name,'device'+part['pkg'])
    def link(d):return dump(dict(name=title(d),uuid=docid(d),source=''))
    value=part['mpn'] if part['ref'].startswith('J') else part['value']
    dev[1][1]['attributes']={'Symbol':docid(sym),'Footprint':docid(fp),'Name':value,
        'Designator':part['ref'][0]+'?','Manufacturer Part':name,'Supplier Footprint':part['pkg'],
        'Add into BOM':'yes','Convert to PCB':'yes','Value':value,
        'SymbolName':link(sym),'FootprintName':link(fp)}
    return sym,fp,tick(dev)
def collect(doc,kind):return [(h,d) for h,d in doc if h['type']==kind and d]
def template(page,n,total):
    for h,d in collect(page,'ATTR'):
        if d.get('key') in ('@Page Count','@Page No','@Page Name','Version'):
            d['value']={'@Page Count':str(total),'@Page No':str(n),'@Page Name':f'P{n}','Version':'v0.7'}[d['key']]
    update(page)
def page_block(n,name,groups,total):
    base=src[-1]
    fid=base[2][0]['id']
    docs={docid(d):d for d in (src[0],src[17])}
    page=copy(base[:3]+[a for a in base if a[1] and a[1].get('parentId')==fid])
    page[0][1]['uuid']=uid(name);page[1][1].update(title=name,zIndex=n)
    template(page,n,total)
    def add(kind,d):
        key=uid(name+kind+str(len(page)))
        page.append(rec(kind,key,d))
        return key
    def note(x,y,s,size=13,clr='#1b3554'):
        add('TEXT',dict(copy(get(base,'TEXT')),x=x,y=y,value=s,fontSize=size,color=clr,zIndex=len(page)))
    note(70,1100,f'{n:02d}   '+name[3:].replace('_',' ').upper(),23)
    note(70,1070,'ROBOTDOG   /   INTEGRATED   /   3S INPUT     •     NAMED NETS CONNECT ACROSS SHEETS',11,'#346267')
    def place(p,x,y):
        sym,fp,dev=make_lib(p)
        for doc in (sym,fp,dev):docs[docid(doc)]=doc
        cid=add('COMPONENT',dict(copy(get(base,'COMPONENT','partId','22035065.1')),
                 partId=title(sym)+'.1',x=x,y=y,zIndex=len(page)))
        for key,value in [('Symbol',docid(sym)),('Device',docid(dev)),('Unique ID',uid(p['ref'])),('Designator',p['ref'])]:
            a=dict(copy(attr(base,'Designator')),parentId=cid,key=key,value=value,
                   x=x-18 if key=='Designator' else None,y=y+20 if key=='Designator' else None,
                   valueVisible=(key=='Designator'),zIndex=len(page),fontSize=11)
            add('ATTR',a)
        note(x+17,y+20,p['value'][:23],10,'#16615e')
        numbers={d['parentId']:int(d['value']) for h,d in collect(sym,'ATTR') if d['key']=='Pin Number'}
        for h,pin in collect(sym,'PIN'):
            net=p['nets'][numbers[h['id']]-1]
            px=x+pin['x'];py=y+pin['y']
            if not net:
                add('ATTR',dict(copy(attr(base,'NO_CONNECT')),parentId=cid+'-'+h['id'],x=px,y=py,zIndex=len(page)))
                continue
            end=px+(115 if pin['rotation']==180 else -115)
            wire=add('WIRE',dict(groupId='',locked=False,zIndex=len(page)))
            add('LINE',dict(copy(get(base,'LINE')),startX=px,endX=end,startY=py,endY=py,lineGroup=wire))
            add('ATTR',dict(copy(attr(base,'NET')),parentId=wire,value=net,x=(px+end)/2,y=py+1,
                 fontSize=8,align='CENTER_BOTTOM',valueVisible=True,zIndex=len(page)))
    for j,(section,parts) in enumerate(groups):
        top=1020-j*(880//len(groups))
        note(70,top,section.replace('_',' '),15,'#225667')
        heights=[top-60]*5
        for p in sorted(parts,key=lambda v:-len(v['nets'])):
            col=heights.index(max(heights))
            x=235+305*col
            y=heights[col]
            place(p,x,y)
            heights[col]-=max(80,60+len(p['nets'])*15) if p['ref'][0] not in 'RC' else 75
        if min(heights)<85:raise ValueError((section,heights))
    guidance={
        5:['J9   XIAO ESP32S3 Sense    /    1 VIN via D2    2 GND    3 D7 (RX)    4 D6 (TX)    5 D4 (SDA)    6 D5 (SCL)',
           'TCA9548A at 0x70    /    Select a single channel.  CH0-1 OLED L/R, CH2-4 ToF L/C/R.  Leave CH5-7 disabled.',
           'ToF harnesses use 3.3 V carriers with local XSHUT pull-ups.  Pins 5 and 6 are open.  Verify actual cable order.'],
        6:['J20 requires an external protected 3S pack, a fuse and a manual disconnect. BUCK_EN restarts automatically.'],
        7:['U25 supplies LOGIC_5V to U2, U11, U22 and the D2 camera branch.  Keep the three 3.3 V rails separate.',
           'Measure 5 V startup, USB reverse feed and camera burst load before plugging in the head harness.'],
        8:['J21 / J22   Left and right front motor power. Keep both outputs independent. All PG signals share R27.'],
        9:['J23 / J24   Left and right rear motor power. Keep both outputs independent. Confirm heat rise under load.']}
    for i,s in enumerate(guidance[n]):note(70,175+30*(len(guidance[n])-i),s,11,'#205762')
    return sorted(docs.values(),key=lambda d:['SYMBOL','FOOTPRINT','DEVICE'].index(d[0][1]['docType']))+[tick(page)]

def reshape(d):
    from board_dxf import vertices,holes
    oldpad=get(d,'PAD')
    outline=get(d,'POLY','layerId',11)
    path=[vertices[0][0]/MM,-vertices[0][1]/MM]
    for i,(x,y,bulge) in enumerate(vertices):
        X,Y,_=vertices[(i+1)%len(vertices)]
        path.extend(['ARC',-90] if bulge else ['L'])
        path.extend([X/MM,-Y/MM])
    outline.update(path=path)
    out=[]
    for h,b in d:
        if h['type'] in ('PAD','STRING') or (h['type']=='POLY' and b and b['layerId']==3):continue
        out.append((h,b))
    for i,(x,y,diam) in enumerate(holes):
        name=f'H{i+1}'
        p=dict(copy(oldpad),num=name,centerX=x/MM,centerY=-y/MM)
        for key in ('hole','defaultPad'):p[key].update(width=diam/MM,height=diam/MM)
        out.append(rec('PAD',uid('NPTH'+name),p))
    update(out)
    return tick(out)
def base_project(target,head_only=False):
    global src,libs,power
    if not head_only:import power_block as power
    with zipfile.ZipFile(OLD/'RobotDog_Main_EasyEDA_Pro.zip') as z:z.extractall(target)
    b=target/'RobotDog_Main'
    pg=b/'sch/Main';proj=b/'RobotDog_Main.eprj3';board=b/'pcb/PCB1.epcb2'
    meta=json.loads(proj.read_text(encoding='utf8'))
    pages=meta['profile']['sheets']
    src=read(pg/'04_IMU_Interfaces.esch2')
    pcb=read(board)
    libs=defaultdict(dict)
    for doc in pcb[:-1]:libs[doc[0][1]['docType']][title(doc)]=doc
    groups=defaultdict(list)
    for part in head_block.parts+([] if head_only else power.parts):
        groups[part['section']].append(part)
    new=[('05_Head_Interface',['HEAD'])]
    if not head_only:
        new.extend([('06_Battery_Protection',['INPUT','SENSE']),('07_Logic_Supply',['LOGIC']),
                    ('08_Front_Servo_Power',['FL','FR']),('09_Rear_Servo_Power',['RL','RR'])])
    total=4+len(new)
    for i,path in enumerate(sorted(pg.glob('*.esch2')),1):
        docs=read(path);d=docs[-1]
        if i==4:
            remove={e['parentId'] for h,e in collect(d,'ATTR') if e['key']=='Designator' and e['value'] in ('J9','J10')}
            remove.update(e['lineGroup'] for h,e in collect(d,'LINE') if e['startX']>=1200 and e['startY']>=600)
            def keep(h,e):
                if not e:return True
                if h.get('id') in remove or e.get('lineGroup') in remove or e.get('parentId','').split('-')[0] in remove:return False
                return not (h['type']=='TEXT' and e['x']>1090 and e['y']>=530)
            d=[(h,e) for h,e in d if keep(h,e)]
            for n,s in enumerate(['05   XIAO  /  OLED  /  ToF','06   3S input and ADC monitoring','07   Logic 5 V','08   Front leg converters','09   Rear leg converters']):
                d.append(rec('TEXT',uid(s),dict(copy(get(d,'TEXT')),x=1100,y=975-n*62,value=s,fontSize=16)))
            docs[-1]=tick(d)
        for h,e in collect(d,'TEXT'):
            e['value']=e['value'].replace('Servo power stays on the power board.', 'Separate servo power outputs on sheets 08 and 09.').replace('v0.6','v0.7').replace('J9, J10: Molex 5267','Head ports on sheet 05')
        template(d,i,total)
        pages[docid(d)].update(version=str(stamp),updateTime=stamp)
        write(path,docs)
    for i,(name,sections) in enumerate(new,5):
        docs=page_block(i,name,[(k,groups[k]) for k in sections],total)
        ident=docid(docs[-1])
        pages[ident]=dict(copy(next(iter(pages.values()))),uuid=ident,title=name,zIndex=i)
        write(pg/(name+'.esch2'),docs)
    pcb[-1]=reshape(pcb[-1])
    write(board,pcb)
    meta['profile']['pcbs'][docid(pcb[-1])].update(version=str(stamp),updateTime=stamp)
    proj.write_bytes(json.dumps(meta,ensure_ascii=False,indent=2).encode())
    print(proj,flush=True)
if __name__=='__main__':
    stage=ROOT/'automation'/sys.argv[1]
    stage.mkdir(parents=True,exist_ok=False)
    base_project(stage,'--head' in sys.argv)
