"""Reproducible B04 collision audit. Run unit then whole after prepare.py, before removing snapshots."""
from delivery import meshdata, stations, D, read, dump, Machine, fk, sample, groups
from collections import Counter,defaultdict
from itertools import combinations, combinations_with_replacement
from pathlib import Path
from manifold3d import Manifold, Mesh64
import numpy as np
import hashlib,sys,subprocess,tempfile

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
def bodies(key,meta):
    p=D/(key+'.json')
    ref=read('evidence/'+key+'.json')
    assert ref.keys()==meta.keys(), (key,len(ref),len(meta),ref.keys()^meta.keys())
    if key=='unit':assert len(meta)==201
    out={};sig=digest(p);vdev=0
    for n,v,f in meshdata(p):
        assert n in ref and n not in out, (key,n)
        try:o=make(v,f)
        except:print('Bad shape',n,flush=True);raise
        err=abs(o.volume()/ref[n]['volume']-1)
        assert err<.04,(n,err)
        vdev=max(err,vdev);out[n]=o
    assert out.keys()==meta.keys() and digest(p)==sig
    print('Validated',key,len(meta),round(vdev,5),flush=True)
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
def fine_file(name):
    return Path(tempfile.gettempdir())/('B04-'+digest(D/(name+'.sc'))+'.precision.json')
def precision(name,ns):
    f=fine_file(name)
    if f.exists():return f
    with tempfile.TemporaryDirectory(dir=f.parent) as tmp:
        interim=Path(tmp)/'fine.json'
        subprocess.run(['solidcraft-cli','export-snapshot',str(D/(name+'.sc')),'--tolerance','.004','--out',str(interim),*[z for n in sorted(ns) for z in ['--body',n]]],check=True)
        assert f==fine_file(name)
        interim.replace(f)
    return f
def joint_bores(m):
    A={frozenset((u['part'],u['id'])):u['part'] for u in m.inserts}
    for x in 'AB':A[frozenset((x+'_Inner','B_'+x+'Axle'))]=x+'_Inner'
    for x in 'RNUL':A[frozenset((x+'_Inner',x+'_Sleeve'))]=x+'_Inner'
    for x in 'RHK':A[frozenset((x+'_Neck',x+'_Spline'))]=x+'_Neck'
    return A
if __name__=='__main__' and 'fine-leg' in sys.argv:
    print(precision('Module',set(joint_bores(Machine().blanks()).values())))
def qualify(objs,model,r,name):
    allowed=joint_bores(model)
    bypart=defaultdict(list);residual=[];checks=[]
    for hit in r['unique_hits']:
        p,q=hit['a'],hit['b']
        key=frozenset((p,q))
        if key not in allowed:
            residual.append(hit)
        else:
            bore=allowed[key];pin=q if p==bore else p
            assert model.meta[bore]['group']==model.meta[pin]['group']
            bypart[bore].append((pin,hit))
    if bypart:
        path=precision(name,set(bypart))
        for n,v,f in meshdata(path):
            if n not in bypart:continue
            fine=make(v,f)
            for pin,hit in bypart[n]:
                overlap=fine^objs[pin];assert overlap.status().name=='NoError'
                v=overlap.volume();checks.append(dict(bore=n,mate=pin,coarse_mm3=hit['max_mm3'],fine_mm3=v))
                if v>EPS:residual.append(dict(hit,max_mm3=v))
        assert len(checks)==sum(map(len,bypart.values()))
    r.update(refined=checks,unresolved=residual,clear=not residual)
    print(name,len(checks),'refined. Remaining',residual,flush=True)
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
                module_sha=ms,chassis_sha=cs,coarse_tolerance_mm=.015,refined_bores_tolerance_mm=.004,
                frame_snapshot_sha256=fsig,unit_snapshot_sha256=usig,world_bodies=count,
                chassis_bodies=len(f),per_leg_bodies=len(u),pairs_per_frame=pairs,pair_breakdown=pair_dist,
                stations={k:dict(origin=o.tolist(),scale=s.tolist()) for k,(o,s) in stations.items()},
                local=q,global_checks=z)
    if 'clear' not in q:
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
    peak=max((v['fine_mm3'] for v in q['refined']+z['refined']),default=0.)
    count=sum(q['boolean_tests'].values())+sum(t.values())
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

기본 검사에 사용한 정밀 메쉬가 남아 있으면 `python source/collisions.py trim`으로 추가 검사를 재현할 수 있다. 기구 간섭 판정만으로는 각 발의 지지 하중이나 모터 토크를 확정할 수 없다.
"""
    assert bool(r['clear'])==(len(r['unresolved'])==0)
    rows='\n'.join(f"- {v['a']} × {v['b']}  ·  최대 {v['max_mm3']:.8g} mm³  ·  프레임 {v['frames']}" for v in r['unresolved'])
    text=f"""# B04 전신 간섭 검사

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

## 자세와 판단 기준

전방은 +X, 좌측은 +Y, 위쪽은 +Z이다. 앞다리와 뒷다리 원점은 각각 X = 140, −140 mm이다. 오른쪽은 Y = −18 mm, 왼쪽은 Y = 18 mm이며 왼쪽 다리는 Y축 좌표를 반전했다.

네 다리에 같은 로컬 각도를 적용해 0~32번 프레임을 검사했다. 0번과 32번은 원점 자세이며 16번의 롤·고관절·무릎 구동각은 각각 −3°, +10°, −24°다. 고정된 차체를 기준으로 오른쪽 앞발 기준점은 원점 자세보다 최대 {lift:.2f} mm 높아졌다. 각 프레임의 구동각과 발 기준점 위치는 [전신 검사 결과](evidence/collisions.json)에 있다.

SolidCraft에서 0.015 mm 기준으로 내보낸 메쉬를 사용했다. 경계 상자 중첩 판정 오차는 10⁻⁶ mm, 교차 체적 보고 기준은 10⁻⁷ mm³다. 1차 검사에서 검출한 원통 체결부 중 다리 {len(q['refined'])}쌍과 차체 {len(z['refined'])}쌍은 구멍이 있는 쪽을 0.004 mm 기준으로 다시 내보내 같은 상대 부품과 재검사했다. 정밀 재검사에서 가장 큰 교차 체적은 {peak:.6g} mm³다. 개별 쌍은 각 결과 파일의 refined 항목에 있다.

{extra}
## 적용 한계

검사 결과는 이산 자세의 명목 형상에 한정된다. 프레임 사이의 연속 구동, 교대 보행, 개별 관절의 끝각, 하중에 의한 변형, 출력 오차, 케이블의 실제 굽힘과 커넥터 접근 공간은 별도 확인해야 한다. 전방·전원 기판은 [가정한 외곽 치수](PCB.md)로 반영했다.

동일한 입력으로 재검사하려면 B04에서 준비 단계로 생성한 unit.json과 frame.json을 그대로 둔 채 `python source/collisions.py unit whole`을 실행한다. [검사 코드](source/collisions.py) · [다리 검사 결과](evidence/collisions-leg.json) · [전신 검사 결과](evidence/collisions.json)
"""
    (D/'COLLISIONS.md').write_text(text,'utf8')
if __name__=='__main__' and 'fine-frame' in sys.argv:
    from frame import Frame
    print(precision('Chassis',{q['part'] for q in Frame().make().inserts}))
if __name__=='__main__' and 'whole' in sys.argv:
    r=assembly()
    write_report(r)
    print('World',r['world_bodies'],r['pairs_per_frame'],r['clear'],flush=True)
if __name__=='__main__' and 'trim' in sys.argv:
    # Only the additional trajectory is written, preserving the standard TRACK results.
    assert all(fine_file(name).exists() for name in ('Chassis','Module')), 'Run standard audit first'
    angles=[[i*x/4 for x in (5.,12.,8.)] for i in range(5)]
    fk_states=[fk(a) for a in angles]
    r=assembly(trim=True)
    if (D/'evidence/collisions.json').is_file():write_report(read('evidence/collisions.json'))
    print('Trim',r['world_bodies'],r['pairs_per_frame'],r['clear'],flush=True)
