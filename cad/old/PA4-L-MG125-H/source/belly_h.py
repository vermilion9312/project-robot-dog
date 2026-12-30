"""Flat exterior and inward stiffening. All values relative to assembly in mm."""
from shapely.geometry import Polygon,box
from drive import bar,disc,outline
from shapely.ops import unary_union
from shapely import affinity
LOW=-28.
def belly(side):
    from hull import anchors,seam,posts,pads,ends,wings
    # Same outer reaches as existing mounts. No bosses on the external side.
    low=abs(ends(side)[0][0])
    def mirror(pts):return [(abs(x),y) for x,y in pts]
    docks=mirror(anchors(side))
    pylon=mirror(posts(side))
    board=mirror(pads(side)+[p for p in pads(0) if p[0]*side>0])
    fixing=mirror(seam(side)+ends(side)+wings(side))
    belt=[box(.22,-51.2,176,51.2),box(.22,-60,17.5,60)]
    ribs=[bar((2.1,0),(183,0),2.4),bar((1.87,-57),(1.87,57),2.26)]
    for y in (-1,1):
        e=low,y*abs(ends(side)[0][1])
        for u in [((174,46*y),(183,y*10),10.6),((183,10*y),(183,0),10.6),((183,10*y),e,11.7),((14,y*54),(6,y*54),12.6)]:
            belt.append(bar(*u))
        belt.append(Polygon([(17,y*59.4),(31,y*51),(17,y*46)]))
        belt.append(Polygon([(171,50*y),(186,12*y),(186,0),(171,0)]))
        ribs+=[bar((2.0,47*y),(175,47*y),2.55),bar((2.0,28*y),(176,28*y),1.92),
           bar((14,54*y),(14,0),2.4),bar((14,53*y),(2.1,53*y),2.4),bar((14,38*y),(51.5,10*y),1.92),
           bar((51.5,10*y),(183,10*y),1.88),bar((14,47*y),(56,0),1.94),bar((56,0),(102,47*y),1.94),
           bar((102,47*y),(145,0),1.94),bar((145,0),(176,46*y),1.94),
           bar((174,46*y),(183,10*y),2.5),bar((182,10*y),e,3.2),bar((183,10*y),(183,0),2.4)]
        for x in sorted(set(p[0] for p in docks)):ribs.append(bar((x,0),(x,47*y),2.6))
    for x,y in board:
        u=10 if abs(y)<25 else 47
        ribs.extend([disc((x,y),4.3),bar((x,u if y>0 else -u),(x,y),2.6)])
    ribs.extend(disc(p,4.9) for p in pylon)
    for p in docks+fixing:
        r=5.65 if p in docks else 5.20
        belt.append(disc(p,r+.40))
        ribs.append(disc(p,r))
    belt.extend(disc(p,5.5) for p in pylon)
    def soften(shapes,r):
        q=unary_union(shapes).buffer(r,quad_segs=3).buffer(-r,quad_segs=3)
        q=q.intersection(box(.22,-62,206,62))
        return q if side>0 else affinity.scale(q,xfact=-1,origin=(0,0))
    outer=Polygon(soften(belt,2.8).exterior).simplify(.14)
    grid=soften(ribs,1.12).simplify(.14)
    assert outer.is_valid and grid.is_valid and outer.contains(grid),str((grid-outer))[:280]
    return outer,grid
if __name__=='__main__':
    for s in (1,-1):
        a,b=belly(s)
        print(s,a.area,b.area,len(b.interiors),a.area*1.2+b.area*3.4,sum(map(len,outline(b))))
