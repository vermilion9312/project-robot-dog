from leg import *
import trimesh
from copy import deepcopy
stations={h+s:(np.array([124 if h=='F' else -124,-18 if s=='R' else 18,0]),np.array([1,1 if s=='R' else -1,1])) for s in 'RL' for h in 'FR'}
def group(k,name):return k+'_'+name if name!='Base' else name
def mult(m):
    a=CAD()
    for k,(O,S) in stations.items():
        prefix=k+'_'
        for n,r in m.meta.items():
            a.meta[prefix+n]=dict(r,id=prefix+n,group=group(k,r['group']),explode=(S*np.array(r['explode'])).tolist())
        for src,dest,q,t,u in [(m.inserts,a.inserts,'p','s','part'),(m.bolts,a.bolts,'top','axis','receiver')]:
            for e in src:
                dest.append({**e,'id':prefix+e['id'],q:(O+e[q]*S).tolist(),t:(S*e[t]).tolist(),u:prefix+e[u]})
    return a
def geo_legs():
    v=read('evidence/unit.json');geo={}
    for k,(O,S) in stations.items():
        for n,b in v.items():
            bb=O+S*np.array([b['box']['min'],b['box']['max']])
            geo[k+'_'+n]=dict(b,box=dict(min=bb.min(0).tolist(),max=bb.max(0).tolist()))
    return geo
def meshdata(path=D/'mesh.json'):
    text=Path(path).read_text('utf8')
    ix=text.index('[',text.index('"bodies"'))+1
    decoder=json.JSONDecoder()
    while True:
        while text[ix] in ' \r\n\t,':ix+=1
        if text[ix]==']':break
        v,ix=decoder.raw_decode(text,ix)
        yield v['name'],np.asarray(v['positions'],float),np.asarray([t for f in v['faces'] for t in f['triangles']],dtype=np.int32)
def parts(frame=False):
    if frame:
        from frame import Frame
        m=Frame().make();geo=read('evidence/frame.json')
    else:
        m=Machine().blanks();geo=read('evidence/unit.json')
    out=D/'print'/'parts';out.mkdir(exist_ok=True,parents=True)
    report=[]
    for n,v0,f0 in meshdata(D/('frame.json' if frame else 'unit.json')):
        if n not in m.axes:continue
        for hand in ('C' if frame else 'RL'):
            a,d=m.axes[n]; meta=m.meta[n]
            name=n if frame else hand+'_'+n
            v,f=v0.copy(),f0
            if hand=='L':
                v[:,1]*=-1;f=f[:,::-1]
                if a=='Y':d*=-1
            ang=degrees(atan2(51,P[1]-Q[1])) if n.startswith('P18') else 0
            if ang:v=v@rot(ang)
            i='XYZ'.index(a);q=v[:,[(i+1)%3,(i+2)%3,i]].copy();q[:,1:3]*=d;q-=q.min(0)
            obj=trimesh.Trimesh(q,f,process=True)
            if obj.volume<0:obj.invert()
            path=out/(name+'.stl');obj.export(path)
            test=trimesh.load_mesh(path);err=abs(test.volume/geo[n]['volume']-1)
            assert test.is_volume and test.body_count==1 and err<.003,(name,test.is_volume,test.body_count,err)
            report.append(dict(id=name,body=name if frame else 'F'+name,hand=hand,quantity=1 if frame else 2,name=meta['name'],material='TPU 95A' if n.startswith('P19') else 'Hyper PLA',color=meta['color'],file='parts/'+path.name,volume=geo[n]['volume'],dimensions=test.extents.tolist(),rotation_y_deg=ang,axis=a,sign=d,error_pct=100*err))
    assert len(report)==len(m.axes)*(1 if frame else 2)
    a=m if frame else mult(m)
    if frame:
        report+=read('parts_legs.json')
        g=read('evidence/geometry_legs.json');g.update(geo)
        ff=read('evidence/fastening_legs.json')
        dump('evidence/geometry.json',g);dump('evidence/fastening.json',dict(inserts=ff['inserts']+a.inserts,bolts=ff['bolts']+a.bolts))
        dump('parts.json',sorted(report,key=lambda r:r['id']))
    else:
        dump('evidence/geometry_legs.json',geo_legs());dump('evidence/fastening_legs.json',dict(inserts=a.inserts,bolts=a.bolts))
        dump('parts_legs.json',sorted(report,key=lambda r:r['id']))
    print('STLs',len(report),max(x['error_pct'] for x in report))
def mesh():
    with (D/'mesh.json').open('w') as out:
        out.write('{"bodies":[')
        comma=''
        for key in ['unit','frame']:
            for n,v,f in meshdata(D/(key+'.json')):
                for k,(O,S) in (stations if key=='unit' else {'':(np.zeros(3),np.ones(3))}).items():
                    out.write(comma+json.dumps(dict(name=k+'_'+n if k else n,positions=(O+v*S).round(7).tolist(),faces=[dict(triangles=(f[:,::-1] if S[1]<0 else f).tolist())]),separators=(',',':')))
                    comma=','
        out.write(']}')
if __name__=='__main__':
    if 'legs' in sys.argv:parts()
    if 'frame' in sys.argv:parts(True)
    if 'mesh' in sys.argv:mesh()
