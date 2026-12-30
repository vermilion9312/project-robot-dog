"""Check physical print geometry and actual, unmodified toolpaths against the staged right-leg snapshot."""
from platecore import *
from PIL import Image,ImageDraw,ImageFont
from build import E
def textfont(size,weight=0):return ImageFont.truetype('C:/Windows/Fonts/malgun'+('bd' if weight else '')+'.ttf',size)
def deposition(path):
    x=y=None;l=0;w=.45;aid=False
    words=re.compile(r'([XYE])([-\.\d]+)')
    with path.open(encoding='utf8') as stream:
        for z in stream:
            if z.startswith(';LAYER_CHANGE'):l+=1
            elif z.startswith(';TYPE:'):aid=z.split(':')[1].strip().lower().startswith(('support','brim','skirt'))
            elif z.startswith(';WIDTH:'):w=float(z[7:])
            elif l and z.startswith(('G1 ','G0 ')) and ('X' in z or 'Y' in z):
                m=dict(words.findall(z.split(';')[0]))
                u=float(m.get('X',x));v=float(m.get('Y',y))
                if float(m.get('E','0'))>0:yield (x,y,u,v,l,w,aid)
                x,y=u,v
def ring_test(name,mesh,point,depth,axis,d,r):
    import trimesh.intersections as ti
    normal=np.eye(3)[axis]
    plane=point+normal*d*depth
    seg=ti.mesh_plane(mesh,normal,plane)
    xy=np.delete(seg-plane,axis,axis=2)
    xy=np.round(xy,6)
    shape=sh.multilinestrings(sh.linestrings(xy))
    circles=list(sh.get_parts(sh.polygonize(sh.get_parts(shape))))
    possible=[z.exterior for z in circles if sh.Polygon(z.exterior).contains(sh.Point(0,0))]
    assert possible,(name,plane)
    ring=min(possible,key=lambda l:l.length)
    rr=np.linalg.norm(np.asarray(ring.coords),axis=1)
    print(name,depth,rr.min(),rr.max(),np.linalg.norm(xy,axis=2).min(),flush=True)
    assert abs(rr.max()-r)<.015 and abs(rr.min()-r)<.018,(name,depth,rr.min(),rr.max())
    return (float(rr.min()*2),float(rr.max()*2))
def artwork(pid,audit,a):
    layer_count=audit['layers']
    x,y,u,v=audit['centerline_bounds_xy_mm']
    scale=min(740/(u-x+6),740/(v-y+6));midpoint=np.array([(x+u)/2,(y+v)/2])
    steps=sorted(set([1, max(2,layer_count//3),round(layer_count*.7),layer_count]))
    if pid=='FR01':steps=[1,32,91,311]
    card=Image.new('RGB',(1760,526),'#f4f6f8')
    g=ImageDraw.Draw(card)
    g.text((25,14),pid+'    /    실제 압출 경로',fill='#142634',font=textfont(25,1))
    g.text((1730,20),'진한 청록   부품      ·      주황   서포트와 브림      /      위에서 본 방향',font=textfont(17),fill='#485d68',anchor='ra')
    for n,l in enumerate(steps):
        view=Image.new('RGB',(840,790),'#ffffff');d=ImageDraw.Draw(view)
        for x,y,X,Y,k,w,aid in a[a[:,4]==l]:
            px=420+(x-midpoint[0])*scale;py=395-(y-midpoint[1])*scale
            qx=420+(X-midpoint[0])*scale;qy=395-(Y-midpoint[1])*scale
            d.line((px,py,qx,qy),fill='#e08446' if aid else '#00656c',width=max(1,round(w*scale)))
        card.paste(view.resize((420,395),Image.Resampling.LANCZOS),(16+438*n,62))
        g.text((226+438*n,476),f'{l} / {layer_count}층    ·    Z {l*.2:.1f} mm',fill='#314851',font=textfont(18,1),anchor='ma')
    card.save(ROOT/'views'/(pid+'-layers.png'))
def fit(a,data):
    m=read(E/'leg-inspect.json')
    bb={b['name']:b['bbox']for b in m['bodies']}
    fc=read(E/'leg-fasteners.json')
    chosen={q['id']:q for q in data['plates']['FR01']['items']}
    notes={};bodies={}
    def act(n,xyz):
        row=data['parts'][n]
        q=chosen[n]
        k='XYZ'.index(row['axis'][0]);d=row['axis'][1]
        u,v,w=np.roll(np.asarray(xyz),-k-1)
        x=u-bb[n]['min'][(k+1)%3];y=d*(v-bb[n]['min' if d==1 else 'max'][(k+2)%3]);z=d*(w-bb[n]['min' if d==1 else 'max'][k])
        if q['rotation']==90:x,y=q['w']-y,x
        x+=q['x']-150;y+=q['y']-150
        # Actual Creality bed placement for FR01
        turn=read(ROOT/'slices/FR01.json')['bed_turn_deg']
        assert abs(turn-90)<.01,turn
        return np.array([150-y,150+x,z])
    for n in chosen:
        mesh=tm.load_mesh(ROOT/'STL'/(n+'.stl'))
        q=chosen[n]
        if q['rotation']:mesh.apply_transform(tm.transformations.rotation_matrix(np.pi/2,[0,0,1]))
        mesh.apply_translation(np.array([q['x'],q['y'],0])-mesh.bounds[0])
        mesh.apply_transform(tm.transformations.rotation_matrix(np.pi/2,[0,0,1],[150,150,0]))
        bodies[n]=mesh
    A=a[a[:,6]==0]
    def test_box(x0,x1):
        lo=np.minimum(x0,x1);hi=np.maximum(x0,x1)
        l,r,b,t=lo[0],hi[0],lo[1],hi[1]
        hit=0;support=0
        z=(a[:,4]-.5)*.2
        sel=a[(z>=lo[2])&(z<=hi[2])&(np.minimum(a[:,0],a[:,2])<=r)&(np.maximum(a[:,0],a[:,2])>=l)&(np.minimum(a[:,1],a[:,3])<=t)&(np.maximum(a[:,1],a[:,3])>=b)]
        if len(sel):
            ls=sh.linestrings(sel[:,:4].reshape(-1,2,2))
            inside=sh.intersects(ls,sh.box(l,b,r,t))
            hit=int(np.sum(inside & (sel[:,6]==0)));support=int(np.sum(inside & (sel[:,6]!=0)))
        return dict(model=hit,removable=support)
    for q in fc['bolts']:
        key=q['id'][2:]
        if key not in fc['tapped']:continue
        n=q['receiver'];x,y,_=q['top'];s=q['axis'][2]
        z=-19.65 if s==1 else 48.87
        pt=act(n,[x,y,z]);v=act(n,[x,y,z+s])-pt
        axis=np.argmax(abs(v));d=v[axis]
        sizes=[ring_test(n,bodies[n],pt,t,axis,d,1.25)for t in (.19,1.6,3.47,5.5,6.98)]
        # Verify a central clear square, deep into the blind pocket.
        pad=np.ones(3)*.57;pad[axis]=0
        empty=test_box(pt+.14*v-pad,pt+6.91*v+pad)
        assert not empty['model'],(n,empty)
        # Nominal cylindrical envelope sampled at the toolpath layer center.
        # Distances of extrusion centerlines are scored separately by material function.
        near=test_box(pt+.105*v-(np.ones(3)-np.abs(v))*1.25,pt+7.04*v+(np.ones(3)-np.abs(v))*1.25)
        print(key,'2.5 square',near)
        notes[key]=dict(start=pt.tolist(),axis=v.tolist(),pilot_diameter_bounds_mm=sizes,core_check=empty,square_2_5=near)
        assert empty['removable']==0
    for h in fc['nuts']:
        if 'Ear' not in h['id']:continue
        n=h['part'];pt=act(n,h['p'])
        v=act(n,np.array(h['p'])+np.array(h['s']))-pt
        pad=(np.ones(3)-abs(v))*.80
        result=test_box(pt+.12*v-pad,pt+7.3*v+pad)
        print(h['id'],'center of mounting hole',result)
        assert not result['model']
        notes[h['id']]=result
    for k,n in [('R','P01_Dock'),('H','P02_Cradle'),('K','P02_Cradle')]:
        bounds=bb[k+'_Servo']
        u,v=(np.array(bounds[t]) for t in ('min','max'))
        box=test_box(act(n,u+.32),act(n,v-.32))
        print('servo',k,box,flush=True)
        assert not box['model'],(k,box)
        notes[k]=box
    store(ROOT/'checks/clearance.json',notes)
def run():
    d=read(ROOT/'checks/parts.json')
    for pid in list(d['plates'])[:5]:
        audit=read(ROOT/'checks'/(pid+'.json'))
        g,=(ROOT/'Gcode').glob(pid+'*.gcode')
        assert audit['status']=='file_checks_passed' and sha(g)==audit['sha256']==read(ROOT/'slices'/(pid+'.json'))['gcode_sha256']
        a=np.array(list(deposition(g)))
        print(pid,len(a),audit['extrusion_segments'],flush=True)
        assert len(a)==audit['extrusion_segments']
        artwork(pid,audit,a)
        if pid=='FR01':fit(a,d)
if __name__=='__main__':run()
