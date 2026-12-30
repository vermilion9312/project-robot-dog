"""Read actual profiles of the two reducer stations from the neutral CAD faces."""
from section_diff import read_part
from leg_view import path
from pathlib import Path
import numpy as np
import shapely as sh
D=Path(__file__).resolve().parents[1]

def draw_profile(f,n):
    # The D/E/F horn plane is Y -88.6. C is offset by 5 mm. Sample the middle of the 5.6 mm gears.
    y=-96.37 if f.parents[1].name.endswith("-C") else -91.37
    v,ix=read_part(f,'G_'+n)
    t=v[ix]
    t=t[(t[:,:,1].min(axis=1)<y)&(t[:,:,1].max(axis=1)>=y)]
    a=t.reshape(-1,3)
    b=t[:,[1,2,0]].reshape(-1,3)
    def coords(idx):
        i,j=a[idx],b[idx]
        p=i+((y-i[:,1])/(j[:,1]-i[:,1]))[:,None]*(j-i)
        return p[:,[0,2]]*[1,-1]
    u=coords((a[:,1]<y)&(b[:,1]>=y))
    w=coords((b[:,1]<y)&(a[:,1]>=y))
    area=sh.build_area(sh.multilinestrings(sh.linestrings(np.stack([u,w],axis=1).round(6))))
    assert area.is_valid and area.area>150 and area.geom_type=='Polygon',(n,area.geom_type,area.area)
    return path(area.simplify(.003))

def profiles(d):
    return {n:draw_profile(d/'evidence/leg.json',n) for n in ['HPinion','HSector','KPinion','KSector']}
