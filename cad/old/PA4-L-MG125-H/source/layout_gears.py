"""Read actual reducer and floor sections from the SolidCraft neutral CAD faces."""
from section_diff import read_part
from leg_view import path
from pathlib import Path
import numpy as np
import shapely as sh
D=Path(__file__).resolve().parents[1]

def section(f,n,y,axis=1):
    # Draw XZ on the gear plane and XY on the floor plane.
    v,ix=read_part(f,n)
    t=v[ix]
    t=t[(t[:,:,axis].min(axis=1)<y)&(t[:,:,axis].max(axis=1)>=y)]
    a=t.reshape(-1,3)
    b=t[:,[1,2,0]].reshape(-1,3)
    def coords(idx):
        i,j=a[idx],b[idx]
        p=i+((y-i[:,axis])/(j[:,axis]-i[:,axis]))[:,None]*(j-i)
        return p[:,[0,3-axis]]*[1,-1]
    u=coords((a[:,axis]<y)&(b[:,axis]>=y))
    w=coords((b[:,axis]<y)&(a[:,axis]>=y))
    area=sh.build_area(sh.multilinestrings(sh.linestrings(np.stack([u,w],axis=1).round(6))))
    assert area.is_valid and area.area>150,(n,area.geom_type,area.area)
    return area

def draw_profile(f,n):
    # D through G share the Y −88.6 horn plane. C is 5 mm farther out.
    y=-96.37 if f.parents[1].name.endswith("-C") else -91.37
    area=section(f,'G_'+n,y)
    assert area.geom_type=='Polygon',(n,area.geom_type,area.area)
    return path(area.simplify(.003))

def profiles(d):
    return {n:draw_profile(d/'evidence/leg.json',n) for n in ['HPinion','HSector','KPinion','KSector']}

FLOOR_Z=-24.57
def floor(d):
    f=d/'evidence/frame.json'
    solids=[section(f,n,FLOOR_Z,axis=2) for n in ('F01_Front','F02_Rear')]
    assert not solids[0].intersects(solids[1])
    return sh.union_all(solids,grid_size=.00001)

def floor_comparison():
    before=floor(D.parent/'old/PA4-L-MG125-F')
    after=floor(D)
    extra=sh.difference(after,before,grid_size=.00001)
    assert extra.area>10000 and after.area>before.area
    return dict(z=FLOOR_Z,original=path(before.simplify(.04)),updated=path(after.simplify(.04)),
                added=path(extra.simplify(.04)),section_gain_mm2=round(extra.area,2))
