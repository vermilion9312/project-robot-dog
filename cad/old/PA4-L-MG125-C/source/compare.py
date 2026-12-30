"""Extract actual axis-aligned CAD extents and print/mass numbers for all 3 bodies."""
import json, math
from pathlib import Path
from hashlib import sha256
D=Path(__file__).resolve().parents[1]
def read(f):return json.loads(f.read_text('utf8'))
def build():
 data=[]
 for v in ['B05-P','PA4-L-MG125-M','PA4-L-MG125-C']:
    d=D.parent/v
    file=d/('evidence/native.json' if v=='B05-P' else 'evidence/native/full-native.json')
    j=read(file)
    def box(n):
        b=j[n]['box']
        return b['min']+b['max']
    def size(b):
        return [round(b[i+3]-b[i],3) for i in range(3)]
    allboxes=[box(n) for n in j]
    bounds=[(min if i<3 else max)(b[i] for b in allboxes) for i in range(6)]
    def mid(b,k):return (b[k]+b[k+3])/2
    x=140 if v=='B05-P' else 124 if v.endswith('M') else 112
    centers=[[mid(box('FR_'+n+'_Horn'),0)-x,mid(box('FR_'+n+'_Horn'),2)] for n in 'HK']
    motors=[box('FR_'+n+'_Servo') for n in 'HK']
    top={n:[round(q,4) for q in box(n)] for n in j if ('_Servo' in n or 'P17_Cowl' in n or 'P19_Sole' in n or n in ['BAT_Pack','PCB_Main','PCB_Head','PCB_Power','F07_Bow','F08_Stern','F19_Keel','F03_Right','F04_Left','F09_Optic','F16_Hatch','F10_Service','F18_Chin'])}
    pads=[]
    for n in 'HK':
        for suff in ['Ear1','Ear2','Servo']:
            u=box('FR_'+n+'_'+suff)
            pads.append([n,suff,round(u[0]-x,4),round(-u[5],4),round(u[3]-u[0],4),round(u[5]-u[2],4)])
    out=dict(model=v,motor_spacing=round(math.dist(*centers),4),case_gap=round(motors[1][0]-motors[0][3],4),shoulder_span=round(motors[1][3]-motors[0][0],4),axisX=x,centers=centers,dimensions=size(bounds),box=bounds,top=top,side=pads)
    if v!='B05-P':
        m=read(d/'evidence/loads.json')
        out.update(kg=m['kg'],walk=m['modes']['walk']['edge']['extreme'],crawl=m['modes']['crawl']['edge']['extreme'],worst=max(z['edge']['extreme'] for z in m['modes'].values() if z['edge'] and not z['dynamic']))
    if v=='PA4-L-MG125-C':
        out['first']=read(D/'evidence/inboard.json')['first']
        out['gap_ear']=round(box('FR_K_Ear1')[0]-box('FR_H_Ear2')[3],3)
        out['gap_bolt']=round(box('FR_B_KEar1')[0]-box('FR_B_HEar3')[3],3)
    data.append(out)
    print(v,out['dimensions'],out['motor_spacing'],out['case_gap'],out['shoulder_span'])
 (D/'evidence/compare.json').write_text(json.dumps(data,ensure_ascii=False,indent=1),'utf8')
 (D/'Layout.html').write_text((D/'source/layout.in.html').read_text('utf8').replace('CAD_DATA',json.dumps(data,ensure_ascii=False,separators=(',',':'))),'utf8')
if __name__=='__main__':build()
