"""Nominal stresses from the same H load for both layouts. Pure geometry comparison."""
from pathlib import Path
from math import pi
import json
D=Path(__file__).resolve().parents[1]
read=lambda n:json.loads((D/'evidence'/n).read_text('utf8'))
loads=read('link-loads.json')
data=read('section-diff.json')
mode=max(loads['modes'],key=lambda k:loads['modes'][k]['reaction105']['N'])
peak=loads['modes'][mode]['reaction105']
force=peak['N']
# local Y = -113.1 mm reference plane, -135.6 mm MR105ZZ race centre.
arm=135.6-113.1
hole=3.42  # conservative full bore, U blind stops 7.1 mm outboard of web.
metrics={}
for k,diam,eye,width,depth,wcut,dcut in [('C',8.4,13.9,5.8,4.8,2.6,3.2),('H',11.,16.,8.,6.,0.,0.)]:
    # Slot through the outside face; dimension from uncut inside face.
    a=width*depth
    b=wcut*dcut
    y=(a*depth/2-b*(depth-dcut/2))/(a-b)
    ix=width*depth**3/12+a*(depth/2-y)**2-wcut*dcut**3/12-b*(depth-dcut/2-y)**2
    iy=depth*width**3/12-dcut*wcut**3/12
    z=pi*(diam**4-hole**4)/(32*diam)
    metrics[k]=dict(P08_area_mm2=a-b,P08_Imin_mm4=min(ix,iy),P08_eye_min_radial_ligament_mm=eye/2-5.35,
        P08_centroid_from_race_mm=y-3,P08_axial_mean_MPa=force/(a-b),
        P07_diameter_mm=diam,P07_nominal_Z_mm3=z,P07_bending_MPa=force*arm/z)
e=dict(assumptions='One common tensile load at the H quasi-static maximum with 105% biased reaction. Uniform net axial stress at the P08 midspan. P07 post carries entire load at the bearing centre, idealized annular cantilever at the web face. M3 load sharing, preload, stress concentration, flexure, fillets, manufacturing, fatigue and shock omitted. Not allowable or failure stresses.',
    source='link-loads.json',mode=mode,**peak,P07_arm_mm=arm,P07_hole_mm=hole,metrics=metrics)
assert abs(metrics['H']['P08_area_mm2']-48)<.001
assert abs(metrics['C']['P08_area_mm2']-19.52)<.001
(D/'evidence'/'member-check.json').write_text(json.dumps(e,indent=2),'utf8')
print(mode,peak)
for key,val in metrics.items():print(key,val)
