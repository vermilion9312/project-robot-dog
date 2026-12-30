"""Display the two bare limb shells and the measured cross sections in the comparison page."""
from section_diff import *
import shapely as sh

def path(geom):
    out=[]
    for g in sh.get_parts(geom):
        if g.geom_type!="Polygon":continue
        for l in [g.exterior,*g.interiors]:
            if l.length<.01:continue
            out.append('M'+' '.join(f'{x:.4f},{y:.4f}' for x,y in l.coords)+'Z')
    return ''.join(out)

def profiles():
    data=json.loads((ROOT/'evidence/section-diff.json').read_text('utf8'))['parts']
    for part,row in data.items():
        row['shape']={}
        for rev,f in REVS.items():
            v,faces=read_part(f,part)
            tri=v[:,[0,2]][faces]*[1.,-1.]
            polys=sh.polygons(tri)
            sel=polys[sh.area(polys)>1e-7]
            body=sh.union_all(sel,grid_size=.00001)
            row['shape'][rev]=path(body.simplify(.035))
            b=prepare(f,part)
            for label,value in row['sections_by_fraction'].items():
                a,lo,hi=b
                t=float(label)
                tr=a[(lo<t)&(t<=hi)]
                start,end=tr.reshape(-1,3),tr[:,[1,2,0]].reshape(-1,3)
                def at(ix):
                    p,q=start[ix],end[ix]
                    return p[:,1:]+(q[:,1:]-p[:,1:])*((t-p[:,0])/(q[:,0]-p[:,0]))[:,None]
                p=at((start[:,0]<t)&(t<=end[:,0]))
                q=at((end[:,0]<t)&(t<=start[:,0]))
                lines=sh.linestrings(np.stack((p,q),axis=1).round(6))
                section=sh.build_area(sh.multilinestrings(lines))
                assert abs(section.area-value[rev]['area_mm2'])<.003,(part,t,section.area,value[rev])
                x,y,X,Y=section.bounds
                value[rev]['path']=path(section.simplify(.005))
                value[rev]['center']=[round((x+X)/2,4),round((y+Y)/2,4)]
    return list(data.values())
if __name__=='__main__':
    data=profiles()
    print('All 28 graphic areas confirmed.')
    (ROOT/'evidence'/'comparison-profiles.json').write_text(json.dumps(data,separators=(',',':')),'utf8')
