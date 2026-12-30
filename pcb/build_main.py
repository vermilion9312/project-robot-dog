"""Native EasyEDA Pro schematic generator. No PCB geometry is modified.

The manifest is the expected electrical contract; audit_main.py compares it
with the netlist exported by EasyEDA after document synchronization.
"""
import json,math,sys,hashlib
from pathlib import Path
from eda_cli import invoke,ROOT

def read(p): return json.loads(p.read_text(encoding='utf8'))
state=read(ROOT/'project-state.json');lib=read(ROOT/'main-library.json');geo=read(ROOT/'symbol-geometry.json')
pages=state['pages']; project=state['project']['uuid']; comps=[];wires=[];flags=[];notes=[]
P=0
def C(ref,code,x,y,nets,rotation=0,dnp=False):
    obj=dict(ref=ref,code=code,page=P,x=x,y=y,rotation=rotation,nets={str(k):v for k,v in nets.items()},dnp=dnp)
    comps.append(obj);return ref
def comp(ref): return next(c for c in comps if c['ref']==ref)
def pin(ref,num):
    c=comp(ref);g=next(p for p in geo[c['code']]['pins'] if str(p['pinNumber'])==str(num))
    a=math.radians(c['rotation']);x=g['x']*round(math.cos(a))-g['y']*round(math.sin(a));y=g['x']*round(math.sin(a))+g['y']*round(math.cos(a))
    return (c['x']+x,c['y']+y)
def W(net,*pts,label=False):
    pts=list(pts);clean=[pts[0]]
    for p in pts[1:]:
        if p!=clean[-1]:clean.append(p)
    if len(clean)>1:wires.append(dict(page=P,net=net,label=label,line=[a for p in clean for a in p]))
def F(net,x,y):flags.append(dict(page=P,net=net,x=x,y=y,type='Ground' if net=='GND' else 'Power'))
def N(text,x,y,size=13,bold=False):notes.append(dict(page=P,text=text,x=x,y=y,size=size,bold=bold))
def stub(ref,num,net,length=100):
    c=comp(ref);p=pin(ref,num);g=next(g for g in geo[c['code']]['pins'] if str(g['pinNumber'])==str(num))
    dx=p[0]-c['x'];dy=p[1]-c['y'];side=g['side']
    # Pins on ICs/connectors use their actual library side; passives are wired explicitly.
    if side=='left':q=(p[0]-length,p[1])
    elif side=='right':q=(p[0]+length,p[1])
    elif side=='top':q=(p[0],p[1]+length)
    else:q=(p[0],p[1]-length)
    W(net,p,q,label=True)
def stubs(ref,exclude=(),length=100):
    for n,net in comp(ref)['nets'].items():
        if net is not None and n not in {str(a) for a in exclude}:stub(ref,n,net,length)
def cap(ref,code,x,y,net,top=None,bottom=None):
    C(ref,code,x,y,{1:'GND',2:net},90)
    a=pin(ref,2);b=pin(ref,1)
    W(net,a,(x,top if top is not None else a[1]+25))
    W('GND',b,(x,bottom if bottom is not None else b[1]-25))
    if top is None:F(net,x,a[1]+25)
    if bottom is None:F('GND',x,b[1]-25)
def header(ref,code,x,y,nets):
    C(ref,code,x,y,nets);stubs(ref,length=115)

# 1. Power and STM32 support.
N('ROBOT DOG / MAIN BOARD',70,1110,24,True)
N('01  POWER + MCU',70,1070,17,True)
C('U1','C8734',900,820,{1:'MAIN_3V3',2:'STATUS_N',5:'OSC_IN',6:'OSC_OUT',7:'NRST',8:'GND',9:'VDDA',10:'FB_ADC',11:'VBAT_ADC',
    12:'USART2_TX',13:'USART2_RX',14:'CURRENT_ADC',18:'MUX_S0',19:'MUX_S1',20:'BOOT1',21:'MUX_S2',22:'MUX_S3',23:'GND',24:'MAIN_3V3',25:'MUX_EN_N',26:'SERVO_OE_N',27:'IMU_INT',28:'PWR_FAULT_N',30:'HEAD_UART_TX',31:'HEAD_UART_RX',34:'SWDIO',35:'GND',36:'MAIN_3V3',37:'SWCLK',39:'SWO',42:'MAIN_I2C_SCL',43:'MAIN_I2C_SDA',44:'BOOT0',47:'GND',48:'MAIN_3V3'})
stubs('U1',exclude=(5,6),length=110)
N('STM32F103C8T6 / 72 MHz / 3.3 V',765,1010,13,True)
C('U2','C51118',260,1000,{1:'LOGIC_5V',2:'GND',3:'LDO_EN',5:'MAIN_3V3'})
C('R1','C25804',160,920,{1:'LDO_EN',2:'LOGIC_5V'},90)
cap('C1','C15849',80,920,'LOGIC_5V',top=1010,bottom=850)
cap('C2','C15849',390,920,'MAIN_3V3',top=1010,bottom=850)
cap('C3','C19666',480,920,'MAIN_3V3',top=1010,bottom=850)
W('LOGIC_5V',(80,1010),pin('U2',1));W('LOGIC_5V',pin('R1',2),(160,1010));F('LOGIC_5V',80,1010)
W('LDO_EN',pin('R1',1),(160,880),(190,880),(190,990),pin('U2',3))
W('GND',pin('U2',2),(200,1000),label=True)
W('MAIN_3V3',pin('U2',5),(500,1010));F('MAIN_3V3',500,1010)
W('GND',(80,850),(480,850));F('GND',80,850)
N('[TARGET] MAIN_3V3 <= 150 mA; check LDO temperature.',70,800,11)
N('LOGIC_5V only. Never feed the 3S battery into U2.',70,775,11)
C('Y1','C12674',570,920,{1:'OSC_OUT',2:'OSC_IN'})
W('OSC_IN',pin('U1',5),(690,895),(690,980),(550,980),pin('Y1',2))
W('OSC_OUT',pin('U1',6),(670,885),(670,920),pin('Y1',1))
cap('C4','C1663',520,860,'OSC_IN',top=920,bottom=810)
cap('C5','C1663',610,860,'OSC_OUT',top=920,bottom=810)
W('OSC_IN',pin('Y1',2),(520,920));W('OSC_OUT',pin('Y1',1),(610,920))
W('GND',(520,810),(610,810));F('GND',520,810)
N('[TARGET] Y1 + C4/C5 beside OSC pins; short loop.',445,740,11)
N('33 pF start value: CL = 16.5 pF + board stray.',445,715,11)
# NRST: direct local R/C/button wiring.
N('RESET / BOOT / STATUS',75,700,15,True)
C('R2','C25804',130,610,{1:'NRST',2:'MAIN_3V3'},90)
cap('C6','C14663',240,500,'NRST',top=560,bottom=450)
C('SW1','C720477',370,500,{1:'GND',2:'NRST'},90)
W('NRST',pin('R2',1),(130,560),(370,560),pin('SW1',2),label=True)
F('MAIN_3V3',130,650);W('MAIN_3V3',pin('R2',2),(130,650))
W('GND',pin('SW1',1),(370,450),(240,450));F('GND',240,450)
C('R3','C25804',540,510,{1:'GND',2:'BOOT0'},90)
C('R4','C21189',540,620,{1:'BOOT0',2:'MAIN_3V3'},90,dnp=True)
W('BOOT0',pin('R4',1),pin('R3',2),label=True);F('MAIN_3V3',540,660);W('MAIN_3V3',pin('R4',2),(540,660));W('GND',pin('R3',1),(540,450));F('GND',540,450)
C('R5','C25804',730,510,{1:'GND',2:'BOOT1'},90)
W('BOOT1',pin('R5',2),(730,570),label=True);W('GND',pin('R5',1),(730,450));F('GND',730,450)
N('R4 = 0R, DNP. Fit only for ROM bootloader.',480,410,11)
# Status LED active low. Cathode pin2, anode pin1.
C('D1','C2290',1310,600,{1:'LED_A',2:'STATUS_N'})
C('R6','C4190',1430,595,{1:'LED_A',2:'MAIN_3V3'})
W('LED_A',pin('D1',1),pin('R6',1));W('MAIN_3V3',pin('R6',2),(1500,595),label=True)
W('STATUS_N',pin('D1',2),(1210,595),label=True)
N('PC13 sinks < 1 mA / active low',1210,545,11)
# One I2C pullup pair for the entire main-board bus.
for ref,x,net in [('R7',1300,'MAIN_I2C_SCL'),('R8',1480,'MAIN_I2C_SDA')]:
    C(ref,'C23162',x,900,{1:net,2:'MAIN_3V3'},90);W(net,pin(ref,1),(x,820),label=True);W('MAIN_3V3',pin(ref,2),(x,960))
W('MAIN_3V3',(1300,960),(1480,960));F('MAIN_3V3',1300,960)
N('I2C: PCA9685 0x40 + MPU6050 0x68',1190,780,12,True)
N('[TARGET] 100 kHz first bring-up; scope SCL/SDA rise.',1190,750,10)
# MCU bypass bank, individually identified for PCB handoff.
N('MCU LOCAL BYPASS + ANALOG SUPPLY',75,350,15,True)
for ref,x in [('C7',110),('C8',220),('C9',330),('C10',440),('C22',550)]:cap(ref,'C14663',x,270,'MAIN_3V3',top=310,bottom=210)
W('MAIN_3V3',(110,310),(550,310));F('MAIN_3V3',110,310);W('GND',(110,210),(550,210));F('GND',110,210)
N('C7: VDD24  C8: VDD36  C9: VDD48  C10: VBAT1',75,180,10)
C('R9','C21189',680,310,{1:'MAIN_3V3',2:'VDDA'})
W('MAIN_3V3',pin('R9',1),(600,310),label=True);W('VDDA',pin('R9',2),(950,310),label=True)
cap('C11','C14663',800,260,'VDDA',top=310,bottom=210);cap('C12','C15849',920,260,'VDDA',top=310,bottom=210)
W('GND',(800,210),(920,210));F('GND',800,210)
N('[TARGET] C7-C12 at their pins; VDDA return to VSSA.',580,155,10)

# 2. PWM driver and leg signal connectors.
P=1
N('02  SERVO PWM / SIGNAL ONLY',70,1110,24,True)
N('12 channels, 220R series, 4 leg harnesses. Servo power stays on the power board.',70,1070,13)
pwm_pins=[6,7,8,9,10,11,12,13,15,16,17,18]
pn={n:'GND' for n in [1,2,3,4,5,14,24,25]};pn.update({23:'SERVO_OE_N',26:'MAIN_I2C_SCL',27:'MAIN_I2C_SDA',28:'MAIN_3V3'});pn.update({p:f'PWM_DRV_{n:02d}' for n,p in enumerate(pwm_pins)})
C('U3','C2678753',350,850,pn)
stubs('U3',exclude=(1,2,3,4,5,14,24,25,28))
for p in [1,2,3,4,5]:W('GND',pin('U3',p),(260,pin('U3',p)[1]))
W('GND',(260,915),(260,875));W('GND',(260,875),(230,875),label=True)
for p in [14,24,25]:stub('U3',p,'GND',70)
cap('C13','C14663',540,970,'MAIN_3V3',top=1020,bottom=910)
W('MAIN_3V3',pin('U3',28),(470,915),(470,1020),(540,1020));F('MAIN_3V3',540,1020);F('GND',540,910)
C('R10','C25804',350,600,{1:'SERVO_OE_N',2:'MAIN_3V3'},90)
W('SERVO_OE_N',pin('R10',1),(350,540),label=True);W('MAIN_3V3',pin('R10',2),(350,650));F('MAIN_3V3',350,650)
N('A0-A5 = GND -> 7-bit address 0x40',100,720,12)
N('EXTCLK = GND / internal oscillator',100,695,12)
N('/OE HIGH at reset: all outputs disabled.',100,505,12)
N('Firmware: configure then drive PB13 LOW.',100,480,12)
N('[SPEC] Output pins: 6-13, 15-18.',100,435,12,True)
N('LED12-LED15 left NC (pins 19-22).',100,410,12)
for k,(leg,x,y) in enumerate([('FL',850,920),('FR',1300,920),('RL',850,560),('RR',1300,560)]):
    j=f'J{k+1}';h=x+190
    C(j,'C185198',h,y,{1:'GND',2:f'PWM_{3*k:02d}',3:f'PWM_{3*k+1:02d}',4:f'PWM_{3*k+2:02d}'})
    N(f'{leg} / 5267-04A: 1 GND, 2 HAA, 3 HFE, 4 KFE',x-90,y+145,11,True)
    stub(j,1,'GND',40)
    for idx,d in enumerate([60,0,-60]):
        ch=k*3+idx;r=f'R{11+ch}';net=f'PWM_{ch:02d}';drv=f'PWM_DRV_{ch:02d}'
        C(r,'C22962',x,y+d,{1:drv,2:net})
        W(drv,pin(r,1),(x-120,y+d),label=True)
        dst=pin(j,idx+2);mid=h-70
        W(net,pin(r,2),(mid,y+d),(mid,dst[1]),dst)
    N('[TARGET] series resistors close to U3 outputs.',x-90,y-130,10)
N('No 6 V rail, no high-current servo return on this sheet.',70,300,13,True)
N('Molex 5267 / 2.50 mm vertical THT. Match pin 1 to the square pad.',70,265,11)

# 3. Feedback MUX and ADC anti-alias RC.
P=2
N('03  SERVO FEEDBACK / 12 TO 1 ADC',70,1110,24,True)
N('Input signals must stay between GND and MAIN_3V3. Leg feedback boards provide scaling.',70,1070,13)
chpins=[9,8,7,6,5,4,3,2,23,22,21,20]
mn={1:'MUX_COM',10:'MUX_S0',11:'MUX_S1',14:'MUX_S2',13:'MUX_S3',15:'MUX_EN_N',24:'MAIN_3V3',12:'GND',16:'GND',17:'GND',18:'GND',19:'GND'}
mn.update({p:f'FB_{n:02d}' for n,p in enumerate(chpins)})
C('U4','C496123',1120,850,mn);stubs('U4',exclude=(24,))
cap('C14','C14663',1480,970,'MAIN_3V3',top=1020,bottom=910)
W('MAIN_3V3',pin('U4',24),(1360,905),(1360,1020),(1480,1020));F('MAIN_3V3',1480,1020);F('GND',1480,910)
for k,(leg,x,y) in enumerate([('FL',250,950),('FR',680,950),('RL',250,620),('RR',680,620)]):
    header(f'J{k+5}','C293436',x,y,{1:'MAIN_3V3',2:'GND',3:f'FB_{3*k:02d}',4:f'FB_{3*k+1:02d}',5:f'FB_{3*k+2:02d}'})
    N(f'{leg} FEEDBACK / 5267-05A',x-100,y+105,13,True)
    N('1 3V3 | 2 GND | 3 HAA | 4 HFE | 5 KFE',x-110,y-95,10)
C('R23','C25804',1390,650,{1:'MUX_EN_N',2:'MAIN_3V3'},90)
W('MUX_EN_N',pin('R23',1),(1390,590),label=True);W('MAIN_3V3',pin('R23',2),(1390,700));F('MAIN_3V3',1390,700)
N('/EN HIGH at reset. Set address before enabling.',960,530,11)
C('R24','C21190',1050,400,{1:'MUX_COM',2:'FB_ADC'})
W('MUX_COM',pin('R24',1),(900,400),label=True)
W('FB_ADC',pin('R24',2),(1260,400),label=True)
cap('C15','C1588',1160,340,'FB_ADC',top=400,bottom=290);F('GND',1160,290)
N('To STM32 PA0 / ADC1_IN0',1140,465,12,True)
N('[TARGET] 1k + 1nF beside PA0. fc ~ 159 kHz.',860,240,11)
N('[TBD-MEASURE] After channel switch, wait for settling; discard first ADC sample.',70,385,12)
N('CH12-CH15 tied to GND; use these channels for a ground-reference self-test.',70,350,12)
N('Mux address: S3 S2 S1 S0 = binary channel index (0..11).',70,315,12)

# 4. IMU and external harnesses.
P=3
N('04  IMU + EXTERNAL INTERFACES',70,1110,24,True)
N('MPU6050 / 3.3 V logic     J9, J10: Molex 5267     J11: STDC14 / 1.27 mm',70,1070,13)
im={1:'GND',8:'MAIN_3V3',9:'GND',10:'IMU_REGOUT',11:'GND',12:'IMU_INT',13:'MAIN_3V3',18:'GND',20:'IMU_CPOUT',23:'MAIN_I2C_SCL',24:'MAIN_I2C_SDA',25:'GND'}
C('U5','C24112',400,900,im);stubs('U5',exclude=(1,8,10,13,20,25),length=95);stub('U5',1,'GND',20)
# EP may be on top; route using actual geometry.
stub('U5',25,'GND',35)
C('C16','C14663',200,865,{1:'GND',2:'IMU_REGOUT'})
W('IMU_REGOUT',pin('C16',2),pin('U5',10));W('GND',pin('C16',1),(130,865),label=True)
C('C17','C16033',620,915,{1:'IMU_CPOUT',2:'GND'})
W('IMU_CPOUT',pin('U5',20),pin('C17',1));W('GND',pin('C17',2),(690,915),label=True)
cap('C18','C1589',220,990,'MAIN_3V3',top=1040,bottom=950)
W('MAIN_3V3',pin('U5',8),(300,885),(300,1040),(220,1040));F('MAIN_3V3',220,1040);F('GND',220,950)
cap('C19','C14663',740,990,'MAIN_3V3',top=1040,bottom=950)
W('MAIN_3V3',pin('U5',13),(480,845),(480,800),(820,800),(820,1040),(740,1040));F('MAIN_3V3',740,1040);F('GND',740,950)
N('AD0 = 0 -> address 0x68. CLKIN + FSYNC = GND.',100,750,12)
N('REGOUT: 100 nF only. CPOUT: 2.2 nF / 50 V.',100,720,12)
N('NC / reserved / AUX pins intentionally unconnected.',100,690,12)
N('[TARGET] bypass capacitors close to the associated pins.',100,660,11)
header('J9','C185191',1400,970,{1:'LOGIC_5V',2:'GND',3:'HEAD_UART_TX',4:'HEAD_UART_RX',5:'GND'})
N('HEAD / 5267-06A',1220,1040,15,True)
N('3 = main TX -> head RX; 4 = main RX <- head TX',1110,865,11)
N('6 = NC. [TARGET] total LOGIC_5V harness <= 1.5 A.',1110,835,11)
header('J10','C185191',1400,670,{1:'LOGIC_5V',2:'GND',3:'VBAT_SENSE',4:'CURRENT_SENSE',5:'PWR_FAULT_N',6:'GND'})
N('POWER BOARD / 5267-06A',1190,750,15,True)
N('[SPEC] Pins 3/4: already scaled to 0..3.3 V.',1130,565,11)
N('Pin 5: open-drain fault, active LOW. No raw VBAT.',1130,535,11)
# UM2910 Rev 5, table 4. Pin names match the zero-padded Samtec catalog pads.
# Pin 11 is optional probe detection, unused on this standalone target.
header('J11','C5563894',1040,390,{'03':'MAIN_3V3','04':'SWDIO','05':'GND','06':'SWCLK',
    '07':'GND','08':'SWO','12':'NRST','13':'USART2_RX','14':'USART2_TX'})
N('STDC14 / SWD + SWO + USART2',865,495,15,True)
N('[SPEC] 3 = Vref only. Power the target separately.',865,300,11)
N('8 = PB3 / SWO     13 = PA3 / RX     14 = PA2 / TX',865,275,11)
N('1, 2, 9, 10, 11 = NC. UART directions at MCU.',865,250,11)
for r,c,x,inputnet,out in [('R25','C20',240,'VBAT_SENSE','VBAT_ADC'),('R26','C21',610,'CURRENT_SENSE','CURRENT_ADC')]:
    C(r,'C21190',x,450,{1:inputnet,2:out});W(inputnet,pin(r,1),(x-125,450),label=True);W(out,pin(r,2),(x+170,450),label=True)
    cap(c,'C1588',x+100,380,out,top=450,bottom=325);F('GND',x+100,325)
N('POWER TELEMETRY / ADC1_IN1 + ADC1_IN4',75,555,14,True)
N('[TARGET] R25/C20 at PA1, R26/C21 at PA4. Check ADC settling.',75,250,11)
C('R27','C25804',1390,385,{1:'PWR_FAULT_N',2:'MAIN_3V3'},90)
W('PWR_FAULT_N',pin('R27',1),(1390,325),label=True);W('MAIN_3V3',pin('R27',2),(1390,440));F('MAIN_3V3',1390,440)

manifest=dict(format='robotdog-main-manifest-v1',project=project,pages=pages,components=comps,wires=wires,flags=flags,notes=notes)

def check_embedded_parts():
    """Catch missing project-local devices before changing even the first sheet."""
    for p, pg in enumerate(pages):
        local = [c for c in comps if c['page']==p and not lib[c['code']]['libraryUuid']]
        if not local:
            continue
        source = ROOT/'RobotDog_Main'/'sch'/'Main'/f'{pg["name"]}.esch2'
        attrs = {}
        records = source.read_text(encoding='utf8').splitlines() if source.is_file() else []
        for line in records:
            if '||' not in line:
                continue
            head, data = line.split('||', 1)
            if json.loads(head)['type'] != 'ATTR' or not data.rstrip('|'):
                continue
            attr = json.loads(data.rstrip('|'))
            if attr and attr.get('key') in ('Designator', 'Device', 'Symbol'):
                attrs.setdefault(attr['parentId'], {})[attr['key']] = attr.get('value')
        bindings = {a.get('Designator'):(a.get('Device'),a.get('Symbol')) for a in attrs.values()}
        for c in local:
            dev = lib[c['code']]
            if bindings.get(c['ref']) != (dev['uuid'],dev['symbolUuid']):
                raise SystemExit(f"{pg['name']} {c['ref']} needs the embedded {dev['name']} device. "
                                 "Restore the v0.6 RobotDog_Main project with its schematic and PCB folders "
                                 "before --apply. Project-local devices cannot be added by catalog name.")

if '--apply' in sys.argv:
    check_embedded_parts()
    # Automation markers live outside the native project. Restoring the project
    # without those markers must not run the initial wire pass a second time.
    for p, pg in enumerate(pages):
        source=ROOT/'RobotDog_Main'/'sch'/'Main'/f'{pg["name"]}.esch2'
        marker=ROOT/'automation'/f'page-{p+1}-created.json'
        if not marker.exists() and source.is_file() and any(
            json.loads(line.split('||',1)[0])['type']=='WIRE'
            for line in source.read_text(encoding='utf8').splitlines() if '||' in line
        ):
            raise SystemExit(f"{pg['name']} already has wires. Omit --apply to regenerate the manifest only.")
(ROOT/'main-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
print(f'Manifest: {len(comps)} components; {len(wires)} wires; {len(flags)} power flags',flush=True)
if '--apply' not in sys.argv:sys.exit()
for p,pg in enumerate(pages):
    marker=ROOT/'automation'/f'page-{p+1}-created.json'
    if marker.exists():print(f'Skip already created {pg["name"]}');continue
    cs=[c for c in comps if c['page']==p];ws=[w for w in wires if w['page']==p];fs=[f for f in flags if f['page']==p]
    existing={}
    source=ROOT/'RobotDog_Main'/'sch'/'Main'/f'{pg["name"]}.esch2'
    for line in source.read_text(encoding='utf8').splitlines():
        if '||' not in line:continue
        h,b=line.split('||',1)
        try:
            a=json.loads(h);v=json.loads(b.rstrip('|'))
        except Exception:continue
        if a['type']=='ATTR' and v.get('key')=='Designator':existing[v['value']]=v['parentId']
    data=dict(cs=cs,ws=ws,fs=fs,existing=existing,identity=dict(projectId=project,schematicName='Main',pageName=pg['name']),lib={c['code']:lib[c['code']] for c in cs})
    code='''const d=DATA;const out={components:[],wires:[],flags:[]};function check(r){if(!r.ok)throw Error(JSON.stringify(r));return r.value;}const i=d.identity;
    for(const c of d.cs){let v;if(d.existing[c.ref])v={primitiveId:d.existing[c.ref],designator:c.ref};else{const dev=d.lib[c.code];v=check(await eda.sch_SourcePrimitiveComponent.add({...i,libraryUuid:dev.libraryUuid,name:dev.name,x:c.x,y:c.y,rotation:c.rotation,designator:c.ref}));}
      const q=check(await eda.sch_SourcePrimitiveComponent.get({...i,primitiveId:v.primitiveId}));if(!q.properties.Footprint||!q.properties.Device)throw Error('Missing library binding: '+c.ref);
      // Preserve internal library binding, and only override business properties after import.
      const reserved=new Set(['Symbol','SymbolName','Device','DeviceName','Devices','Footprint','FootprintName','Footprints','Unique ID']);
      const props=Object.fromEntries(Object.entries(q.properties).filter(([k,v])=>!reserved.has(k)&&typeof v==='string'));
      if(c.dnp){props['Add into BOM']='no';props['DNP']='yes';check(await eda.sch_SourcePrimitiveComponent.update({...i,primitiveId:v.primitiveId,properties:props}));}
      // Hide long connector model names; the designator and nearby harness legend remain visible.
      if(c.ref.startsWith('J'))check(await eda.sch_SourcePrimitiveComponent.updateAttribute({...i,primitiveId:v.primitiveId,key:'Name',valueVisible:false}));
      const pins=check(await eda.sch_SourcePin.getGeometry({...i,primitiveId:v.primitiveId}));
      for(const pin of pins){if(!Object.prototype.hasOwnProperty.call(c.nets,pin.pinNumber)){check(await eda.sch_SourcePin.setNoConnect({...i,primitiveId:v.primitiveId,pinId:pin.pinId,noConnect:true}));}}
      out.components.push({ref:c.ref,code:c.code,...v,pins});
    }
    for(const w of d.ws)out.wires.push(check(await eda.sch_SourcePrimitiveWire.add({...i,line:w.line,...(w.label?{net:w.net}:{})})));
    for(const f of d.fs)out.flags.push(check(await eda.sch_SourcePrimitiveComponent.addNetFlag({...i,type:f.type,net:f.net,x:f.x,y:f.y})));
    out.persist=check(await eda.sch_SourceDocument.waitForPersistReady({projectId:i.projectId,timeoutMs:30000}));return out;'''.replace('DATA',json.dumps(data))
    result=invoke(code,f'create-page-{p+1}');marker.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8');print(pg['name'],len(result['components']),len(result['wires']),flush=True)
