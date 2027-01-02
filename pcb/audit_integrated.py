"""Audit a routed MG125-J board against the schematics, DXF and editor checks."""
from collections import Counter
from pathlib import Path
import csv, hashlib, json, math, sys, zipfile
from integrate import ROOT, OLD, OUT, read, get, collect, MM
from board_dxf import vertices, holes, source_sha256
from layout import parts,verify

E=ROOT/'exports'
def check(condition,why):
    if not condition:raise ValueError(why)
def load(path):
    return json.loads(path.read_text(encoding='utf8'))
def save(path,data):
    path.write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode())
def csvwrite(path,rows):
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def mm(x):return round(x*MM,3)
def audit(proj,captures):
    raw=load(captures/'netlist.json')
    n=json.loads(raw['n']) if isinstance(raw['n'],str) else raw['n']
    check(raw['erc']==[],'ERC')
    g=load(captures/'geometry.json')
    layers=g['stackup']['layers']
    copper=[l['layerId'] for l in layers if l['kind']=='copper']
    check(copper==[1,15,16,2] and mm(g['stackup']['totalThickness'])==1.6,'stackup')
    check(len(g['parts'])==len(parts)==len(n['components'])==221,'component count')
    pads={(p['ref'],int(q['num'])):q['net'] for p in g['parts'] for q in p['pads']}
    sch={(c['props']['Designator'],int(k)):v['net'] for c in n['components'].values() for k,v in c['pinInfoMap'].items()}
    pinlist={(ref,i+1):net for ref,p in parts.items() for i,net in enumerate(p['nets'])}
    check(pads==sch==pinlist and len(pads)==692,'Schematic, design list or PCB net mismatch')
    check('R4' not in parts and parts['JP1']['populate']=='FIT' and parts['JP1']['mpn']=='B-2100S02P-A110','BOOT jumper')
    check(pads['JP1',1]==pads['R3',2]==pads['U1',44]=='BOOT0' and pads['JP1',2]=='MAIN_3V3'
          and pads['R3',1]==pads['R5',1]=='GND' and pads['R5',2]==pads['U1',20]=='BOOT1'
          and parts['R3']['value']==parts['R5']['value']=='10kΩ','BOOT straps')
    jumper=next(c['props'] for c in n['components'].values() if c['props']['Designator']=='JP1')
    check(jumper.get('DNP')!='yes' and jumper.get('Add into BOM')!='no','JP1 assembly')
    ports=[]
    for ch in range(12):
        leg,axis=divmod(ch,3)
        ref='J'+str(1+leg if axis==0 else 30+leg*2+axis)
        name=('FL','FR','RL','RR')[leg]
        rail='SERVO_6V_'+name
        raw,div=f'SERVO_FB_{ch:02}',f'FB_{ch:02}'
        check([pads[ref,k] for k in range(1,5)]==['GND',rail,f'PWM_{ch:02}',raw],ref+' servo pinout')
        check(pads['F'+str(leg+1),2]==rail and sum(v==rail for v in pads.values())==4,'Fuse '+name)
        check(pads[f'R{140+ch}',1]==raw and pads[f'R{140+ch}',2]==pads[f'R{152+ch}',1]==div
              and pads[f'R{152+ch}',2]=='GND' and pads['U4',9-ch if ch<8 else 31-ch]==div,'ADC '+div)
        check(parts[ref]['mpn']=='22-03-5045','5267 motor connector')
        ports.append({'ref':ref,'leg':name,'axis':('HAA','HFE','KFE')[axis],'channel':ch})
    check(not set(parts).intersection({f'J{k}' for k in (5,6,7,8,21,22,23,24)}),'Obsolete connectors')
    check(not verify() and list(parts.values())==load(OUT/'parts.json'),'Incorrect placement plan')
    for p in g['parts']:
        r=p['ref'];t=parts[r]
        check(p['layer']==1 and round(p['rotation'])%360==t['a'] and
              math.dist([p['x']*MM,-p['y']*MM],[t['x'],t['y']])<.003,'location '+r)
        if '5267-' in t['pkg']:
            pins=sorted(p['pads'],key=lambda a:int(a['num']))
            for q in pins:
                check(q['layer']==12 and mm(q['hole'][1])==.85 and abs(mm(q['shape'][1])-1.7)<.005,'5267 geometry')
            for a,b in zip(pins,pins[1:]):
                check(abs(math.hypot(a['x']-b['x'],a['y']-b['y'])*MM-2.5)<.004,'5267 pitch')
        if r=='JP1':
            pins=sorted(p['pads'],key=lambda a:int(a['num']))
            check(len(pins)==2 and [q['shape'][0] for q in pins]==['RECT','ELLIPSE'],'JP1 pad shapes')
            for i,q in enumerate(pins):
                check(q['layer']==12 and mm(q['hole'][1])==1.10 and abs(mm(q['shape'][1])-1.80)<.004
                      and abs(mm(q['x'])-19.7)<.004 and abs(-mm(q['y'])-(50.13+2.54*i))<.004,'JP1 through hole')
        if r=='J20':
            check(t['pkg']=='XT60PB-M' and len(p['pads'])==2,'Battery connector')
            for q in p['pads']:
                plus=int(q['num'])==1
                check(q['layer']==12 and mm(q['hole'][1])==4.60 and abs(mm(q['shape'][1])-6.25)<.004
                      and q['net']==('VBAT_RAW' if plus else 'GND') and abs(mm(q['x'])-83.5)<.003
                      and abs(-mm(q['y'])-(149.1 if plus else 141.9))<.003,'XT60 pinout')
        if r in ('U5','L1','L2','L3','L4','L5'):
            item=next(c for c in n['components'].values() if c['props']['Designator']==r)
            check(item['props']['Manufacturer Part']==t['mpn'] and item['props']['Supplier Part' if r=='U5' else 'LCSC Part #']==t['lcsc'],r+' sourcing')
            if r=='U5':
                check(item['pinInfoMap']['12']['name']=='CS' and pads[r,12]=='MAIN_3V3' and
                      pads[r,1]=='GND' and pads[r,4]=='IMU_INT' and pads[r,13]=='MAIN_I2C_SCL' and
                      pads[r,14]=='MAIN_I2C_SDA','I2C straps')
            else:
                dx,w,h=(2.125,2.25,6.30)
                for q in p['pads']:
                    x=t['x']+(-dx if int(q['num'])==1 else dx)
                    check(abs(mm(q['x'])-x)<.004 and abs(mm(q['y'])+t['y'])<.004 and
                          abs(mm(q['shape'][1])-w)<.004 and abs(mm(q['shape'][2])-h)<.004,r+' land dimensions')
        if t['pkg']=='RPA10':
            q=next(q for q in p['pads'] if str(q['num'])=='8')
            check(q['layer']==1 and q['shape'][0]=='POLYGON','VIN fingers')
            import power_block
            path=[v for v in q['shape'][1] if v!='L']
            poly=[(round(x*MM-t['x'],3),round(-y*MM-t['y'],3)) for x,y in zip(path[::2],path[1::2])]
            check(poly[:-1]==power_block.rpa8_polygon and poly[-1]==poly[0],'RPA VIN polygon offsets')
    pcb=proj/'pcb/PCB1.epcb2';docs=read(pcb);d=docs[-1]
    from component_models import check_models
    step=captures/'Board.step'
    models=check_models(proj,docs,parts,load(captures/'models.json'),step if step.is_file() else None)
    active=[(h['type'],v) for h,v in d if v]
    counts=Counter(k for k,v in active)
    check(all(abs(l['thickness']*MM-.035)<.0001 for l in layers if l['kind']=='copper'),'1 oz on all layers')
    check(counts['LINE']>0 and counts['VIA']>0 and counts['FILL']>0,'Missing routing')
    drills=[v for k,v in active if k=='FILL' and v['layerId']==12]
    check(all(v['layerId'] in (1,2) for k,v in active if k in ('LINE','FILL') and v not in drills),'Unexpected inner routing')
    pours={(v['layerId'],v['netName']) for k,v in active if k=='POUR' and not v['keepIsland']}
    check(pours=={(15,'GND'),(16,'VBAT_PROTECTED'),(16,'MAIN_3V3'),(16,'HEAD_3V3'),(1,'GND'),(2,'GND')}
          and counts['POURED']==counts['POUR']==6,'Missing plane or ground pour')
    check({h['id'] for h,v in collect(d,'POUR')}=={json.loads(h['id'])[1] for h,v in collect(d,'POURED')
          if v['pourFill'] and all(o['fill'] and o['path'] for o in v['pourFill'])},'Empty copper')
    check(all(v['ruleContext'][key]['content'][0]['connType']=='DIRECT'
              for h,v in collect(d,'RULE') if '"COPPER"' in h['id'] for key in ('sglPad','mulPad')),'Thermals')
    check(all((not p['hole'] or p['hole'].get('width')==p['hole'].get('height')==0) for doc in docs if doc[0][1]['docType']=='FOOTPRINT'
        for h,p in collect(doc,'PAD') if p['layerId']==1),'SMD hole in native library')
    nh=[(mm(v['centerX']),-mm(v['centerY']),mm(v['hole']['width'])) for k,v in active
        if k=='PAD' and v['layerId']==12 and not v['plated']]
    for drill in drills:
        shape,x,y,r=drill['path']
        check(shape=='CIRCLE' and not drill['netName'] and drill['fillStyle']=='SOLID','NPTH definition')
        nh.append((mm(x),-mm(y),mm(2*r)))
    check(sorted(nh)==sorted(map(tuple,holes)),'NPTH positions')
    outline=[v['path'] for k,v in active if k=='POLY' and v['layerId']==11]
    target=[vertices[0][0],-vertices[0][1]]
    for i,(_,_,curve) in enumerate(vertices):
        x,y,_=vertices[(i+1)%len(vertices)]
        target.extend((['ARC',-90] if curve else ['L'])+[x,-y])
    check(len(outline)==1 and len(outline[0])==len(target) and all(
        a==b if isinstance(b,str) or b==-90 else abs(mm(a)-b)<.002 for a,b in zip(outline[0],target)),'DXF boundary')
    mechanical=load(OUT/'mechanical.json')
    check(mechanical['dxf_sha256']==source_sha256 and mechanical['parts']==len(parts)
          and not mechanical['envelope_errors'] and not mechanical['frame_contacts'],'CAD envelope')
    silk=load((captures if (captures/'silk.json').exists() else OUT)/'silk.json')
    revision=next((l['text'].split()[1][1:] for l in silk['labels'] if l['text'].startswith('J V0.9.')), '0.9.1')
    dfm_revision=revision in ('0.9.2','0.9.3','0.9.4','0.9.5','0.9.6','0.9.7','0.9.8')
    if revision=='0.9.8':
        reg=next(c['props'] for c in n['components'].values() if c['props']['Designator']=='U25')
        p25=next(p for p in g['parts'] if p['ref']=='U25')
        pin1=next(q for q in p25['pads'] if str(q['num'])=='1')
        check(reg.get('LCSC Part #')=='C311983' and reg['Manufacturer Part']=='TPS54302DDCR'
              and p25['rotation']==0 and pin1['net']=='GND' and abs(mm(pin1['x'])-16.45)<.004
              and abs(mm(pin1['y'])+89.75)<.004,'U25 part and pin 1 orientation')
    texts=Counter((v.get('text',v.get('value')),mm(v['x']),-mm(v['y']),v['angle']%360,mm(v['fontSize']))
        for k,v in active if (k=='STRING' or k=='ATTR' and v['key']=='Designator' and v['valueVisible'])
        and v['layerId']==3 and not v['mirror'] and v['origin']=='CENTER_MIDDLE')
    check(texts==Counter((l['text'],l['x'],l['y'],l['a'],l['h']) for l in silk['labels']),'Silk readback')
    labels={(l['ref'],l['pin']):l for l in silk['labels'] if l['role']=='pin'}
    groups={l['ref'] for l in silk['labels'] if l['role']=='group'}
    check(groups=={r for r in parts if r.startswith('J')} and len(groups)==21 and
          set(labels)=={k for k in pads if k[0] in groups} and len(labels)==98,'Connector silk')
    for p in g['parts']:
        if p['ref'] not in groups:continue
        for pad in p['pads']:
            idx=int(pad['num']);l=labels[p['ref'],idx]
            delta=(l['x']-mm(pad['x']) if parts[p['ref']]['a']%180==0 else l['y']+mm(pad['y']))
            if p['ref'] in ('J12','J13') and dfm_revision:
                check(l['text']==str(idx)+['GND','3V3','SCL','SDA'][idx-1],'OLED function')
            else:
                check(l['text'].split()[0]==str(idx),'Pin number '+p['ref'])
            check(abs(delta)<.004,'Pin alignment '+p['ref'])
    check([labels['JP1',i]['text'] for i in (1,2)]==['1 BOOT0','2 3V3']
          and {l['text'] for l in silk['labels'] if l['ref']=='JP1'}==
          {'JP1 BOOT0','1 BOOT0','2 3V3','OPEN: RUN','SHORT: BOOT'},'JP1 legends')
    for port in ports:
        ref=port['ref']
        check([labels[ref,i]['text'] for i in range(1,5)]==['1 GND','2 +6V','3 PWM','4 FB'],'Servo silk')
        check(any(l['text']==' '.join((ref,port['leg'],port['axis'])) for l in silk['labels']),'Motor label '+ref)
    nets=Counter(v for v in pads.values() if v)
    rats=g['ratlines']
    check(not rats['hasMore'] and not rats['items'] and rats['total']==0,'Unrouted connections')
    drc=load(captures/'drc.json')
    check(drc['state']=='passed' and drc['failedItems']==drc['totalCount']==0 and not drc['violations']
          and all(group['count']==0 for group in drc['groups']),'DRC')
    check(len(list((proj/'sch/Main').glob('*.esch2')))==9,'Schematic pages')
    summary=dict(revision=revision,board_sha256=sha(pcb),stage='Routed, bench verification pending',fabrication_ready=False,
        outline_mm=[168,90],thickness_mm=1.6,copper_layers=copper,dxf_sha256=source_sha256,
        schematic_pages=9,placement_items=len(parts),nets=len(nets),pads=len(pads),NC=len(pads)-sum(nets.values()),
        connector_groups=len(groups),labeled_connector_pins=len(labels),tracks=counts['LINE'],vias=counts['VIA'],
        fills=counts['FILL']-len(drills),pours=counts['POUR'],copper_um=[35,35,35,35],
        erc=0,drc={'No Connection':drc['totalCount'],'other':0},ratlines=rats['total'],
        boot_jumper=dict(reference='JP1',pitch_mm=2.54,default='OPEN: RUN',short='SHORT: BOOT'),
        models_3d=models,servo_ports=ports,pack_input='J20 XT60PB-M',hidden_designators=silk['hidden_refs'],frame_contacts=mechanical['frame_contacts'])
    print(summary)
    return summary,n,g,labels
def release(proj,captures):
    summary,n,g,labels=audit(proj,captures)
    schrefs={c['props']['Designator']:c for c in n['components'].values()}
    bom=[];pins=[]
    for ref,p in sorted(parts.items(),key=lambda kv:(kv[0].rstrip('0123456789'),int(''.join(filter(str.isdigit,kv[0]))))):
        fit=p.get('populate','FIT')
        bom.append(dict(reference=ref,section=p['section'],mpn=p['mpn'],footprint=p['pkg'],value=p['value'],
                        populate=fit,x_mm=p['x'],y_mm=p['y'],rotation_ccw=p['a']))
        for num,v in sorted(schrefs[ref]['pinInfoMap'].items(),key=lambda item:int(item[0])):
            label=labels.get((ref,int(num)),{}).get('text','')
            pins.append(dict(reference=ref,pin=num,pin_name=v['name'],net=v['net'],
                             state='CONNECTED' if v['net'] else 'NC',top_silk=label))
    csvwrite(E/'main-bom.csv',bom);csvwrite(E/'main-pin-net.csv',pins)
    save(E/'native-netlist.json',n);save(E/'native-erc.json',[])
    save(OUT/'geometry.json',g);save(OUT/'routing-audit.json',summary);save(OUT/'native-drc.json',load(captures/'drc.json'))
    save(E/'native-source-sha256.json',{p.relative_to(proj.parent).as_posix():sha(p) for p in sorted(proj.rglob('*')) if p.is_file()})
    if (captures/'Board.step').is_file():
        with zipfile.ZipFile(OUT/'RobotDog_Main_STEP.zip','w',zipfile.ZIP_DEFLATED) as z:
            z.write(captures/'Board.step','RobotDog_Main.step')
    with zipfile.ZipFile(ROOT/'RobotDog_Main_EasyEDA_Pro.zip','w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(proj.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(proj.parent))
if __name__=='__main__':
    captures=ROOT/'automation'/sys.argv[1]
    release(captures/'RobotDog_Main',captures)
