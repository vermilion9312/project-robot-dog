"""Measure transverse copper on the two stored EasyEDA Pro inner planes.
This is a geometric screen, not a current-density or thermal simulation.
"""
from math import sin, cos, tan, radians, ceil, pi
from shapely.geometry import Polygon, Point, LineString
from shapely import union_all
from integrate import ROOT, OUT, MM, read, collect, json
from hashlib import sha256

def contour(path):
    # POURED cache uses ten-mil units, unlike editor primitives (mil).
    def xy(x,y):return (x*10*MM,y*10*MM)
    pts=[xy(*path[:2])]
    i=2
    while i<len(path):
        if path[i]=='L':
            i+=1
        elif path[i]=='ARC':
            angle=radians(path[i+1]);a,b=pts[-1];x,y=xy(*path[i+2:i+4])
            i+=4
            if abs(angle)>1e-8:
                dx,dy=x-a,y-b
                t=.5/tan(angle/2)
                cx,cy=(x+a)/2-dy*t,(y+b)/2+dx*t
                n=ceil(abs(angle)/(pi/90))
                for j in range(1,n):
                    c,s=cos(angle*j/n),sin(angle*j/n)
                    pts.append((cx+(a-cx)*c-(b-cy)*s,cy+(a-cx)*s+(b-cy)*c))
            pts.append((x,y))
        else:
            pts.append(xy(*path[i:i+2]))
            i+=2
    # The native loop may end a few floating-point units from its start.
    if abs(pts[-1][0]-pts[0][0])+abs(pts[-1][1]-pts[0][1])<1e-8:pts[-1]=pts[0]
    return [(x,-y) for x,y in pts]

def measure(path):
    d=read(path)[-1]
    fills={json.loads(h['id'])[1]:v['pourFill'] for h,v in collect(d,'POURED')}
    plated=[(v['centerX']*MM,-v['centerY']*MM,v['holeDiameter']*MM) for h,v in collect(d,'VIA')]
    g=json.loads((OUT/'geometry.json').read_bytes())
    plated.extend((v['x']*MM,-v['y']*MM,v['hole'][1]*MM) for c in g['parts'] for v in c['pads']
                  if v['layer']==12 and v['hole'])
    holes=union_all([Point(x,y).buffer(dia/2,32) for x,y,dia in plated])
    report={'pcb_sha256':sha256(path.read_bytes()).hexdigest(),'coordinates':'mm, Y increases from head to rear',
            'scope':'Sum of copper widths across each cut through the stored inner pour, subtracting drill voids. '
                    'Excludes pad copper extending beyond the pour. Parallel spans do not imply uniform current. '
                    'No via entry, local constriction, heating or electrical rating inferred.',
            'y_step_mm':.05,'max_arc_step_deg':2,'planes':{}}
    for h,v in collect(d,'POUR'):
        name=v['netName']
        if v['layerId'] not in (15,16):continue
        form,=fills[h['id']]
        outer,*inner=[contour(p) for p in form['path']]
        area=Polygon(outer,inner)
        if not area.is_valid:raise ValueError(name+' pour geometry')
        assert abs(area.bounds[0]-.662)<.02 and abs(area.bounds[2]-89.338)<.02
        metal=area.difference(holes)
        item=report['planes'][name]={'layer':v['layerId'],'area_mm2':round(metal.area,2)}
        if name not in ('VBAT_PROTECTED','GND'):continue
        lo,hi=(133.2,148.9) if name=='VBAT_PROTECTED' else (108.0,145.6)
        rows=[]
        for step in range(round(lo*20),round(hi*20)+1):
            y=step/20
            cut=metal.intersection(LineString([(0,y),(90,y)]))
            rows.append((cut.length,y,max(seg.length for seg in getattr(cut,'geoms',[cut]))))
        width,y,span=min(rows)
        item.update(y_range_mm=[lo,hi],minimum_summed_width_mm=round(width,2),
                    at_y_mm=y,longest_contiguous_span_there_mm=round(span,2))
    return report

if __name__=='__main__':
    result=measure(ROOT/'RobotDog_Main/pcb/PCB1.epcb2')
    print(result['planes'])
    (OUT/'plane-sections.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
