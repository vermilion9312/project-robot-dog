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

def equilibrium(feet,cg,W,contacts,grav,coeff,transfer=None):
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
        if transfer is not None:
            old,new,phase=transfer
            def boundary(k):
                i=KEYS.index(k)
                return low if n[i]>0 else high
            # Unload/restore through the nearest admissible diagonal and
            # the least-squares force distribution. Phase eases to rest
            # at both ends of the four-foot transfer interval.
            x=(1.-phase)**2*boundary(old)+phase**2*boundary(new)
            f0+=n*x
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
    from kin import rot,groups,ROLL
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
                roll_weight+=G*((p[1]-ROLL[1]*body[3])*up[2]-p[2]*up[1])/1000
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
        crosscheck.extend([abs(gterm[0]-roll_weight),abs(perN[0]+((footlocal[1]-ROLL[1])*up[2]-footlocal[2]*up[1])/1000)])
        gravity.append(gterm);slope.append(perN);feet.append(pos)
    assert max(crosscheck)<1e-7
    feet=np.array(feet);actual=np.array(actual);gravity=np.array(gravity);slope=np.array(slope)
    cog/=kg
    res=equilibrium(feet,cog,kg*G,contacts,gravity,slope,frame.get("transfer"))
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
    oldfile=ROOT.parent/'B05-PA4-L'/'evidence'/'torque.json'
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
    for k,m in models.items():
        checks=[pose(m,sole,f) for f in paths['walk']]
        result['profiles'][k].update(walk_peak_Nm=max(x['peak_Nm'] for x in checks if x['balanced']),
            walk_margin_mm=min(x['support_margin_mm'] for x in checks),walk_valid=sum(x['balanced'] for x in checks))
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
    text(.035,.891,f"추정 질량 {model['kg']:.2f} kg    ·    배터리 145 g과 전장·부자재 250 g 포함    ·    기립·보행 정적 계산과 관성 보정",'#c5d4df',10.7)
    text(.964,.945,'MG996R    /    6.0 V',white,14,True,'right')
    text(.964,.891,'정지 한계  1.079 N·m','#ffe5ae',11.7,True,'right')
    box(.024,.144,.56,.676,white)
    text(.043,.777,'12개 서보 중 최대 요구량',navy,14,True)
    text(.565,.778,'단위 N·m',muted,10,False,'right')
    data=[('중립',stances['home']),('대체 기립',stances['trim']),('몸 낮추기',stances['lower'])]
    for label,s in list(r['paths'].items()):
        if s['critical'] and len(data)<7:
            data.append((path_label(label),s['critical']))
    data.append(('관성 및 오차¹',{'peak_Nm':r['cycle']['allowance_10pct_Nm']}))
    v_max=max(1.25,max(p['peak_Nm'] for _,p in data)*1.06)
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
    ax.set_aspect('equal');ax.set_xlim(-172,220);ax.set_ylim(-138,138)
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
    text(.621,.214,f'중립에서 바로 들면 지지 여유 {-d:+.1f} mm',red if d>0 else green,11.1,True)
    text(.621,.174,f"보행 중 패드 모서리 기준 최소 여유 {r['paths']['walk']['mesh_min_margin_mm']:.1f} mm",muted,10)
    text(.032,.089,'정지 한계는 회전을 멈춘 순간의 제조사 수치입니다. 연속 동작과 발열 여유를 판정할 수 없습니다.',navy,11,True)
    text(.032,.047,'¹ 보행에 그룹별 관성 하중, 접점 변화, 압력 중심 ±2 mm와 가정 손실 10%를 적용했습니다. 착지 충격과 전압 강하는 제외했습니다.',muted,10)
    fig.savefig(ROOT/'Torque.png')
    plt.close(fig)

def document(r):
    from paths import keys,walk
    sources=r['sources'];base=r['profiles']['base'];s=r['stance'];m=base['mass_g']
    home=s['home'];w=r['paths']['walk'];sit=r['paths']['sit'];v=w['critical'];d=r['cycle']
    def axes(a):return ' / '.join(f'{x:.3f}' for x in a)
    trial=r["trial"]
    test=max(d["allowance_10pct_Nm"],trial["allowance_10pct_Nm"])
    verdict='목표 이내' if test<STALL*.5 and not d['unbalanced_count'] and not trial['unbalanced_count'] else '추가 검토 필요'
    comparison=r.get('comparison')
    lines=[
        '# B05-PA4-S · 저속 보행 하중과 시험 순서','',
        f"**{verdict}** · 기준 질량 {base['kg']:.3f} kg, 수평면 순차 보행에서 정적 최대 {v['peak_Nm']:.3f} N·m, 관성·접촉·하중 편차를 반영하고 10%를 더한 시험 조건에서 {test:.3f} N·m로 계산했다. 실물의 연속 토크와 자립 보행은 확인되지 않았다.",'',
        f"[TowerPro MG996R 사양]({sources['servo']})의 정지 토크는 6 V에서 11 kgf·cm({STALL:.3f} N·m), 4.8 V에서 9.4 kgf·cm({LOW:.3f} N·m)이다. 정지 토크의 절반인 **{.5*STALL:.3f} N·m**를 6 V 예비 설계 목표로 정했다. 연속 허용치는 제조사에서 제시하지 않아 이 기준은 실물 시험을 위한 가정이다.",'',
        '![기립과 보행 최대 요구량](Torque.png)','',
        '## 지면에서 한 발씩 들어 올리는 방법','',
        f"평평한 바닥에서 오른뒤 → 오른앞 → 왼뒤 → 왼앞 순으로 진행한다. 한 주기는 {d['period_s']:.1f}초이고 몸통이 평균 {d['speed_mm_s']:.2f} mm/s로 {d['stride_mm']:.0f} mm 전진한다. 한 발을 {d['lift_mm']:.0f} mm 들고 옮기는 데 1.2초, 다음 발로 하중을 옮기는 네 발 지지 구간에 1.2초를 쓴다. 네 발 지지 때 움직임의 방향을 바꾸므로 순간적으로 몸통이 후진할 수 있다.",'',
        f"기립 높이를 중립보다 {d['body_raise_mm']:.1f} mm 높여 무릎을 펴고, 좌우 ±{d['sway_mm']:.0f} mm, 앞뒤 ±{d['surge_mm']:.1f} mm로 몸통을 옮긴다. 앞뒤 다리 기준점 X는 +140 및 −104 mm, 벌림 회전축 Y는 ±76 mm다. 발바닥 중심선은 중립 Y = ±96.1 mm다. 중립 벌림축부터 접지 중심선까지 거리는 20.1 mm다. 허벅지와 무릎 봉의 두 축간 거리는 각각 {math.hypot(32,71):.3f} mm다.",'',
        'TPU 패드 반경 13 mm와 기울기 방향에 따른 접지 모서리 거리를 사용했다. 디딘 동안 종아리 회전각 φ에 대해 발 중심 X에서 13φ를 뺀 좌표를 고정해 구름을 허용한다. 좌우 기울기에도 같은 원리로 접촉면의 수평 속도를 보정한다. 발이 실제로 미끄러지는 양은 바닥 마찰과 변형에 따라 달라진다.','',
        '## 정적 검사','',
        '| 자세 | 평형 및 높이 충족 | 최소 지지 여유 mm | 최대 N·m | 6 V 정지 한계 ÷ 요구량 |',
        '|---|---:|---:|---:|---:|',
        f"| 중립 기립 | 1 / 1 | {home['support_margin_mm']:.2f} | {home['peak_Nm']:.3f} | {home['stall_factor_6V']:.2f}배 |"]
    for label,e in [('앉기',sit),('보행 · 중앙 접점',w)]:
        c=e['critical']
        lines.append(f"| {label} | {e['valid_count']} / {e['count']} | {e['min_margin_mm']:.2f} | {c['peak_Nm']:.3f} | {c['stall_factor_6V']:.2f}배 |")
    lines += [f"| 보행 · 실제 형상의 최저점 | {w['rigid_count']} / {w['count']} | {w['mesh_min_margin_mm']:.2f} | {w['rigid_critical']['peak_Nm']:.3f} | {STALL/w['rigid_critical']['peak_Nm']:.2f}배 |",'',
        f"중립 무게중심 X는 {home['cg_mm'][0]:.2f} mm이다. 오른뒤 발을 중립에서 바로 들면 지지 여유가 {r['three']['home']['RR']['support_margin_mm']:+.2f} mm다. 지지 여유는 무게중심의 수직선이 지지다각형 경계 안에 있을 때 양수다. 보행 중 중앙 접점 기준 삼각 지지 {w['three_foot']['valid']}개와 네 발 지지 {w['four_foot']['valid']}개가 평형 및 높이 조건을 만족한다. 중앙 접점에 대한 정적 최대 요구량은 {NAMES[KEYS.index(v['critical_leg'])]} {AXES[v['critical_axis']]}축, {v['frame']+1}번째 표본이다.",'',
        f"지지 발의 높이 차이와 바닥 침범을 합쳐 1 mm 이내로 평가했다. 보행 중 실제 패드 형상의 최대 높이 오차는 {w['max_mesh_floor_error_mm']:.3f} mm다. 수직 반력 합과 모멘트 평형을 풀고, 각 관절의 가상 변위에 따른 중력 및 접지력의 일을 계산했다. 다리 좌표의 벌림축 오프셋을 반영하고 회전축에서 직접 계산한 모멘트와 대조했다.",'',
        '네 발로 지지할 때는 수직 반력이 유일하지 않다. 가장 최근에 내려놓은 발의 반력이 0인 경계에서 다음에 들 발의 반력이 0인 경계로 이동하도록 평형식을 만족하는 해 중 하나를 선택한다. 중간 제어점은 반력 제곱합 최소 해다. 실제 MG996R은 위치 제어이므로 이 하중 분배를 보장하지 않는다. 발 높이 오차와 TPU 눌림을 실측해야 한다.','',
        '## 20 ms 간격의 보행 하중과 오차 검사','',
        '| 접점 | 축별 최대 R / H / K (N·m) | 축별 최대 실효값 (N·m) | 최소 여유 mm | 한 발 최대 N |',
        '|---|---:|---:|---:|---:|']
    for tag,title in [('center','패드 중심선'),('tread','메시 최저점')]:
        c=d[tag]
        lines.append(f"| {title} | {axes(c['axes_Nm'])} | {axes(c['rms_Nm'])} | {c['margin_mm']:.2f} | {c['force_max_N']:.2f} |")
    lines+=['',
        f"한 주기 {d['samples']}개 시점에서 각 운동 그룹의 질량을 그 그룹의 무게중심에 모았다. 20 ms 간격의 중앙 차분으로 가속도를 구했다. 전체 무게중심의 최대 가속도는 {d['peak_com_accel_m_s2']:.3f} m/s²다. 수직·수평 반력과 세 축 모멘트의 평형을 만족하도록 수평력은 수직력에 비례시킨 뒤 회전 모멘트 잔차를 보정했다. 메시 접지 가정에서 최대 수평력/수직력은 {d['tread']['max_shear_ratio']:.3f}이다. 마찰 시험 결과는 아니다.",'',
        f"두 접점 가정 각각에서 지면 합력의 작용점을 앞뒤 및 좌우 ±2 mm 조합으로 옮겼다. 기준을 포함한 10가지 조건에서 평형을 만족하지 못한 표본은 {d['unbalanced_count']}개다. 최소 지지 여유는 **{d['min_margin_with_offsets_mm']:.2f} mm**, 최대 요구량은 **{d['peak_with_offsets_Nm']:.3f} N·m**다. 여기에 손실을 가정해 10%를 더하면 **{d['allowance_10pct_Nm']:.3f} N·m**다. 오차와 손실 가정은 보증 상한이 아니다.",'',
        f"[천천히 시작하고 멈추는 단일 주기](evidence/torque-trial.csv)는 처음과 마지막 1.2초에 진행률을 5차 곡선으로 조절해 {trial['period_s']:.1f}초 동안 걷는다. 20 ms 간격에서 같은 10개 조건에 대해 평형 불가 {trial['unbalanced_count']}회, 최소 지지 여유 {trial['min_margin_with_offsets_mm']:.2f} mm, 10% 가산 후 최대 요구량 {trial['allowance_10pct_Nm']:.3f} N·m다.",'',
        '관절 자체의 회전 관성, 충격, 백래시, 구조물 휨, 모터 속도에 따른 토크 감소, 발열 및 전원 강하는 이 계산으로 판정할 수 없다. 지면 합력 위치 오차는 유효 편심에 대한 민감도이며 실측 하중 분포와 다를 수 있다.','',
        '| 축 | 최소 ° | 최대 ° | 최대 속도 °/s |','|---|---:|---:|---:|']
    for j,a in enumerate(AXES):
        lines.append(f"| {a} | {d['min_deg'][j]:.2f} | {d['max_deg'][j]:.2f} | {d['angular_peak_deg_s'][j]:.2f} |")
    lines+=['','## 질량 가정과 제작 편차','',
        f"- CAD 체적과 PA4-L의 유효 밀도(몸통 0.835, 다리 0.840 g/cm³)를 적용한 PLA {m['pla']:.1f} g, 패드당 3.32 g인 TPU {m['tpu']:.1f} g이다. 실제 인쇄 조건에 따라 달라진다.",
        f"- MG996R은 케이스 중심에 55 g씩 합계 {m['servo']:.0f} g, [CNHL S220403BK]({sources['battery']})은 145 g을 반영했다. 전장과 부자재 합계 {m['electric']:.0f} g 중 메인 보드 32, 헤드 보드 22, 전원 보드와 강압부 75, 카메라 12, OLED 두 개 12, 거리 센서 9, 배선·접착 및 고정재 88 g은 가정값이다.",
        f"- [625ZZ]({sources['625ZZ']}) 및 [MR105ZZ]({sources['MR105ZZ']}) 베어링 {m['bearing']:.1f} g, 강재·알루미늄·황동 체결품과 혼 {m['metal']:.1f} g, 인서트 {m['insert']:.1f} g, 기타 {m['misc']:.1f} g을 합쳤다.",'',
        '| 가정 | 출력물 배율 | 전장 g | 총질량 kg | 보행 정적 최대 N·m | 최소 지지 여유 mm |',
        '|---|---:|---:|---:|---:|---:|']
    for k,title in [('light','경량'),('base','기준'),('heavy','중량')]:
        a=r['profiles'][k]
        lines.append(f"| {title} | {a['print_and_electric_scale'][0]:.0%} | {a['mass_g']['electric']:.0f} | {a['kg']:.3f} | {a['walk_peak_Nm']:.3f} | {a['walk_margin_mm']:.2f} |")
    if comparison:
        prev=comparison['PA4'];new=comparison['compact']
        lines+=['',f"이전 PA4-L의 질량 {prev['kg']:.3f} kg과 비교하면 몸통 출력물 {prev['frame_g']-new['frame_g']:.1f} g, 다리 출력물 합계 {prev['legs_g']-new['legs_g']:.1f} g을 줄였다. 이전 보행 정적 최대 {comparison['walk_Nm']:.3f} N·m에는 52 mm의 보폭과 종전 발 위치를 사용했다. 질량뿐 아니라 구조와 동작까지 변경했으므로 같은 기구를 단순 경량화한 결과로 해석할 수 없다."]
    lines+=['','## 실물 시험 순서','',
        '1. 본체를 받침대에 올리고 발을 띄운다. 조립 전에 12개 위치제어형 서보의 중립·극성·실제 작동 범위와 동봉 혼 방향을 각각 확인한다. [Walk.csv](Walk.csv)는 CAD 기준 **상대 각도**다. 각 다리의 R은 벌림, H는 허벅지, K는 무릎 크랭크다. 좌우는 각 다리의 로컬 좌표를 사용한다. PWM 명령으로 직접 사용할 수 없다.',
        '2. 각 다리부터 천천히 0° 자세에서 첫 행의 자세까지 이동한다. 발을 띄운 채로 첫 행부터 마지막 행까지 재생하고, 역방향 구동·링크 걸림·전선 당김 및 나사 풀림을 검사한다. 6 V 서보 전원과 비상 차단 수단을 준비하고 전압과 전류를 기록한다. 3S 배터리를 서보에 직접 연결하지 않는다.',
        '3. 평평한 바닥에서 첫 행 자세로 네 발을 내려놓는다. 발마다 저울을 놓아 지지 상태를 확인하고 넘어짐 방지용 보조 지지를 준비한다. 0° 중립에서 발을 바닥에 붙인 채 첫 행으로 강제 이동하지 않는다. 하중이 한 발에 몰리면 지지를 복원하고 영점과 패드 높이를 먼저 조정한다.',
        '4. 첫 행과 끝 행은 관절 각도가 같고 네 발이 모두 닿는다. 한 주기만 시험할 때는 시작과 끝을 완만하게 만든 [시험 각도표](evidence/torque-trial.csv)를 사용한다. 연속 시험은 경계의 중복 행 하나를 빼고 이어 붙인다. 하중을 받는 동안 20 mm 전진과 세 발 지지가 재현되는지 확인한다. 누적 미끄럼, 축 처짐, 떨림, 전압 저하 또는 과열이 나타나면 즉시 지지하고 전원을 차단한다. 연속 보행 가능 여부는 반복 시험과 발열 기록으로 판단한다.','',
        '[경로 생성](source/paths.py) · [하중 계산](source/torque.py) · [보행 한 주기 반력 및 토크](evidence/torque-cycle.csv) · [자세와 접촉](evidence/torque-paths.json) · [전체 계산](evidence/torque.json)','',
        '각 부품 메시 unit.json과 frame.json을 생성한 작업 폴더에서 `python -B source/paths.py`와 `python -B source/torque.py`를 순서대로 실행한다.']
    image_report(r)
    (ROOT/'TORQUE.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

def cycle_check(rows,sole,trial=False):
    """20 ms point-mass inverse dynamics for one cycle. Flat, non-slipping floor.
    Includes moment balance about z and proportional shear plus yaw correction.
    Excludes link spin inertia, horn lash, pad impact and servo losses."""
    import paths as p
    from delivery import stations
    from kin import groups,LIMITS
    import csv
    dt=p.cycle/480
    ramp=1.2 if trial else 0.
    period=p.cycle+ramp
    n=int(round(period/dt))
    def timing(t):
        def ease_time(t):
            x=t/ramp
            return ramp*x**4*(2.5+x*(-3.+x))
        if t<ramp:return ease_time(t)
        if t>period-ramp:return p.cycle-ease_time(period-t)
        return t-ramp/2
    seq=[p.walk(timing(i*dt)/p.cycle) for i in range(n+1)]
    q=np.array([[f['q'][k] for k in KEYS] for f in seq])
    assert np.max(np.abs(q[-1]-q[0]))<1.e-8
    for j,(a,b) in enumerate(LIMITS):
        assert q[:,:,j].min()>=a-1.e-6 and q[:,:,j].max()<=b+1.e-6
    shifts=np.array([f['shift'] for f in seq])
    speed=abs(np.diff(q,axis=0)/dt)
    def csvfile(name,header,lines):
        with (ROOT/name).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(header);w.writerows(lines)
    csvfile('evidence/torque-trial.csv' if trial else 'Walk.csv',['t_s','support','body_x_mm','body_y_mm','body_z_mm']+[k+'_'+a+'_deg' for k in KEYS for a in 'RHK'],
        ([round(i*dt,3),'+'.join(f['contacts']),*shifts[i].round(5),*q[i].ravel().round(5)] for i,f in enumerate(seq)))
    model=scaled(rows,(1.,1.))
    base=model[2]
    masses=[base['Chassis'][3]]
    points=[np.broadcast_to(base['Chassis'][:3]/base['Chassis'][3],(n,3))]
    deriv=[np.zeros((n,3,3))]
    legs=[None]
    nom=np.array([[f['feet'][k] for k in KEYS] for f in seq[:-1]])
    actual=np.zeros_like(nom)
    df=np.zeros((n,4,3,3,4));T=np.zeros((n,4,3,4))
    for l,k in enumerate(KEYS):
        o,s=stations[k]
        poses=[transforms(tuple(v)) for v in q[:-1,l]]
        for group in groups:
            h=base[group]
            if not h[3]:continue
            center=h/h[3]
            points.append(o+s*(np.array([m[0][group] for m in poses])@center))
            masses.append(h[3])
            deriv.append(s*(np.array([m[1][group] for m in poses])@center))
            legs.append(l)
        df[:,l]=np.array([m[1]['Shin'] for m in poses])*s[None,None,:,None]
        T[:,l]=np.array([m[0]['Shin'] for m in poses])*s[None,:,None]
        T[:,l,:,3]+=o
        for i,sh in enumerate(T[:,l]):
            h=sole@sh[2,:3]
            c=sole[h<=h.min()+1e-5].mean(axis=0)
            actual[i,l]=sh[:,:3]@c+sh[:,3]
    pos=np.stack(points,axis=1)
    m=np.asarray(masses)
    assert abs(m.sum()-model[0])<1.e-8
    world=pos+shifts[:-1,None,:]
    nxt=np.roll(world,-1,axis=0);nxt[-1,:,0]+=p.stride
    prv=np.roll(world,1,axis=0);prv[0,:,0]-=p.stride
    acc=(nxt+prv-2.*world)/dt**2/1.e3
    eff=(acc+[0.,0.,G])*m[None,:,None]
    total=eff.sum(axis=1)
    at=pos.copy();at[:,:,2]+=shifts[:-1,2,None]-p.floor
    moment=np.cross(at,eff).sum(axis=1)
    cop=np.column_stack([-moment[:,1],moment[:,0],moment[:,2]])/total[:,2,None]
    gravity=np.zeros((n,4,3))
    for i,l in enumerate(legs):
        if l is not None:gravity[:,l]+=np.einsum('nij,nj->ni',deriv[i],eff[:,i])/1000.
    out=dict(samples=n,period_s=period,ramp_s=ramp,dt_s=dt,stride_mm=p.stride,lift_mm=p.height,sway_mm=p.amp,surge_mm=p.surge,body_raise_mm=p.raise_z,
             speed_mm_s=p.stride/period,angular_peak_deg_s=speed.max(axis=(0,1)),min_deg=q.min(axis=(0,1)),max_deg=q.max(axis=(0,1)),
             peak_com_accel_m_s2=np.linalg.norm(total/m.sum()-[0,0,G],axis=1).max(),cg_offset_tests_mm=2.,
             model='Point at each rigid group centroid. Gravity, translational inertia, foot-plane force and moment balance. No rotational inertia, impact or friction losses. No hardware control.')
    for tag,foot in [('center',nom),('tread',actual)]:
        # Point fixed in the sole while taking a virtual displacement.
        local=np.einsum('nlij,nli->nlj',T[:,:,:,:3],foot-T[:,:,:,3])
        J=(np.einsum('nlkij,nlj->nlki',df[:,:,:,:,:3],local)+df[:,:,:,:,3])/1000.
        def evaluate(dx,dy):
            values=[];slack=[];mu=[];normal=[];failed=0;maxerr=0
            for i,f in enumerate(seq[:-1]):
                con=f['contacts']
                xy=foot[i,:,:2]
                c=cop[i,:2]+[dx,dy]
                res=equilibrium(foot[i],c,total[i,2],con,gravity[i],-J[i,:,:,2],f.get('transfer'))
                slack.append(res['support_margin_mm'])
                if not res['balanced']:
                    failed+=1;continue
                fn=res['forces_N']
                rel=xy-c
                fxy=fn[:,None]*total[i,:2]/total[i,2]
                yaw=moment[i,2]+dx*total[i,1]-dy*total[i,0]
                yaw_rest=yaw-np.sum(xy[:,0]*fxy[:,1]-xy[:,1]*fxy[:,0])
                beta=yaw_rest/np.sum(fn*(rel*rel).sum(axis=1))
                fxy+=fn[:,None]*beta*np.column_stack([-rel[:,1],rel[:,0]])
                forces=np.column_stack([fxy,fn])
                dv=forces.sum(axis=0)-total[i]
                mm=np.cross(np.column_stack([xy,np.zeros(4)]),forces).sum(axis=0)
                err=mm-np.array([c[1]*total[i,2],-c[0]*total[i,2],yaw])
                maxerr=max(maxerr,np.linalg.norm(dv),np.linalg.norm(err)/1000.)
                mu.append(np.max(np.linalg.norm(fxy,axis=1)/np.maximum(fn,1.e-6)))
                normal.append(fn)
                values.append(gravity[i]-np.einsum('lij,lj->li',J[i],forces))
            assert maxerr<1.e-6
            v=np.array(values);forces=np.array(normal)
            if not trial and not failed and dx==dy==0 and tag=='tread':
                csvfile('evidence/torque-cycle.csv',['t_s','support','margin_mm']+[k+'_N' for k in KEYS]+[k+'_'+a+'_Nm' for k in KEYS for a in 'RHK'],
                     ([round(i*dt,3),'+'.join(seq[i]['contacts']),round(slack[i],4),*forces[i].round(5),*v[i].ravel().round(6)] for i in range(n)))
            return dict(offset_mm=[dx,dy],unbalanced=failed,margin_mm=min(slack),peak_Nm=np.abs(v).max(),axes_Nm=np.abs(v).max(axis=(0,1)),
                        rms_Nm=np.sqrt((v*v).mean(axis=0)).max(axis=0),force_max_N=forces.max(),max_shear_ratio=max(mu),
                        max_force_step_N=np.abs(forces-np.roll(forces,1,axis=0)).max(),max_balance_residual=maxerr)
        out[tag]=evaluate(0.,0.)
        out[tag]['offset_cases']=[evaluate(x,y) for x in (-2.,2.) for y in (-2.,2.)]
    cases=[c for tag in ('center','tread') for c in [out[tag],*out[tag]['offset_cases']]]
    out.update(peak_with_offsets_Nm=max(c['peak_Nm'] for c in cases),min_margin_with_offsets_mm=min(c['margin_mm'] for c in cases),
               unbalanced_count=sum(c['unbalanced'] for c in cases))
    out['allowance_10pct_Nm']=1.10*out['peak_with_offsets_Nm']
    return out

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
    result["cycle"]=cycle_check(rows,sole)
    result["trial"]=cycle_check(rows,sole,trial=True)
    out=ROOT/'evidence'/'torque.json'
    out.write_text(json.dumps(result,ensure_ascii=False,default=serialize,allow_nan=False,indent=1),'utf8')
    print(root.name,result['profiles']['base']['kg'],{k:round(v['peak_Nm'],4) for k,v in result['stance'].items()},flush=True)
    document(result)

if __name__=='__main__':main()
