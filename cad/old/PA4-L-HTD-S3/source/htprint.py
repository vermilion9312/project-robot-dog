"""Right-front module. Build printable-only K1 Max geometry, then reopen and validate.
Run python -B source/htprint.py from this revision. Select R or L for one side.
Unchanged plates can be retained only after comparing every source triangle.
"""
import csv
from collections import Counter, defaultdict
import gc
from hashlib import sha256
from html import escape
import json
import mmap
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from xml.parsers import expat
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import numpy as np
import shapely as sh
import trimesh as tm

D=Path(__file__).resolve().parents[1]
REV='PA4-L-HTD-S3'
HAND='R'
BED=300.0
EDGE=12.0
GAP=14.0
COLORS={'#48484b':'건메탈','#323c48':'건메탈','#181e25':'블랙','#d71d23':'레드',
        '#26282d':'블랙','#e7e8dc':'아이보리','#ff6426':'오렌지'}
TRIAL={'P01','P03','P04','P10','P25','P27','P28'}
def trial(n):
    return n.split('_')[0] in TRIAL

def require(condition, text):
    if not condition: raise ValueError(text)

def read(path): return json.loads(path.read_text(encoding='utf-8-sig'))
def write(path, value): path.write_text(value,encoding='utf-8')
def digest(path):
    h=sha256()
    with path.open('rb') as f:
        while block:=f.read(2**20): h.update(block)
    return h.hexdigest()

def inputs(test):
    if test:
        base=D.parent/'B05-PA4-L'
        selected=read(base/'parts_legs.json')
        metadata={r['id'][2:]:dict(r,axis=[r['axis'],r['sign']],category='print') for r in selected if r['hand']=='R'}
        return base/'unit.json',metadata,read(base/'evidence/unit.json')
    ev=D/'evidence'
    return ev/'mesh.json',read(ev/'meta.json'),read(ev/'unit.json')

def bodies(path, keep):
    # Parse one SolidCraft body at a time and skip fasteners without decoding.
    with path.open('rb') as src:
        with mmap.mmap(src.fileno(),0,access=mmap.ACCESS_READ) as buf:
            start=buf.find(b'"bodies":[')
            require(start>=0,'SolidCraft snapshot missing bodies')
            p=re.compile(rb'\{"name":"([^"]+)","material":')
            marks=[(i.start(),i[1].decode('utf8')) for i in p.finditer(buf,start)]
            end=[a for a,_ in marks[1:]]+[len(buf)]
        for (i,n),j in zip(marks,end,strict=True):
            if n not in keep:continue
            src.seek(i)
            body,_=json.JSONDecoder().raw_decode(src.read(j-i).decode('utf8'))
            require(body['closed'],n+' non-closed SolidCraft mesh')
            v=np.array(body['positions'],dtype=float).reshape(-1,3)
            f=np.concatenate([np.array(z['triangles'],dtype=np.int32).reshape(-1,3) for z in body['faces']])
            del body
            yield n,v,f
            del v,f

def check(m,n):
    # A closed, consistently oriented, connected solid has exactly one
    # ascending and one descending triangle edge for each unordered pair.
    f=m.faces
    k=len(m.vertices)
    u=f.ravel()
    v=f[:,[1,2,0]].ravel()
    asc=u<v
    require(np.all(u!=v),n+' degenerate edges')
    a=u[asc]; b=v[asc]
    left=np.sort(k*a+b)
    right=np.sort(k*v[~asc]+u[~asc])
    require(np.array_equal(left,right) and np.all(np.diff(left)>0),n+' open or inconsistent')
    # Parallel union of vertex sets, compressing paths each pass.
    root=np.arange(k)
    while True:
        x=root[a]; y=root[b]
        if np.array_equal(x,y):break
        np.minimum.at(root,np.maximum(x,y),np.minimum(x,y))
        while not np.array_equal(root,root[root]):root=root[root]
    require(root.max()==0,n+' disconnected solids')
    require(np.isfinite(m.vertices).all() and abs(m.bounds[0,2])<1e-4 and .2<=m.extents[2]<=299,n+' bed reference')

def volume(m):
    a,b,c=m.triangles.transpose(1,0,2)
    return float(np.sum(np.einsum('ij,ij->i',a,np.cross(b,c))))/6

def layer_shape(m,level=.10):
    """Exact horizontal mid-layer area by clipping oriented triangle projections.
    By the divergence theorem the cap contribution equals minus the signed area
    of all surface triangles below level, projected onto XY.
    """
    z=np.sort(m.triangles[:,:,2],axis=1)
    a,b,c=z.T
    frac=(c<=level).astype(float)
    low=(a<level)&(b>=level)
    high=(b<level)&(c>level)
    frac[low]=(level-a[low])**2/((b[low]-a[low])*(c[low]-a[low]))
    frac[high]=1-(c[high]-level)**2/((c[high]-a[high])*(c[high]-b[high]))
    return float(-np.dot(m.face_normals[:,2]*m.area_faces,frac))

def downward(m):
    nz=m.face_normals[:,2]
    bed=(m.triangles[:,:,2].max(axis=1)<1.e-5)&(nz<-.999)
    risk=(nz<=-np.sqrt(.5)+1e-7)&~bed
    return bed,risk

def orient(v,f,axis,sign):
    """Print axis from CAD. Pure rotations only, preserving right handedness."""
    i='XYZ'.index(axis)
    q=v[:,[(i+1)%3,(i+2)%3,i]].copy()
    q[:,1:]*=sign
    q-=q.min(axis=0)
    m=tm.Trimesh(q,f,process=False)
    m.merge_vertices()
    if volume(m)<0:m.invert()
    m._cache.clear()
    return m

def make_part(path,n,v,f,item,geo):
    axis,sign=item['axis']
    require(axis in ('X','Y','Z') and sign in (-1,1),n+' print normal')
    mesh=orient(v,f,axis,sign)
    require(geo['closed'] and geo['volume']>0,n+' native unclosed')
    native=np.array([geo['box'][s] for s in ('min','max')])
    delta=np.max(np.abs(np.array([v.min(0),v.max(0)])-native))
    require(delta<.12,n+' mesh misplaced '+str(delta))
    file='parts/'+n+'.stl'
    mesh.export(path/file)
    # Binary STL stores independent corners. Verify every corner before
    # reusing the CAD face indices to recover topology, with no auto repair.
    dtype=np.dtype([('normal','<f4',3),('tri','<f4',(3,3)),('flags','<u2')])
    with (path/file).open('rb') as src:
        src.seek(80)
        count=int.from_bytes(src.read(4),'little')
        require(count==len(mesh.faces),n+' STL triangle count')
        raw=np.fromfile(src,dtype=dtype)
        require(len(raw)==count and np.array_equal(raw['tri'],mesh.triangles.astype('<f4')),n+' STL data')
    del raw
    m=tm.Trimesh(mesh.vertices.astype('<f4'),mesh.faces,process=False)
    del mesh
    require(len(np.unique(np.ascontiguousarray(m.vertices,dtype='<f8').view('V24')))==len(m.vertices),n+' STL rounded vertices merge')
    check(m,n+' STL')
    err=abs(volume(m)/geo['volume']-1)*100
    require(err<.5,n+' CAD/STL volume discrepancy '+str(err))
    bed,risk=downward(m)
    contact=float(m.area_faces[bed].sum())
    first=layer_shape(m)
    danger=max(0.,float(-np.dot(m.area_faces[risk],m.face_normals[risk,2])))
    require(first>1,n+' insufficient first-layer section')
    require(contact>=1,n+' no flat contact surface. Reorient part.')
    cadcolor=item['color'].lower()
    require(re.fullmatch('#[0-9a-f]{6}',cadcolor),n+' invalid body color')
    # Similar dark greys in CAD denote the same physical filament.
    color={'#33383e':'#48484b','#323c48':'#48484b'}.get(cadcolor,cadcolor)
    tpu=n.startswith('P19_') or 'TPU' in item.get('material','').upper()
    row=dict(id=n,name=item['name'],material=('TPU 95A' if tpu else 'Hyper PLA'),
        color=color,cadColor=cadcolor,colorName=COLORS.get(color,color),quantity=1,file=file,axis=axis,sign=sign,
        dimensions=m.extents.round(4).tolist(),triangleCount=len(m.faces),
        volume=round(geo['volume'],5),volumeErrorPct=round(float(err),6),
        firstLayerSection_mm2=round(first,3),bedContact_mm2=round(contact,3),
        reviewProjected_mm2=round(danger,3),nativeBoundsError_mm=round(float(delta),6),
        sha256=digest(path/file))
    m._cache.clear()
    return m,row

def family(n,r):
    """Print hub adapters and actuator interfaces early for fit trials."""
    idx=int(n[1:3]) if re.match(r'P\d\d',n) else 0
    color=r['color']
    if trial(n): k=0
    elif r['material']=='TPU 95A': k=6
    elif color=='#d71d23': k=3
    elif color=='#e7e8dc': k=4
    elif color=='#181e25': k=5
    elif idx in (5,6,8,17): k=2
    else: k=1
    return (k,color)

def arrange(names,meshes):
    # Bottom-left packing with free vertical-axis rotations. Preserve all floors.
    queue=sorted(names,key=lambda n:(-np.prod(meshes[n].extents[:2]),n))
    while queue:
        boxes=[]
        skipped=[]
        for n in queue:
            w0,h0=map(float,meshes[n].extents[:2])
            choices=[]
            for rot,w,h in [(0,w0,h0),(90,h0,w0)]:
                for y in sorted({0.}|{b[1]+b[3]+GAP for b in boxes}):
                    if y+h>BED-2*EDGE: continue
                    for x in sorted({0.}|{b[0]+b[2]+GAP for b in boxes}):
                        if x+w>BED-2*EDGE: continue
                        if all(max(x-a-c,a-x-w,y-b-d,b-y-h)>=GAP-.0001 for a,b,c,d,*_ in boxes):
                            choices.append((max(x+w,y+h),x+y,y,x,w,h,rot))
            if not choices:skipped.append(n);continue
            _,_,y,x,w,h,rot=min(choices)
            boxes.append((x,y,w,h,rot,n))
        require(boxes,'Part too large for K1 Max '+str(queue))
        cx=(BED-max(x+w for x,y,w,h,*_ in boxes))/2
        cy=(BED-max(y+h for x,y,w,h,*_ in boxes))/2
        yield [dict(id=n,x=x+cx,y=y+cy,w=w,h=h,rotation=rot) for x,y,w,h,rot,n in boxes]
        queue=skipped

def boundary(m,mask):
    """Visible region from projected triangle seams; closed loops in plan view."""
    f=m.faces[mask]
    if not len(f):return ''
    e=f[:,[0,1,1,2,2,0]].reshape(-1,2)
    key=e.min(axis=1)*np.int64(len(m.vertices))+e.max(axis=1)
    _,i,c=np.unique(key,return_index=True,return_counts=True)
    nxt=defaultdict(list)
    for u,v in e[i[c==1]]:nxt[int(u)].append(int(v))
    paths=[]
    while nxt:
        a=b=next(iter(nxt))
        ids=[]
        while True:
            ids.append(b)
            q=nxt[b].pop()
            if not nxt[b]:del nxt[b]
            b=q
            if b==a:break
        xy=m.vertices[ids,:2]
        line=sh.LineString(np.vstack((xy,xy[0]))).simplify(.035,preserve_topology=False)
        if len(line.coords)>3:
            paths.append('M'+'L'.join(f'{x:.3f},{300-y:.3f}' for x,y in list(line.coords)[:-1])+'Z')
    return ''.join(paths)

def drawing(path,plate,placed,review=False):
    """Two independent drawings per plate. Review is geometric, not generated support."""
    title=escape(plate['id']+'   ·   '+plate['material']+'   ·   '+plate['colorName'])
    labels=('청록   바닥 접촉면     /     주황   검토할 하향면     /     회색   외곽' if review
            else f"{HAND}   /   {len(placed)}개  ·  {1 if HAND=='C' else 2}회   /   위에서 본 배치")
    out=[f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="-18 -26 336 350" font-family="Malgun Gothic,sans-serif" fill="#182534">
<title>{title} · {labels}</title>
<defs><pattern id="grid" width="10" height="10" patternUnits="userSpaceOnUse"><path d="M10 0H0V10" fill="none" stroke="#e3e8ed" stroke-width=".4"/></pattern>
<pattern id="major" width="50" height="50" patternUnits="userSpaceOnUse"><rect width="50" height="50" fill="url(#grid)"/><path d="M50 0H0V50" fill="none" stroke="#bfcbd4" stroke-width=".55"/></pattern></defs>
<rect x="-18" y="-26" width="336" height="350" fill="#f4f7fa"/>
<rect x="-18" y="-26" width="336" height="19" fill="#1c3042"/><rect x="-18" y="-26" width="6" height="19" fill="#d71d23"/>
<text x="0" y="-14" font-size="7" fill="white" font-weight="bold">{title}</text>
<text x="300" y="-14" font-size="5.2" fill="white" text-anchor="end">{"하향면 검토" if review else "출력 배치"}</text>
<rect width="300" height="300" fill="white"/><rect width="300" height="300" fill="url(#major)" stroke="#657687" stroke-width=".5"/>
<rect x="{EDGE}" y="{EDGE}" width="{300-2*EDGE}" height="{300-2*EDGE}" stroke="#8598aa" stroke-dasharray="2 2" stroke-width=".4" fill="none"/>
<g font-size="4.4" font-family="monospace">''']
    for i in range(0,301,50):
        out.append(f'<text x="{i}" y="307" text-anchor="middle">{i}</text><text x="-3" y="{301-i}" text-anchor="end">{i}</text>')
    out.append('</g>')
    for n,m in placed.items():
        top=boundary(m,m.face_normals[:,2]>1e-6)
        color=plate['color'] if not review else '#cbd4dc'
        out.append(f'<g><title>{escape(n)}</title><path d="{top}" stroke="#1f364b" stroke-width=".32" fill="{color}"/>')
        if review:
            bed,risk=downward(m)
            out.append(f'<path d="{boundary(m,bed)}" fill="#09776d"/><path d="{boundary(m,risk)}" fill="#ed712c" opacity=".9"/>')
        else:
            high=(m.face_normals[:,2]>1e-6)&(m.triangles_center[:,2]>m.extents[2]*.68)
            out.append(f'<path d="{boundary(m,high)}" fill="#fff" opacity=".18"/>')
        label=escape(n.split('_')[0])
        x=m.bounds[:,0].mean()
        y=300-m.bounds[0,1]+6.6
        out.append(f'<text x="{x:.3f}" y="{y:.3f}" text-anchor="middle" font-size="5.4" font-weight="bold">{label}</text></g>')
        m._cache.clear()
    out.append(f'''<text x="0" y="317" font-size="5" font-weight="bold">{labels}</text>
<text x="300" y="317" text-anchor="end" font-size="5">K1 MAX   /   300 × 300 mm</text></svg>''')
    name=plate['supportPreview' if review else 'preview']
    write(path/name,''.join(out))
    ET.parse(path/name)

def verify_3mf(stream,pid,placed):
    """Compare every triangle and vertex to the verified STL in bed space.
    Process one object at a time, avoiding a multi-hundred MB XML tree.
    """
    objects={}
    items=[]
    def start(tag,attrs):
        nonlocal n,f,v,vi,fi
        tag=tag.rsplit('}',1)[-1]
        if tag=='model':
            require(attrs['unit']=='millimeter',pid+' units')
        elif tag=='object':
            n=attrs['name']
            require(n in placed and n not in objects.values(),pid+' unexpected object '+n)
            objects[attrs['id']]=n
            vi=fi=0
            v=np.empty_like(placed[n].vertices)
            f=np.empty_like(placed[n].faces)
        elif tag=='vertex':
            v[vi]=attrs['x'],attrs['y'],attrs['z']
            vi+=1
        elif tag=='triangle':
            f[fi]=attrs['v1'],attrs['v2'],attrs['v3']
            fi+=1
        elif tag=='item':
            items.append(objects[attrs['objectid']])
            if 'transform' in attrs:
                mat=np.array(attrs['transform'].split(),float).reshape((4,3))
                require(np.array_equal(mat,np.eye(4,3)),pid+' extra transform')
    def end(tag):
        nonlocal f,v
        if tag.rsplit('}',1)[-1]=='object':
            m=placed[n]
            require((vi,fi)==(len(m.vertices),len(m.faces)),n+' 3MF size')
            require(np.allclose(v,m.vertices,rtol=0,atol=1e-7),n+' 3MF vertices')
            require(np.array_equal(f,m.faces),n+' 3MF topology')
            f=v=None
    n=f=v=vi=fi=None
    parser=expat.ParserCreate(namespace_separator='}')
    parser.StartElementHandler=start
    parser.EndElementHandler=end
    parser.ParseFile(stream)
    require(sorted(items)==sorted(placed),pid+' build list')

def make_plate(path,no,items,meshes,rows,pid=None):
    pid=pid or f'{HAND}-{no:02d}'
    first=rows[items[0]['id']]
    base='plates/'+pid
    placed={}
    scene=tm.Scene()
    gaps=[];margins=[];hulls=[]
    for x in items:
        n=x['id']
        row=rows[n]
        row['plate']=pid
        require(all(row[k]==first[k] for k in ('color','material')),pid+' mixed plate')
        m=meshes[n].copy()
        if x['rotation']:
            m.apply_transform(tm.transformations.rotation_matrix(np.pi/2,[0,0,1]))
        m.apply_translation(np.array([x['x'],x['y'],0])-m.bounds[0])
        m.units='mm'
        scene.add_geometry(m,node_name=n,geom_name=n)
        placed[n]=m
        hull=sh.convex_hull(sh.multipoints(m.vertices[:,:2]))
        gaps.extend(float(hull.distance(other)) for other in hulls)
        hulls.append(hull)
        margins.append(float(np.min([m.bounds[0,:2],300-m.bounds[1,:2]])))
    require(min(margins)>=EDGE-1e-4 and min(gaps,default=GAP)>=GAP-1e-4,pid+' packing')
    file=base+'.3mf'
    scene.export(path/file)
    with ZipFile(path/file) as z:
        require(z.testzip() is None and not any('gcode' in s.lower() for s in z.namelist()),pid+' file contents')
        with z.open('3D/3dmodel.model') as model:
            verify_3mf(model,pid,placed)
    require(np.allclose(scene.bounds[:,:2].mean(0),[150.,150.],atol=1e-4),pid+' centre')
    plate=dict(id=pid,model3mf=file,quantity=len(items),repeat=1,items=items,material=first['material'],
        color=first['color'],colorName=first['colorName'],dimensions=scene.extents.round(4).tolist(),
        minBedMargin_mm=round(min(margins),4),minHullGap_mm=round(min(gaps),4) if gaps else None,
        volume_mm3=round(sum(volume(m) for m in placed.values()),4),sha256_3mf=digest(path/file),
        preview=base+'.svg',supportPreview=base+'-support.svg')
    drawing(path,plate,placed)
    drawing(path,plate,placed,True)
    print(pid,len(placed),'parts',plate['dimensions'],flush=True)
    return plate

def run_side(hand):
    global HAND
    HAND=hand;test=False
    src,meta,geo=inputs(test)
    keep={n for n,i in meta.items() if i.get('category')=='print'}
    require(keep and all(re.fullmatch(r'[A-Za-z0-9_\-]+',n) for n in keep),'Missing or malformed part list')
    root=D/'print'/HAND
    root.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=root,prefix='test-' if test else 'stage-') as td:
        path=Path(td)
        for sub in ('parts','plates'):(path/sub).mkdir()
        rows={};meshes={};groups=defaultdict(list)
        retained=[]
        prior=D.parent/'PA4-L-HTD-S2'
        other={n for n in keep if not trial(n) and n[:3] not in ('P05','P06','P17','P08','P19')}
        if '--all' not in sys.argv and (prior/'evidence/mesh.json').is_file():
            old=read(prior/'print'/hand/'catalog.json')
            def stamps(file):
                return {n:sha256(v.tobytes()+f.tobytes()).hexdigest() for n,v,f in bodies(file,other)}
            reroll='--reroll' in sys.argv
            if reroll:
                old=read(root/'catalog.json')
                other={n for n in keep if not trial(n)}
                before={r['id']:r['cad_sha256'] for r in old['parts'] if r['id'] in other}
                require(old['revision']==REV and set(before)==other,'missing same-version plate validation')
                for r in old['parts']:
                    n=r['id']
                    if n not in other:continue
                    axis,sign=meta[n]['axis']
                    if hand=='L' and axis=='Y':sign*=-1
                    require((r['axis'],r['sign'],r['name'])==(axis,sign,meta[n]['name']),n+' changed orientation or label')
                require(before==stamps(src),'CAD change outside the cartridge')
            else:
                before=stamps(prior/'evidence/mesh.json')
                require(old['source_sha256']==digest(prior/'evidence/mesh.json'),'previous leg source')
            if reroll or (set(before)==other and before==stamps(src)):
                if not reroll:
                    past=read(prior/'evidence/meta.json')
                    require(all(meta[n]==past[n] for n in other),'changed orientation or print labels')
                rows.update({r['id']:r for r in old['parts'] if r['id'] in other})
                for n,r in rows.items():r['cad_sha256']=before[n]
                retained=old['plates'][1:] if reroll else [old['plates'][i-1] for i in (2,4,5,6)]
                import shutil
                for r in rows.values():
                    shutil.copyfile(root/r['file'],path/r['file'])
                    require(digest(root/r['file'])==r['sha256'],r['id']+' changed STL')
                for r in retained:
                    require(digest(root/r['model3mf'])==r['sha256_3mf'],r['id']+' changed 3MF')
                    for key in ['model3mf','preview','supportPreview']:
                        shutil.copyfile(root/r[key],path/r[key])
                print(hand,'unchanged plates',len(retained),flush=True)
        for n,v,f in bodies(src,keep-set(rows)):
            require(n not in rows,'Duplicate '+n)
            stamp=sha256(v.tobytes()+f.tobytes()).hexdigest()
            if n=='P06_Shin':
                # Place the broad knee / inlay face down, not the end of the new 33 mm ankle.
                meta[n]['axis']=['Y',1]
            if n=='P19_Sole':
                # Put the TPU fastening tab on the bed. It changed sides in S3.
                meta[n]['axis']=['Y',-1]
            if HAND=='L':
                v[:,1]*=-1;f=f[:,::-1]
                bx=geo[n]['box'];bx['min'][1],bx['max'][1]=-bx['max'][1],-bx['min'][1]
                if meta[n]['axis'][0]=='Y':meta[n]['axis'][1]*=-1
            meshes[n],rows[n]=make_part(path,n,v,f,meta[n],geo[n])
            rows[n]['cad_sha256']=stamp
            groups[family(n,rows[n])].append(n)
            r=rows[n]
            print(n,r['bedContact_mm2'],r['firstLayerSection_mm2'],r['reviewProjected_mm2'],r['volumeErrorPct'],flush=True)
            gc.collect()
        require(rows.keys()==keep,'Missing geometry '+str(keep-rows.keys()))
        if not test:
            require(TRIAL<={n.split('_')[0] for n in rows},'Missing trial parts')
        plates=[]
        for k,names in sorted(groups.items()):
            for boxes in arrange(names,meshes):
                plates.append(make_plate(path,k[0]+1 if retained else len(plates)+1,boxes,meshes,rows))
                for b in boxes:del meshes[b['id']]
                gc.collect()
        plates.extend(retained)
        plates.sort(key=lambda p:p['id'])
        require([p['id'] for p in plates]==[f'{hand}-{i:02d}' for i in range(1,8)],'Unexpected plate split')
        require(Counter(x['id'] for p in plates for x in p['items'])==Counter(keep),'Part count')
        if not test:
            require({x['id'].split('_')[0] for x in plates[0]['items']}==TRIAL,'First plate must include the complete roll-axis fixture')
        report=dict(revision=REV,source_sha256=digest(src),printer='Creality K1 Max',bed=[300]*3,
            units='mm',nozzle=.4,edge=EDGE,gap=GAP,quantity=len(rows),unique=len(rows),
            parts=[rows[n] for n in sorted(rows)],plates=plates,runs=len(plates),sliced=False)
        import htprint_page
        report['copies']=2;report['hand']=HAND
        report['quantity']=2*len(rows)
        for r in report['parts']:r['quantity']=2
        for r in report['plates']:r['repeat']=2
        write(path/'catalog.json',json.dumps(report,ensure_ascii=False,indent=1))
        with (path/'parts.csv').open('w',newline='',encoding='utf-8-sig') as o:
            table=csv.writer(o);table.writerow(['ID','판 번호','부품명','수량','소재','색상','STL'])
            for x in report['parts']:table.writerow([x['id'],x['plate'],x['name'],2,x['material'],x['colorName'],x['file']])
        write(path/'README.md',('오른쪽' if hand=='R' else '왼쪽')+' 앞·뒷다리용입니다. 같은 판을 각 두 번 출력합니다. P19만 TPU 95A입니다. 나머지는 Hyper PLA 0.4 mm 노즐, K1 Max 기준입니다. 베드에서 올라오는 지지재와 혼 구멍, 베어링 자리에 남을 지지재를 슬라이서에서 확인하세요. 첫 번째 판의 일곱 부품(P27 가이드에는 브림 권장)으로 양쪽 혼 체결과 회전 상태를 먼저 확인하세요. S3의 P01을 사용하고 가이드 심재는 M3×60으로 조립하세요. P10 캠·P27 가이드·P28 받침은 S2와 같습니다. P06 정강이와 P19 발바닥은 같은 S3끼리 조립하세요. P05·P15에 연결되는 인장 스프링 축은 기존 위치 두 곳의 볼트를 M3×20으로 교체합니다. 02~06은 ../Balance/README.md의 설정을 참고하세요. 3MF는 배치용이며 G-code를 포함하지 않습니다.')
        htprint_page.guide(path,report)
        target=path/'index.html'
        write(target,target.read_text('utf8').replace('오른쪽 앞다리',('오른쪽' if HAND=='R' else '왼쪽')+' 앞·뒷다리').replace('각 1회','같은 판을 각 2회').replace('한 세트 ','다리 하나당 ').replace('PA4-L / HTD-45H','PA4-L S3 / HTD-45H').replace('S2용 P10·P28을 짝으로 사용하세요.','S3용 P01과 M3×60 가이드 볼트를 사용하세요.').replace('베드와 필라멘트에 맞는 TPU 설정을 선택합니다.','P19 나사 탭의 머리 자리를 베드로 향하게 놓습니다. 베드와 필라멘트에 맞는 TPU 설정을 선택합니다.').replace('허벅지 지지암과 정강이의 하향면을 확인하세요.','P06은 무릎 바깥면을 베드에 눕힙니다. 허벅지 지지암과 정강이의 하향면을 확인하세요.'))
        if not test:
            for f in sorted(path.rglob('*')):
                if f.is_file():
                    dest=root/f.relative_to(path)
                    dest.parent.mkdir(exist_ok=True)
                    f.replace(dest)
    print(('Dry-run ' if test else 'Published ')+str(len(plates))+' plates, '+str(len(rows))+' components',flush=True)

if __name__=='__main__':
    for hand in ([s for s in sys.argv[1:] if s in ('R','L')] or ['R','L']):run_side(hand)
