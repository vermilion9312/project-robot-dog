"""Check the head in its fitted orientation on the J frame. Units mm."""
import math
import numpy as np
from manifold3d import Manifold
from crosscheck import load, bodies, CachedMesh
from full_native import digest, STATIONS
from cad import dump, OUT
from nose import CZ, TILES, SIDES, TOF, TOF_FRONT, TOF_BACK, EAR, TOF_PINS, OLED_PINS, PIN4, PIN6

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
    front=TOF_FRONT+1.56
    ears={}
    for y,side in TILES:
        def face(x):
            margin=.50+(x-front)*math.tan(math.radians(13.5))
            return [[x,y+i*(2.45+margin),-5.1+j*(1.25+margin)]
                    for i in (-1,1) for j in (-1,1)]
        check('ToF_27deg_'+side,Manifold.hull_points(face(front)+face(205.)))
        pcb=blocks['PCB_ToF_'+side]
        assert np.allclose(np.subtract(pcb.bounding_box()[4:],pcb.bounding_box()[1:3]),[25.,10.])
        # Measure both projected locating pins in the actual receiving holes.
        for j in (-1,1):
            key=side+str(j)
            point=(TOF_FRONT-1.15,y+EAR*j,TOF)
            pin=Manifold.cylinder(1.14,1.15,1.15,96).rotate((0,90,0)).translate(point)^blocks['F07_Bow']
            gap=pcb.min_gap(pin,2.)
            assert abs(gap-.45)<.04,(key,gap)
            ears[key]=round(gap,4)
        # Move the whole SMT envelope to both extremes of the 0.45 mm
        # nominal radial freedom and ensure the flat pads cannot touch.
        check('SMD_play_'+side,prism((190.90,y-7.875,TOF-2.77),
                                    (192.59,y+7.875,TOF+5.03)),('PCB_ToF_'+side,))
        for k in PIN6:
            bore=Manifold.cylinder(1.70,.465,.465,32).rotate((0,90,0)).translate((TOF_BACK-.05,y+2.54*k,TOF_PINS))
            assert (pcb^bore).volume()<.001
    # 51° half-angle from the nominal front glass, including a 1 mm setback.
    cone=Manifold.cylinder(3.15,2.5,2.5+3.15*math.tan(math.radians(51)),96)
    check('camera_102deg',cone.rotate((0.,90.,0.)).translate((202.8,0,CZ)),
          ('PCB_Pupil','PCB_Lens','PCB_Rim','PCB_Barrel'))
    for s,side in SIDES:
        y=53*s
        pcb=blocks['PCB_OLED_'+side]
        assert np.allclose(np.subtract(pcb.bounding_box()[4:],pcb.bounding_box()[1:3]),[26.5,27.7])
        for k in PIN4:
            bore=Manifold.cylinder(1.7,.465,.465,32).rotate((0,90,0)).translate((190.15,y+2.54*k,OLED_PINS))
            assert (pcb^bore).volume()<.001
        check('FPC_retainer_'+side,prism((188.05,y-6.,7.50),(189.18,y+6.,11.9)))
        check('display_normal_'+side,prism((193.8,y-11.3,14.15),(203.,y+11.3,25.85)),
              ('F09_Optic','PCB_Pixels_'+side))
        check('OLED_back_'+side,prism((187.8,y-7,12),(190.2,y+7,28)))
        check('OLED_wire_'+side,prism((176.,y-5.,OLED_PINS-.75),(190.2,y+5.,OLED_PINS+.75)))
        # Low-profile leads turn in the gap behind the rear SMD strip.
        y=63*s
        check('ToF_fan_'+side,prism((189.86,y-7.1,-11.25),(192.58,y+7.1,-9.95)))
        check('ToF_riser_'+side,prism((189.86,y-4.6,-10.25),(190.72,y+4.6,3.95)))
        u,v=sorted((31*s,65*s))
        check('ToF_side_'+side,prism((189.85,u,2.20),(191.10,v,4.16)))
        y=31*s
        check('ToF_exit_'+side,prism((179.,y-1.7,21.),(191.02,y+1.7,23.8)))
        check('ToF_up_'+side,prism((189.94,y-1.7,3.),(191.02,y+1.7,23.8)))
    check('ToF_F_exit',prism((140.,-.25,-11.54),(191.02,4.2,-9.64)))
    check('camera_exit',prism((142.,-4.,21.0),(189.55,-.8,24.0)))
    flex_gap={}
    for _,side in SIDES:
        flex=blocks['PCB_OLEDglass_'+side]
        flex_gap[side]=round(flex.min_gap(blocks['F20_Eye_'+side],2.),4)
        assert flex_gap[side]>=.7,flex_gap
    gaps={}
    for n in ['F20_Eye_R','F20_Eye_L','F21_Centre']:
        for other in (['PCB_Camera','PCB_ToF_F'] if 'Centre' in n else
                      ['PCB_OLED_'+n[-1],'PCB_ToF_'+n[-1]]):
            gap=blocks[n].min_gap(blocks[other],1.)
            gaps[other]=round(gap,4)
            assert abs(gap-.25)<.001,(n,other,gap)
    details=dict(scope='Neutral, modeled board envelopes only. Gauge shapes test local wire corridors, not cables, bend radii or a routed harness. Air apertures do not predict reflections or image quality.',
        sha256={f:digest(OUT/f) for f in ('leg.json','frame.json')},
        flex_to_plate_mm=flex_gap,ear_pin_radial_gaps_mm=ears,rear_allowance_mm=gaps,probes=windows,failed=fail)
    print(gaps,fail,flush=True)
    assert not fail
    dump(OUT/'head-clearance.json',details)
if __name__=='__main__':validate()
