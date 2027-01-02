"""Component locations in mm from front left. Positive rotation is CCW viewed from above."""
from integrate import ROOT,OLD,OUT,csv,json
from board_dxf import extent,board,keepouts
from shapely.geometry import Point
from itertools import combinations
import head_block,power_block,direct_schematic,imu_pcb

def table(name):
    with (OLD/'exports'/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
main={p['reference']:dict(ref=p['reference'],value=p['value'],pkg=p['footprint'],mpn=p['mpn'],
                          nets=[],section='CONTROL',populate=p['populate'],lcsc=p['lcsc'])
      for p in table('main-bom.csv') if p['reference'] not in {f'J{i}' for i in range(1,11)}}
for pin in table('main-pin-net.csv'):
    r=pin['reference']
    if r in main:
        n=int(pin['pin'])
        while len(main[r]['nets'])<n:main[r]['nets'].append('')
        main[r]['nets'][n-1]=pin['net']
main['U5'].update(value='LSM6DSVETR',mpn='LSM6DSVETR',lcsc='C41785564',pkg=imu_pcb.FP_NAME,nets=imu_pcb.NETS)
main['C16']['nets']=['GND','MAIN_3V3']
del main['C17'],main['C18']
del main['R4']
main['JP1']=dict(ref='JP1',value='BOOT0',mpn='B-2100S02P-A110',pkg='HDR-TH_2P-P2.54-V-M-1',
                 section='CONTROL',populate='FIT',lcsc='C124375',nets=['BOOT0','MAIN_3V3'])
parts={**main,**{p['ref']:p.copy() for p in head_block.parts+power_block.parts+direct_schematic.servos+direct_schematic.dividers}}
sizes={'R0603':(2.82,1.46,.65),'C0603':(2.32,1.52,1.1),'C1210':(4.68,2.84,2.8),
       'R2512':(7.9,3.65,1),'F2410':(7.1,3.25,3.2),'XT60PB-M':(15.8,8.6,19.3),
       'SOT23-5':(3.15,3.85,1.5),'SOT23-6':(3.15,3.85,1.6),'SOD123':(4.5,1.95,1.6),
       'SMA':(5.85,3,2.6),'RPA10':(3.6,3.6,1.2),'FEXU0660S':(6.4,6.2,6.0),
       'TDSON8':(5.4,6.85,1.4),'TSSOP24':(7.55,8,1.4)}
special={'JP1':(5.08,2.54,8.54),'U1':(10.2,10.2,1.65),'U2':(3.1,3.9,1.5),'U3':(8.3,9.9,1.35),
         'U4':(15.7,12.2,2.7),'U5':(3.1,2.6,1.0),'Y1':(14.6,5.05,4.8),
         'D1':(3.25,1.7,1.2),'SW1':(5.8,3.25,3.5),'J11':(9.6,7.35,5.5)}
def put(ref,x,y,a=0):
    p=parts[ref]
    if ref in special:w,h,z=special[ref]
    elif ref.startswith('J') and p['pkg']!='XT60PB-M':
        p['pkg']=f"5267-0{len(p['nets'])}A"
        w,h,z=2.5*(len(p['nets'])-1)+4.9,4.9,10.2
    else:w,h,z=sizes[p['pkg']]
    p.update(x=round(x,3),y=round(y,3),a=a%360,w=w,h=h,z=z)

# J9 and the five remote I2C modules enter at the front. Mounted connectors
# point upwards. Leg signal connectors stay in verified side openings.
for ref,x in [('J14',13),('J9',45),('J16',77)]:put(ref,x,4.2)
for ref,x in [('J12',13),('J15',45),('J13',77)]:put(ref,x,16)
for ch,servo in enumerate(direct_schematic.servos):
    leg,axis=divmod(ch,3)
    row=((27.5,43,59) if leg<2 else (87.5,115,129.6))[axis]
    put(servo['ref'],85.5 if leg%2 else 4.5,row,270 if leg%2 else 90)
    # Keep divided nodes beside the analog switch. The two rows
    # follow U4's channel order, including the reversed group 8..11.
    x=59.67+ch*2 if ch<8 else 72.25-(ch-8)*2.1
    put(f'R{140+ch}',x,38.85 if ch<8 else 64.25,270 if ch<8 else 90)
    put(f'R{152+ch}',x,42.25 if ch<8 else 60.85,90 if ch<8 else 270)
put('J11',65,32,270)
put('JP1',19.7,51.4,270)
put('U10',45,30.3)
put('C30',50.9,26.25,180)
put('U11',29.5,9)
put('C31',26.1,10.3)
put('C32',26.1,7.7)
put('C33',33.55,5)
put('D2',29.5,4.5)
put('C34',22,16)
put('C35',68,16,180)
put('C36',56.45,14.8)
for i in range(3):put(f'R{30+i}',51.2,28.2+1.85*i)
for i in range(6):put(f'R{33+i}',38.9,26+1.85*i,180)
for i in range(4):put(f'R{39+i}',51.2,33.75+1.85*i)

# Retain the crystal, MCU supply bypass and three ADC filters as one cluster.
prev=json.loads((OLD/'main-pcb-placement.json').read_text(encoding='utf8'))
for c in prev['placements']:
    r=c['ref']
    if r in 'U1 Y1 C4 C5 C6 C7 C8 C9 C10 C11 C12 C15 C20 C21 C22 R2 R3 R5 R9 R24 R25 R26'.split():
        put(r,c['x']+1.5,c['y']+12,c['rotation'])
for ref,q in {
 'U3':(23.5,33.1),'C13':(29.8,29,180),'R10':(29.8,31.2),'R7':(36.25,30,90),'R8':(36.25,34.1,90),
 'U4':(65.4,51.4,180),'C14':(75.55,56.2,180),'R23':(63.2,60.2,90),
 'U5':(52,63.9,180),'C16':(52.8,60.55,270),
 'C19':(50.8,60.55,270),'SW1':(20.2,63.7),'D1':(18.3,69.3),'R6':(22.1,69.3),
 'U2':(41.7,68.5),'C1':(38.4,69.8),'C2':(38.4,67.2),'C3':(41.7,65.1,180),
 'R1':(45.25,69.8),'R27':(54,50.5,90)
}.items():put(ref,*q)
for i in range(8):put(f'R{11+i}',17,26.8+1.8*i,180)
for i in range(4):put(f'R{19+i}',33.4,39.25-1.8*i)

# Four copies of the same power stage. The high current terminal pads
# stay on the outside. Never join the regulated outputs.
for i in range(4):
    x=26 if i%2==0 else 61
    y=109 if i<2 else 132.5
    put(f'U{26+i}',x,y)
    put(f'L{i+1}',x+2,y+7.5)
    for j,(dx,dy,a) in enumerate([(4.9,-3.6,0),(4.9,-.45,0),(-5.6,5.1,0),
            (-5.6,8.35,0),(-5.6,11.6,0),(3.8,2.25,180),(-1.35,2.65,0),(-4.65,2.1,0)]):
        put(f'C{120+i*8+j}',x+dx,y+dy,a)
    for j,(dx,dy) in enumerate([(-4.45,.3),(-4.45,-1.6),(-1,-3.65)]):
        put(f'R{120+i*3+j}',x+dx,y+dy)
    put(f'F{i+1}',15 if not i%2 else 75,y+7,90)


for ref,q in {
 'J20':(83.5,145.5,90),'U20':(51,155.2),'Q20':(42,154.45),'D20':(35.5,150.3),
 'C100':(47.5,156.5),'C101':(47.5,154),
 'U21':(65,156),'D21':(72.65,153.9),'C102':(68.6,154.75,180),'C103':(61.4,157.25),
 'R100':(68.6,152.7),'R101':(61.3,153.4),'R102':(61.3,155.3),'R103':(57.85,155.3),
 'R104':(68.6,157.3),'R105':(68.6,159.2),'R106':(61.3,159.2),'R118':(61.3,161.1),
 'U22':(13.5,155),'C104':(10.25,156.3),'C105':(10.25,153.7),
 'U23':(20.5,155),'C106':(17.1,153.7),'U24':(20.5,162),'C108':(17.1,160.7),
 'R111':(10.7,160),'R112':(14.1,160),'R113':(10.7,162),'R114':(14.1,162),'C107':(17.25,163.25),
 'U25':(17.4,88.5),'L5':(18.10,96.15),'C109':(21.9,89.35),'C112':(20.7,86.65),
 'C110':(25.05,92.35),'C111':(25.05,95.45),'C113':(14.25,85.6),
 'R115':(14.25,87.5),'R116':(14.25,89.35),'R117':(14.25,91.2)
}.items():put(ref,*q)
for i in range(4):put(f'R{107+i}',27.85,150.15+4.25*i,180)
# Keep assembly angles aligned with the local power cell layouts.
import battery_routes,logic_routes,servo_routes
for cell in (battery_routes,logic_routes,servo_routes):
    for ref in cell.flips:parts[ref]['a']=(parts[ref]['a']+180)%360
missing=[r for r,p in parts.items() if 'x' not in p]
if missing:raise ValueError(missing)
bodies={ref:extent(p)[0] for ref,p in parts.items()}

def verify():
    errors=[]
    for ref,shape in bodies.items():
        if not board.buffer(-.5).covers(shape):errors.append((ref,'edge'))
        for x,y,radius in keepouts:
            if shape.distance(Point(x,y))<radius:errors.append((ref,'post',x,y))
    for (r,b),(s,c) in combinations(bodies.items(),2):
        if b.distance(c)<.08:errors.append((r,s,round(b.distance(c),3)))
    return errors
if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'parts.json').write_bytes(json.dumps(list(parts.values()),indent=2,ensure_ascii=False).encode())
    print(len(parts),verify())
