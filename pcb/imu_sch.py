"""Rev 097, sheet 04. Keep existing part/document identifiers for the caller."""
from integrate import collect,rec,uid

names='SDO/SA0 SDx SCx INT1 VDDIO GND GND VDD INT2 OCS_AUX SDO_AUX CS SCL SDA'.split()
nets='GND GND GND IMU_INT MAIN_3V3 GND GND MAIN_3V3 - - - MAIN_3V3 MAIN_I2C_SCL MAIN_I2C_SDA'.split()
pins={f'e{i}':n for n,i in enumerate([5,9,13,17,21,25,29,53,57,61,65,69,73,77],1)}
def dy(n):
    return 15*(4-n if n<=7 else n-11)

def symbol(doc):
    old={h['id']:v['y'] for h,v in collect(doc,'PIN')}
    discard=old.keys()-pins.keys()
    out=[]
    for h,v in doc:
        k=h['type']; i=h.get('id')
        if v is not None:
            if k=='PIN':
                if i in discard:
                    if out[-1][0]['type']=='ELE_PLACEHOLDER': out.pop()
                    continue
                v.update(y=dy(pins[i]))
            elif k=='ATTR':
                p=v['parentId']
                if p in discard: continue
                if p in pins:
                    n=pins[p]
                    if v['y'] is not None: v['y']=round(v['y']+dy(n)-old[p],5)
                    if v['key']=='Pin Name': v['value']=names[n-1]
                    if v['key']=='Pin Number': v['value']=str(n)
        out.append([h,v])
    doc[:]=out
    assert len(collect(doc,'PIN'))==14

def sheet(doc):
    u='b520cf21415ad462'
    c16='a1a07655607db77a'
    remove={'ffa1bf04f9e0b3d1','d006552539ae311e'}
    wires={v['lineGroup'] for h,v in collect(doc,'LINE') if v['startY']>650}
    base=next(v for h,v in collect(doc,'LINE') if v['lineGroup']=='423890fb14ae1ba0')
    label=next(v for h,v in collect(doc,'ATTR') if v['key']=='NET' and v['parentId']=='423890fb14ae1ba0')
    notes={
        1070:'LSM6DSVETR / 3.3 V logic     Head ports on sheet 05     J11 STDC14 / 1.27 mm',
        750:'I2C 0x6A (7-bit). CS high, SA0 low. INT1 to IMU_INT.',
        720:'Check WHO_AM_I (0x0F) and driver on first article.',
        690:'SDx and SCx tied to GND. INT2 and AUX pins 10, 11 left open.',
        660:'C16 and C19, 100 nF each, bypass VDDIO and VDD respectively.',
    }
    out=[]
    for h,v in doc:
        if v is not None:
            k=h['type']; i=h.get('id'); p=v.get('parentId','')
            if k=='COMPONENT':
                if i in remove: continue
                if i==c16: v.update(x=220,y=990,rotation=90)
            elif k=='WIRE' and i in wires: continue
            elif k=='LINE' and v['lineGroup'] in wires: continue
            elif k=='ATTR':
                if p in wires or p in remove: continue
                if v['key']=='NO_CONNECT' and p.startswith(u+'-'):
                    n=pins.get(p.split('-')[-1])
                    if n not in (9,10,11): continue
                    v.update(x=455,y=900+dy(n))
                if p==c16 and v['key'] in ('Designator','Name'):
                    v.update(x=235,y=990 if v['key']=='Designator' else 978,rotation=0)
            elif k=='TEXT' and v['y'] in notes: v['value']=notes[v['y']]
        out.append([h,v])
    z=max(v.get('zIndex',0) or 0 for _,v in out if v)
    def wire(name,x1,y1,x2,y2,net):
        nonlocal z
        i=uid('imu97-wire-'+name)
        z+=2
        out.extend([rec('WIRE',i,dict(groupId='',locked=False,zIndex=z-1)),
                    rec('LINE',uid('imu97-line-'+name),dict(base,lineGroup=i,startX=x1,startY=y1,endX=x2,endY=y2)),
                    rec('ATTR',uid('imu97-label-'+name),dict(label,parentId=i,zIndex=z,value=net,x=(x1+x2)/2,y=(y1+y2)/2+(3 if y1==y2 else 0),valueVisible=y1==y2))])
    for n,net in enumerate(nets,1):
        if net=='-': continue
        x1,x2=(250,345) if n<=7 else (455,550)
        y=900+dy(n)
        wire('U5-'+str(n),x1,y,x2,y,net)
    for c,x in [('C16',220),('C19',740)]:
        wire(c+'-1',x,950,x,970,'GND')
        wire(c+'-2',x,1010,x,1040,'MAIN_3V3')
    doc[:]=out
    assert len([v for _,v in collect(doc,'ATTR') if v['key']=='NO_CONNECT' and v['parentId'].startswith(u+'-')])==3
