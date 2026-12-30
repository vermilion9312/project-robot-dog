"""K1 Max plate builder and local, non-printing Creality Print mass audit.

Run from this revision with python -B source/plates.py. The only source data
are the SolidCraft snapshot and per-body metadata. Output is geometry-only.
The slicer is never connected to a printer and no G-code is published.
"""
from __future__ import annotations
import argparse, csv, gc, hashlib, json, math, mmap, os, re, shutil, sys, tempfile
from collections import defaultdict
from html import escape
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile, ZIP_DEFLATED

sys.dont_write_bytecode = True
for k in 'OPENBLAS_NUM_THREADS OMP_NUM_THREADS MKL_NUM_THREADS'.split():
    os.environ[k]='1'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path.home()/'.codex/skills/mechanism-builder/scripts'))
sys.path.append(str(Path(tempfile.gettempdir())/'Kangal-A-deps'))
import numpy as np
import trimesh as tm
import shapely as sh
import slice_k1 as tool

# Upper faces use the signed world axis, with only proper rotations.
BED, MARGIN, GAP = 300., 13., 14.
PRESETS={'gear':(4,4,25),'structure':(3,4,15),'link':(5,5,30),'shell':(2,3,8),'tpu':(3,4,18)}
LIGHT={'gear':(3,4,20),'structure':(3,3,10),'link':(5,5,30),'shell':(2,3,6),'tpu':(3,4,15)}
COLOURS={'#d71d23':'빨강','#dd2026':'빨강','#d71924':'빨강','#181e25':'검정','#323c48':'건메탈','#48484b':'건메탈','#26282d':'검정','#33383e':'차콜','#36393e':'차콜','#e7e8dc':'아이보리','#cecfca':'웜 그레이'}
CLASS={'gear':'기어','structure':'구조부','link':'보강 링크','shell':'외장','tpu':'발 패드'}
FLEX='Generic TPU @'+tool.PRINTER
class Copy:
    """Keep the finished offline slicer export if local hardlinks are disabled."""
    def __getattr__(self,key):return getattr(os,key)
    @staticmethod
    def link(source,target):
        try:os.link(source,target)
        except OSError:
            stage=target.with_suffix('.partial')
            try:
                shutil.copyfile(source,stage)
                stage.replace(target)
            finally:stage.unlink(missing_ok=True)
tool.os=Copy()
def require(ok,label):
    if not ok:raise ValueError(label)
def read(p):return json.loads(p.read_text('utf-8-sig'))
def store(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def chunks(path,keep):
    # Skip the nonprintable bodies without deserializing the full assembly.
    with path.open('rb') as src, mmap.mmap(src.fileno(),0,access=mmap.ACCESS_READ) as buf:
        start=buf.find(b'"bodies":[')
        require(start>=0,'Use SolidCraft compact snapshot format')
        marks=[(m.start(),m[1].decode('utf8')) for m in re.finditer(rb'\{"name":"([^"]+)","material":',buf)]
        marks=[i for i in marks if i[0]>=start]
        ends=[i for i,_ in marks[1:]]+[len(buf)]
        for (i,n),j in zip(marks,ends):
            if n not in keep:continue
            b,_=json.JSONDecoder().raw_decode(buf[i:j].decode('utf8'))
            require(b['closed'],n+' open source geometry')
            v=np.array(b['positions'],dtype='f8').reshape(-1,3)
            f=np.concatenate([np.asarray(a['triangles'],dtype='i4').reshape(-1,3) for a in b['faces']])
            yield n,v,f

def pilot_mesh(n,v,f,hardware):
    # Native is a post-tap assembly envelope. Restore material in M3 tapped
    # receiving holes for the printer. All threads in this revision run along Z.
    from manifold3d import Manifold,Mesh64
    rings=[]
    for bolt in hardware['bolts']:
        key=bolt['id'][2:]
        if hardware['tapped'].get(key)!=n:continue
        x,y,z=bolt['top']
        d=bolt['axis'][2]
        assert abs(d)==1
        a,b=next(ab for name,ab in [
            ('Flank',(-19.65,7.15)),('Roof',(48.87,7.15)),('Wing',(-23.4,9.5)),('End',(-23.4,9.4)),
            ('Crown',(47.8,10.5)),('Spine',(50.,10)),('Hatch',(53.7,9))] if key.startswith(name))
        start=min(a+.012*d,a+b*d)
        outer=Manifold.cylinder(b-.012,1.66,1.66,40)
        core=Manifold.cylinder(b+1,1.25,1.25,48).translate([0,0,-.5])
        rings.append((outer-core).translate([x,y,start]))
    if not rings:return v,f
    s=Mesh64(vert_properties=np.array(v,dtype=float),tri_verts=np.array(f,dtype=np.uint64))
    s.merge();obj=Manifold(s)
    orig=obj.volume()
    for r in rings:obj=obj+r
    require(obj.volume()>orig and len(obj.decompose())==1,n+' tap stock')
    out=obj.to_mesh64()
    return np.array(out.vert_properties[:,:3]),np.array(out.tri_verts)
LINK_PARTS=frozenset(('P07_Rocker','P08_Link109','P16_Coupler'))

def category(n,m):
    if n in LINK_PARTS:return 'link'
    key=(n+' '+m.get('name','')).lower()
    if 'print_class' in m:return m['print_class']
    if n=='P19_Sole' or 'tpu' in key:return 'tpu'
    if any(w in key for w in ('gear','sector','pinion','기어','피니언','섹터','치형')):return 'gear'
    if any(w in key for w in ('inlay','fairing','cowl','bezel','cover','cap_','외피','인레이','장식','베젤','커버','배지')):return 'shell'
    return 'structure'

def mesh_for(name,v,f,row,base):
    axis,d=row['axis']
    require(d in (-1,1) and axis in ['X','Y','Z'],name+' print normal')
    k='XYZ'.index(axis)
    q=v[:,[(k+1)%3,(k+2)%3,k]].copy()
    q[:,1:]*=d
    q-=q.min(axis=0)
    m=tm.Trimesh(q,f,process=False)
    m.merge_vertices()
    m.remove_unreferenced_vertices()
    if m.volume<0:m.invert()
    require(m.is_volume and m.body_count==1,name+' nonmanifold or split')
    nominal=float(m.volume)
    require(0.19<=m.extents[2]<290 and m.extents[:2].max()<=BED-2*MARGIN,name+' size out of range')
    file=base/'STL'/(name+'.stl')
    m.export(file)
    check=tm.load_mesh(file)
    require(check.is_volume and check.body_count==1 and abs(check.volume/nominal-1)<0.001,name+' invalid STL round-trip')
    require(abs(check.bounds[0,2])<1e-4 and np.max(abs(check.extents-m.extents))<1e-3,name+' shifted in STL')
    nz=check.face_normals[:,2]
    bed=(check.triangles[:,:,2].max(axis=1)<.0001)&(nz<-.999)
    risk=(nz<-.7071)&~bed
    down=-float(np.dot(check.area_faces[risk],nz[risk]))
    colour=row.get('color','#323c48').lower()
    kind=category(name,row)
    require(kind in CLASS,name+' print class '+str(kind))
    info=dict(id=name,name=row.get('name',name),kind=kind,material='TPU 95A' if kind=='tpu' else 'Hyper PLA',
              color=colour,axis=[axis,d],file=file.relative_to(base).as_posix(),sha256=sha(file),
              volume_mm3=round(nominal,3),size_mm=check.extents.round(3).tolist(),
              contact_mm2=round(float(check.area_faces[bed].sum()),2),downward_mm2=round(down,2))
    check._cache.clear()
    return check,info

def pack(ids,meshes):
    queue=sorted(ids,key=lambda i:(-np.prod(meshes[i].extents[:2]),i))
    while queue:
        boxes=[];later=[]
        for n in queue:
            a,b=map(float,meshes[n].extents[:2])
            choices=[]
            for angle,w,h in [(0,a,b),(90,b,a)]:
                for y in sorted({0.}|{r[1]+r[3]+GAP for r in boxes}):
                    if y+h>BED-2*MARGIN:continue
                    for x in sorted({0.}|{r[0]+r[2]+GAP for r in boxes}):
                        if x+w>BED-2*MARGIN:continue
                        if all(max(x-i-s,i-x-w,y-j-t,j-y-h)>=GAP-.0001 for i,j,s,t,*_ in boxes):
                            choices.append((max(x+w,y+h),x+y,y,x,w,h,angle))
            if not choices:later.append(n);continue
            _,_,y,x,w,h,a=min(choices)
            boxes.append((x,y,w,h,a,n))
        require(boxes,'packing failed '+str(queue))
        dx=(BED-max(x+w for x,y,w,h,*_ in boxes))/2
        dy=(BED-max(y+h for x,y,w,h,*_ in boxes))/2
        yield [dict(id=n,x=x+dx,y=y+dy,w=w,h=h,rotation=a) for x,y,w,h,a,n in boxes]
        queue=later

def footprint(m):
    # Project seams between upward and downward triangles into closed loops.
    f=m.faces[m.face_normals[:,2]>.000001]
    e=f[:,[0,1,1,2,2,0]].reshape(-1,2)
    key=e.min(axis=1)*np.int64(len(m.vertices))+e.max(axis=1)
    _,ix,count=np.unique(key,return_index=True,return_counts=True)
    nxt=defaultdict(list)
    for a,b in e[ix[count==1]]:nxt[int(a)].append(int(b))
    paths=[]
    while nxt:
        a=b=next(iter(nxt));ids=[]
        while True:
            ids.append(b);q=nxt[b].pop()
            if not nxt[b]:del nxt[b]
            b=q
            if b==a:break
        xy=m.vertices[ids,:2]
        coords=sh.LineString(np.vstack([xy,xy[0]])).simplify(.03,preserve_topology=False).coords
        if len(coords)>=4:paths.append('M'+'L'.join(f'{x:.2f},{BED-y:.2f}' for x,y in list(coords)[:-1])+'Z')
    return ''.join(paths)
def plate(base,pid,items,meshes,rows):
    placed={}; scene=tm.Scene(); lines=[]
    title=rows[items[0]['id']]
    art=['<svg xmlns="http://www.w3.org/2000/svg" width="880" viewBox="-12 -33 324 349" font-family="Malgun Gothic, sans-serif">',
         '<defs><pattern id="grid" patternUnits="userSpaceOnUse" width="25" height="25"><path d="M25 0H0V25" fill="none" stroke="#c6d2db" stroke-width=".3"/></pattern></defs>',
         '<rect x="-12" y="-33" width="324" height="349" fill="#f6f8fa"/>',
         '<rect width="300" height="300" fill="url(#grid)" stroke="#758796" stroke-width=".4"/>',
         f'<text x="0" y="-19" font-size="7.5" font-weight="700" fill="#182535">{pid}　{CLASS[title["kind"]]}  /  {title["material"]}　·　{len(items)}개</text>',
         '<text x="0" y="-8" font-size="4.5" fill="#486077">K1 Max　·　300 × 300 mm　·　격자 25 mm　·　배치 위에서 본 모습</text>']
    for i,r in enumerate(items,1):
        n=r['id'];rows[n].update(plate=pid,index=i)
        m=meshes[n].copy()
        if r['rotation']:m.apply_transform(tm.transformations.rotation_matrix(np.pi/2,[0,0,1]))
        m.apply_translation(np.array([r['x'],r['y'],0.])-m.bounds[0])
        require(np.min([m.bounds[0,:2],BED-m.bounds[1,:2]])>MARGIN-.001,pid+' margins')
        m.units='mm'; scene.add_geometry(m,node_name=n,geom_name=n); placed[n]=m
        colour=rows[n]['color']
        if not re.fullmatch('#[a-f0-9]{6}',colour):colour='#293949'
        art.append(f'<path fill="{colour}" fill-rule="nonzero" stroke="#25354b" stroke-width=".19" d="{footprint(m)}"><title>{escape(n)}</title></path>')
        x=r['x']+r['w']/2;y=BED-r['y']+5.2
        lines.append(f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="middle" font-weight="700" font-size="4" fill="#16445f">{i:02d}</text>')
    preview=base/'plates'/(pid+'.svg')
    preview.write_text('\n'.join(art+lines+['<text x="0" y="310" font-size="4.2" fill="#486077">앞쪽　·　번호는 부품표와 같습니다.</text>','</svg>']),encoding='utf8')
    file=base/'plates'/(pid+'.3mf')
    scene.export(file)
    # Trimesh generates optional random p:UUID markers on every run. Drop
    # them and stabilize ZIP timestamps for byte-identical plate caching.
    with ZipFile(file) as z:
        content={k:z.read(k) for k in z.namelist()}
        require(z.testzip() is None and not any('gcode' in k.lower() for k in content),'Non-geometry archive')
    content['3D/3dmodel.model']=re.sub(rb' p:UUID="[a-fA-F0-9-]+"',b'',content['3D/3dmodel.model'])
    from zipfile import ZipInfo
    with ZipFile(file,'w') as z:
        for k,buf in sorted(content.items()): z.writestr(ZipInfo(k),buf,compress_type=ZIP_DEFLATED,compresslevel=4)
    del content
    chk=tm.load_scene(file)
    require(chk.units in ('mm','millimeters','millimeter',None),pid+' mm units')
    mm=chk.to_geometry()
    require(mm.is_volume and mm.body_count==len(items) and np.max(abs(mm.bounds-scene.bounds))<1e-3,pid+' misplaced 3MF')
    volumes=sorted([m.volume for m in placed.values()])
    require(np.allclose(sorted([m.volume for m in mm.split(only_watertight=False)]),volumes,rtol=.0001),pid+' 3MF volume discrepancy')
    return dict(id=pid,items=items,color=title['color'],kind=title['kind'],material=title['material'],
                file=file.relative_to(base).as_posix(),preview=preview.relative_to(base).as_posix(),
                sha256=sha(file),volume_mm3=round(sum(volumes),3),size_mm=scene.extents.round(3).tolist()),mm

def profiles(exe,w,p,settings,support):
    walls,caps,fill=settings
    tool.profile_files(exe,w,SimpleNamespace(walls=walls,infill=fill,support=support))
    f=read(w/'material.json')
    cfg=read(w/'process.json')
    if p['kind']=='tpu':
        f=tool.read_profile(exe.parent/'resources/profiles/Creality/filament',FLEX)
        require(f['filament_type']==['TPU'] and float(f['filament_diameter'])==1.75,'Installed TPU profile')
        store(w/'material.json',f)
        cfg.update(outer_wall_speed='30',inner_wall_speed='40',sparse_infill_speed='40',top_surface_speed='30',
                   internal_solid_infill_speed='40',initial_layer_speed='22',initial_layer_infill_speed='25')
    if p['kind']=='gear':cfg.update(outer_wall_speed='36',inner_wall_speed='60',outer_wall_acceleration='1000')
    label='MG125-'+p['kind']+('-support' if support else '')
    cfg.update(name=label,print_settings_id=label,filename_format='{input_filename_base}.gcode',
               top_shell_layers=str(caps),bottom_shell_layers=str(caps),top_shell_thickness=f'{.2*caps:.1f}',
               bottom_shell_thickness=f'{.2*caps:.1f}')
    cfg['from']='User';cfg.pop('setting_id',None)
    store(w/'process.json',cfg)
    return f,cfg

def estimate(w,g,p,model,material,settings):
    # Creality uses M83 and G1. Positive XY extrusion equals the reported
    # length to rounding. Ignore retract/recover moves and segregate supports.
    words=re.compile(r'([XYE])([-.\d]+)')
    x=y=None;is_aux=False;layer=0
    xs=[];ys=[];es=[];first=[];aux=0.
    with g.open(encoding='utf8',errors='replace') as stream:
        for line in stream:
            if line.startswith(';LAYER_CHANGE'):layer+=1
            elif line.startswith(';TYPE:'):
                is_aux=line[6:].lower().strip().startswith(('support','skirt','brim','wipe tower','prime tower'))
            elif line.startswith(('G0 ','G1 ')):
                if not ('X' in line or 'Y' in line):continue
                v=dict(words.findall(line.split(';')[0]))
                if 'X' in v:x=float(v['X'])
                if 'Y' in v:y=float(v['Y'])
                e=float(v.get('E','0'))
                if e<=0 or not layer:continue
                if is_aux:aux+=e;continue
                if layer==1:first.append(len(es))
                xs.append(x);ys.append(y);es.append(e)
            elif line.startswith(('G2 ','G3 ','M82')):raise ValueError('Expected relative extrusion and linear paths only')
    with g.open('rb') as stream:
        head=stream.read(65536).decode('utf8','replace')
        stream.seek(-min(g.stat().st_size,180000),2);tail=stream.read().decode('utf8','replace')
    expect='START_PRINT EXTRUDER_TEMP='+material['nozzle_temperature_initial_layer']+' BED_TEMP='+material['hot_plate_temp_initial_layer']
    require(expect in head and '\nEND_PRINT' in tail and '; CONFIG_BLOCK_END' in tail and '; gcode_lines = ' in tail,'Incomplete slice')
    actual=dict(re.findall(r'^; (\w+) = ([^\r\n]+)',tail,re.M))
    keys='wall_loops top_shell_layers bottom_shell_layers sparse_infill_density layer_height enable_support'.split()
    for name in keys:
        require(abs(float(settings[name].rstrip('%'))-float(actual[name].rstrip('%')))<1e-6,'Preset mismatch '+name)
    limits={s:float(v) for s,v in re.findall(r'^; ((?:MIN|MAX)[XYZ]) = ([\d.\-]+)',head,re.M)}
    require(abs(limits['MINZ'])<.01 and abs(limits['MAXZ']-model.extents[2])<.07,'Slicer Z change')
    require(all(limits['MIN'+k]>=1 and limits['MAX'+k]<=299 for k in 'XY'),'XY bounds')
    require(first and es and layer,'Missing deposited model')
    xy=np.array([xs,ys],float).T
    e=np.asarray(es); total=e.sum()+aux
    mm=float(re.search(r'; filament used \[mm\] = ([\d.]+)',tail)[1])
    grams=float(re.search(r'; total filament used \[g\] = ([\d.]+)',tail)[1])
    duration=re.search(r'; estimated printing time \(normal mode\) = ([^\r\n]+)',tail)[1]
    require(grams>0 and abs(total-mm)<max(.2,.0005*mm),f'Extrusion mismatch {total:.4f} vs {mm:.4f}')
    # The CLI may rotate the entire collection about Z. Invert the placement
    # using both the source footprint and the deposited path bounding box.
    boxes=np.array([[b['x'],b['y'],b['x']+b['w'],b['y']+b['h']] for b in p['items']])
    if len(boxes)==1:
        ids=np.zeros(len(e),dtype=int);turn=None
    else:
        hull=sh.convex_hull(sh.multipoints(model.vertices[:,:2]))
        hv=np.array(hull.exterior.coords)
        edges=np.diff(hv,axis=0)
        angles={0.}
        for seg in edges:
            angles.add(round(-math.atan2(seg[1],seg[0])%(np.pi/2),7))
        # Include the angle implied by the toolpath if hull alignment used a
        # slightly simplified outline. Only exact plate-wise rotations qualify.
        probe=xy[::max(1,len(xy)//5000)]
        actual_size=np.ptp(xy,axis=0)
        fit=[]
        for x0 in angles:
            for k in range(4):
                a=x0+k*np.pi/2
                c,s=math.cos(a),math.sin(a)
                rot=np.array([[c,s],[-s,c]])
                hv2=hv@rot
                error=max(abs(np.ptp(hv2,axis=0)-actual_size))
                fit.append((error,a,rot,150.-(hv2.min(0)+hv2.max(0))/2))
        best=None
        for err,angle,rot,offset in sorted(fit,key=lambda r:r[0])[:40]:
            q=(probe-offset)@rot.T
            dx=np.maximum(boxes[:,0]-q[:,0,None],q[:,0,None]-boxes[:,2])
            dy=np.maximum(boxes[:,1]-q[:,1,None],q[:,1,None]-boxes[:,3])
            overflow=np.maximum(dx,dy).min(1)
            score=np.maximum(overflow,0).mean()+np.maximum(overflow,0).max()+.03*err
            if best is None or score<best[0]:best=(score,angle,rot,offset)
        _,angle,rot,offset=best;turn=round(math.degrees(angle),5)
        q=(xy-offset)@rot.T
        ids=np.full(len(e),-1,dtype=int)
        for i,(x0,y0,x1,y1) in enumerate(boxes):
            ids[(q[:,0]>x0-1.5)&(q[:,0]<x1+1.5)&(q[:,1]>y0-1.5)&(q[:,1]<y1+1.5)]=i
        require(ids.min()>=0,'Unassigned extrusion in '+p['id']+' '+str((ids<0).sum())+' lines')
    weights=np.bincount(ids,weights=e,minlength=len(boxes))*grams/total
    require(set(ids[first])==set(range(len(boxes))) and weights.min()>0,p['id']+' missing first layer')
    return dict(engine=next(t for t in head.splitlines() if 'generated by' in t).split(' on ')[0].strip('; '),
        filament_g=grams,net_g=round(float(weights.sum()),5),aux_g=round(grams*aux/total,5),estimated_time=duration,
        per_part_g={b['id']:round(float(weights[i]),5) for i,b in enumerate(p['items'])},layers=layer,
        filament_mm=mm,verified_mm=round(float(total),3),bed_turn_deg=turn,limits=limits,
        density_g_cm3=float(material['filament_density']),actual={k:actual[k] for k in keys},
        nozzle_c=material['nozzle_temperature_initial_layer'],bed_c=material['hot_plate_temp_initial_layer'],
        first_layer_for_all=True,profile=material.get('name',''),gcode_sha256=sha(g))
import subprocess, time
def run_cli(exe, work):
    log = work / 'job.log'
    dest = work / 'offline.gcode'
    cmd = [str(exe), '--cli', '--slice', '0', '--outputdir', str(work),
           '--load-settings', str(work / 'printer.json') + ';' + str(work / 'process.json'),
           '--load-filaments', str(work / 'material.json'), str(work / 'plate.stl')]
    # Some Windows builds discard the staged export on exit. Preserve only this
    # child process's own staged file. Require successful finalization after exit.
    tmp = (Path(tempfile.gettempdir()) / 'crealityprint_model').resolve()
    with log.open('wb') as stream:
        child = subprocess.Popen(cmd, cwd=work, stdout=stream, stderr=subprocess.STDOUT,
                                 creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        candidate = None
        deadline = time.monotonic() + 360
        try:
            while child.poll() is None:
                if time.monotonic() >= deadline:
                    raise ValueError('Local slicer timed out')
                if candidate is None:
                    hit = re.search(r'export path ([^\r\n]+?\.gcode)\s*$', log.read_text(
                        encoding='utf-8', errors='replace'), re.MULTILINE)
                    if hit:
                        path = Path(hit[1]).resolve()
                        if (tmp in path.parents and path.parent.name == 'Metadata'
                                and f'#{child.pid}#' in path.parent.parent.name
                                and path.name == f'.{child.pid}.0.gcode'):
                            candidate = path
                if candidate is None:
                    for folder in tmp.glob(f'*#{child.pid}#*'):
                        path=folder/'Metadata'/f'.{child.pid}.0.gcode'
                        if path.parent.is_dir() and path.resolve()==path:
                            candidate=path
                            break
                if candidate and not dest.exists():
                    try:
                        if candidate.is_file() and not candidate.is_symlink():
                            tool.os.link(candidate, dest)
                    except OSError:
                        pass
                time.sleep(0 if candidate and not dest.exists() else .001)
        finally:
            if child.poll() is None:
                child.terminate()
                child.wait(timeout=15)
    require(child.returncode == 0, f'Slicer exit code {child.returncode}')
    if dest.is_file():
        final_log = log.read_text(encoding='utf-8', errors='replace').replace('\\', '/')
        require(f'to {candidate.as_posix()} successfully' in final_log and
                'Exporting G-code finished' in final_log, 'Incomplete slicer export')
    else:
        normal = [p for p in work.glob('*.gcode') if p.is_file()]
        require(len(normal) == 1, 'CLI did not retain an unambiguous export. Use the slicer UI.')
        dest = normal[0]
    return dest


def run_slice(exe,base,p,model,preset,support,redo):
    log=base/'slices'/(p['id']+'.json')
    with tempfile.TemporaryDirectory(prefix='.work-',dir=base) as temp:
        w=Path(temp)
        f,cfg=profiles(exe,w,p,preset,support)
        process=base/'profiles'/(cfg['name']+'.json')
        shutil.copyfile(w/'process.json',process)
        profile_hash=hashlib.sha256(b''.join((w/(k+'.json')).read_bytes() for k in ('process','material','printer'))).hexdigest()
        key=dict(plate_sha256=p['sha256'],settings_sha256=profile_hash,revision=1)
        if not redo and log.exists() and read(log).get('key')==key:
            ans=read(log);print('cache',p['id'],ans['net_g'],flush=True)
            return ans
        model.export(w/'plate.stl')
        for attempt in range(6):
            try:
                g=run_cli(exe,w)
                ans=estimate(w,g,p,model,f,cfg)
                break
            except ValueError as exc:
                if attempt>=5 or not str(exc).startswith(('CLI did not retain','Slicer exit code','Incomplete slicer')):raise
                print('retry',p['id'],exc,flush=True)
                (w/'offline.gcode').unlink(missing_ok=True)
        ans.update(key=key,support=support,process=process.relative_to(base).as_posix(),
                   process_sha256=sha(process),material_name=FLEX if p['kind']=='tpu' else tool.FILAMENT)
        store(log,ans)
        print(p['id'],round(ans['net_g'],2),'g net',ans['filament_g'],'g gross',ans['estimated_time'],flush=True)
        return ans

def summary(base,rows,plates,inp,target):
    total=round(sum(p['slice']['net_g'] for p in plates),4)
    gross=round(sum(p['slice']['filament_g'] for p in plates),3)
    seconds=sum(int(i)*{'d':86400,'h':3600,'m':60,'s':1}[unit] for p in plates for i,unit in
                re.findall(r'(\d+)\s*([dhms])',p['slice']['estimated_time']))
    shown=[k for k in CLASS if k!='link' or LINK_PARTS.intersection(rows)]
    by_kind={k:round(sum(p['slice']['net_g'] for p in plates if p['kind']==k),4) for k in shown}
    by_material={k:round(sum(p['slice']['filament_g'] for p in plates if p['material']==k),3) for k in ('Hyper PLA','TPU 95A')}
    for p in plates:
        for n,g in p['slice']['per_part_g'].items():rows[n]['net_g']=g
    require(abs(sum(r['net_g'] for r in rows.values())-total)<.005,'Mass allocation')
    require(set(rows)=={n for p in plates for n in p['slice']['per_part_g']},'Incomplete delivery')
    data=dict(revision=ROOT.name,input_sha256=inp,printer=tool.PRINTER,bed='High Temp Plate',normal_layer_mm=.20,
              net_g=total,filament_g=gross,aux_g=round(gross-total,4),target_g=target,
              margin_g=round(target-total,4),within_target=total<=target,
              count=len(rows),parts=[rows[n] for n in sorted(rows)],plates=plates,
              net_by_class_g=by_kind,filament_by_material_g=by_material,estimated_seconds=seconds,
              estimate_only=True,repeat_each=1,plate_count=len(plates))
    store(base/'summary.json',data)
    store(ROOT/'evidence'/(dict(printLeg='leg',printFrame='frame',printLeft='left')[base.name]+'-grams.json'),{r['id']:r['net_g'] for r in data['parts']})
    with (base/'weights.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['판','번호','ID','부품명','개수','소재','색상','위쪽 축','순질량 g','체적 mm³','가로 mm','세로 mm','높이 mm','베드 접촉 mm²','하향면 투영 mm²','STL'])
        for p in plates:
            for b in p['items']:
                r=rows[b['id']]
                w.writerow([p['id'],r['index'],r['id'],r['name'],1,r['material'],r['color'],('+' if r['axis'][1]>0 else '−')+r['axis'][0],
                            round(r['net_g'],3),r['volume_mm3'],*r['size_mm'],r['contact_mm2'],r['downward_mm2'],r['file']])
    title=ROOT.name+' · '+dict(printLeg='우측 1다리',printLeft='좌측 1다리',printFrame='몸통 1대')[base.name]
    engine=plates[0]['slice']['engine'].removeprefix('generated by ').replace('Creality_Print','Creality Print')
    desc='목표 안에 들어옵니다.' if total<=target else '**목표를 초과합니다.**'
    doc=[f'# {title}','',f'부품 {len(rows)}개를 한 번씩 출력합니다. 해당 세트의 순질량은 **{total:.2f} g**입니다. {target:g} g {desc}',
         '',f'슬라이서에서 계산한 총 소모량은 {gross:.2f} g이며 이 중 제거하는 지지재 등은 {gross-total:.2f} g입니다. 서보·축·베어링·볼트·육각너트·스프링은 별도입니다. 실제 출력물을 다듬은 뒤 저울로 확인하세요.',
         '',f'판 교체를 제외한 합산 시간은 약 {seconds//3600}시간 {seconds%3600//60}분입니다. 예상 사용량은 Hyper PLA {by_material["Hyper PLA"]:.2f} g과 TPU {by_material["TPU 95A"]:.2f} g입니다. 시작 시 노즐 청소나 실패분에 쓸 여분도 준비하세요.',
         '',f'{engine}에서 기본 K1 Max 0.4 mm 노즐, High Temp Plate, 0.20 mm 적층으로 계산했습니다. 각 3MF에는 배치된 형상만 들어 있습니다. Creality Print에서 해당 소재와 공정을 선택하고 배율을 100%로 유지한 채 다시 슬라이스하세요. 장비 전송용 G-code는 포함하지 않았습니다.',
         '','|'+'|'.join('TPU 발 패드' if k=='tpu' else CLASS[k] for k in shown)+'|','|'+'---:|'*len(shown),'|'+'|'.join(f'{by_kind[k]:.2f} g' for k in shown)+'|',
         '','[부품별 질량과 방향](weights.csv) · [개별 STL](STL/) · [검증 기록](summary.json)','',
         '|판|배치|소재|공정|벽 / 상하층 / 채움|자동 지지재|순질량 g|소모량 g|예상 시간|',
         '|---|---|---|---|---|---|---:|---:|---|']
    for p in plates:
        v=p['slice'];a=v['actual']
        doc.append(f'|[{p["id"]}]({p["file"]})|[배치도]({p["preview"]})|{p["material"]} {COLOURS.get(p["color"],p["color"])}|[{CLASS[p["kind"]]}]({v["process"]})|{a["wall_loops"]} / {a["top_shell_layers"]} / {a["sparse_infill_density"]}|{"사용" if v["support"] else "끔"}|{v["net_g"]:.2f}|{v["filament_g"]:.2f}|{v["estimated_time"]}|')
    if 'link' in shown:
        doc+=['','P07 로커, P08 긴 링크와 P16 짧은 링크에는 보강 링크 공정을 적용합니다. 벽 5줄, 상하 각 5층, 채움 30%입니다. P07의 지지재를 제거한 뒤 축 뿌리와 너트 자리, P08과 P16의 베어링 자리에 균열이나 층 분리가 없는지 확인하세요.']
    doc+=['','## 출력 전 확인','',
          'Hyper PLA와 TPU를 구분합니다. TPU 발 패드는 Generic TPU 프로필로 추산했습니다. 실제 필라멘트의 권장 베드와 온도, 건조 조건을 확인하세요.',
          '기어는 치형이 XY 평면에 오도록 배치했습니다. 베어링 자리와 혼 포켓, 육각너트 포켓에 들어간 지지재는 조립 전에 완전히 제거합니다. 첫 층 접촉 면적이 작거나 긴 돌출부가 있으면 브림과 서포트를 미리보기에서 조정하고 소재량을 다시 확인합니다.',
          '수치는 장비 실측 전의 추정치입니다. 각 판의 압출 경로에서 부품별 재료 길이 비율을 구해 슬라이서가 보고한 질량에 반영했습니다. 첫 층에서 모든 부품의 경로를 확인했습니다. 지지재와 브림은 순질량에서 제외했습니다.','',
          '## 판별 부품표']
    for p in plates:
        v=p['slice']
        doc+=['',f'### {p["id"]} · {CLASS[p["kind"]]}', '',
              f'첫 층 노즐 {v["nozzle_c"]} °C, 베드 {v["bed_c"]} °C · [슬라이스 기록](slices/{p["id"]}.json)','',
              f'![{p["id"]} 배치](plates/{p["id"]}.svg)','',
              '|번호|부품|이름|순질량 g|','|---|---|---|---:|']
        for b in p['items']:
            r=rows[b['id']]
            doc.append(f'|{r["index"]:02d}|[{r["id"]}]({r["file"]})|{r["name"]}|{r["net_g"]:.2f}|')
    (base/'README.md').write_text('\n'.join(doc)+'\n',encoding='utf8')
    print('RESULT',total,'g net,',gross,'g gross,',len(rows),'parts,',len(plates),'plates',flush=True)
    print('largest',[(r['id'],round(r['net_g'],2))for r in sorted(rows.values(),key=lambda r:-r['net_g'])[:9]],flush=True)

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--dest',default='print')
    a.add_argument('--evidence',type=Path,default=ROOT/'evidence')
    a.add_argument('--only',nargs='*')
    a.add_argument('--geometry',action='store_true',help='orient/pack without slicing')
    a.add_argument('--no-support',action='store_true')
    a.add_argument('--light',action='store_true')
    a.add_argument('--redo',action='store_true')
    a.add_argument('--target',type=float,default=125.)
    a.add_argument('--set',default='leg',choices=['leg','frame','left'])
    args=a.parse_args()
    stem='leg' if args.set=='left' else args.set
    base=(ROOT/args.dest).resolve()
    require(base.parent==ROOT and base.name.startswith(('print','testprint')),'Destination must be a print folder in this revision')
    require(not args.only or base.name!='print','Use --dest testprint for a subset')
    for folder in ['STL','profiles','plates','slices']:(base/folder).mkdir(parents=True,exist_ok=True)
    exe,=Path(os.environ['ProgramFiles']).glob('Creality/Creality Print 7*/CrealityPrint.exe')
    src=args.evidence.resolve()
    meta=read(src/(stem+'-meta.json'))
    keep={n for n,r in meta.items() if r.get('category')=='print'}
    if args.only:keep&=set(args.only)
    require(keep,'No printable geometry selected')
    require(all(re.fullmatch('[a-zA-Z0-9_\\-]+',n) for n in keep),'Unexpected part ID')
    rows={}; groups=defaultdict(list); meshes={}
    for n,v,f in chunks(src/(stem+'.json'),keep):
        require(n not in rows,'Duplicate model '+n)
        v,f=pilot_mesh(n,v,f,read(src/(stem+'-fasteners.json')))
        # Support the deck on its transverse ribs. The eight standoffs grow upwards.
        if n in ("F01_Front","F02_Rear"):meta[n]["axis"]=["Z",1]
        if args.set=='left':
            v[:,1]*=-1;f=f[:,[2,1,0]]
            if meta[n]['axis'][0]=='Y':meta[n]['axis'][1]*=-1
        meshes[n],r=mesh_for(n,v,f,meta[n],base)
        rows[n]=r
        groups[(r['kind'],r['color'])].append(n)
        print(n,r['kind'],round(r['volume_mm3']*.00124,2),'g solid',r['contact_mm2'],'mm2 base',r['downward_mm2'],'mm2 down',flush=True)
    require(set(rows)==keep,'Missing mesh '+str(keep-set(rows)))
    print('TOTAL solid PLA-equivalent',round(sum(r['volume_mm3'] for r in rows.values())*.00124,2),'g',flush=True)
    plates=[]
    for (kind,colour),names in sorted(groups.items(),key=lambda x:(list(CLASS).index(x[0][0]),x[0][1])):
        for items in pack(names,meshes):
            pid=({'frame':'CH','leg':'R','left':'L'}[args.set]+'-%02d')%(len(plates)+1)
            p,model=plate(base,pid,items,meshes,rows)
            print(pid,kind,'items',len(items),flush=True)
            if not args.geometry:
                settings=(LIGHT if args.light else PRESETS)[kind]
                support=not args.no_support and any(rows[i['id']]['downward_mm2']>15 for i in items)
                p['slice']=run_slice(exe,base,p,model,settings,support,args.redo)
            plates.append(p)
            del model
            for b in items:del meshes[b['id']]
            gc.collect()
    if not args.geometry:summary(base,rows,plates,{f:sha(src/f) for f in (stem+'-meta.json',stem+'.json')},args.target)
if __name__=='__main__':main()

