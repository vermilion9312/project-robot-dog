"""Extract actual axis-aligned CAD extents and shaft, ear, housing and mass data for each revision."""
import json, math, layout_gears
from pathlib import Path
D=Path(__file__).resolve().parents[1]
def read(f):return json.loads(f.read_text('utf8'))
def reinforcement(f,g):
 root=(D.parent if f['model']==D.name else D.parent/'old')/f['model']
 m=read(D/'evidence/mass-method.json')['report']
 delta={}
 for key,qty in [('frame',1),('leg',2),('left',2)]:
    delta[key]=qty*sum(a['estimated_g']-a['F_g'] for a in m[key].values())
    assert abs(qty*sum(a['new_mm3']-a['F_mm3'] for a in m[key].values())*.00124-delta[key])<.01
 body=delta['frame']
 motors=delta['leg']+delta['left']
 total=1000*(g['kg']-f['kg'])
 assert min(motors,body)>0 and 0<total<=25 and abs(body+motors-total)<.01,(motors,body,total)
 assert f['dimensions']==g['dimensions'] and f['top']==g['top'] and f['side']==g['side']
 for file in ('torque-paths','routines','poses'):
    name='evidence/'+file+'.json'
    assert (D/name).read_bytes()==(root/name).read_bytes()
 walk=read(D/'evidence/gait-report.json')['motions']['walk']
 assert abs(walk['travel_mm'][0]-52)<1e-6 and walk['seconds']==4
 return dict(added_g=round(total,5),frame_g=round(body,5),mounts_g=round(motors,5),limit_g=25,
             floor=layout_gears.floor_comparison(),stride=walk['travel_mm'][0],period=walk['seconds'])

def build():
 data=[]
 for v in ['PA4-L-MG125-C','PA4-L-MG125-D','PA4-L-MG125-E','PA4-L-MG125-F','PA4-L-MG125-G']:
    d=D.parent/'old'/v
    file=d/'evidence/native/full-native.json'
    j=read(file)
    def box(n):
        b=j[n]['box']
        return b['min']+b['max']
    def size(b):
        return [round(b[i+3]-b[i],3) for i in range(3)]
    allboxes=[box(n) for n in j]
    bounds=[(min if i<3 else max)(b[i] for b in allboxes) for i in range(6)]
    def mid(b,k):return (b[k]+b[k+3])/2
    x=112
    centers=[[mid(box('FR_'+n+'_Horn'),0)-x,mid(box('FR_'+n+'_Horn'),2)] for n in 'HK']
    motors=[box('FR_'+n+'_Servo') for n in 'HK']
    top={n:[round(q,4) for q in box(n)] for n in j if ('_Servo' in n or 'P17_Cowl' in n or 'P19_Sole' in n or n in ['BAT_Pack','PCB_Main','PCB_Head','PCB_Power','F07_Bow','F08_Stern','F19_Keel','F03_Right','F04_Left','F09_Optic','F16_Hatch','F10_Service','F18_Chin'])}
    pads=[]
    for n in 'HK':
        for suff in ['Ear1','Ear2','Servo']:
            u=box('FR_'+n+'_'+suff)
            pads.append([n,suff,round(u[0]-x,4),round(-u[5],4),round(u[3]-u[0],4),round(u[5]-u[2],4)])
    out=dict(model=v,motor_spacing=round(math.dist(*centers),4),case_gap=round(motors[1][0]-motors[0][3],4),shoulder_span=round(motors[1][3]-motors[0][0],4),axisX=x,centers=centers,dimensions=size(bounds),box=bounds,top=top,side=pads)
    m=read(d/'evidence/loads.json')
    out.update(kg=m['kg'],walk=m['modes']['walk']['edge']['extreme'],crawl=m['modes']['crawl']['edge']['extreme'],worst=max(z['edge']['extreme'] for z in m['modes'].values() if z['edge'] and not z['dynamic']))
    del m
    out['gears']=layout_gears.profiles(d)
    out.update(gear_sign=1 if v[-1] in ('E','F','G') else -1, deltaZ=abs(centers[1][1]-centers[0][1]),
               pinionZ=[c[1] for c in centers], caseZ=[-pads[t][3] for t in (2,5)],
               flangeZ=[max(-p[3] for p in pads if p[0]==n and p[1]!='Servo') for n in 'HK'],
               pitch=[math.dist(c,[i*43.,0.]) for i,c in enumerate(centers)])
    if v.endswith(('-F','-G')):
        z=math.sqrt(31**2-17.5**2)
        for col,value in [('pinionZ',z),('caseZ',z+10),('flangeZ',z+16.55)]:
            assert max(abs(x-value) for x in out[col])<.001,(col,out[col])
        assert out['deltaZ']<.0001 and abs(out['case_gap']-15)<.0001
        assert max(abs(a-b) for a,b in zip(out['pitch'],[31,math.hypot(z,25.5)]))<.0001

        out['first']=read(d/'evidence/inboard.json')['first']
    data.append(out)
    print(v,out['dimensions'],out['motor_spacing'],out['case_gap'],out['shoulder_span'])
 data[-1]['reinforcement']=reinforcement(data[-2],data[-1])
 (D/'evidence/compare.json').write_text(json.dumps(data,ensure_ascii=False,indent=1),'utf8')
 (D/'Layout.html').write_text((D/'source/layout.in.html').read_text('utf8').replace('CAD_PROFILES',(D/'evidence/comparison-profiles.json').read_text('utf8')).replace('CAD_DATA',json.dumps(data,ensure_ascii=False,separators=(',',':'))),'utf8')
if __name__=='__main__':build()
