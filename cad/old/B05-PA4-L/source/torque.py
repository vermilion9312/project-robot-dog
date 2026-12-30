"""Static load and support audit. No force control, balance or dynamics simulation.
python -B source/torque.py [evidence/torque-paths.json]

Paths consist of {name:[{q:{FR:[R,H,K],...}, contacts:[...], pitch_deg:0,
roll_deg:0, feet:{FR:[x,y,z],...}}, ...]}. Angles in local degrees. Feet
in the world frame relative to the rotated chassis origin (mm). No shift.
"""
from pathlib import Path
import json, sys, argparse, hashlib, mmap, re, math, os
from collections import defaultdict
from functools import lru_cache
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
G=9.80665
STALL=11*G/100
LOW=9.4*G/100
KEYS=['FR','FL','RR','RL']
NAMES=['오른앞','왼앞','오른뒤','왼뒤']
AXES=['벌림','허벅지','크랭크']
SCENARIOS={'light':(.8,.6),'base':(1.,1.),'heavy':(1.2,1.4)}
MASS_GROUPS=['pla','tpu','servo','bearing','metal','insert','misc','battery','electric']
fixed_electric={'PCB_Main':32,'PCB_Head':22,'PCB_Power':75,'PCB_Camera':12,
                'PCB_OLED_R':6,'PCB_OLED_L':6,'PCB_ToF_L':3,'PCB_ToF_R':3,'PCB_ToF_F':3}
assert sum(fixed_electric.values())+88==250
def read(p):
    return json.loads(p.read_text('utf-8-sig'))
def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def native_mesh(path):
    # Extract one SolidCraft body at a time. Never read the full assembly mesh.
    with path.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as buf:
        start=buf.find(b'"bodies":[')
        assert start>0
        markers=[i.start() for i in re.compile(rb'\{"name":"[^"]+","material":').finditer(buf,start)]
        marks=markers+[len(buf)]
        dec=json.JSONDecoder()
        for j,k in zip(marks,marks[1:]):
            row=dec.raw_decode(buf[j:k].decode())[0]
            assert row['closed']
            v=np.array(row['positions'],dtype=float)
            f=np.concatenate([np.array(g['triangles'],dtype=np.int32).reshape(-1,3) for g in row['faces']])
            anchor=v.mean(0)
            a,b,c=(v-anchor)[f].transpose(1,0,2)
            six=np.einsum('ij,ij->i',a,np.cross(b,c))
            center=anchor+six@(a+b+c)/(4*six.sum())
            yield row['name'],center,abs(six.sum()/6),v

def mass(n,v):
    """Mass in g. v = native solid volume in mm³, not sliced extrusion volume."""
    tail=n.split('_')[-1]
    if n in fixed_electric:return 'electric',fixed_electric[n]
    if n=='F09_Optic':return 'misc',v*.0014
    if n=='BAT_Pack':return 'battery',145.
    if n=='BAT_Strap':return 'misc',5.
    if n.startswith(('BAT_','PCB_')):return 'included',0.
    if n.startswith('P19_'):return 'tpu',3.32
    if re.match(r'^[PF]\d\d_',n):return 'pla',v*(.000835 if n[0]=='F' else .000840)
    if tail=='Servo':return 'servo',55.
    if tail in ('Gear','Spline','Lead','Elbow','Plug','Ear1','Ear2') and n[1]=='_':
        return 'included',0.
    if n.startswith('I_'):return 'insert',.43
    if n.startswith(('W_Main','W_Head','W_Power')):return 'misc',v*.0012
    if tail in ('Outer','Inner'):
        # The two rings have coincident centroids on a common revolute axis.
        # Their split has no effect on the static gravity result.
        outer=.835 if n[0] in 'AB' else .86
        return 'bearing',(1.23 if n[0] in 'AB' else 4.53)*(outer if tail=='Outer' else 1-outer)
    if tail in ('Horn','Neck','Thin1','Thin2'):return 'metal',v*.0027
    if tail=='Sleeve':return 'metal',v*.0085
    if n.startswith(('B_','W_')) or tail in ('Shim1','Shim2','Shim3','OEM'):
        return 'metal',v*.00785
    raise ValueError('assign mass to '+n)

def records(root):
    from leg import Machine
    # Use the source that exported the individual shapes for group membership.
    meta=Machine().blanks().meta
    native_path=root/'evidence'/'native.json'
    native=read(native_path) if native_path.exists() else {}
    hashes={}; out=[]; pts=None
    for src in ('unit','frame'):
        geom=read(root/'evidence'/(src+'.json'))
        source=root/(src+'.json')
        hashes[src]=digest(source)
        seen=set()
        if src=='unit':
            assert set(meta)==set(geom),(set(meta)^set(geom))
        for n,cen,vol,v in native_mesh(source):
            nd=geom[n]
            assert nd['closed'] and n not in seen
            seen.add(n)
            if native:
                for b in ([k+'_'+n for k in KEYS] if src=='unit' else [n]):
                    assert native[b]['closed'] and abs(native[b]['volume']-nd['volume'])<.012,b
            group=meta[n]['group'] if src=='unit' else 'Chassis'
            rel=abs(vol/nd['volume']-1)
            assert rel<.03,(n,vol,nd['volume'])
            cat,g=mass(n,nd['volume'])
            out.append(dict(id=n,group=group,category=cat,g=g,center_mm=cen,volume_mm3=nd['volume'],rel_volume_err=rel))
            if n=='P19_Sole':pts=np.unique(v,axis=0)
        assert seen==set(geom),set(geom)-seen
    assert pts is not None
    # 70 g for additional cabling/connectors, 18 g for tape and cable retention.
    for key,g,loc in [('loom',70,[0,0,5]),('adhesives',18,[0,0,0])]:
        out.append(dict(id=key,group='Chassis',category='electric',g=g,center_mm=np.array(loc)))
    return out,pts,dict(geometry=root.name,snapshots_sha256=hashes,native_count_checked=len(native),
                        max_mesh_volume_relative_error=max(i.get('rel_volume_err',0) for i in out))

def scaled(rows,scale):
    parts=defaultdict(float); aggregates=defaultdict(lambda:np.zeros(4))
    for r in rows:
        k=r['category']; g=r['g']*(scale[0] if k in ('pla','tpu') else scale[1] if k=='electric' else 1.)
        if g<=0:continue
        parts[k]+=g*(1 if r['group']=='Chassis' else 4)
        aggregates[r['group']]+=g*np.r_[r['center_mm'],1.]
    kg=sum(parts.values())/1000
    assert abs(parts['servo']-660)<1e-7 and abs(parts['battery']-145)<1e-7
    return kg,dict(parts),{k:v*.001 for k,v in aggregates.items()}

@lru_cache(maxsize=1600)
def transforms(q):
    from kin import solution,fk,groups
    t,sh,rock,la,lb=solution(np.asarray(q))
    # Derivatives of every affine transformation w.r.t. the three LOCAL
    # actuator angles in radians. Includes both four-bar loop closures.
    e=1e-5
    diffs=[]
    for dq in np.eye(3)*np.degrees(e):
        pp,mm=fk(q+dq),fk(q-dq)
        diffs.append({g:(pp[g]-mm[g])/(2*e) for g in groups})
    return t,{g:np.array([j[g] for j in diffs]) for g in groups},(la,lb)

def hull_margin(xy,c):
    # Signed distance to the closest supporting line of the convex hull.
    seq=sorted(map(tuple,xy))
    def half(seq):
        h=[]
        for p in seq:
            while len(h)>1:
                a,b=h[-2:]
                if (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])>0:break
                h.pop()
            h.append(p)
        return h
    h=np.array(half(seq)[:-1]+half(seq[::-1])[:-1])
    if len(h)<=2:
        if len(h)==0:return None
        d=h[-1]-h[0]
        p=h[0]+d*np.clip((c-h[0])@d/max(1e-16,d@d),0,1)
        return -np.linalg.norm(c-p)
    d=np.roll(h,-1,axis=0)-h
    w=c-h
    return np.min((d[:,0]*w[:,1]-d[:,1]*w[:,0])/np.linalg.norm(d,axis=1))

def equilibrium(feet,cg,W,contacts,grav,coeff):
    ix=np.array([KEYS.index(k) for k in contacts],dtype=int)
    assert len(set(ix))==len(ix)
    pos=feet[ix,:2]
    margin=hull_margin(pos,cg[:2])
    res=dict(support_margin_mm=margin,balanced=False)
    if not len(ix):return res
    # Force and moment equilibrium. Scale moments for numerical conditioning.
    M=np.vstack([np.ones(len(ix)),(pos-cg[:2]).T/200.])
    b=np.array([W,0,0])
    f,*_=np.linalg.lstsq(M,b,rcond=None)
    if np.linalg.norm(M@f-b)>1e-7:return res
    # Overconstrained stance has one free diagonal load transfer variable.
    # For 4 feet choose minimum norm (symmetric when geometry is symmetric).
    f0=np.zeros(4);f0[ix]=f
    if len(ix)==4:
        if np.linalg.matrix_rank(M)<3:return res
        n=np.zeros(4); n[ix]=np.linalg.svd(M)[2][-1]
        lo=max(-f0[i]/n[i] for i in range(4) if n[i]>1e-10)
        hi=min(-f0[i]/n[i] for i in range(4) if n[i]<-1e-10)
        if lo>hi+1e-8:return res
        f0+=n*np.clip(0.,lo,hi)
        # A convex piecewise-linear objective. Exact minimax via line crossings.
        a=(grav+coeff*f0[:,None]).ravel()
        s=(coeff*n[:,None]).ravel()
        a=np.r_[a,-a];s=np.r_[s,-s]
        i,j=np.triu_indices(len(a),1)
        sel=np.abs(s[i]-s[j])>1e-10
        i=i[sel];j=j[sel]
        ts=(a[j]-a[i])/(s[i]-s[j])
        low=max(-f0[i]/n[i] for i in range(4) if n[i]>1e-10)
        high=min(-f0[i]/n[i] for i in range(4) if n[i]<-1e-10)
        ts=np.r_[low,0,high,ts[(ts>=low)&(ts<=high)]]
        peaks=(a[:,None]+s[:,None]*ts).max(axis=0);q=np.argmin(peaks)
        res.update(best_possible_peak_Nm=peaks[q],best_load_N=f0+n*ts[q],
                   extreme_load_peak_Nm=peaks.max())
    if f0.min()<-1e-7:return res
    assert abs(f0.sum()-W)<1e-6 and np.linalg.norm(f0@feet[:,:2]-cg[:2]*W)<1e-4
    tau=grav+coeff*f0[:,None]
    i,j=np.unravel_index(np.argmax(abs(tau)),tau.shape)
    peak=abs(tau[i,j])
    # Hypothetical vertical sling acting through total COM. If all normal
    # reactions are scaled together the three equilibrium equations still hold.
    # It leaves leg self-weight unchanged. Solve the actuator bound exactly.
    floor=0.;ceiling=1.
    for w,rate in zip(grav.ravel(),(tau-grav).ravel()):
        if abs(rate)<1e-12:
            if abs(w)>.5*STALL:floor=2.
            continue
        left,right=sorted([(-.5*STALL-w)/rate,(.5*STALL-w)/rate])
        floor=max(floor,left);ceiling=min(ceiling,right)
    aid=W*(1-ceiling) if floor<=ceiling else None
    res.update(balanced=True,forces_N=f0,torque_Nm=tau,peak_Nm=peak,
               axis_abs_max_Nm=abs(tau).max(axis=0),critical_leg=KEYS[i],critical_axis=int(j),
               stall_factor_6V=STALL/peak,ratio_of_stall_6V=peak/STALL,assist_to_half_stall_N=aid)
    return res

def pose(model,sole,frame,mesh_contact=False):
    from kin import rot,groups
    from delivery import stations
    kg,_,masses=model
    qs=frame['q'];contacts=list(frame.get('contacts',KEYS))
    rotation=rot(float(frame.get('pitch_deg',0)))@rot(float(frame.get('roll_deg',0)),True)
    cog=rotation@masses['Chassis'][:3]
    actual=[];gravity=[];slope=[];feet=[];crosscheck=[];levers=[]
    for k in KEYS:
        t,j,arms=transforms(tuple(float(a) for a in qs[k]))
        levers.extend(arms)
        loc,mirror=stations[k]
        # Reflection acts on spatial positions, not the left-leg motor commands.
        R=rotation@np.diag(mirror)
        x0=rotation@loc
        up=R[2]
        gterm=np.zeros(3)
        roll_weight=0.
        for g in groups:
            body=masses[g]
            p=t[g]@body
            cog+=R@p+x0*body[3]
            gterm+=G/1000*((j[g]@body)@up)
            if g!='Base':
                roll_weight+=G*(p[1]*up[2]-p[2]*up[1])/1000
        sh=t['Shin']
        h=sole@(up@sh[:,:3])
        # Centroid of the lowest mesh vertices. The cylinder may touch at a
        # single lateral edge when the leg rolls, rather than at its midpoint.
        pt=sole[h<=h.min()+1e-5].mean(axis=0)
        pos=R@(sh[:,:3]@pt+sh[:,3])+x0
        actual.append(pos)
        if not mesh_contact and k in frame.get('feet',{}):
            pos=np.asarray(frame['feet'][k],dtype=float)
            pt=sh[:,:3].T@(R.T@(pos-x0)-sh[:,3])
        footlocal=R.T@(pos-x0)
        perN=-(j['Shin']@np.r_[pt,1])@up/1000
        crosscheck.extend([abs(gterm[0]-roll_weight),abs(perN[0]+(footlocal[1]*up[2]-footlocal[2]*up[1])/1000)])
        gravity.append(gterm);slope.append(perN);feet.append(pos)
    assert max(crosscheck)<1e-7
    feet=np.array(feet);actual=np.array(actual);gravity=np.array(gravity);slope=np.array(slope)
    cog/=kg
    res=equilibrium(feet,cog,kg*G,contacts,gravity,slope)
    def spread(points):
        z=[points[KEYS.index(k),2] for k in contacts]
        return max(z)-points[:,2].min() if z else None
    res.update(contacts=contacts,cg_mm=cog,foot_mm=feet,sole_mm=actual,gravity_Nm=gravity,
               contact_Nm_per_N=slope,ideal_spread_mm=spread(feet),mesh_spread_mm=spread(actual),
               max_sole_xy_difference_mm=np.linalg.norm(feet[:,:2]-actual[:,:2],axis=1).max(),
               min_link_arm_mm=min(levers),roll_moment_residual=max(crosscheck))
    return res

def uniform(q,omit=None):
    return dict(q={k:q for k in KEYS},contacts=[k for k in KEYS if k!=omit])
def print_limits(rows,sole,frames):
    """Exact affine feasibility in printed mass for each nominal three-point support.
    Rigid geometry is held fixed. Three non-collinear supports have unique normal
    reactions. We constrain their signs and the magnitude of all actuator torques.
    The zero-print endpoint is only a mathematical intercept for the inequalities.
    """
    fixed=scaled(rows,(0.,1.))
    full=scaled(rows,(1.,1.))
    for key in full[2]:fixed[2].setdefault(key,np.zeros(4))
    def solve(model,f):
        v=pose(model,sole,f)
        ids=np.array([KEYS.index(k) for k in f['contacts']])
        p=v['foot_mm'][ids,:2]
        R=np.vstack((np.ones(3),p.T))
        forces=np.zeros(4)
        forces[ids]=np.linalg.solve(R,model[0]*G*np.r_[1.,v['cg_mm'][:2]])
        tau=v['gravity_Nm']+v['contact_Nm_per_N']*forces[:,None]
        if v['balanced']:
            assert np.max(np.abs(tau-v['torque_Nm']))<1.e-8
            assert np.max(np.abs(forces-v['forces_N']))<1.e-8
        return np.r_[forces[ids],tau.ravel()]
    cases=[(i,f) for i,f in enumerate(frames) if len(f['contacts'])==3]
    a=np.array([solve(fixed,f) for _,f in cases])
    z=np.array([solve(full,f) for _,f in cases])
    b=z-a
    def bounds(limit):
        # Each row of c + d * fraction <= 0 is a half-line in the same scalar.
        c=np.hstack((-a[:,:3],a[:,3:]-limit,-a[:,3:]-limit))
        d=np.hstack((-b[:,:3],b[:,3:],-b[:,3:]))
        lower=d<-1.e-12;upper=d>1.e-12
        lo=max(0.,np.max(-c[lower]/d[lower],initial=0.))
        hi=min(1.,np.min(-c[upper]/d[upper],initial=1.))
        ok=(lo<=hi+1.e-9 and not np.any(c[~(lower|upper)]>1.e-9))
        if not ok:return None
        u=a+b*hi
        assert u[:,:3].min()>-1.e-7 and np.abs(u[:,3:]).max()<limit+1.e-7
        return dict(min_fraction=lo,max_fraction=hi,max_print_g=1000.*(full[0]-fixed[0])*hi,
                    max_total_kg=fixed[0]+(full[0]-fixed[0])*hi)
    return dict(model='fixed geometry and all nonprint masses, one scale on all PLA and TPU, nominal tripod support only',
        samples=len(cases),nonprint_kg=fixed[0],baseline_print_g=(full[0]-fixed[0])*1000.,
        stall=bounds(STALL),half_stall=bounds(STALL/2))

def reductions(rows):
    oldfile=ROOT.parent/'B05-PA4'/'evidence'/'torque.json'
    if not oldfile.exists():return None
    old=read(oldfile)
    def split(values):
        kg,_,_=scaled(values,(1.,1.))
        groups=defaultdict(float)
        for r in values:
            if r['category'] not in ('pla','tpu'):continue
            groups['frame_g' if r['group']=='Chassis' else 'legs_g']+=r['g']*(1 if r['group']=='Chassis' else 4)
        return dict(kg=kg,**groups)
    ref=old['parts_per_unit_or_frame']
    for x in ref:x['center_mm']=np.array(x['center_mm'])
    a=split(ref);z=split(rows)
    assert abs(a['kg']-old['profiles']['base']['kg'])<1.e-7
    return dict(PA4=a,compact=z,previous_sha256=digest(oldfile),
        home_Nm=old['stance']['home']['peak_Nm'],trim_Nm=old['stance']['trim']['peak_Nm'],
        walk_Nm=old['paths']['walk']['critical']['peak_Nm'])

def analyze(rows,sole,origin,paths):
    models={s:scaled(rows,scale) for s,scale in SCENARIOS.items()}
    model=models['base']
    poses={'home':[0,0,0],'trim':[5,12,8],'lower':[0,10,-21]}
    result=dict(**origin,order=KEYS,axis_order=['R','H','K'],stall_Nm={'6V':STALL,'4.8V':LOW},
            parts_per_unit_or_frame=rows,stance={},profiles={},paths={},three={},stance_q_deg=poses)
    for s,m in models.items():
        result['profiles'][s]=dict(kg=m[0],mass_g=m[1],print_and_electric_scale=SCENARIOS[s],
                        poses={n:pose(m,sole,uniform(q)) for n,q in poses.items()})
    result['stance']=result['profiles']['base']['poses']
    result['comparison']=reductions(rows)
    if 'walk' in paths:result['print_limits']=print_limits(rows,sole,paths['walk'])
    result['cg_notes']='Coordinates in mm relative to chassis origin, with rotation and no translation. +X forward, +Y left, +Z up.'
    result['units']='Mass g except kg fields. Torque N m. Angles in degrees. Forces N.'
    result['sources']={'servo':'https://towerpro.com.tw/product/mg996r/',
        '625ZZ':'https://www.ezo-brg.co.jp/english/product/spec.php?eid=00545',
        'MR105ZZ':'https://www.ezo-brg.co.jp/english/product/spec.php?eid=00457&unit=mm',
        'battery':'https://chinahobbyline.com/products/cnhl-black-series-shorty-2200mah-3s-11-1v-40c-lipo-battery-with-xt60-plug'}
    for n in ['home','trim']:
        result['three'][n]={k:pose(model,sole,uniform(poses[n],k)) for k in KEYS}
    for name,seq in paths.items():
        if not isinstance(seq,list) or not seq:continue
        main=[];rigid=[]
        for i,frame in enumerate(seq):
            a=pose(model,sole,frame); a.update(frame=i,q=frame['q'],pitch_deg=frame.get('pitch_deg',0),
                                              roll_deg=frame.get('roll_deg',0))
            b=pose(model,sole,frame,mesh_contact=True) if 'feet' in frame else a
            # Keep both interpretations. Unsupported poses have NO fictitious
            # equal-load assignment and never enter a peak-torque statistic.
            main.append(a)
            rigid.append(dict(frame=i,**{k:b[k] for k in ('balanced','peak_Nm','support_margin_mm','forces_N','torque_Nm') if k in b}))
        good=[a for a in main if a['balanced']]
        gok=[a for a in good if a['ideal_spread_mm']<=1]
        meshok=[b for b in rigid if b['balanced'] and main[b['frame']]['mesh_spread_mm']<=1]
        best=lambda l:max(l,key=lambda a:a['peak_Nm']) if l else None
        critical=best(gok)
        tripods=[a for a in gok if len(a['contacts'])==3]
        three=[a for a in main if len(a['contacts'])==3]
        four=[a for a in main if len(a['contacts'])==4]
        def partition(frames):
            ok=[a for a in frames if a['balanced'] and a['ideal_spread_mm']<=1]
            return dict(count=len(frames),valid=len(ok),at_or_over_stall=sum(a['peak_Nm']>=STALL for a in ok),
                        peak_Nm=max((a['peak_Nm'] for a in ok),default=None),
                        lowest_margin_mm=min((a['support_margin_mm'] for a in frames),default=None))
        result['paths'][name]=dict(count=len(main),eq_count=len(good),valid_count=len(gok),
            three_foot=partition(three),four_foot=partition(four),
            stable_area_count=sum(a['support_margin_mm']>1e-5 for a in gok),
            mesh_min_margin_mm=min((b['support_margin_mm'] for b in rigid if b['support_margin_mm'] is not None),default=None),
            mesh_eq_count=sum(b['balanced'] for b in rigid),
            ideal_no_equilibrium_frames_1based=[a['frame']+1 for a in main if not a['balanced']],
            mesh_no_equilibrium_frames_1based=[a['frame']+1 for a in rigid if not a['balanced']],
            ncontacts={str(m):sum(len(a['contacts'])==m for a in main) for m in range(5)},
            stall_count=sum(a['peak_Nm']>=STALL for a in gok),critical=critical,
            min_margin_mm=min((a['support_margin_mm'] for a in main if a['support_margin_mm'] is not None),default=None),
            rigid_count=len(meshok),rigid_critical=best(meshok),tripod_critical=best(tripods),
            xy_mesh_discrepancy_mm=max(a['max_sole_xy_difference_mm'] for a in main),
            max_mesh_floor_error_mm=max((a['mesh_spread_mm'] or 0) for a in main),frames=main,rigid=rigid)
    return result

def serialize(x):
    if isinstance(x,np.ndarray):return x.tolist()
    if isinstance(x,np.generic):return x.item()
    raise TypeError(repr(x))

def path_label(name):
    names={'sit':'앉기','seated':'앉은 자세','stand':'기립','walk':'네 발 순차 보행',
           'step':'한 걸음','rise':'일어서기','lower':'몸 낮추기','squat':'몸 낮추기',
           'trot':'대각선 교대','crawl':'저속 보행','trim':'기립 전환','rest':'휴식 자세',
           'stride':'전진','back':'후진','turn':'회전','sitstand':'앉았다 일어서기'}
    return names.get(name.lower(),name)

def image_report(r):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.font_manager import FontProperties
    from matplotlib.patches import Rectangle,Polygon
    from matplotlib.ticker import NullLocator
    def font(size,bold=False):
        if os.name=='nt':
            return FontProperties(fname='C:/Windows/Fonts/'+('malgunbd' if bold else 'malgun')+'.ttf',size=size)
        return FontProperties(family='Noto Sans CJK KR',weight='bold' if bold else 'regular',size=size)
    navy='#142b40'; muted='#566d7a'; green='#057b6b'; red='#be3c32'; amber='#a36008'
    white='#ffffff';pale='#edf2f5'
    fig=plt.figure(figsize=(14.4,8.4),dpi=135,facecolor='#f4f7f8')
    def box(x,y,w,h,c):
        fig.add_artist(Rectangle((x,y),w,h,transform=fig.transFigure,fc=c,ec='none',zorder=-3))
    def text(x,y,s,c=navy,size=11,b=False,align='left'):
        fig.text(x,y,s,va='center',ha=align,color=c,fontproperties=font(size,b))
    model=r['profiles']['base'];stances=r['stance']
    box(0,.853,1,.147,navy)
    text(.034,.945,r['geometry']+'    /    한 축이 감당해야 하는 토크',white,19,True)
    text(.035,.891,f"추정 질량 {model['kg']:.2f} kg    ·    배터리 145 g과 전장·부자재 250 g 포함    ·    수직 반력만 고려한 정적 계산",'#c5d4df',10.7)
    text(.964,.945,'MG996R    /    6.0 V',white,14,True,'right')
    text(.964,.891,'정지 한계  1.079 N·m','#ffe5ae',11.7,True,'right')
    box(.024,.144,.56,.676,white)
    text(.043,.777,'12개 서보 중 최대 요구량',navy,14,True)
    text(.565,.778,'단위 N·m',muted,10,False,'right')
    data=[('중립',stances['home']),('대체 기립',stances['trim']),('몸 낮추기',stances['lower']),
          ('앞발 하중 해제',r['three']['home']['FR'])]
    for label,s in list(r['paths'].items()):
        if s['critical'] and len(data)<7:
            data.append((path_label(label),s['critical']))
    v_max=max(2.2,max(p['peak_Nm'] for _,p in data)*1.06)
    x=.18;w=.301
    for frac,txt,c in [(.5,'50% 목표',green),(1.,'정지 한계',red)]:
        u=x+w*STALL*frac/v_max
        box(u-.0007,.264,.0014,.419,c)
        text(u,.701,txt,c,9.1,True,'center')
    for i,(label,v) in enumerate(data):
        y=.648-i*.351/(len(data)-1)
        val=v['peak_Nm'];c=red if val>=STALL else amber if val>=STALL/2 else green
        text(.043,y,label,navy,10.7,True)
        box(x,y-.012,w,.024,pale);box(x,y-.012,w*val/v_max,.024,c)
        for f in [.5,1.]:
            u=x+w*STALL*f/v_max
            box(u-.0006,y-.014,.0012,.028,white if val>STALL*f else (green if f==.5 else red))
        text(.565,y,f"{val:.2f}",c,11.8,True,'right')
    text(.043,.209,'50%는 정지 한계 대비 2배 여유를 보는 설계 목표입니다.',muted,10)
    text(.043,.175,'보행·앉기 수치는 반력 평형과 발 높이 조건을 만족한 표본에만 적용합니다.' if r['paths']
        else '연속 허용 토크와 주행 중 충격은 따로 확인해야 합니다.',muted,9.5)
    box(.602,.144,.374,.676,white)
    text(.621,.777,'중립에서 뒤쪽 한 발을 뗄 때',navy,14,True)
    test=r['three']['home']['RR'];feet=np.asarray(test['foot_mm']);cg=test['cg_mm']
    ax=fig.add_axes((.62,.271,.337,.436))
    ax.set_aspect('equal');ax.set_xlim(-143,243);ax.set_ylim(-187,187)
    ax.xaxis.set_major_locator(NullLocator());ax.yaxis.set_major_locator(NullLocator())
    for s in ax.spines.values():s.set_visible(False)
    ax.add_patch(Polygon(feet[[0,1,3,2],:2],fc='#f8faf9',ec='#bdccd4',lw=1.3,ls='--'))
    ax.add_patch(Polygon(feet[[0,1,3],:2],fc='#d3f0e9',ec=green,lw=1.7))
    for i,(x1,y1,z1) in enumerate(feet):
        c=green if i!=2 else red
        ax.scatter([x1],[y1],color=c,s=74,edgecolors=white,lw=1.2,marker='o' if i!=2 else 'X',zorder=3)
        ax.text(x1+(-13 if i>=2 else 13),y1,KEYS[i],color=c,va='center',ha='right' if i>=2 else 'left',
                fontproperties=font(10,True))
    ax.scatter([cg[0]],[cg[1]],s=88,edgecolors=white,lw=1.2,color=red,zorder=4)
    ax.annotate('무게중심',xy=cg[:2],xytext=(-62,-76),color=red,fontproperties=font(10.5,True),
                arrowprops=dict(arrowstyle='-',color=red,lw=1.0))
    ax.text(96,74,'지지 영역',color=green,fontproperties=font(10.8,True),ha='center')
    ax.text(202,0,'앞',color=muted,ha='left',va='center',fontproperties=font(10))
    d=-test['support_margin_mm']
    text(.621,.214,f'무게중심이 지지선 밖으로 {d:.1f} mm 벗어납니다.',red,11.1,True)
    text(.621,.174,'다리를 들기 전에 무게중심 이동이 필요합니다.',muted,10)
    text(.032,.089,'정지 한계는 회전을 멈춘 순간의 제조사 수치입니다. 연속 동작과 발열 여유를 판정할 수 없습니다.',navy,11,True)
    text(.032,.047,'구동 손실, 가속, 착지 충격과 전압 강하는 제외했습니다. 기준 질량과 접촉점 가정은 TORQUE.md에 기록했습니다.',muted,10)
    fig.savefig(ROOT/'Torque.png')
    plt.close(fig)

def document(r):
    sources=r['sources'];base=r['profiles']['base'];s=r['stance'];m=base['mass_g']
    home=s['home'];trim=s['trim'];tri=r['three']['home']['FR']
    def f(x,d=3):return '—' if x is None else f'{x:.{d}f}'
    def critical(v):
        return NAMES[KEYS.index(v['critical_leg'])]+' '+AXES[v['critical_axis']]
    def details(v):
        return ' / '.join(f(x) for x in v['axis_abs_max_Nm'])
    labels={'home':'중립','trim':'대체 기립','lower':'몸 낮추기'}
    title=r['geometry']
    lines=[f'# {title} · 정지 하중과 서보 토크','',
      f"**MG996R 12개의 토크 여유는 부족하다.** 배터리와 전장을 포함한 기준 질량은 {base['kg']:.3f} kg이다. 중립에서 가장 큰 요구량은 {home['peak_Nm']:.3f} N·m이며, 6 V 정지 한계의 {home['ratio_of_stall_6V']:.1%}다. 대체 기립에서도 {trim['ratio_of_stall_6V']:.1%}를 쓴다. 실제 자립과 보행은 검증되지 않았다.",'',
      f"[TowerPro MG996R 사양]({sources['servo']})의 정지 토크는 6 V에서 11 kgf·cm({STALL:.3f} N·m), 4.8 V에서 9.4 kgf·cm({LOW:.3f} N·m)다. 정지 토크는 축이 멈췄을 때의 값이다. 제조사가 연속 허용 토크를 명시하지 않아, 예비 설계에서는 정지 토크 대비 2배의 여유를 목표로 삼았다. 6 V 기준 목표 요구량은 축당 {STALL/2:.3f} N·m 이하다. 이 기준을 충족해도 연속 운전을 보증하지 않는다.",'',
      '![대표 자세별 정적 토크와 지지 영역](Torque.png)','',
      '## 네 발을 모두 디딜 때','',
      '아래의 각도는 벌림·허벅지·무릎 구동 크랭크 순서이며 CAD 영점에 대한 상대 각도다. 토크는 12개 서보 중 각 축별 절댓값의 최댓값이다. 좌우가 거의 대칭인 자세에서 수직 반력은 앞·뒤 각각 한 발씩 좌우 평균을 표시한다.','',
      '| 자세 | 세 축 각도 ° | 앞 / 뒤 한 발 N | 축별 최대 N·m | 6 V 정지 한계 ÷ 최대 요구량 |',
      '|---|---|---|---|---:|']
    for n,a in s.items():
        v=a['forces_N']
        lines.append(f"| {labels[n]} | {' / '.join(map(str,r['stance_q_deg'][n]))} | {sum(v[:2])/2:.2f} / {sum(v[2:])/2:.2f} | {details(a)} | {a['stall_factor_6V']:.2f}배 |")
    lines+=['',f"중립에서 무게중심 X는 {home['cg_mm'][0]:.1f} mm다. 앞·뒤 접점의 가운데가 X = {(home['foot_mm'][0][0]+home['foot_mm'][2][0])*.5:.1f} mm라 뒤쪽 두 발에 무게의 {sum(home['forces_N'][2:])/sum(home['forces_N']):.0%}가 걸린다. 오른뒤 벌림축의 경우 지면 반력에 의한 토크 항 {home['contact_Nm_per_N'][2][0]*home['forces_N'][2]:.3f} N·m와 다리 자중 항 {home['gravity_Nm'][2][0]:.3f} N·m를 부호까지 합쳤다.",'',
      f"네 발의 수직 반력은 평형식만으로 유일하게 정해지지 않는다. 표에는 음수가 없는 최소 제곱합 분포를 썼다. 네 발의 하중 배분을 조절해 최대 요구량을 최소화해도 중립 {home['best_possible_peak_Nm']:.3f}, 대체 기립 {trim['best_possible_peak_Nm']:.3f} N·m다. 이 한계는 수직 반력만 가정한 결과다. 발이 비틀리거나 바닥이 고르지 않으면 하중이 한쪽으로 더 쏠릴 수 있다.",'',
      '## 세 발로 지지할 수 있는가','',
      '다리 각도를 유지하고 한 발의 지면 반력만 0으로 내리는 순간을 계산했다. 양수 여유는 무게중심 수직선이 지지삼각형 안에 있다는 뜻이다. 음수는 전도 경계 밖이다. 그 경우 음수 반력을 허용하거나 임의로 세 발에 하중을 나누지 않았다.','',
      '| 자세 | 하중을 뺀 발 | 지지선 여유 mm | 가장 큰 요구량 N·m | 해당 서보 |',
      '|---|---|---:|---:|---|']
    for n,sets in r['three'].items():
        for key,a in sets.items():
            lines.append(f"| {labels[n]} | {NAMES[KEYS.index(key)]} | {a['support_margin_mm']:+.1f} | {f(a.get('peak_Nm'))} | {critical(a) if a['balanced'] else '정적 평형 불가'} |")
    lines+=['','대각선 두 점만 지지하면 지지 면적이 0이다. 무게중심이 그 선분 위에 있더라도 정적 복원 여유가 없다.','']
    if r['paths']:
        lines+=['## 앉기와 이동 경로 검사','',
          '각 표본에서 지정된 지지 발만 사용했다. 지지 발 사이의 높이 차이와 나머지 발의 바닥 침범을 합쳐 1 mm까지 허용한 가상 점접촉 검사다. 이 값은 바닥의 실제 변형량을 측정한 결과가 아니다. 아래의 최대 요구량은 평형과 높이 조건을 만족한 표본만 대상으로 한다. 평형을 만들 수 없는 순간에는 토크값을 부여하지 않았다.','',
          '| 동작 | 평형·높이 충족 / 전체 | 그중 지지 여유 양수 | 6 V 한계 이상 | 최대 N·m | 해당 서보 · 표본 번호 |',
          '|---|---:|---:|---:|---:|---|']
        for name,e in r['paths'].items():
            v=e['critical']
            lines.append(f"| {path_label(name)} | {e['valid_count']} / {e['count']} | {e['stable_area_count']} | {e['stall_count']} | {f(v['peak_Nm']) if v else '—'} | {critical(v)+' · '+str(v['frame']+1) if v else '—'} |")
        lines+=['','표본 번호는 1부터 센다. 차체를 회전시킨 뒤 차체 원점을 기준으로 제공된 접점에 반력을 걸었다. 원점까지의 평행이동은 모멘트에 영향을 주지 않는다. 추가로 TPU 발바닥 형상을 강체로 보고 최저점에 하중이 작용하는 경우도 계산했다. 지지 발 수는 원래 경로와 같다.','',
          '| 동작 | 강체 바닥 기준 평형·높이 충족 | 강체 기준 최대 N·m | 지정 접점과 XY 차이 최대 mm | 바닥 높이 오차 최대 mm |',
          '|---|---:|---:|---:|---:|']
        for name,e in r['paths'].items():
            a=e['rigid_critical']
            lines.append(f"| {path_label(name)} | {e['rigid_count']} / {e['count']} | {f(a['peak_Nm']) if a else '—'} | {e['xy_mesh_discrepancy_mm']:.2f} | {e['max_mesh_floor_error_mm']:.2f} |")
        if 'sit' in r['paths']:
            end=r['paths']['sit']['frames'][-1]
            if end['balanced']:
                v=end['forces_N']
                lines+=['',f"**앉기가 끝나는 순간** 차체 피치는 {end['pitch_deg']:.1f}°다. 앞발 하나당 {sum(v[:2])/2:.2f} N, 뒷발 하나당 {sum(v[2:])/2:.2f} N을 받는다. 이때 최대 요구량은 {end['peak_Nm']:.3f} N·m이고, 이동 도중의 최대값은 위 표에 따로 표시했다."]
        if 'walk' in r['paths']:
            w=r['paths']['walk'];t=w['three_foot'];a=w['four_foot']
            lines+=['',f"**순차 보행에서 발 하나를 든 구간**은 {t['count']}개 표본이다. 이 중 수직 반력의 평형과 발 높이 조건을 만족한 {t['valid']}개에서 {t['at_or_over_stall']}개가 정지 한계 이상이다. 네 발 구간은 {a['count']}개 중 {a['valid']}개가 같은 조건을 만족했고 {a['at_or_over_stall']}개가 한계 이상이다.",
              '',f"지정 접점을 쓴 최소 지지 여유는 {w['min_margin_mm']:+.2f} mm다. 강체 발바닥의 최저점에서는 {w['mesh_min_margin_mm']:+.2f} mm이며 {w['count']}개 중 {w['mesh_eq_count']}개 표본에서 수직 반력의 평형을 만족한다. 발이 기울면 접점이 패드 가운데에서 가장자리로 옮겨갈 수 있다. 실물 TPU의 눌림과 접촉 압력 분포를 알 수 없어 두 경우 모두 비교했다. 이러한 자세에서 토크가 충분하더라도 보행 안정성은 별도로 확보해야 한다."]
        lines+=['','앉은 자세도 발 이외의 지지점을 가정하지 않았다. 배나 뒤쪽이 실물 바닥 또는 별도 받침에 닿아 하중을 받으면 반력을 다시 계산해야 한다. 동작 경로의 모든 중간 시각과 마찰·쏠림·착지 충격은 검증 범위 밖이다.','']
    comparison=r.get('comparison')
    if comparison and 'walk' in r['paths']:
        prev=comparison['PA4'];new=comparison['compact']
        kgdiff=prev['kg']-new['kg']
        lines+=['## PA4와 같은 기준으로 비교','',
            f"앞뒤 관절 간격은 280 mm에서 248 mm로 32 mm 줄었다. 배터리·전장과 서보 수를 유지하고 같은 유효 밀도를 적용했을 때 총질량은 {kgdiff*1000:.0f} g({kgdiff/prev['kg']*100:.1f}%) 줄었다. 부품의 형상과 무게중심, 접지 위치가 달라지므로 토크 변화율은 질량 변화율과 다르다.",'',
            '| 항목 | PA4 | PA4-L |','|---|---:|---:|',
            f"| 몸통 출력물 g | {prev['frame_g']:.0f} | {new['frame_g']:.0f} |",
            f"| 다리 네 개의 출력물 g | {prev['legs_g']:.0f} | {new['legs_g']:.0f} |",
            f"| 전체 kg | {prev['kg']:.3f} | {new['kg']:.3f} |",
            f"| 중립 최대 N·m | {comparison['home_Nm']:.3f} | {home['peak_Nm']:.3f} |",
            f"| 대체 기립 최대 N·m | {comparison['trim_Nm']:.3f} | {trim['peak_Nm']:.3f} |",
            f"| 걷기 최대 N·m · 지정 접점 | {comparison['walk_Nm']:.3f} | {r['paths']['walk']['critical']['peak_Nm']:.3f} |",'']
    if 'print_limits' in r:
        b=r['print_limits'];lim=b['stall']
        lines+=['## 출력물만 가볍게 하면 걸을 수 있을까','',
            f"현재 형상과 지정 접점을 유지하고 PLA·TPU 각 부품의 질량에 같은 비율을 곱했다. 나머지 {b['nonprint_kg']:.3f} kg은 고정했다. 세 발 지지 {b['samples']}개 자세에서 수직 반력이 모두 음이 아니고 12축 요구 토크가 각각 한계 이내가 되는 질량 비율의 교집합을 구했다.",'']
        if lim:
            lines+=[f"6 V 정지 한계까지만 허용해도 **모든 출력물 합계 {lim['max_print_g']:.0f} g 이하**, 총질량 {lim['max_total_kg']:.3f} kg 이하여야 이 조건을 만족한다. 현재 추정 출력물 {b['baseline_print_g']:.0f} g에서 {1-lim['max_fraction']:.0%}를 추가로 덜어내야 하는 계산이다. 강성·내구성·접촉 오차·동하중을 고려하면 기준은 더 엄격해질 수 있다.",'']
        else:
            lines+=['6 V 정지 한계 이내로 세 발 지지를 만족하는 공통 질량 비율이 없다.','']
        if b['half_stall'] is None:
            lines+=['**정지 한계의 절반을 목표로 하면 가능한 비율이 없다.** 출력물 무게가 0인 가상의 경우도 계산에 포함했다. 현재 보폭·지지 자세를 유지하는 경우의 한계이며, 무게중심을 옮기거나 발 위치와 기구를 바꾼 경우에는 다시 계산해야 한다.','']
    lines+=['## 질량을 어떻게 가정했나','',
      f"- PLA {m['pla']:.1f} g과 TPU {m['tpu']:.1f} g을 합쳤다. 이전 B04·B05-P 슬라이스 추정을 참고해 각 PLA 부품의 CAD 체적에 차체 0.835, 다리 0.840 g/cm³의 유효 밀도를 적용했다. TPU 발 패드는 하나에 3.32 g으로 두었다. 이 개정의 실측 질량은 아니다.",
      f"- [MG996R]({sources['servo']})은 케이스 중심에 55 g씩 배분해 합계 {m['servo']:.0f} g으로 두었다. 모터 본체 내부 기어와 기본 케이블을 중복해서 더하지 않았다. [CNHL S220403BK]({sources['battery']}) 145 g을 상부 배터리 위치에 더했다.",
      f"- 전기부와 부자재 {m['electric']:.0f} g은 가정값이다. 메인 기판 32, 헤드 기판 22, 전원 기판과 강압부 75, 카메라 12, OLED 두 개 12, 거리 센서 세 개 9, 추가 배선·커넥터 70, 접착재·케이블 고정재 18 g이다. 기판과 센서는 해당 설치 위치에, 배선과 고정재는 차체 중심 부근에 놓았다.",
      f"- [625ZZ]({sources['625ZZ']}) 4.53 g과 [MR105ZZ]({sources['MR105ZZ']}) 1.23 g을 사용해 베어링 {m['bearing']:.1f} g을 더했다. 나머지 금속 부품은 CAD 체적에 강재 7.85, 황동 8.5, 알루미늄 2.7 g/cm³를 적용해 {m['metal']:.1f} g으로 잡았다. 인서트 {m['insert']:.1f} g은 개당 0.43 g, 고정띠·PVC·절연 와셔는 합계 {m['misc']:.1f} g으로 가정했다.",'',
      '| 계산 조건 | 출력물 | 전장·부자재 | 합계 kg | 중립 최대 N·m | 대체 기립 최대 N·m |',
      '|---|---:|---:|---:|---:|---:|']
    for tag,name in [('light','경량 가정'),('base','기준'),('heavy','중량 가정')]:
        a=r['profiles'][tag];b=a['poses']
        lines.append(f"| {name} | {a['print_and_electric_scale'][0]:.0%} | {a['mass_g']['electric']:.0f} g | {a['kg']:.3f} | {b['home']['peak_Nm']:.3f} | {b['trim']['peak_Nm']:.3f} |")
    lines+=['','위 범위는 민감도 비교용이다. 제작 편차의 상한이나 하한으로 해석하지 않는다. 실측할 때는 지지재를 제거한 출력물과 기판·배선을 따로 달고, 네 발 밑의 저울로 앞뒤 하중 비율을 확인한다.','',
      '## 제작과 시험 판단','',
      f"1. 현 구성은 몸통을 별도 받침으로 지지한 상태에서 관절별로 점검한다. 무게중심 바로 위에서 수직으로 지지하고 발별 반력 비율을 그대로 유지할 수 있다면, 중립에서 목표치까지 낮추려면 약 {home['assist_to_half_stall_N']:.1f} N, 대체 기립에서는 {trim['assist_to_half_stall_N']:.1f} N의 추가 지지가 필요하다. 실제 받침 위치와 움직임에 따라 달라진다.",
      f"2. 앞발 하나의 하중을 뺄 때 이미 중립에서 {tri['peak_Nm']:.2f} N·m가 필요하다. 정지 한계 대비 2배의 여유만 가정해도 해당 축에 약 {2*tri['peak_Nm']:.2f} N·m({2*tri['peak_Nm']*100/G:.1f} kgf·cm)가 필요하다. 더 높은 토크의 구동기를 선택할 때는 실제 전압에서의 연속 토크, 발열, 구동기 자체 무게와 고정 구조를 함께 다시 검토한다.",
      '3. 후방 발을 들기 전에는 무게중심을 지지삼각형 안으로 옮겨야 한다. 배터리 위치 조정만으로 충분하다고 가정하지 않는다. 벌림축에서 발까지의 좌우 거리를 줄이고 자세별 발 위치와 감속비를 검토하는 편이 우선이다.','',
      '## 계산법과 재현','',
      '삼각형 표면과 내부 기준점으로 만든 부호 있는 사면체를 적분해 개별 부품의 체적 중심을 구했다. 질량에는 SolidCraft의 솔리드 체적을 사용했다. 인필과 실제 전자부품 내부의 질량 분포는 균일하게 근사했다. 앞뒤 축은 X = ±124 mm, 좌우 축은 Y = ±18 mm이며 왼쪽 다리의 Y 좌표는 반사했다. 자세마다 109 mm 링크의 폐회로를 풀고 팔과 발의 위치를 갱신했다.','',
      '지면 수직 반력 합은 전체 무게이고, 반력으로 생기는 앞뒤 및 좌우 모멘트 합은 각각 중력 모멘트와 같아야 한다. 각 서보 요구량은 각도 1 rad당 움직이는 부품의 위치 변화율에 각 부품 무게를 곱한 합에서, 접촉점의 높이 변화율에 해당 발의 반력을 곱한 값을 뺐다. 접촉점은 미분 중 동일한 물질점으로 유지했다. 벌림축은 모멘트 팔로 따로 계산해 교차 검증했다. 베어링 마찰, 서보 백래시, 전압 강하, 동적 관성 및 외부 지지 장치의 하중은 기본 계산에서 제외했다.','',
      '[계산 코드](source/torque.py) · [부품별 가정과 자세별 수치](evidence/torque.json)'+(' · [동작 입력](evidence/torque-paths.json)' if r['paths'] else ''),'',
      '원 프로젝트에서 unit.json과 frame.json을 생성한 뒤 `python -B source/torque.py`를 실행한다. 동작을 포함하려면 evidence/torque-paths.json이 있어야 한다. 수치 파일의 다리 순서는 FR, FL, RR, RL이며 각도와 토크의 순서는 벌림, 허벅지, 크랭크다.']
    image_report(r)
    (ROOT/'TORQUE.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('path',nargs='?',type=Path,default=ROOT/'evidence'/'torque-paths.json')
    ap.add_argument('--geometry',type=Path,default=ROOT)
    args=ap.parse_args()
    root=args.geometry.resolve()
    sys.path.insert(0,str(root/'source'))
    data=read(args.path) if args.path.exists() else {}
    rows,sole,origin=records(root)
    if data:origin['paths_sha256']=digest(args.path)
    result=analyze(rows,sole,origin,data)
    out=ROOT/'evidence'/'torque.json'
    out.write_text(json.dumps(result,ensure_ascii=False,default=serialize,allow_nan=False,indent=1),'utf8')
    print(root.name,result['profiles']['base']['kg'],{k:round(v['peak_Nm'],4) for k,v in result['stance'].items()},flush=True)
    document(result)

if __name__=='__main__':main()
