"""v0.9 schematic migration: 12 direct four-wire servo ports and one pack inlet.

Build a clean work copy from the last checked project. Refresh the board from
the schematic in EasyEDA Pro before applying placement, silk or routing.
"""
import sys
import shutil
import zipfile
import json
from copy import deepcopy
from integrate import ROOT, MM, stamp, docid, dump, read, write, uid, update, tick, rec, collect, get, attr

SOURCE = ROOT / 'old/v0.8-routed/RobotDog_Main_EasyEDA_Pro.zip'
LEGS = ('FL', 'FR', 'RL', 'RR')
AXES = ('HAA', 'HFE', 'KFE')
servos = []
for i, leg in enumerate(LEGS):
    for j, axis in enumerate(AXES):
        ch = 3*i+j
        servos.append(dict(ref='J'+str(i+1 if j==0 else 30+2*i+j),
            pkg='5267-04A', mpn='22-03-5045', section='SERVO',
            value=f'{leg} {axis}', lcsc='C185198', populate='FIT',
            nets=['GND', f'SERVO_6V_{leg}', f'PWM_{ch:02}', f'SERVO_FB_{ch:02}']))

dividers=[]
for ch in range(12):
    raw,adc=f'SERVO_FB_{ch:02}',f'FB_{ch:02}'
    for ref,value,code,nets in [(140+ch,'56k','5602',[raw,adc]),(152+ch,'47k','4702',[adc,'GND'])]:
        dividers.append(dict(ref=f'R{ref}',value=value,mpn=f'0603WAF{code}T5E',pkg='R0603',
                             section='FEEDBACK',lcsc='',populate='FIT',nets=nets))


def refs(page):
    return {e['value']:e['parentId'] for h,e in collect(page,'ATTR') if e['key']=='Designator'}


def drop(page, removed):
    page[:] = [(h,e) for h,e in page if e is not None and h.get('id') not in removed
               and e.get('lineGroup') not in removed and e.get('parentId','').split('-')[0] not in removed]


def label(page, x, y, text, size=12, color='#205762'):
    data = dict(get(page, 'TEXT'), value=text, x=x, y=y, color=color,
                fontWeight=(size>=14), fontSize=size, zIndex=len(page))
    page.append(rec('TEXT',uid(f"{docid(page)}-{x}-{y}-{text}"),data))


def wire(page, key, net, x, y, end, size=8):
    ident = uid('direct-wire-'+key)
    page.append(rec('WIRE',ident,dict(groupId='',locked=False,zIndex=len(page))))
    page.append(rec('LINE',uid('line'+ident),dict(get(page,'LINE'),
                    startX=x, startY=y, endX=end, endY=y, lineGroup=ident)))
    page.append(rec('ATTR',uid('name'+ident),dict(attr(page,'NET'),parentId=ident,value=net,
                    x=(x+end)/2,y=y+1,align='CENTER_BOTTOM',valueVisible=True,fontSize=size,zIndex=len(page))))


def reposition(page, cid, x, y):
    part = next(e for h,e in collect(page,'COMPONENT') if h['id']==cid)
    for h,e in collect(page,'ATTR'):
        if e.get('parentId')==cid and e.get('x') is not None:
            e.update(x=e['x']+x-part['x'], y=e['y']+y-part['y'])
    part.update(x=x,y=y)


def copy_part(page, src, ref):
    cid=uid('direct-'+ref)
    for h,e in list(page):
        if h.get('id')==src:
            page.append(rec('COMPONENT',cid,dict(deepcopy(e),zIndex=len(page))))
        elif e.get('parentId')==src:
            a=dict(deepcopy(e),parentId=cid,zIndex=len(page))
            if a['key']=='Designator':a['value']=ref
            if a['key']=='Unique ID':a['value']=uid(ref)
            page.append(rec('ATTR',uid(cid+h['id']),a))
    return cid


def motor_page(page):
    ids=refs(page)
    removed={e['lineGroup'] for h,e in collect(page,'LINE') if min(e['startX'],e['endX'])>=700}
    removed.update(h['id'] for h,e in collect(page,'TEXT') if e['x']>=700 or e['y']<350)
    drop(page,removed)
    for h,e in collect(page,'TEXT'):
        if e['y']==1110:e['value']='02  SERVO PWM / MOTOR PORTS'
        if e['y']==1070:e['value']='MG996R with position tap. 12 channels via U3 and 220R resistors.'
    for leg,(x,top) in enumerate([(730,1035),(1180,1035),(730,675),(1180,675)]):
        title=('FRONT LEFT','FRONT RIGHT','REAR LEFT','REAR RIGHT')[leg]
        label(page,x,top,f'{LEGS[leg]}    /    {title}',16)
        for axis in range(3):
            i=3*leg+axis
            connector=servos[i]
            ref=connector['ref']
            cid=ids[ref] if axis==0 else copy_part(page,ids['J1'],ref)
            y=top-75-axis*95
            # The embedded Molex 5267 symbol has pin 3 at its local origin Y.
            reposition(page,cid,x+300,y)
            reposition(page,ids[f'R{11+i}'],x+120,y)
            label(page,x+335,y+24,AXES[axis],12)
            wire(page,ref+'-in',f'PWM_DRV_{i:02}',x,y,x+100)
            for pin,net in enumerate(connector['nets'],1):
                wire(page,f'{ref}-{pin}',net,x+140 if pin==3 else x+160,y+30-10*pin,x+280,7)
    label(page,70,295,'MOLEX 5267-04A    /    1 GND    2 +6 V    3 PWM    4 POSITION',14)
    label(page,70,260,'Each motor uses one keyed 2.50 mm plug. Pin 1 mates to the square pad.')
    label(page,70,225,'Power from sheets 08 and 09. Position feedback to sheet 03.')


def feedback_page(docs):
    page=docs[-1]
    ids=refs(page)
    removed={ids[f'J{i}'] for i in range(5,9)}
    removed.update(e['lineGroup'] for h,e in collect(page,'LINE') if max(e['startX'],e['endX'])<800)
    removed.update(h['id'] for h,e in collect(page,'TEXT') if '5267-05A' in e['value'] or '1 3V3' in e['value'])
    drop(page,removed)
    for h,e in collect(page,'TEXT'):
        if e['y']==1070:e['value']='Pin 4 on sheet 02 provides the raw position voltage. Nominal divider gain = 47 / (56 + 47) = 0.456. Keep all U4 inputs within GND to MAIN_3V3.'
        e['value']=e['value'].replace('settling; discard','settling and discard').replace('GND; use','GND. Use')
    # Keep the same pads, axis-to-channel map and mux pin numbers as before.
    # A divider occupies each path between an external wiper and its mux input.
    symbol=next(d for d in docs if d[0][1]['docType']=='SYMBOL' and d[1][1].get('title')=='0603WAF1001T5E')
    fp=next(d for d in docs if d[1][1].get('title')=='R0603')
    proto=next(d for d in docs if d[0][1]['docType']=='DEVICE' and d[1][1].get('title')=='0603WAF1001T5E')
    def link(lib):return dump(dict(uuid=docid(lib),name=lib[1][1]['title'],source=''))
    by_mpn={}
    for p in dividers:
        mpn=p['mpn']
        if mpn in by_mpn:continue
        dev=deepcopy(proto[:2])
        dev[0][1]['uuid']=uid('device-'+mpn)
        a={'Symbol':docid(symbol),'Footprint':docid(fp),'Name':p['value'],'Value':p['value'],
           'Manufacturer Part':mpn,'Supplier Footprint':'R0603','Designator':'R?','Tolerance':'1%',
           'Add into BOM':'yes','Convert to PCB':'yes','SymbolName':link(symbol),'FootprintName':link(fp)}
        dev[1][1]=dict(title=mpn,tags=['Resistors'],source='',attributes=a)
        update(dev)
        docs.insert(docs.index(proto)+1,tick(dev))
        by_mpn[mpn]=docid(dev)
    for i,leg in enumerate(LEGS):
        x=75+(i%2)*420
        ty=1005-(i//2)*275
        label(page,x,ty,f'{leg}    /    CH {3*i:02} - {3*i+2:02}',15)
        for j in range(3):
            ch=3*i+j
            y=ty-60-75*j
            a,b=dividers[2*ch:2*ch+2]
            label(page,x,y-5,AXES[j],10)
            for part,dx in ((a,175),(b,295)):
                cid=copy_part(page,ids['R24'],part['ref'])
                reposition(page,cid,x+dx,y)
                for h,e in collect(page,'ATTR'):
                    if e['parentId']==cid and e['key']=='Device':e['value']=by_mpn[part['mpn']]
            wire(page,a['ref']+'-raw',a['nets'][0],x+40,y,x+155)
            wire(page,a['ref']+'-adc',a['nets'][1],x+195,y,x+275)
            wire(page,b['ref']+'-gnd',b['nets'][1],x+315,y,x+380)


def power_page(docs, n):
    page=docs[-1]
    ids=refs(page)
    removed={ids['J'+str(21+2*(n-8)+i)] for i in range(2)}
    removed.update(e['lineGroup'] for h,e in collect(page,'LINE')
                   if e['startX']==1085 and e['startY'] in (960,945,520,505))
    removed.update(h['id'] for h,e in collect(page,'TEXT')
                   if e['value'].startswith(('6V ','J21 / J22','J23 / J24')))
    drop(page,removed)
    docs[:]=[d for d in docs if d[1][1].get('title') not in ('WIRE-2','RD_WIRE-2_2','RD_POWER2')]
    for k in range(2):
        i=2*(n-8)+k
        y=960-440*k
        outs=' / '.join(p['ref'] for p in servos[3*i:3*i+3])
        label(page,1020,y+8,f'SERVO_6V_{LEGS[i]}',13)
        label(page,1020,y-18,outs+'   pin 2',11)
    label(page,70,205,'Motor ports on sheet 02. Keep positive outputs independent. All PG signals share R27.',11)


def pack_envelope(fp):
    """Set the mechanical box only. The keyed profile remains on the silk."""
    from pack_connector import HOUSING
    w,b=(round(t/(2*MM),5) for t in HOUSING[:2])
    get(fp,'POLY','layerId',48)['path']=[-w,-b,'L',w,-b,w,b,-w,b,-w,-b]


def refresh_envelope(source,dest):
    """Clone the synchronized project and restore the J20 envelope and model links."""
    base=dest/'RobotDog_Main'
    shutil.copytree(source/'RobotDog_Main',base)
    profile=base/'RobotDog_Main.eprj3'
    meta=json.loads(profile.read_bytes())
    for file,kind in [('pcb/PCB1.epcb2','pcbs'),('sch/Main/06_Battery_Protection.esch2','sheets')]:
        docs=read(base/file)
        fp,=[d for d in docs if d[0][1]['docType']=='FOOTPRINT' and d[1][1]['title']=='RD_XT60PB-M']
        pack_envelope(fp)
        update(fp)
        update(docs[-1])
        write(base/file,docs)
        meta['profile'][kind][docid(docs[-1])].update(version=str(stamp),updateTime=stamp)
    profile.write_bytes(json.dumps(meta,ensure_ascii=False,indent=2).encode())
    from component_models import bind_models
    bind_models(base)
    print(profile)


def battery_page(docs):
    page=docs[-1]
    cid=refs(page)['J20']
    mpn='XT60PB-M'
    sym,fp,dev=[next(d for d in docs if d[1][1].get('title')==title)
                for title in ('RD_WIRE-2_2','RD_POWER2','WIRE-2')]
    for doc,name,kind in [(sym,'RD_'+mpn,'symbol'),(fp,'RD_'+mpn,'foot'),(dev,mpn,'device')]:
        doc[0][1]['uuid']=uid(kind+name)
        doc[1][1].update(title=name,description='AMASS XT60PB-M board-mounted battery input')
        update(doc)
        tick(doc)
    name=sym[1][1]['title']
    pid=name+'.1'
    for h,e in sym:
        if h['type']=='PART':
            h['id']=pid
            e['title']=pid
        if e.get('partId'):e['partId']=pid
    attr(sym,'Symbol')['value']=name
    attr(fp,'Footprint')['value']=fp[1][1]['title']
    def mil(v):return round(v/MM,5)
    for h,e in collect(fp,'PAD'):
        pos=e['num']=='1'
        e.update(centerX=mil(-3.60 if pos else 3.60),centerY=0,
                 defaultPad={'padType':'RECT' if pos else 'ELLIPSE','width':mil(6.25),'height':mil(6.25)})
        if pos:e['defaultPad']['radius']=0
        e['hole'].update(width=mil(4.60),height=mil(4.60))
    w,b=mil(7.65),mil(4.30)
    c=mil(1.45)
    pack_envelope(fp)
    get(fp,'POLY','layerId',3)['path']=[-w+mil(1),b,'L',-w,b,-w,b-mil(1)]
    mark=dict(get(fp,'POLY','layerId',3),zIndex=53,path=[w-c,-b,'L',w,-b+c,w,b-c,w-c,b])
    fp.append(rec('POLY','e53',mark))
    tick(fp)
    def link(lib):return dump(dict(uuid=docid(lib),name=lib[1][1]['title'],source=''))
    attr_dev=dev[1][1]['attributes']
    attr_dev.update(Symbol=docid(sym),Footprint=docid(fp),Name=mpn,Value=mpn,Manufacturer='AMASS',
                    SymbolName=link(sym),FootprintName=link(fp))
    attr_dev['Manufacturer Part']=attr_dev['Supplier Footprint']=mpn
    for h,e in collect(page,'COMPONENT'):
        if h['id']==cid:e['partId']=pid
    for h,e in collect(page,'ATTR'):
        if e['parentId']==cid and e['key']=='Symbol':e['value']=docid(sym)
        if e['parentId']==cid and e['key']=='Device':e['value']=docid(dev)
    for h,e in collect(page,'TEXT'):
        if e['value']=='BAT 3S IN':e['value']='XT60PB-M   3S'


def strip_pcb(docs):
    d=docs[-1]
    ids=refs(d)
    # Retain the control and power placements, mechanical outline, NPTHs and all rules.
    removed={ids['J'+str(j)] for j in (5,6,7,8,20,21,22,23,24)}
    drop(d,removed)
    d[:]=[(h,e) for h,e in d if h['type'] not in ('STRING','VIA','POUR','POURED','LINE','FILL')
          and not (h['type']=='PAD_NET' and json.loads(h['id'])[1] in removed)]
    docs[:]=[doc for doc in docs if doc[1][1].get('title') not in ('RD_POWER2','WIRE-2','RD_WIRE-2_2')]
    update(d)
    tick(d)


def build(folder):
    folder.mkdir(exist_ok=False,parents=True)
    with zipfile.ZipFile(SOURCE) as z:z.extractall(folder)
    base=folder/'RobotDog_Main'
    project=base/'RobotDog_Main.eprj3'
    meta=json.loads(project.read_bytes())
    for n,path in enumerate(sorted((base/'sch/Main').glob('*.esch2')),1):
        docs=read(path)
        page=docs[-1]
        if n==2:motor_page(page)
        elif n==3:feedback_page(docs)
        elif n==6:battery_page(docs)
        elif n in (8,9):power_page(docs,n)
        if n in (2,3):
            if any(e[k]%5 for h,e in collect(page,'LINE') for k in ('startX','startY','endX','endY')):
                raise ValueError('Net endpoint off schematic grid')
            if any(e[k]%5 for h,e in collect(page,'COMPONENT') for k in ('x','y')):
                raise ValueError('Part off schematic grid')
        attr(page,'Version')['value']='v0.9'
        update(page)
        tick(page)
        write(path,docs)
        meta['profile']['sheets'][docid(page)].update(version=str(stamp),updateTime=stamp)
    pcb=base/'pcb/PCB1.epcb2'
    docs=read(pcb)
    strip_pcb(docs)
    write(pcb,docs)
    meta['profile']['pcbs'][docid(docs[-1])].update(version=str(stamp),updateTime=stamp)
    project.write_bytes(json.dumps(meta,ensure_ascii=False,indent=2).encode())
    print(project)


if __name__=='__main__':
    dest=ROOT/'automation'/sys.argv[1]
    if dest.resolve().parent!=(ROOT/'automation').resolve():raise ValueError('Use a fresh work folder')
    if len(sys.argv)==4 and sys.argv[2]=='--from-synced':
        src=ROOT/'automation'/sys.argv[3]
        if src.resolve().parent!=(ROOT/'automation').resolve():raise ValueError('Use a synced work copy')
        refresh_envelope(src,dest)
    else:
        build(dest)
