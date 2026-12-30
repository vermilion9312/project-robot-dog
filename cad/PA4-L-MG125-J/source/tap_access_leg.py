"""Check the isolated J pilot solids for hand-tap access or a stepped insert socket.
Run python -B source/tap_access_leg.py from PA4-L-MG125-J.
Tool sizes are geometric probes only. No heat or torque model is included.
"""
from pathlib import Path
from collections import Counter
import json,math
import numpy as np
from manifold3d import Manifold
from crosscheck import bodies,CachedMesh
from full_native import digest
D=Path(__file__).resolve().parents[1]
E=D/'evidence'
tol=.001
SHAFT={3:4.}
WRENCH_RADIUS=55.
PROJECTION=40.
MARGIN=1.
def probe(p,d,start,end,r):
    u=np.roll(d,1)
    R=np.column_stack((u,np.cross(d,u),d,p+d*start))
    return Manifold.cylinder(float(end-start),float(r),float(r),64).transform(R)
def check_intersect(s,t):
    i=s^t
    assert i.status().name=='NoError'
    return max(0.,i.volume())
def check_insert(s,p,d,a):
    """Prove that a socket and its smaller tip relief both exist in the pilot."""
    assert a['kind']=='insert' and a['metric']=='M3' and a['pitch']==.5
    face=a['socket_depth'];depth=a['cut_mm']
    assert a['drill']==4 and face==6 and depth>face and a['engagement']==5
    assert a.get('tip_relief_diameter',3.4)==3.4 and 5<=a['penetration']<depth
    # Each void and the material just outside it are tested independently.
    def annulus(start,end,r0,r1):
        ring=probe(p,d,start,end,r1)-probe(p,d,start-.01,end+.01,r0)
        return max(0.,ring.volume()-check_intersect(s,ring))
    end=probe(p,d,depth+.02,depth+.12,1.6)
    stop=check_intersect(s,end)
    errors=dict(
        approach=check_intersect(s,probe(p,d,-30.,-.03,2.15)),
        socket=check_intersect(s,probe(p,d,.015,face-.015,1.95)),
        relief=check_intersect(s,probe(p,d,face-.015,depth-.015,1.65)),
        stock=annulus(.04,face-.04,2.06,2.24),
        shoulder=annulus(face+.03,face+.16,1.78,1.93),
        far_end=stop if a['through'] else abs(stop-end.volume()))
    return dict(key=a['key'],part=a['part'],kind='insert',metric=a['metric'],
        through=a['through'],socket_diameter_mm=4.,socket_depth_mm=6.,tip_relief_mm=3.4,
        approach_diameter_mm=4.3,approach_length_mm=30.,
        gauge_error_mm3={k:round(v,7) for k,v in errors.items()},
        accessible=bool(max(errors.values())<tol),face=p.tolist(),axis=d.tolist())
def project(s,p,d,t):
    v=np.asarray(s.to_mesh64().vert_properties,float)[:,:3]
    limit=-np.min((v-p)@d)
    if limit<.01:return 0.
    # Closest axial plane that clears a 110 mm wrench sweep.
    obj=s^probe(p,d,-limit-.20,-.01,WRENCH_RADIUS)
    if obj.volume()<tol:return 0.
    xyz=np.asarray(obj.to_mesh64().vert_properties,float)[:,:3]
    return max(0.,-np.min((xyz-p)@d))
def access(s,p,d,a,reverse=False,short=False):
    assert a['kind']=='tap' and a['metric']=='M3' and a['pitch']==.5 and a['drill']==2.5
    start=p.copy();direction=d.copy()
    if reverse:start+=a['cut_mm']*d;direction*=-1
    diameter=int(a['metric'][1])
    # Tap lead clearance at the far end, plus 1 mm stand-off for the wrench.
    full=a['through'] and not short
    lead=(4 if full else 1.25)*a['pitch']
    penetration=(a['cut_mm'] if full else a['engagement'])+lead
    stock=a['cut_mm']
    overrun=penetration-stock
    shaft=probe(start,direction,-85.,-.03,SHAFT[diameter]/2)
    shaft_over=check_intersect(s,shaft)
    throat=probe(start,direction,-85.,-.03,diameter/2)
    throat_over=check_intersect(s,throat)
    tip=0.
    envelope=None
    if overrun>.01:
        hit=s^probe(start,direction,stock+.01,penetration,diameter/2)
        assert hit.status().name=='NoError'
        tip=max(0.,hit.volume())
        if tip>=tol:
            z=(np.asarray(hit.to_mesh64().vert_properties,float)[:,:3]-start)@direction
            envelope=[round(float(q),5) for q in (min(z),max(z))]
    projection=project(s,start,direction,a)+penetration+MARGIN
    return dict(face=start.tolist(),axis=direction.tolist(),shaft_diameter_mm=SHAFT[diameter],
       axial_shaft_obstruction_mm3=round(shaft_over,7),nominal_thread_obstruction_mm3=round(throat_over,7),
       lead_clearance_overlap_mm3=round(tip,7),lead_mm=lead,penetration_with_lead_mm=round(penetration,5),
       outlet_contact_depth_range_mm=envelope,
       bottom_remaining_mm=None if full else round(stock-penetration,5),wrench_clearance_projection_mm=math.ceil(projection*10-1.e-5)/10,
       accessible=bool(shaft_over<tol and tip<tol and projection<=PROJECTION and (overrun<0 or a['through'])))
def run():
    records=json.loads((E/'leg-tap.json').read_bytes())
    targets={a['part'] for a in records}
    parts={b['name']:CachedMesh(b,'pilot') for b in bodies(E/'leg-pilot.json') if b['name'] in targets}
    assert len(records)==46 and targets==parts.keys()
    results=[];inserts=[];bad=[];reverse=[];short=[];wrench=[]
    for a in records:
        p=np.array(a['p'],float);d=np.array(a['s'],float)
        n=a['part'];key=a['key'];s=parts[n].real()
        if a['kind']=='insert':
            socket=check_insert(s,p,d,a);inserts.append(socket)
            if not socket['accessible']:bad.append(key)
            print(key,'socket',socket['accessible'],socket['gauge_error_mm3'],flush=True)
            continue
        # Leave 0.05 mm per side for polygonization of the ideal pilot.
        reject=check_intersect(s,probe(p,d,.015,a['cut_mm']-.015,a['drill']/2-.05))
        z=a['cut_mm']
        end=probe(p,d,z+.02,z+.12,a['drill']/2-.10)
        stop=check_intersect(s,end)
        bottom=stop<tol if a['through'] else abs(stop-end.volume())<tol
        f=access(s,p,d,a)
        r=access(s,p,d,a,True) if a['through'] else None
        if r and r['accessible'] and (not f['accessible'] or f['wrench_clearance_projection_mm']>r['wrench_clearance_projection_mm']+3):
            choice='back';reverse.append(key)
        else:choice='front'
        chosen=r if choice=='back' else f; limited=None
        if a['through'] and not chosen['accessible'] and a['engagement']<a['cut_mm']:
            limited=access(s,p,d,a,short=True)
            if limited['accessible']:
                chosen=limited;choice='front_short';short.append(key)
        if reject>tol or not bottom or not chosen['accessible']:bad.append(key)
        wrench.append(chosen['wrench_clearance_projection_mm'])
        results.append(dict(key=key,part=n,kind='tap',metric=a['metric'],through=a['through'],nominal_pilot_mm=a['drill'],
            clear_pilot_gauge_overlap_mm3=round(reject,7),far_end_matches_type=bottom,
            front=f,back=r,front_short=limited,preferred=choice))
        print(key,a['metric'],a['through'],'front',f['accessible'],f['wrench_clearance_projection_mm'],
              'back', (r['accessible'],r['wrench_clearance_projection_mm']) if r else '-',
              'choice',choice,'issue'if key in bad else '',flush=True)
    assert len(results)==42 and len(inserts)==4
    report=dict(scope='Isolated SolidCraft pilot parts. Front is the screw entry. Back only for through taps. Insert checks use a straight approach gauge and stepped bore. No installed assembly, heat tool, torque, shrinkage, chip pocket, fixture or cable model.',
        assumptions=dict(wrench_swept_radius_mm=WRENCH_RADIUS,tip_to_wrench_projection_mm=PROJECTION,
           minimum_wrench_clearance_mm=MARGIN,shank_envelope_diameter_mm=SHAFT,entry_probe_length_mm=85.,
           lead_pitches_through=4,lead_pitches_blind=1.25,pilot_probe_radius_relief_mm=.05,
           front_short='Thread only to screw engagement plus 1.25 pitches of lead when a full 4-pitch through pass touches material at the outlet.'),
        preferred_max_wrench_clearance_projection_mm=max(wrench),through_count=sum(1 for a in results if a['through']),
        sha256={q:digest(E/q) for q in ['leg-pilot.json','leg-tap.json']},counts=dict(Counter(v['metric']for v in records)),
        count=len(results),insert_count=len(inserts),sockets=inserts,prefer_back=reverse,short_lead_through=short,obstructions=bad,records=results)
    (E/'tap-access-leg.json').write_text(json.dumps(report,indent=1),encoding='utf8')
    print('prefer_back',reverse,'short through',short,'bad',bad,'wrench max',max(wrench),flush=True)
    assert not bad,bad
if __name__=='__main__':run()
