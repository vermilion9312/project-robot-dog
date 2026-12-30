"""Quasistatic loads for PA5. Re-run after source/gait.py and source/prepare.py.
Use --preview for a console-only PA4 mass approximation. No hardware output.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
from kin import groups,driver,ratio,R_ZERO,D_ZERO,ECC,move,pt,N,Q,P,rot,fk
from gait import SECONDS,FLOOR,TIP,LEGS,ease,origin,ORDER
ETA=.80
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
    from gait import origin
    kg,_,masses=model
    qs=frame['q'];contacts=list(frame.get('contacts',KEYS))
    rotation=rot(float(frame.get('pitch_deg',0)))@rot(float(frame.get('roll_deg',0)),True)
    cog=rotation@masses['Chassis'][:3]
    actual=[];gravity=[];slope=[];feet=[];crosscheck=[];levers=[]
    reductions=[];dgrav=[];eccentric=[];shin_points=[]
    for k in KEYS:
        t,j,arms=transforms(tuple(float(a) for a in qs[k]))
        levers.extend(arms)
        loc,mirror=origin(k),np.array([1,1 if k[1]=='R' else -1,1])
        # Reflection acts on spatial positions, not the left-leg motor commands.
        R=rotation@np.diag(mirror)
        x0=rotation@loc
        up=R[2]
        gterm=np.zeros(3)
        roll_weight=0.
        reduction=ratio(qs[k][0]);reductions.append(reduction)
        theta=math.radians(driver(qs[k][0]))
        pin=np.array([0.,-ECC*math.sin(theta),D_ZERO+ECC*math.cos(theta)])
        pin_speed=np.array([0.,-ECC*math.cos(theta),-ECC*math.sin(theta)])*reduction
        lever=math.hypot(pin[1],pin[2]-R_ZERO)
        eccentric.append(lever)
        direct=0.
        for g in groups:
            body=masses[g]
            p=t[g]@body
            cog+=R@p+x0*body[3]
            gterm+=G/1000*((j[g]@body)@up)
            if g in ('Driver','Slider'):
                if g=='Driver':
                    rate=np.cross([1.,0.,0.],p-np.array([0.,0.,D_ZERO])*body[3])*reduction
                    direct=G*((j[g][0]@body)@up)/1000
                else:
                    rate=np.cross([1.,0.,0.],p-pin*body[3])+pin_speed*body[3]
                roll_weight+=G*(rate@up)/1000
            elif g!='Base':
                roll_weight+=G*(p[1]*up[2]-(p[2]-body[3]*R_ZERO)*up[1])/1000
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
        shin_points.append((t,footlocal,up,float(qs[k][0])))
        perN=-(j['Shin']@np.r_[pt,1])@up/1000
        crosscheck.extend([abs(gterm[0]-roll_weight),abs(perN[0]+(footlocal[1]*up[2]-(footlocal[2]-R_ZERO)*up[1])/1000)])
        # Energy derivative of Driver is referred straight to its own input.
        # The output and the slider require the instantaneous reduction and
        # assumed transmission efficiency. H/K remain direct drive.
        dgrav.append(direct)
        gterm[0]=direct/reduction+(gterm[0]-direct)/(reduction*ETA)
        perN[0]/=reduction*ETA
        gravity.append(gterm);slope.append(perN);feet.append(pos)
    assert max(crosscheck)<1e-7
    feet=np.array(feet);actual=np.array(actual);gravity=np.array(gravity);slope=np.array(slope)
    cog/=kg
    res=equilibrium(feet,cog,kg*G,contacts,gravity,slope)
    def spread(points):
        z=[points[KEYS.index(k),2] for k in contacts]
        return max(z)-points[:,2].min() if z else None
    res.update(roll_ratio=np.asarray(reductions),eccentric_arm_mm=np.asarray(eccentric),
               driver_gravity_Nm=np.asarray(dgrav)/reductions)
    if res['balanced']:
        out=(res['torque_Nm'][:,0]*reductions-dgrav)*ETA
        res.update(roll_output_Nm=out,pin_normal_N=np.abs(out)*1000/eccentric,
                   rod_axial_N=np.array([rod_force(masses,*inputs,force) for inputs,force in zip(shin_points,res['forces_N'])]))
    res.update(contacts=contacts,cg_mm=cog,foot_mm=feet,sole_mm=actual,gravity_Nm=gravity,
               contact_Nm_per_N=slope,ideal_spread_mm=spread(feet),mesh_spread_mm=spread(actual),
               max_sole_xy_difference_mm=np.linalg.norm(feet[:,:2]-actual[:,:2],axis=1).max(),
               min_link_arm_mm=min(levers),roll_moment_residual=max(crosscheck))
    return res

def rod_force(masses,t,foot,up,r,force):
    """Sagittal free-body equilibrium, including weight of shin and coupler.
    Positive along Q→P = tension at the lower joint. Do not infer buckling
    capacity, radial bearing life or transverse stress from this scalar.
    """
    proj=rot(-r,True)[[0,2]]
    W=proj@up
    n=proj@move(t['Thigh'],pt(N))
    p=proj@move(t['Rocker'],pt(P))
    q=proj@move(t['Shin'],pt(Q))
    def center(name):
        return proj@(t[name]@masses[name])/masses[name][3]
    def cross(a,b):return a[0]*b[1]-a[1]*b[0]
    u=(p-q)/np.linalg.norm(p-q)
    v=np.array([-u[1],u[0]])
    # About P for the 109 mm link, then about N for the shin.
    trans=cross(center('Link')-p,-masses['Link'][3]*G*W)/cross(q-p,v)
    M=cross(center('Shin')-n,-masses['Shin'][3]*G*W)+cross(proj@foot-n,force*W)
    return -(M+cross(q-n,trans*v))/cross(q-n,u)

def serialize(x):
    if isinstance(x,np.ndarray):return x.tolist()
    if isinstance(x,np.generic):return x.item()
    raise TypeError(repr(x))

def preview():
    """Proxy for early trajectory selection only. Never exported as final loads."""
    root=ROOT.parent/'B05-PA4'
    rows=read(root/'evidence/torque.json')['parts_per_unit_or_frame']
    for row in rows:
        p=row['center_mm']=np.array(row['center_mm'],dtype=float)
        if row['id']=='R_Servo':p[2]=D_ZERO-10.45
        if row['id'].startswith('P19_'):p+=TIP-[50,-131.1,-155]
        elif row['group']=='Thigh':p+=[19,0,-4]
        elif row['group']=='Shin':p+=[20,0,-11]
        elif row['group']=='Link':p+=[18,0,-6]
    kg,parts,m=scaled(rows,(1.,1.))
    for g in groups:m.setdefault(g,np.zeros(4))
    m['Chassis'][3]+=4.-kg
    with (root/'unit.json').open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as buf:
        start=buf.find(b'{"name":"P19_Sole","material":')
        end=buf.find(b'{"name":"',start+1)
        v=json.JSONDecoder().raw_decode(buf[start:end].decode())[0]
        sole=np.unique(np.asarray(v['positions']),axis=0)+TIP-[50,-131.1,-155]
    return (4.,parts,m),sole

def unload(frames,results):
    """Alternate idealized four-contact redistribution, with no impulse at
    liftoff. Interpolate along the one free diagonal in the exact equilibrium
    equations. Does not assume a real servo can set the required normal force.
    """
    n=len(frames)
    for i,v in enumerate(results):
        if not v['balanced']:continue
        f=v['forces_N'].copy()
        if len(v['contacts'])==4:
            prev=next((j for j in range(i-1,-1,-1) if len(frames[j]['contacts'])==3),None)
            nxt=next((j for j in range(i+1,n) if len(frames[j]['contacts'])==3),None)
            start=0 if prev is None else prev+1
            stop=n-1 if nxt is None else nxt-1
            u=(i-start)/max(1,stop-start)
            phase=nxt if prev is None else prev if nxt is None or u<=.5 else nxt
            if phase is not None:
                k=next(k for k in range(4) if KEYS[k] not in frames[phase]['contacts'])
                M=np.vstack([np.ones(4),(v['foot_mm'][:,:2]-v['cg_mm'][:2]).T/200.])
                axis=np.linalg.svd(M)[2][-1]
                lo=max(-a/b for a,b in zip(f,axis) if b>1e-10)
                hi=min(-a/b for a,b in zip(f,axis) if b<-1e-10)
                w=u if prev is None else 1-u if nxt is None else abs(2*u-1)
                f+=axis*np.clip(-f[k]/axis[k],lo,hi)*ease(w)
                assert min(f)>-1e-7 and np.max(abs(M@f-[f.sum(),0,0]))<1e-6
        v.update(transfer_N=f,transfer_Nm=v['gravity_Nm']+v['contact_Nm_per_N']*f[:,None])

def report_series(model,sole,seq,rigid):
    out=[pose(model,sole,frame,rigid) for frame in seq]
    unload(seq,out)
    for i,v in enumerate(out):
        v['index']=i
        v['height_error_mm']=v['mesh_spread_mm'] if rigid else v['ideal_spread_mm']
        v['valid']=v['balanced'] and v['height_error_mm']<=1.
    ok=[v for v in out if v['valid']]
    summary=dict(total=len(out),valid=len(ok),invalid=[v['index'] for v in out if not v['valid']],
            min_margin_mm=min(v['support_margin_mm'] for v in out),
            margin_index=int(np.argmin([v['support_margin_mm'] for v in out])),
            min_3_margin_mm=min(v['support_margin_mm'] for v in out if len(v['contacts'])==3),
            max_height_error_mm=max(v['height_error_mm'] for v in out),
            max_roll_check=max(v['roll_moment_residual'] for v in out))
    if not ok:return summary,out
    peak=max(ok,key=lambda v:v['peak_Nm'])
    a=np.array([v['torque_Nm'] for v in ok])
    b=np.array([v['transfer_Nm'] for v in ok])
    maximum=np.max(abs(a),axis=(0,1))
    min_support=max(ok,key=lambda v:np.max(v['forces_N']))
    summary.update(max_axis_Nm=maximum,peak_Nm=peak['peak_Nm'],peak_index=peak['index'],
        leg=peak['critical_leg'],axis=peak['critical_axis'],stall_factor=STALL/peak['peak_Nm'],
        peak_position_rms_Nm=np.max(np.sqrt(np.mean(a*a,axis=0)),axis=0),
        peak_force_N=np.max(min_support['forces_N']),
        worst4_Nm=max(v['extreme_load_peak_Nm'] for v in ok if 'extreme_load_peak_Nm' in v),
        best4_Nm=max(v['best_possible_peak_Nm'] for v in ok if 'best_possible_peak_Nm' in v),
        transfer_max_axis_Nm=np.max(abs(b),axis=(0,1)),
        transfer_force_step_N=np.max(abs(np.diff(np.array([v['transfer_N'] for v in ok]),axis=0))),
        min_norm_force_step_N=np.max(abs(np.diff(np.array([v['forces_N'] for v in ok]),axis=0))),
        roll_output_Nm=max(np.max(abs(v['roll_output_Nm'])) for v in ok),
        pin_normal_N=max(np.max(v['pin_normal_N']) for v in ok),
        rod_range_N=[min(v['rod_axial_N'].min() for v in ok),max(v['rod_axial_N'].max() for v in ok)],
        min_lever_mm=min(v['min_link_arm_mm'] for v in ok),
        min_ratio=min(v['roll_ratio'].min() for v in ok),max_ratio=max(v['roll_ratio'].max() for v in ok),
        n_over_stall=sum(bool(v['peak_Nm']>=STALL) for v in ok),
        n_over_goal=sum(bool(v['peak_Nm']>STALL*.5) for v in ok),
        R_efficiency_Nm={str(e):max(np.max(abs(v['roll_output_Nm']/v['roll_ratio']/e+
                v['driver_gravity_Nm'])) for v in ok) for e in (.8,.7,.6,.5,.4)})
    return summary,out

def sensitivity(model,seq,rigid):
    """Move the same mass longitudinally; vary pressure distribution via inertia.
    The COM acceleration correction is only a point-mass sensitivity screen.
    """
    kg=model[0]
    bias={}
    for dx,dy in ((5,0),(-5,0),(0,5),(0,-5)):
        vals=[]
        for v in rigid:
            vals.append(equilibrium(v['foot_mm'],v['cg_mm']+[dx,dy,0],kg*G,v['contacts'],
                                    v['gravity_Nm'],v['contact_Nm_per_N']))
        bias[f'{dx},{dy}']=dict(min_margin_mm=min(a['support_margin_mm'] for a in vals),
            invalid=[i for i,a in enumerate(vals) if not a['balanced']],
            peak_Nm=max((a['peak_Nm'] for a in vals if a['balanced']),default=None))
    center=np.array([v['cg_mm']+np.array(frame['shift']) for v,frame in zip(rigid,seq)])
    dt=SECONDS/(len(seq)-1)
    d2=np.diff(center,n=2,axis=0)/dt**2
    d2=np.vstack([np.zeros(3),d2,[0.,0.,0.]])
    dyn={}
    for seconds in (SECONDS,SECONDS/2,SECONDS/4):
        accel=d2*(SECONDS/seconds)**2
        margins=[]
        for frame,v,com,acc in zip(seq,rigid,center,accel):
            xy=np.array([v['foot_mm'][KEYS.index(k),:2] for k in frame['contacts']])
            projected=v['cg_mm'][:2]-(com[2]-FLOOR)*acc[:2]/(G*1000+acc[2])
            margins.append(hull_margin(xy,projected))
        dyn[str(seconds)]=dict(critical_margin_mm=min(margins),max_com_accel_m_s2=np.linalg.norm(accel,axis=1).max()/1000,
                               outside_frames=[i for i,v in enumerate(margins) if v<=0])
    return dict(com_change_mm=bias,point_mass_estimate=dyn)

def motion_check(seq,rigid):
    """Material-point slip from adjacent transformations, not foot-centre drift."""
    dt=SECONDS/(len(seq)-1)
    q=np.array([[frame['q'][k] for k in KEYS] for frame in seq])
    servo=q.copy()
    servo[:,:,0]=np.vectorize(driver)(servo[:,:,0])
    tangent=np.zeros((len(seq)-1,4))
    hold=np.zeros_like(tangent)
    for i,(f,h) in enumerate(zip(seq,seq[1:])):
        for k in set(f['contacts'])&set(h['contacts']):
            ix=KEYS.index(k)
            side=np.array([1,1 if k[1]=='R' else -1,1])
            # Project the lowest-point contact back to material coordinates.
            t0=transforms(tuple(f['q'][k]))[0]['Shin']
            t1=transforms(tuple(h['q'][k]))[0]['Shin']
            p0=(rigid[i]['sole_mm'][ix]-origin(k))*side
            p1=(rigid[i+1]['sole_mm'][ix]-origin(k))*side
            mid=.5*(t0[:,:3].T@(p0-t0[:,3])+t1[:,:3].T@(p1-t1[:,3]))
            delta=(move(t1,mid)-move(t0,mid))*side+np.array(h['shift'])-f['shift']
            tangent[i,ix]=np.linalg.norm(delta[:2])
            hold[i,ix]=np.linalg.norm(np.array(h['feet'][k])+h['shift']-f['feet'][k]-f['shift'])
    # Independent sub-samples to bound aliasing of the reported finite
    # difference speed. This does not add simulated support poses.
    from gait import desired
    subdiv=8
    fine=np.array([[state['q'][k] for k in KEYS]
        for state in (desired(i/subdiv) for i in range((len(seq)-1)*subdiv+1))])
    assert np.max(abs(q-fine[::subdiv]))<1e-7
    fine[:,:,0]=np.vectorize(driver)(fine[:,:,0])
    speed=np.max(abs(np.diff(fine,axis=0)/dt*subdiv),axis=(0,1))
    # Full reversal span (not +/-). Slot-to-shoe width and diametral pin fit.
    arm=min(min(v['eccentric_arm_mm']) for v in rigid)
    model_clearance=(14.30-14.)+(5.20-4.95)
    play_angle=2*math.asin(.5*model_clearance/arm)
    loss=[]
    for i,frame in enumerate(seq):
        for k in KEYS:
            qk=frame['q'][k]
            T,j,_=transforms(tuple(qk))
            jac=j['Shin']@np.r_[TIP,1.]
            jac[0]/=ratio(qk[0])
            loss.append(abs(jac)*math.radians(1))
    return dict(duration_s=SECONDS,samples=len(seq),stride_mm=seq[-1]['shift'][0]-seq[0]['shift'][0],
        speed_mm_s=(seq[-1]['shift'][0]-seq[0]['shift'][0])/SECONDS,
        swing_samples=sum(len(v['contacts'])==3 for v in seq),
        max_lift_mm=max(p[2]+f['shift'][2]-FLOOR for f in seq for p in f['feet'].values()),
        q_min_deg=q.min((0,1)),q_max_deg=q.max((0,1)),input_min_deg=servo.min((0,1)),
        input_max_deg=servo.max((0,1)),input_peak_deg_s=speed,speed_dt_s=dt/subdiv,
        frame_peak_deg_s=np.max(abs(np.diff(servo,axis=0)/dt),axis=(0,1)),
        nominal_stance_drift_mm=hold.max(),max_tangent_step_mm=tangent.max(),
        summed_tangent_mm_per_leg=tangent.sum(0),per_input_degree_tip_error_xyz_mm=np.max(loss,0),
        reversal_clearance_mm=model_clearance,roll_play_deg=math.degrees(play_angle),
        nominal_lateral_travel_mm=abs(TIP[2]-R_ZERO)*play_angle,
        nominal_vertical_travel_mm=abs(TIP[1])*play_angle)

def run(model,sole,seq):
    results={}
    for mode in ['nominal','rigid']:
        summary,frames=report_series(model,sole,seq,mode=='rigid')
        print(mode,len(frames),summary['min_margin_mm'],summary.get('max_axis_Nm'),
            'transfer',summary.get('transfer_max_axis_Nm'),'invalid',summary['invalid'][:10],flush=True)
        results[mode]=dict(summary=summary,frames=frames)
    frames=results['rigid']['frames']
    results.update(motion=motion_check(seq,frames),sensitivity=sensitivity(model,seq,frames),
                   kg=model[0],mass_g=model[1])
    return results

def analyze(rows,sole,meta,seq):
    result=run(scaled(rows,SCENARIOS['base']),sole,seq)
    cases={}
    for key,factors in SCENARIOS.items():
        if key=='base':continue
        model=scaled(rows,factors)
        summary,_=report_series(model,sole,seq,True)
        cases[key]=dict(kg=model[0],scale_print_electric=factors,summary=summary)
    kg,_,masses=scaled(rows,(1.,1.))
    if kg<4.:
        masses['Chassis'][3]+=4.-kg
        summary,_=report_series((4.,{},masses),sole,seq,True)
        cases['ballast_4kg']=dict(kg=4.,add_kg_at_origin=4-kg,summary=summary)
    result.update(meta,parts_per_unit_or_frame=rows,leg_order=KEYS,axis_order=['R','H','K'],
                  stall_Nm=STALL,stall_low_Nm=LOW,efficiency=ETA,weight_cases=cases,
                  gait_sha256=digest(ROOT/'evidence/gait.json'),swing_order=list(ORDER),
                  script_sha256={f:digest(ROOT/'source'/f) for f in ('gait.py','kin.py','torque.py')})
    print('kg',kg,'rigid',json.dumps(result['rigid']['summary'],default=serialize),flush=True)
    print('motion',json.dumps(result['motion'],default=serialize),flush=True)
    print('sensitivity',json.dumps(result['sensitivity'],default=serialize),flush=True)
    for k,c in cases.items():print(k,c['kg'],c['summary']['min_margin_mm'],c['summary'].get('max_axis_Nm'))
    return result

def document(result):
    kg=result['kg']
    a=result['nominal']['summary']
    b=result['rigid']['summary']
    frames=result['rigid']['frames']
    m=result['motion']
    s=result['sensitivity']
    e=b['R_efficiency_Nm']
    home=frames[0]
    g=result['mass_g']
    stamp=lambda x:' / '.join(f'{v:.3f}' for v in x)
    short=lambda x:' / '.join(f'{v:.2f}' for v in x)
    parts='\n'.join(f'| {label} | {g[key]:.1f} |' for key,label in zip(MASS_GROUPS,
        ['PLA 출력물','발바닥 TPU','MG996R 12개','베어링','금속 체결 부품·혼·부싱',
         '열압입 인서트','창·스트랩·기타','배터리','기판·추가 배선·고정재']))
    cases=[]
    for k,c in result['weight_cases'].items():
        v=c['summary']
        label={'light':'출력물 −20%, 전장 −40%','heavy':'출력물 +20%, 전장 +40%',
               'ballast_4kg':'몸통 원점에 추가 질량'}[k]
        cases.append(f"| {label} | {c['kg']:.3f} | {v['min_margin_mm']:.2f} | {stamp(v['max_axis_Nm'])} |")
    shifts=[]
    for k,v in s['com_change_mm'].items():
        shifts.append(f"| {k} | {v['min_margin_mm']:.2f} | {v['peak_Nm']:.3f} | {len(v['invalid'])} |")
    dyn=[]
    for k,v in s['point_mass_estimate'].items():
        dyn.append(f"| {float(k):g} | {v['max_com_accel_m_s2']:.2f} | {v['critical_margin_mm']:.2f} | {len(v['outside_frames'])} |")
    goals=['6 V 스톨 토크의 50% 이내', '최저 지지 여유 5 mm']
    passed=[max(a['peak_Nm'],b['peak_Nm'])<=.5*STALL,
            min(a['min_margin_mm'],b['min_margin_mm'])>=5]
    verdict=' · '.join(f'{k} 기준 '+('충족' if ok else '미달') for k,ok in zip(goals,passed))
    if len(frames)!=min(a['valid'],b['valid']):verdict='평형 또는 지면 높이 조건을 벗어나는 표본이 있어 경로 재검토 필요'
    J=m['per_input_degree_tip_error_xyz_mm']
    return f"""# B05-PA5 저속 전진 시 필요한 토크

**계산 질량 {kg:.3f} kg · 보폭 {m['stride_mm']:.0f} mm · 주기 {m['duration_s']:g}초 · 평균 {m['speed_mm_s']:.2f} mm/s**

{verdict}. 계산은 수평 바닥에서의 준정적 추정이다. MG996R의 실제 연속 운전 토크와 발의 마찰, 조립체의 강성은 확인되지 않았다.

가장 먼저 **발의 좌우 유격과 실물 무게중심**을 확인한다. 무게중심이 수평으로 5 mm 빗나가면 강체 접촉에서 남는 최소 여유는 {b['min_margin_mm']-5:.2f} mm까지 줄어든다. 도면상 슬롯과 부싱의 반전 유격만으로도 발이 좌우로 약 {m['nominal_lateral_travel_mm']:.2f} mm 움직일 수 있다. 이 두 오차가 겹칠 때의 전도 방지는 보장되지 않는다.

## 가장 큰 부하

강체 접촉에서 **{NAMES[KEYS.index(b['leg'])]} {AXES[b['axis']]} 서보**의 최대 토크가 **{b['peak_Nm']:.3f} N·m**이다. 시작 후 {b['peak_index']*SECONDS/(len(frames)-1):.2f}초, 표본 {b['peak_index']}에서 발생한다. [TowerPro MG996R 사양](https://towerpro.com.tw/product/mg996r/)의 6 V 스톨 11 kgf·cm({STALL:.3f} N·m) 중 {100*b['peak_Nm']/STALL:.1f}%, 4.8 V 스톨 9.4 kgf·cm({LOW:.3f} N·m) 중 {100*b['peak_Nm']/LOW:.1f}%다. 스톨의 50%인 {STALL*.5:.3f} N·m은 설계 비교용 목표이며 제조사의 연속 운전 허용값은 공개 사양에서 확인되지 않는다.

| 지지점 모델 | 유효 표본 | R 벌림 / H 허벅지 / K 크랭크 최대 입력 토크 (N·m) | 최소 지지 여유 (mm) |
|---|---:|---:|---:|
| 영점 기립, 강체 | 1 | {stamp(home['axis_abs_max_Nm'])} | {home['support_margin_mm']:.2f} |
| 보행, 발 중심 아래 | {a['valid']}/{a['total']} | {stamp(a['max_axis_Nm'])} | {a['min_margin_mm']:.2f} |
| 보행, 실제 발바닥 형상의 최저점 | {b['valid']}/{b['total']} | {stamp(b['max_axis_Nm'])} | {b['min_margin_mm']:.2f} |

강체 기준, 한 주기 동안 각 축에서 가장 큰 서보별 RMS 토크는 R/H/K 순으로 {stamp(b['peak_position_rms_Nm'])} N·m이다. 한 발에 걸리는 최대 수직력은 {b['peak_force_N']:.1f} N이며, P19 발바닥 접지 높이의 최대 편차는 {b['max_height_error_mm']:.3f} mm다. 평형을 이루고 접지 높이 차가 1 mm 이내인 표본만 유효한 것으로 집계했다.

## 보행 경로와 실제 조립 오차

오른뒤 → 오른앞 → 왼뒤 → 왼앞 순으로 한 발씩 최대 {m['max_lift_mm']:.1f} mm 들어 올린다. {m['samples']}개 표본 중 세 발 지지 {m['swing_samples']}개, 네 발 지지 {m['samples']-m['swing_samples']}개다. 시작과 끝에 12축이 모두 상대각 0°에 오며 몸통이 X방향으로 {m['stride_mm']:.0f} mm 이동한다. 각도는 다리별 로컬 좌표이고 실제 서보 펄스의 영점과 방향은 조립 후 맞춰야 한다.

| 항목 | R / H / K |
|---|---:|
| 관절 최솟값 (°) | {short(m['q_min_deg'])} |
| 관절 최댓값 (°) | {short(m['q_max_deg'])} |
| 서보 최솟값 (°) | {short(m['input_min_deg'])} |
| 서보 최댓값 (°) | {short(m['input_max_deg'])} |
| 입력 최대 속도 추정 (°/s, {1000*m['speed_dt_s']:.1f} ms 차분) | {short(m['input_peak_deg_s'])} |

6 V 사양 속도 0.15초/60°는 약 400°/s에 해당한다. 하중을 걸면 속도가 떨어지며 이 표에는 충격과 각 부품의 가속 토크가 빠져 있다.

- **반전 유격**. 슬롯 14.30과 슬라이더 14.00, 구멍 5.20과 부싱 4.95 mm의 지름 차를 합한 도면상 반전 폭은 {m['reversal_clearance_mm']:.2f} mm다. 한쪽에서 반대쪽까지 R 출력 약 {m['roll_play_deg']:.2f}°, 영점에서 발 중심 좌우 {m['nominal_lateral_travel_mm']:.2f} mm, 상하 {m['nominal_vertical_travel_mm']:.2f} mm에 해당한다. 출력 치수 오차와 서보 자체 유격은 별도다.
- **서보 입력 1° 오차 예시**. 다른 축을 고정할 때 발 중심의 최대 변위 성분은 R 좌우 {J[0][1]:.2f} mm, H 전후 {J[1][0]:.2f} mm, K 전후 {J[2][0]:.2f} mm다. 유격이 하중 방향에 따라 달라지므로 실측이 필요하다.
- **접지 미끄럼**. 명목 지지점의 표본 간 이동은 {m['nominal_stance_drift_mm']:.1e} mm 이내다. 그러나 접촉하는 발바닥 재료가 회전하면서 바닥과 상대 이동하려는 양은 한 구간 최대 {m['max_tangent_step_mm']:.2f} mm, 다리별 한 주기 누적 {min(m['summed_tangent_mm_per_leg']):.1f}~{max(m['summed_tangent_mm_per_leg']):.1f} mm로 추정된다. 이는 실제 미끄러진 거리나 전진 거리 손실을 뜻하지 않는다. 발의 탄성과 마찰이 결과를 바꾼다.

## 하중 전달

R 출력 토크는 최대 {b['roll_output_Nm']:.2f} N·m이다. 편심 7 mm와 축간 거리 34.8 mm를 적용한 서보 입력각은 r + asin((34.8/7) sin r)이다. 이를 출력각 r로 미분한 순간 감속비는 {b['min_ratio']:.3f}~{b['max_ratio']:.3f}다. 편심핀에 걸리는 슬롯 벽 법선 방향 힘은 최대 {b['pin_normal_N']:.1f} N, 109 mm 링크 축력은 {b['rod_range_N'][0]:.1f}~{b['rod_range_N'][1]:.1f} N으로 추정된다. 축력의 양수는 인장이다. 핀 굽힘, 슬라이더 면압, 볼트 풀림과 출력층 파손에 대한 강도 검증은 별도로 해야 한다.

| R 전달 효율 가정 | 80% | 70% | 60% | 50% | 40% |
|---|---:|---:|---:|---:|---:|
| R 입력 최대 (N·m) | {e['0.8']:.3f} | {e['0.7']:.3f} | {e['0.6']:.3f} | {e['0.5']:.3f} | {e['0.4']:.3f} |

기본 효율 80%는 가정이다. 슬라이더 마찰이 커지면 R이 한계 축이 될 수 있다. H와 K는 직결 서보이고 외부 관절 마찰을 제외했다. 네 발 지지 시 반력 배분에 따른 최대 토크의 범위는 이상적으로 유리한 배분에서 {b['best4_Nm']:.3f} N·m, 불리한 배분에서 {b['worst4_Nm']:.3f} N·m이다. 발을 들기 전 반력을 연속적으로 덜어 주는 별도 평형 예에서는 표본 간 최대 반력 변화가 {b['min_norm_force_step_N']:.1f} N에서 {b['transfer_force_step_N']:.1f} N으로 줄었다. 위치 제어만으로 이 반력 배분을 구현할 수 있다는 보장은 없다.

## 질량과 무게중심

| 항목 | 질량 (g) |
|---|---:|
{parts}
| **합계** | **{kg*1000:.1f}** |

기립 시 전체 무게중심 X/Y/Z는 몸통 원점 기준 {short(home['cg_mm'])} mm다. +X는 전방, +Y는 왼쪽, +Z는 위쪽이다. 몸통과 한 다리의 폐합 형상에서 각각 부피와 무게중심을 계산하고, 네 다리의 위치·좌우 반사·움직이는 링크 변환을 적용했다. 체적 대비 메시 오차의 최댓값은 {100*result['max_mesh_volume_relative_error']:.2f}%다. 내부가 불균일한 구매품은 외형 중심으로 근사했다.

- PLA는 이전 출력 추정에 따른 겉보기 밀도 몸통 0.835, 다리 0.840 g/cm³를 적용했고 TPU 발바닥은 개당 3.32 g으로 가정했다. 이 설계의 슬라이서 질량이나 완제품 실측으로 갱신해야 한다.
- MG996R은 개당 55 g, [CNHL Shorty 3S 2200 mAh](https://chinahobbyline.com/products/cnhl-black-series-shorty-2200mah-3s-11-1v-40c-lipo-battery-with-xt60-plug)는 145 g을 적용했다. 서보 리드선과 배터리 케이블은 중복 가산하지 않았다.
- [625ZZ](https://www.ezo-brg.co.jp/english/product/spec.php?eid=00545) 4.53 g, [MR105ZZ](https://www.ezo-brg.co.jp/english/product/spec.php?eid=00457&unit=mm) 1.23 g, 인서트 0.43 g을 적용했다. 강재 7.85, 황동 8.5, 알루미늄 2.7 g/cm³로 근사했다.
- 전장은 메인 32 g, 헤드 22 g, 전원부 75 g, 카메라 12 g, OLED 한 쌍 12 g, ToF 세 개 9 g, 추가 배선 70 g, 접착재·고정재 18 g을 가정했다.

| 질량 변화 가정 | 합계 (kg) | 강체 최소 여유 (mm) | 최대 R / H / K (N·m) |
|---|---:|---:|---:|
{chr(10).join(cases)}

같은 총질량에서 몸통 내부 질량의 배치만 바꿔 전체 무게중심을 이동한 경우도 계산했다. 강체 지지 여유는 투영한 무게중심과 지지 다각형 변의 최소 거리다. 수평 오차 벡터 길이가 5 mm 이내이면 방향과 관계없이 정적 잔여 여유의 하한은 **{b['min_margin_mm']-5:.2f} mm**다. 이는 X와 Y 각각 5 mm의 동시 오차나 발 위치 오차까지 포함하지 않는다.

| 전체 무게중심 이동 X,Y (mm) | 최소 여유 (mm) | 최대 토크 (N·m) | 평형 불가 표본 |
|---|---:|---:|---:|
{chr(10).join(shifts)}

## 속도 변화와 시험 순서

같은 경로의 무게중심 가속도를 이차 차분으로 추정했다. 지면에서 무게중심까지의 높이를 h라 할 때 하중 중심을 수평으로 −h·aₓᵧ/(g+a_z)만큼 이동한 점질량 근사다. 자세별 각운동량 변화, 미끄럼, 착지 충격은 계산하지 않았다.

| 주기 (초) | 최대 가속도 (m/s²) | 최소 여유 (mm) | 여유 ≤ 0인 표본 |
|---|---:|---:|---:|
{chr(10).join(dyn)}

1. 실물을 계량하고 배터리를 고정한 상태로 바닥의 네 발 반력을 재어 무게중심을 확인한다. 좌우 유격과 영점 오차를 먼저 줄인다.
2. 몸통을 지지대에 걸고 한 다리씩 움직여 슬라이더 걸림, 편심핀 풀림, 배선 당김과 다리 간 간섭을 살핀다.
3. 넘어짐을 막는 보조 지지를 유지하고 영점 기립에서 시작한다. 저속으로 한 발씩 들어 올리며 발바닥 끌림과 서보 전압 강하·발열을 확인한다. 목표 자세를 유지하지 못하면 즉시 하중을 덜고 정지한다.

### 계산 재현

PA5 폴더에서 `python -B source/gait.py`, 이어서 `python -B source/torque.py`를 실행한다. [입력 경로](evidence/gait.json)와 [표본별 계산 결과](evidence/load.json)에는 위치 mm, 각도 °, 힘 N, 토크 N·m을 사용했다. 표본 번호는 0부터 시작한다.

각 표본에서 수직력 합과 두 방향 모멘트를 맞춘다. 세 발은 유일한 해, 네 발은 음수가 아닌 해 중 수직력 제곱합이 최소인 해를 쓴다. 명목 접촉은 발 중심 아래, 강체 접촉은 실제 P19 메시의 최저 꼭짓점 평균을 쓴다. 독립 관절각을 ±0.00001 rad씩 바꾸며 두 폐루프를 다시 풀고 모든 부품의 중력 위치에너지 미분에서 접지 반력의 가상일을 뺀다. R 구동 혼과 편심핀의 자체 중량은 서보에 직접 반영한다. 나머지 R 부하는 순간 감속비와 효율로 나눈다. 이 문서는 시뮬레이션용 계산서이며 제어 신호를 생성하지 않는다.
"""

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preview',action='store_true')
    args=parser.parse_args()
    seq=read(ROOT/'evidence/gait.json')['walk']
    from gait import build,verify
    assert seq==build(),'Refresh evidence/gait.json with source/gait.py'
    verify(seq)
    if args.preview:
        run(*preview(),seq)
        return
    result=analyze(*records(ROOT),seq)
    (ROOT/'evidence/load.json').write_text(json.dumps(result,default=serialize,allow_nan=False,
                    ensure_ascii=False,indent=1),'utf8')
    (ROOT/'TORQUE.md').write_text(document(result),'utf8')

if __name__=='__main__':main()

