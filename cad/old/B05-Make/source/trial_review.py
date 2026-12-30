"""Compare the G1 extrusion paths with both gauge formats. All checks are offline."""
import os,hashlib,json
from pathlib import Path
import numpy as np
import trimesh as tm
import shapely as sh
import resvg_py
ROOT=Path(__file__).resolve().parents[1]/'print'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exposures(f,nums):
    paths={i:[] for i in nums}
    x=y=w=None
    n=0
    total=0
    with f.open(encoding='utf8') as stream:
        for raw in stream:
            if raw.startswith(';LAYER_CHANGE'):n+=1
            elif raw.startswith(';WIDTH:'):w=float(raw.split(':')[1])
            elif raw.startswith(';Z:'): assert abs(float(raw.split(':')[1])-.2*n)<1e-4
            elif raw.startswith('G1 '):
                v={a[0]:float(a[1:]) for a in raw.partition(';')[0].split()[1:] if a[0] in 'XYE'}
                u,t=v.get('X',x),v.get('Y',y)
                if n and v.get('E',0)>0 and ('X' in v or 'Y' in v):
                    total+=1
                    if n in paths and (u,t)!=(x,y):paths[n].append([x,y,u,t,w])
                x,y=u,t
    return {k:np.array(x) for k,x in paths.items()},total,n
def section(m,h):
    pts=tm.intersections.mesh_plane(m,[0,0,1],[0,0,h])[:,:,:2]
    for dec in (5,4,3):
        a=pts.round(dec)
        a=a[(a[:,0]!=a[:,1]).any(axis=1)]
        lines=sh.multilinestrings(a)
        if sh.is_empty(sh.boundary(lines)):
            poly=sh.build_area(lines)
            if poly.is_valid and poly.area>0:return poly
    raise ValueError(h)
def evaluate(folder,group):
    base=ROOT/'trial'/folder
    f,=base.glob('*.gcode')
    src,=(ROOT/'gauges'/group).glob('*.3mf')
    s=read(base/'slice.json');c=read(base/'check.json')
    assert sha(f)==s['gcode_sha256']==c['sha256'] and c['status']=='file_checks_passed'
    assert sha(src)==s['sha256'] and not s['estimate_only']
    n=c['layers'];turn=s['bed_turn_degrees']
    mesh=[]
    for file in [src,src.with_suffix('.stl')]:
        m=tm.load_scene(file).to_geometry()
        assert m.body_count==s['components'] and m.is_volume and np.allclose(m.extents,s['size_mm'],atol=.001)
        m.apply_translation([150-m.bounds[:,0].mean(),150-m.bounds[:,1].mean(),-m.bounds[0,2]])
        m.apply_transform(tm.transformations.rotation_matrix(np.radians(turn),[0,0,1],point=[150,150,0]))
        mesh.append(m)
    assert abs(mesh[0].volume/mesh[1].volume-1)<1e-5
    nums=(1,n//2,n)
    paths,total,count=exposures(f,nums)
    assert count==n and total==c['extrusion_segments'],(count,total,c)
    results=[];art=[]
    for k in nums:
        z=k*.2-.1
        p=paths[k]
        assert np.isfinite(p).all() and min(p[:,4])>0
        poly,stl=[section(m,z) for m in mesh]
        delta=poly.symmetric_difference(stl).area
        assert delta/poly.area<1e-4
        parts=sh.get_parts(poly)
        mid=(p[:,:2]+p[:,2:4])*.5
        dist=sh.distance(sh.points(mid),poly)
        channels=sh.linestrings(p[:,:4].reshape(-1,2,2))
        absent=[j for j,part in enumerate(parts) if not sh.contains_xy(part,mid[:,0],mid[:,1]).any()]
        outside=sh.length(sh.difference(channels,poly)).sum()
        print(folder,k,len(parts),len(p),dist.max(),outside,absent,flush=True)
        results.append(dict(layer=k,z_mm=round(.2*k,2),cad_section_mm=round(z,2),sections=len(parts),segment_count=len(p),
                            cad_stl_section_difference_mm2=round(delta,6),unrepresented_sections=absent,
                            segment_midpoint_outside_max_mm=round(float(dist.max()),6),
                            centerline_outside_length_mm=round(float(outside),6)))
        art.append((k,p,parts))
    r=dict(status='sampled_layers_match' if all(not a['unrepresented_sections'] and a['centerline_outside_length_mm']==0 for a in results) else 'review',
           scope='Native G1 positive-E XY centerlines and CAD midplanes at three layers only. Line spread, unselected layers, real print and fit not verified.',
           input_sha256=s['sha256'],stl_sha256=sha(src.with_suffix('.stl')),gcode_sha256=sha(f),bed_turn_degrees=turn,layers=count,extrusion_segments=total,samples=results)
    (base/'layer-review.json').write_text(json.dumps(r,indent=2),'utf8')
    chart(base,mesh[0].extents,art,turn)
def chart(base,ext,art,turn):
    w,h=ext[:2]
    narrow=w<h
    cw,ch=(436,526) if narrow else (604,round(555*h/w)+44)
    W,H=(1460,2*ch+250) if narrow else (1460,3*ch+240)
    factor=min((cw-34)/w,(ch-28)/h)
    a=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Malgun Gothic, sans-serif"><rect width="100%" height="100%" fill="#f2f5f6"/>']
    def t(x,y,l,size=19,color='#24354c',b=400):
        a.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{b}">{l}</text>')
    ident={'01-G01-05':'G01–05  ·  서보와 체결부','02-G06':'G06  ·  저널과 베어링','03-J01':'J01  ·  연결봉 지그'}[base.name]
    t(34,39,'B05     /     K1 MAX     /     0.20 mm',18,'#08766a',700)
    t(32,86,ident,33,'#152940',700)
    t(953,46,'시편 배치 회전각 '+str(turn)+'°    ·    아래쪽이 프린터 문 방향',18)
    t(953,82,'첫 층, 중간 층, 마지막 층을 같은 배율로 표시',18)
    if narrow:
        t(27,196,'모델',20,'#60718c',700)
        t(27,218,'단면',20,'#60718c',700)
        t(27,216+ch,'압출',20,'#097568',700)
        t(27,238+ch,'경로',20,'#097568',700)
    else:
        t(194,132,'모델 단면',21,'#60718c',700)
        t(824,132,'G-code 압출 경로',21,'#097568',700)
    for i,(n,p,parts) in enumerate(art):
        x,y=(95+i*(cw+15),160) if narrow else (192,148+(ch+15)*i)
        if narrow:t(x+4,139,f'{n}층    /    Z {n*.2:.1f} mm',20,'#203247',700)
        else:
            t(34,y+ch/2-4,f'{n}층',24,'#203247',700)
            t(34,y+ch/2+24,f'Z {n*.2:.1f} mm',18)
        for j in (0,1):
            X=x if narrow else x+j*(cw+20)
            Y=y+j*(ch+15) if narrow else y
            a.append(f'<rect x="{X}" y="{Y}" width="{cw}" height="{ch}" rx="12" fill="white" stroke="#d5dfe4"/>')
            a.append(f'<g transform="translate({X+cw/2},{Y+ch/2}) scale({factor},-{factor}) translate(-150,-150)">')
            if not j:
                for part in parts:
                    line=''.join('M'+'L'.join(f'{x0:.4f},{y0:.4f}' for x0,y0 in ring.coords)+'Z' for ring in [part.exterior,*part.interiors])
                    a.append(f'<path d="{line}" fill-rule="evenodd" fill="#778da5"/>')
            else:
                for width in np.unique(p[:,4]):
                    line=''.join(f'M{a0:g},{b0:g}L{c0:g},{d0:g}' for a0,b0,c0,d0,_ in p[p[:,4]==width])
                    a.append(f'<path d="{line}" stroke="#08786b" fill="none" stroke-width="{width}" stroke-linecap="round"/>')
            a.append('</g>')
    t(32,H-24,'각 층 두께의 중앙에서 자른 모델과 실제 G-code의 압출선을 비교했습니다. 이동 경로는 생략했습니다.',18,'#42576f')
    a.append('</svg>')
    svg=''.join(a)
    (base/'layers.svg').write_text(svg,'utf8')
    fonts=[str(Path(os.environ['WINDIR'])/'Fonts'/k) for k in ('malgun.ttf','malgunbd.ttf')]
    (base/'layers.png').write_bytes(resvg_py.svg_to_bytes(svg_string=svg,font_files=fonts,skip_system_fonts=True,font_family='Malgun Gothic'))
if __name__=='__main__':
    for folder,group in [('01-G01-05','fit'),('02-G06','g06'),('03-J01','jig')]:evaluate(folder,group)

