"""Check the head in its fitted orientation on the J frame. Units mm."""
import math
import numpy as np
from manifold3d import Manifold
from crosscheck import load, bodies, CachedMesh
from full_native import digest, STATIONS
from cad import dump, OUT
from nose import CZ, YC, ZC, TILES, SIDES, VISOR_Z, TOF

def prism(a,b):
    return Manifold.cube(np.subtract(b,a)).translate(a)

def validate():
    frame=load('frame')
    # The forward legs are fixed in neutral for wire exit checks only.
    blocks={k:v.real() for k,v in frame.items() if v.bounding_box()[3]>135}
    for raw in bodies(OUT/'leg.json'):
        if max(p[0] for p in raw['positions'])<23:continue
        for station in ('FR','FL'):
            off,sign=STATIONS[station]
            blocks[station+'_'+raw['name']]=CachedMesh(raw,'leg').transform(np.column_stack((np.diag(sign),off)))
    windows={}
    fail=[]
    def check(tag,tool,omit=()):
        a=np.array(tool.bounding_box())
        bad={}
        for name,other in blocks.items():
            if name in omit:continue
            b=np.array(other.bounding_box())
            if np.min(np.minimum(a[3:],b[3:])-np.maximum(a[:3],b[:3]))<1.e-5:continue
            c=tool^other
            assert c.status().name=='NoError'
            if c.volume()>.001:bad[name]=round(c.volume(),4)
        windows[tag]=dict(bounds=a.round(4).tolist(),obstructions_mm3=bad)
        if bad:fail.append((tag,bad))
    # Project the entire emitter/receiver envelope through air, without film.
    # Square pyramid encloses a 27 degree cone. Include 0.4 mm of lateral play.
    for y,side in TILES:
        def face(x):
            margin=.40+(x-193.86)*math.tan(math.radians(13.5))
            return [[x,y+i*(2.45+margin),-5.1+j*(1.25+margin)]
                    for i in (-1,1) for j in (-1,1)]
        check('ToF_27deg_'+side,Manifold.hull_points(face(193.86)+face(205.)))
    # 51° half-angle from the nominal front glass, including a 1 mm setback.
    cone=Manifold.cylinder(3.15,2.5,2.5+3.15*math.tan(math.radians(51)),96)
    check('camera_102deg',cone.rotate((0.,90.,0.)).translate((202.8,0,CZ)),
          ('PCB_Pupil','PCB_Lens','PCB_Rim','PCB_Barrel'))
    for s,side in SIDES:
        y=53*s
        check('display_normal_'+side,prism((193.8,y-11.3,14.15),(203.,y+11.3,25.85)),
              ('F09_Optic','PCB_Pixels_'+side))
        check('OLED_back_'+side,prism((187.8,y-7,12),(190.2,y+7,28)))
        check('OLED_wire_'+side,prism((176.,y-5.,31.25),(190.2,y+5.,32.75)))
        # Low-profile leads turn in the 1.63 mm space behind the ToF.
        y=63*s
        check('ToF_fan_'+side,prism((189.94,y-8.1,-11.31),(191.02,y+8.1,-10.06)))
        check('ToF_riser_'+side,prism((189.94,y-4.6,-10.25),(191.02,y+4.6,3.95)))
        u,v=sorted((31*s,65*s))
        check('ToF_side_'+side,prism((189.85,u,2.70),(191.10,v,4.56)))
        y=31*s
        check('ToF_exit_'+side,prism((179.,y-1.7,21.),(191.02,y+1.7,23.8)))
        check('ToF_up_'+side,prism((189.94,y-1.7,3.),(191.02,y+1.7,23.8)))
    check('ToF_F_exit',prism((140.,-.25,-11.54),(191.02,4.2,-9.64)))
    check('camera_exit',prism((142.,-4.,21.0),(189.55,-.8,24.0)))
    gaps={}
    for n in ['F20_Eye_R','F20_Eye_L','F21_Centre']:
        for other in (['PCB_Camera','PCB_ToF_F'] if 'Centre' in n else
                      ['PCB_OLED_'+n[-1],'PCB_ToF_'+n[-1]]):
            gap=blocks[n].min_gap(blocks[other],1.)
            gaps[other]=round(gap,4)
            assert abs(gap-.25)<.001,(n,other,gap)
    details=dict(scope='Neutral, modeled board envelopes only. Gauge shapes test local wire corridors, not cables, bend radii or a routed harness. Air apertures do not predict reflections or image quality.',
        sha256={f:digest(OUT/f) for f in ('leg.json','frame.json')},
        rear_allowance_mm=gaps,probes=windows,failed=fail)
    print(gaps,fail,flush=True)
    assert not fail
    dump(OUT/'head-clearance.json',details)
if __name__=='__main__':validate()
