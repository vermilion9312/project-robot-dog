"""Reproducible B05 collision audit. Run unit then whole after prepare.py, before removing snapshots."""
from delivery import stations, D, read, dump, Machine, fk, sample, groups
from collections import Counter
from itertools import combinations, combinations_with_replacement
from pathlib import Path
from manifold3d import Manifold, Mesh64
import numpy as np
import hashlib,sys,json

EPS=1e-7  # mm3
BB_EPS=1e-6  # mm
angles=[sample(i) for i in range(33)]
fk_states=[fk(a) for a in angles]
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def make(p,f):
    s=Mesh64(vert_properties=np.ascontiguousarray(p,dtype=np.float64),tri_verts=np.ascontiguousarray(f,dtype=np.uint64))
    s.merge()
    o=Manifold(s)
    assert o.status().name=='NoError' and not o.is_empty() and o.volume()>0, o.status()
    return o
_reusable={}
def snapshot(path):
    # Read one SolidCraft body at a time without retaining the full JSON text.
    with path.open(encoding='utf8') as fp:
        buf=fp.read(131072)
        while '"bodies"' not in buf:
            extra=fp.read(131072)
            assert extra
            buf+=extra
        buf=buf[buf.index('[',buf.index('"bodies"'))+1:]
        decoder=json.JSONDecoder()
        while True:
            buf=buf.lstrip(' \t\r\n,')
            if not buf:
                buf=fp.read(262144)
                assert buf
                continue
            if buf.startswith(']'):return
            try:row,used=decoder.raw_decode(buf)
            except json.JSONDecodeError:
                extra=fp.read(max(524288,len(buf)))
                assert extra
                buf+=extra
                continue
            buf=buf[used:]
            vertices=np.asarray(row['positions'],float)
            faces=np.asarray([t for f in row['faces'] for t in f['triangles']],dtype=np.int32)
            name=row['name'];del row
            yield name,vertices,faces

def bodies(key,meta):
    p=D/(key+'.json')
    ref=read('evidence/'+key+'.json')
    assert ref.keys()==meta.keys(), (key,len(ref),len(meta),ref.keys()^meta.keys())
    if key=='unit':assert len(meta)==202
    out={};sig=digest(p);vdev=0
    if key in _reusable and _reusable[key][1]==sig:return _reusable[key]
    for n,v,f in snapshot(p):
        assert n in ref and n not in out, (key,n)
        try:o=make(v,f)
        except:print('Bad shape',n,flush=True);raise
        err=abs(o.volume()/ref[n]['volume']-1)
        assert err<.04,(n,err)
        vdev=max(err,vdev);out[n]=o
    assert out.keys()==meta.keys() and digest(p)==sig
    print('Validated',key,len(meta),round(vdev,5),flush=True)
    _reusable[key]=(out,sig)
    return out,sig
def mat(T):
    y=np.eye(4);y[:3,:]=T;return y
def bbox(o):return np.asarray(o.bounding_box())
def pack(objects,names):
    bs=np.array([bbox(objects[n]) for n in names])
    return (list(names),bs,bs[:,:3].min(axis=0),bs[:,3:].max(axis=0))
def overlaps(xx,yy,same=False):
    mask=(xx[:,None,:3]<yy[None,:,3:]-BB_EPS).all(axis=-1)&(yy[None,:,:3]<xx[:,None,3:]-BB_EPS).all(axis=-1)
    return zip(*np.where(np.triu(mask,1) if same else mask))
def broad(pa,pb,rel):
    # Express the second group in the first one's frame, reject separated group bounds first.
    M=rel[:3,:3];d=rel[:3,3]
    def bounds(lo,hi):
        c=(lo+hi)*.5@M.T+d
        e=(hi-lo)*.5@np.abs(M).T
        return c-e,c+e
    low,high=bounds(pb[2],pb[3])
    if np.any(pa[2]>=high-BB_EPS) or np.any(pa[3]<=low+BB_EPS):return None
    low,high=bounds(pb[1][:,:3],pb[1][:,3:])
    return np.column_stack((low,high))
class Scan:
    def __init__(self):
        self.cache={};self.tests=Counter();self.candidates=Counter();self.hits={};self.rejects=0
    def scan(self,family,a,b,pa,pb,src,dst,rel,prefix1='',prefix2='',same=False):
        key=(family,a,b,prefix1,prefix2,tuple(np.round(rel[:3,:].ravel(),10)))
        if key not in self.cache:
            xx=pa[1];yy=pb[1] if same else broad(pa,pb,rel)
            rows=[];transformed={}
            if yy is None:self.rejects+=1
            else:
                for j,k in overlaps(xx,yy,same):
                    self.candidates[family]+=1
                    n,m=pa[0][j],pb[0][k];v=src[n]
                    if k not in transformed:
                        q=dst[m] if same else dst[m].transform(rel[:3,:])
                        transformed[k]=q,bbox(q)
                    q,y=transformed[k]
                    if (xx[j,:3]>=y[3:]-BB_EPS).any() or (xx[j,3:]<=y[:3]+BB_EPS).any():continue
                    self.tests[family]+=1
                    overlap=v^q
                    assert overlap.status().name=='NoError', (n,m,overlap.status())
                    volume=overlap.volume()
                    if volume>EPS:rows.append((prefix1+n,prefix2+m,volume))
            self.cache[key]=rows
        for name1,name2,v in self.cache[key]:
            p=(name1,name2)
            if p not in self.hits:
                print('hit',self.i,family,name1,name2,round(v,9),flush=True)
                self.hits[p]=dict(kind=family,a=name1,b=name2,max_mm3=v,frames=[])
            row=self.hits[p];row['frames'].append(self.i);row['max_mm3']=max(v,row['max_mm3'])
    def progress(self):
        if self.i%8==0:print('frame',self.i,'bool',dict(self.tests),'unique',len(self.hits),flush=True)
    def results(self):
        return dict(broad_candidates=dict(self.candidates),boolean_tests=dict(self.tests),unique_hits=list(self.hits.values()),cache_entries=len(self.cache),separated_group_checks=self.rejects)
def partitions(U,m):
    return {k:pack(U,[n for n,v in m.meta.items() if v['group']==k]) for k in groups}
def unit_check(m,U,usig,save=True):
    blocks=partitions(U,m);S=Scan()
    assert sum(len(v[0]) for v in blocks.values())==len(U)
    for i,t in enumerate(fk_states):
        S.i=i
        for a,b in combinations_with_replacement(groups,2):
            rel=np.eye(4) if a==b else np.linalg.inv(mat(t[a]))@mat(t[b])
            S.scan('leg',a,b,blocks[a],blocks[b],U,U,rel,same=a==b)
        S.progress()
    result=dict(bodies=len(U),snapshot_sha256=usig,angles_deg=angles,pairs_per_frame=len(U)*(len(U)-1)//2,**S.results())
    if save:dump('evidence/collisions-leg.json',result)
    return result

def loadUnit():
    m=Machine().blanks()
    U,sig=bodies('unit',m.meta)
    return m,U,sig
if __name__=='__main__' and 'unit' in sys.argv:
    unit_check(*loadUnit())
def joint_bores(m):
    A={frozenset((u['part'],u['id'])):u['part'] for u in m.inserts}
    A[frozenset(('W_NAxle','B_NAxle'))]='W_NAxle'
    for x in 'AB':
        for j in '12':
            name=x+'_Thin'+j
            A[frozenset((name,'B_'+x+'Axle'))]=name
    for x in 'RNULAB':A[frozenset((x+'_Inner',x+'_Sleeve'))]=x+'_Inner'
    for x in 'RHK':A[frozenset((x+'_Neck',x+'_Spline'))]=x+'_Neck'
    return A
def vertices(o):
    return np.asarray(o.to_mesh64().vert_properties,dtype=float)[:,:3].copy()
def axial(frame,dirs,origin):
    u=np.asarray(dirs,dtype=float);u=u/np.linalg.norm(u)
    w=frame-np.asarray(origin,dtype=float);t=w@u
    rho=np.linalg.norm(w-t[:,None]*u,axis=1)
    return t,rho
def bore_specs(model):
    # Read axes and diameters of the concentric rings from the generated sketch commands.
    specs={v['id']:(v['part'],v['p'],v['s'],2.,1.988 if v['id'] in ('I_EndL','I_EndU') else 1.99) for v in model.inserts}
    sk=None;circles=[]
    for cmd in model.cmds:
        op=cmd['command'];p=cmd['params']
        if op=='sketch.create':sk=p;circles=[]
        elif op=='sketch.circle.center':circles.append(p)
        elif op=='solid.extrude' and p.get('body_name','').endswith(('_Inner','_Neck')):
            n=p['body_name'];assert len(circles)==2
            a,b=circles[-1]['center'];rad=circles[-1]['radius']
            if sk['plane']=='XZ':origin=(a,sk['offset'],-b);axis=(0,1,0)
            else:assert sk['plane']=='YZ';origin=(sk['offset'],a,b);axis=(1,0,0)
            if n.endswith('_Neck'):pin=n[0]+'_Spline';r=2.74
            else:pin=n[0]+'_Sleeve';r=2.475
            specs[pin]=n,origin,axis,rad,r
    return specs
def qualify(objs,model,r,name):
    allowed=joint_bores(model);specs=bore_specs(model);residual=[];checks=[];crowns=[]
    for hit in r['unique_hits']:
        p,q=hit['a'],hit['b'];key=frozenset((p,q))
        if key==frozenset(('P17_Cowl','P11_Bridge')):
            Z=46.45
            # The pad is an extrusion starting on the upper floor of the seating pocket.
            pad=vertices(objs['P11_Bridge']);cloud=vertices(objs[p]^objs[q])
            err=float(max(abs(cloud[:,2]-Z)))
            ok=bool(abs(pad[:,2].min()-Z)<1e-5 and err<.0001 and hit['max_mm3']<.00001)
            crowns.append(dict(cap='P17_Cowl',truss='P11_Bridge',common_plane_z=Z,coarse_mm3=hit['max_mm3'],pad_min_z=float(pad[:,2].min()),plane_error_mm=err,passed=ok))
            if not ok:residual.append(hit)
        elif key in {frozenset(('F11_Hood','F14_TrussF')),frozenset(('F12_Trunk','F15_TrussR'))}:
            outer,inner=sorted((p,q))
            # The two operations partition space along one exact cylindrical surface.
            def locate(n,op):
                v=[cmd['params'] for cmd in model.cmds if cmd['command']=='solid.cylinder' and cmd['params'].get('targets')==[n] and cmd['params']['operation']==op and cmd['params']['radius']==320 and abs(cmd['params']['base'][2]+267.8)<1e-7]
                assert len(v)==1;return {k:v[0][k] for k in ('base','height','axis','radius')}
            ref=locate(outer,'intersect');assert ref==locate(inner,'cut') and ref['axis']=='X'
            radii=lambda o:axial(vertices(o),[1,0,0],ref['base'])[1]
            capmax=float(radii(objs[outer]).max());trimmin=float(radii(objs[inner]).min())
            rho=radii(objs[outer]^objs[inner]);loss=float(max(abs(rho-ref['radius'])))
            ok=capmax<=320.00005 and trimmin>=319.99995 and loss<=.0151
            crowns.append(dict(cap=outer,truss=inner,common_cylinder=ref,coarse_mm3=hit['max_mm3'],largest_cap_radius=capmax,smallest_truss_radius=trimmin,intersection_radial_error=loss,passed=bool(ok)))
            if not ok:residual.append(hit)
        elif key in allowed:
            bore=allowed[key];pin=q if p==bore else p
            assert model.meta[bore]['group']==model.meta[pin]['group']
            if '_Thin' in bore or bore=='W_NAxle':
                q=next(x for x in model.cmds if x['command']=='solid.extrude' and x['params'].get('body_name')==bore)
                ix=model.cmds.index(q)
                sk=next(c['params'] for c in reversed(model.cmds[:ix]) if c['command']=='sketch.create')
                holes=[c['params'] for c in model.cmds[ix-5:ix] if c['command']=='sketch.circle.center']
                assert sk['plane']=='XZ' and len(holes)==2
                a,b=holes[-1]['center']
                origin,axis,rad,d=(a,sk['offset'],-b),(0,1,0),holes[-1]['radius'],1.49
            else:
                b,origin,axis,rad,d=specs[pin];assert b==bore
            t,br=axial(vertices(objs[bore]),axis,origin);hh,shaft=axial(vertices(objs[pin]),axis,origin)
            h,span=axial(vertices(objs[bore]^objs[pin]),axis,origin)
            band=(abs(br-rad)<1e-5)
            if pin.startswith('I_'):band&=(t>=-.7)&(t<=7.25)
            # Select the stem where the collar is absent. The M3 head is outside the bearing.
            a0,a1=t[band].min(),t[band].max()
            if pin.startswith('B_'):
                if '_Thin' in bore or bore=='W_NAxle':
                    # Seat contact is at t=0. Ensure every point of the head
                    # stays on the outside and check the actual stem cylinder.
                    head=shaft>d+1e-5
                    assert head.any() and max(hh[head])<=a0+1e-6
                    stem=abs(shaft-d)<1e-5
                    assert min(hh[stem])<=a0+1e-6 and max(hh[stem])>=a1-1e-6
                    assert min(h)>a0+1e-6 and max(h)<a1-1e-6
                    xx=shaft[stem]
                else:xx=shaft[(hh>=a0-1e-5)&(hh<=a1+1e-5)]
                if len(xx)==0:xx=shaft[abs(shaft-d)<1e-5]
            else:xx=shaft
            v=float(max(xx));loss=float(max(abs(span-rad)));delta=rad-v
            ok=(band.sum()>=12 and abs(v-d)<1e-5 and delta>.009 and loss<=.0151 and min(h)>a0-.02 and max(h)<a1+.02)
            row=dict(bore=bore,mate=pin,axis_origin=list(origin),axis=list(axis),coarse_mm3=hit['max_mm3'],radius=rad,observed_bore_axis_range=[float(a0),float(a1)],observed_overlap_range=[float(min(h)),float(max(h))],ring_vertices=int(band.sum()),pin_radius=v,radial_clearance=delta,intersection_radial_error=loss,passed=bool(ok))
            if not ok:print('Nonconforming bore',row,flush=True);residual.append(hit)
            checks.append(row)
        else:residual.append(hit)
    r.update(refined=checks,common_surfaces=crowns,unresolved=residual,clear=not residual)
    print(name,len(checks),'axis checks. Common surfaces',crowns,'Remaining',residual,flush=True)
    return r
if __name__=='__main__' and 'qualify' in sys.argv:
    mm,uu,ss=loadUnit()
    r=read('evidence/collisions-leg.json')
    assert ss==r['snapshot_sha256']
    dump('evidence/collisions-leg.json',qualify(uu,mm,r,'Module'))
def whole(U,um,body):
    # Entire chassis, all covers, boards, supports, washers and feet in a joint coordinate system.
    blocks=partitions(U,um);main=pack(body,list(body));S=Scan()
    stage={k:mat(np.column_stack((np.diag(scale),offset))) for k,(offset,scale) in stations.items()}
    feet=[];windows={};clips=0
    for k in stations:
        for g in groups:
            # The box encloses every transformed member bbox at all 33 samples.
            # Trim large, irregular hull meshes only where an entire group may reach.
            bb=blocks[g][1];c=(bb[:,:3]+bb[:,3:])*.5;e=(bb[:,3:]-bb[:,:3])*.5
            lo=[];hi=[]
            for t in fk_states:
                T=stage[k]@mat(t[g]);M=T[:3,:3].T
                mid=c@M+T[:3,3];rad=e@np.abs(M)
                lo.append((mid-rad).min(0));hi.append((mid+rad).max(0))
            mn=np.min(lo,axis=0)-.01;mx=np.max(hi,axis=0)+.01
            zone=Manifold.cube(mx-mn).translate(mn)
            keep={}
            for i,n in enumerate(main[0]):
                z=main[1][i]
                if np.any(z[:3]>mx) or np.any(z[3:]<mn):continue
                v=body[n]
                if n.startswith('F0') and g!='Base':
                    clips+=1
                    v=v^zone
                    assert v.status().name=='NoError'
                    if v.is_empty():continue
                keep[n]=v
            if keep:windows[k,g]=pack(keep,list(keep)),keep
    print('Prepared',len(windows),'chassis windows',clips,'clips',flush=True)
    for i,t in enumerate(fk_states):
        S.i=i
        if not i:S.scan('chassis_internal','Chassis','Chassis',main,main,body,body,np.eye(4),same=True)
        transforms={k:{g:stage[k]@mat(t[g]) for g in groups} for k in stations}
        feet.append({k:(transforms[k]['Shin']@np.array([50.,-131.1,-168,1.]))[:3].tolist() for k in stations})
        for k in stations:
            for g in groups:
                if (k,g) not in windows:continue
                mw,wb=windows[k,g]
                S.scan('chassis_leg','Chassis',g,mw,blocks[g],wb,U,transforms[k][g],'',k+'_')
        for a,b in combinations(stations,2):
            for g in groups:
                inv=np.linalg.inv(transforms[a][g])
                for h in groups:
                    S.scan('leg_leg',g,h,blocks[g],blocks[h],U,U,inv@transforms[b][h],a+'_',b+'_')
        S.progress()
    out=S.results()
    for row in out['unique_hits']:
        if row['kind']=='chassis_internal':row['frames']=list(range(len(fk_states)))
    out['feet_mm']=feet;out['chassis_window_booleans']=clips;out['window_margin_mm']=.01
    for key in ('broad_candidates','boolean_tests'):
        for fam in ('chassis_internal','chassis_leg','leg_leg'):out[key].setdefault(fam,0)
    return out

def rail_landing(model):
    from frame import DECK
    result={}
    for side,name in ((-1,'F03_Right'),(1,'F04_Left')):
        begin=next(i for i,e in enumerate(model.cmds) if e['command']=='sketch.create' and e['params'].get('name')==name+'Arc')
        arc=next(e['params'] for e in model.cmds[begin+1:] if e['command']=='sketch.arc.three_point' and np.allclose(e['params']['end'],[110*side,DECK]))
        p=np.array([arc[k] for k in ['start','through','end']],float)*[side,1]
        c=np.linalg.solve(2*(p[:2]-p[-1]),(p[:2]**2-p[-1]**2).sum(axis=1))
        R=float(np.linalg.norm(c-p[-1]))
        # This arc is entirely below its centre and monotone in |Y|. Only consider a low tangent inside the trimmed interval.
        assert c[1]>p[:,1].max() and np.all(np.diff(p[:,0])<0)
        lower=float(c[1]-R if p[:,0].min()<=c[0]<=p[:,0].max() else p[:,1].min())
        result[name]=dict(axis_abs_Y_Z=c.tolist(),R=R,three_points_abs_Y_Z=p.tolist(),arc_min_Z=lower,deck=DECK,nominal_penetration_mm=max(0.,DECK-lower))
    return result

def assembly(trim=False):
    from frame import Frame
    ms=digest(D/'Module.sc');cs=digest(D/'Chassis.sc')
    m,u,usig=loadUnit()
    q=unit_check(m,u,usig,False) if trim else read('evidence/collisions-leg.json')
    assert q['snapshot_sha256']==usig and q['angles_deg']==angles
    fm=Frame().make()
    assert all(r['group']=='Base' for r in fm.meta.values())
    f,fsig=bodies('frame',fm.meta)
    assert all(np.sign(np.prod(s))==(-1 if k.endswith('L') else 1) for k,(o,s) in stations.items())
    z=whole(u,m,f)
    count=len(f)+4*len(u);pairs=count*(count-1)//2
    pair_dist={'leg_internal':4*len(u)*(len(u)-1)//2,'chassis_internal':len(f)*(len(f)-1)//2,'chassis_leg':len(f)*4*len(u),'leg_leg':6*len(u)**2}
    assert sum(pair_dist.values())==pairs
    report=dict(sample_count=len(angles),angles_deg=angles,threshold_mm3=EPS,bbox_epsilon_mm=BB_EPS,
                module_sha=ms,chassis_sha=cs,coarse_tolerance_mm=.015,bore_check='shaft envelope, points on bore and overlap distance to exact nominal cylinder',
                frame_snapshot_sha256=fsig,unit_snapshot_sha256=usig,world_bodies=count,
                chassis_bodies=len(f),per_leg_bodies=len(u),pairs_per_frame=pairs,pair_breakdown=pair_dist,
                rail_landing=rail_landing(fm),stations={k:dict(origin=o.tolist(),scale=s.tolist()) for k,(o,s) in stations.items()},
                local=q,global_checks=z)
    if 'clear' not in q or not q.get('refined') or 'observed_bore_axis_range' not in q['refined'][0]:
        q=qualify(u,m,q,'Module')
        if not trim:dump('evidence/collisions-leg.json',q)
    report['local']=q
    report['global_checks']=qualify(f,fm,z,'Chassis')
    report['clear']=q['clear'] and z['clear']
    report['unresolved']=q['unresolved']+z['unresolved']
    assert ms==digest(D/'Module.sc') and cs==digest(D/'Chassis.sc')
    assert usig==digest(D/'unit.json') and fsig==digest(D/'frame.json')
    dump('evidence/trim.json' if trim else 'evidence/collisions.json',report)
    return report

def write_report(r):
    q=r['local'];z=r['global_checks'];p=r['pair_breakdown'];t=z['boolean_tests']
    feet=z['feet_mm']
    lift=max(frame['FR'][2] for frame in feet)-feet[0]['FR'][2]
    peak=max((v['intersection_radial_error'] for v in q['refined']+z['refined']),default=0.)
    count=sum(q['boolean_tests'].values())+sum(t.values())
    surfaces=[]
    for entry in q['common_surfaces']+z['common_surfaces']:
        region=entry['cap']+' · '+entry['truss']
        if 'common_plane_z' in entry:
            test='공통 안착면 Z 46.45'
            mismatch=entry['plane_error_mm']
        else:
            test='동일 원통의 교집합과 절삭 · R 320'
            mismatch=entry['intersection_radial_error']
        surfaces.append(f"| {region} | {test} | {entry['coarse_mm3']:.7g} | {mismatch:.7g} | {'명목 접촉' if entry['passed'] else '재검토'} |")
    seats='\n'.join(surfaces)
    clearance=min(v['radial_clearance'] for v in q['refined']+z['refined'])
    rn=sum(v['passed'] for v in q['refined']+z['refined'])
    extra=''
    if (D/'evidence/trim.json').is_file():
        tr=read('evidence/trim.json')
        if all(tr[k]==r[k] for k in ('module_sha','chassis_sha','frame_snapshot_sha256','unit_snapshot_sha256')):
            ft=tr['global_checks']['feet_mm']
            rr='\n'.join(f"| {i*25}% | {a[0]:g} | {a[1]:g} | {a[2]:g} | {f['FR'][0]:.2f} | {f['RR'][0]:.2f} | {f['FR'][1]:.2f} | {f['FR'][2]:.2f} |" for i,(a,f) in enumerate(zip(tr['angles_deg'],ft)))
            extra=f"""
## 별도 자세 검사

원점부터 롤 +5°, 고관절 +12°, 무릎 +8°까지 같은 간격으로 5개 자세를 [추가 검사](evidence/trim.json)했다. 미해결 간섭은 {len(tr['unresolved'])}쌍이다. 표의 각도는 도, 고정된 차체에 대한 발 기준점 좌표는 mm 단위다. 왼쪽 다리는 Y의 부호만 바뀐다.

| 구간 | 롤 | 고관절 | 무릎 | 앞발 X | 뒷발 X | 오른쪽 Y | 공통 Z |
|---|---:|---:|---:|---:|---:|---:|---:|
{rr}

기본 검사와 동일한 내보내기 파일로 `python source/collisions.py trim`으로 추가 검사를 재현할 수 있다. 기구 간섭 판정만으로는 각 발의 지지 하중이나 모터 토크를 확정할 수 없다.
"""
    assert bool(r['clear'])==(len(r['unresolved'])==0)
    rows='\n'.join(f"- {v['a']} × {v['b']}  ·  최대 {v['max_mm3']:.8g} mm³  ·  프레임 {v['frames']}" for v in r['unresolved'])
    text=f"""# B05-PA4 전신 간섭 검사

**정지 자세를 포함한 동시 구동 {r['sample_count']}개 자세에서 미해결 간섭 {len(r['unresolved'])}쌍**

차체 {r['chassis_bodies']}개와 다리당 {r['per_leg_bodies']}개씩 총 {r['world_bodies']:,}개 솔리드를 비교했다. 체결부의 면 접촉은 허용하고 내부 체적이 겹치는 경우를 찾았다.
{rows}

## 검사 범위

| 비교 대상 | 자세당 전체 조합 | 실제 부품 간 교차 연산 횟수 |
|---|---:|---:|
| 각 다리 내부 | {p['leg_internal']:,} | {q['boolean_tests']['leg']:,} |
| 차체 내부 | {p['chassis_internal']:,} | {t['chassis_internal']:,} |
| 차체와 네 다리 | {p['chassis_leg']:,} | {t['chassis_leg']:,} |
| 서로 다른 다리 6조 | {p['leg_leg']:,} | {t['leg_leg']:,} |
| 합계 | {r['pairs_per_frame']:,} | {count:,} |

오른쪽 열은 33개 자세 전체에서 중복을 제외한 1차 연산 수다. 축에 평행한 경계 상자로 먼저 분리된 부품을 제외했다. 차체의 복잡한 부분은 움직이는 그룹의 33개 자세를 모두 포함하고 사방으로 0.01 mm 넓힌 상자로 {z['chassis_window_booleans']}회 잘라 비교 범위를 줄였다. 같은 상대 위치의 부품은 결과를 재사용했다. 다리 내부는 좌우 반사와 평행 이동에 대해 교차 체적이 보존되므로 공통 모듈로 한 번 검사했다.

## 바닥과 옆 프레임

F03·04 하단의 둥근 연결부를 지나는 원호의 실제 구간을 계산했다. 원호 중심의 |Y|는 {r['rail_landing']['F03_Right']['axis_abs_Y_Z'][0]:.4f} mm이고, 바닥과 만나는 원호 끝은 |Y|=110 mm다. 따라서 최저 높이가 원호의 끝점 Z={r['rail_landing']['F03_Right']['arc_min_Z']:.4f} mm에 있다. 좌우 바닥 접합면의 명목 침범량은 각각 {r['rail_landing']['F03_Right']['nominal_penetration_mm']:.4f} mm와 {r['rail_landing']['F04_Left']['nominal_penetration_mm']:.4f} mm다. 원호 좌표는 간섭 검사 파일의 rail_landing 항목에 있다.

## 자세와 판단 기준

전방은 +X, 좌측은 +Y, 위쪽은 +Z이다. 앞다리와 뒷다리 원점은 각각 X = 140, −140 mm이다. 오른쪽은 Y = −18 mm, 왼쪽은 Y = 18 mm이며 왼쪽 다리는 Y축 좌표를 반전했다.

네 다리에 같은 로컬 각도를 적용해 0~32번 프레임을 검사했다. 0번과 32번은 원점 자세이며 16번의 롤·고관절·무릎 구동각은 각각 −3°, +10°, −24°다. 고정된 차체를 기준으로 오른쪽 앞발 기준점은 원점 자세보다 최대 {lift:.2f} mm 높아졌다. 각 프레임의 구동각과 발 기준점 위치는 [전신 검사 결과](evidence/collisions.json)에 있다.

SolidCraft 원본의 0.015 mm 분할 기준으로 내보낸 메쉬를 사용했다. 경계 상자 판정 오차는 10⁻⁶ mm, 교차 체적 보고 기준은 10⁻⁷ mm³다. 분할된 곡면은 실제 곡면과 다르므로 아래 접촉부는 CAD 명목 형상과 대조했다. 메쉬가 명목 형상에서 벗어나는 범위와 공통면의 방정식을 확인했다.

### 원통 체결부

다리 {len(q['refined'])}쌍과 차체 {len(z['refined'])}쌍에서 축 중심선과 보어 반지름, 삽입물 외경 및 교차점의 반지름 범위를 대조했다. 실제 물체가 닿을 수 있는 구간에 대해 구멍 표면과 교차점의 반지름 차이가 최대 {peak:.7f} mm였다. 최소 명목 반지름 여유는 {clearance:.5f} mm이다. {rn}쌍이 명목상 분리되어 있고 나머지 결과는 위의 미해결 목록에 포함했다. 각 쌍의 좌표와 수치는 결과 파일 refined 항목에 기록했다. 열압입 뒤의 인서트 모델은 중심과 체결부만 나타낸다.

### 외장 공통 곡면과 좌면

| 부품 | CAD 접촉 기준, mm | 1차 교차 체적, mm³ | 교차점의 최대 표면 이탈, mm | 판정 |
|---|---|---:|---:|---|
{seats}

앞뒤 상판 외피와 빨간 브리지는 중심이 Y=0, Z=−267.8 mm이고 X 방향인 같은 원통을 경계로 한다. 덮개는 원통 안쪽, 브리지는 원통 바깥쪽이다. 커널 명령의 반지름·축·시작점·길이가 일치하고 모든 교차점이 분할 오차 안에 있는지를 검사했다. 어깨 가드와 브리지는 바닥 높이와 겹침의 위치를 공통 안착면에 대조했다. 부품 간에는 명목상 틈이 없는 곳이므로 출력물의 변형이나 표면 거칠기로 인한 들뜸이 없는지 따로 확인해야 한다.

{extra}
## 적용 한계

검사 결과는 이산 자세의 명목 형상에 한정된다. [추가 검사](evidence/trials.json)에서 앉기와 보행의 표본 및 관절 한계 조합을 별도로 검토했다. 프레임 사이의 연속 구동, 임의로 조합한 모든 관절각, 하중에 의한 변형, 출력 오차, 케이블의 실제 굽힘과 커넥터 접근 공간은 별도 확인해야 한다. 전방·전원 기판은 [가정한 외곽 치수](PCB.md)로 반영했다.

동일한 입력으로 재검사하려면 B05-PA4에서 준비 단계로 생성한 unit.json과 frame.json을 그대로 둔 채 `python source/collisions.py unit whole`을 실행한다. [검사 코드](source/collisions.py) · [다리 검사 결과](evidence/collisions-leg.json) · [전신 검사 결과](evidence/collisions.json)
"""
    (D/'COLLISIONS.md').write_text(text,'utf8')
if __name__=='__main__' and 'whole' in sys.argv:
    r=assembly()
    write_report(r)
    print('World',r['world_bodies'],r['pairs_per_frame'],r['clear'],flush=True)
if __name__=='__main__' and 'trim' in sys.argv:
    # Retain the main trajectory report and test the independent trim poses.
    angles=[[i*x/4 for x in (5.,12.,8.)] for i in range(5)]
    fk_states=[fk(a) for a in angles]
    r=assembly(trim=True)
    if (D/'evidence/collisions.json').is_file():write_report(read('evidence/collisions.json'))
    print('Trim',r['world_bodies'],r['pairs_per_frame'],r['clear'],flush=True)
