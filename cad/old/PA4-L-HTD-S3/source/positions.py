"""Static native inspection models with actual lower shoe placement and coil pitch."""
from balancer import *
from leg import Machine
import math
from check import digest
def build():
    a=Machine().blanks()
    result={}
    where=D/'Cartridge';where.mkdir(exist_ok=True)
    for q,key in [(-6,'closed'),(0,'neutral'),(6,'open')]:
        phi=math.radians(q)
        dz=-26.*math.sin(phi)+13*(1-math.cos(phi))
        v=CAD();sketch=[]
        for z in a.cmds:
            p=z['params'];op=z['command']
            if op.startswith('sketch.'):sketch.append(z);continue
            if op=='solid.move':
                if 'P01_Dock' in p['bodies']:v.c(op,**dict(p,bodies=['P01_Dock']))
            else:
                n=p.get('body_name') or p.get('body') or p.get('targets',[''])[0]
                if n in NAMES:
                    if n=='R_Coil':
                        add_coil(v,n,XY,-5.+dz,45.5-dz,12.,1.4,18)
                    else:
                        v.cmds.extend(sketch+[z])
            sketch=[]
        if q:
            v.c('solid.move',bodies=['P10_Saddle'],axis=[1,0,0],origin=[0,0,0],angle=q,name='Abduction')
            v.c('solid.move',bodies=['P28_Shoe'],translate=[0,0,dz],name='FollowCam')
        for n in NAMES:v.c('appearance.assign',bodies=[n],color=a.meta[n]['color'])
        v.c('document.inspect',measure=True)
        file=where/('S-'+key+'.sc')
        data=sc(v.cmds,'--save',file)[-1]
        assert all(not x.get('error') and not x.get('warning') for x in data['timeline'])
        assert all(f['wires_ok'] and not f['dof'] and f['status']=='solved' for f in data['sketches'])
        bodies={d['name']:d for d in data['bodies']}
        assert set(bodies)==set(NAMES) and all(d['closed'] and d['volume_mm3']>0 for d in bodies.values())
        coil=bodies['R_Coil']['bbox'];shoe=bodies['P28_Shoe']['bbox']
        assert abs(coil['min'][2]-(-5.+dz))<.003 and abs(coil['max'][2]-40.5)<.003
        assert abs(shoe['min'][2]-(-7.+dz))<.0001
        result[key]=dict(q=q,length=45.5-dz,force=(11.5+dz)*1.735,travel=dz,
             sha256=digest(file),coil=coil,shoe=shoe,solids=len(bodies),warnings=0)
        print(key,45.5-dz,flush=True)
    dump('evidence/positions.json',result)
if __name__=='__main__':build()

