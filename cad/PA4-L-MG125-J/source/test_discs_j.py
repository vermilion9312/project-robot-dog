"""Check J output gear pockets against SolidCraft pilot and assembly snapshots."""
import json, math
import numpy as np
from tap_access_leg import E, probe, check_intersect, digest, bodies, CachedMesh
from pose import A,B,H0,K0,P,fk125,move,pt
from shapely.geometry import LineString,Point

def run():
    bolts={b['id']:b for b in json.loads((E/'leg-fasteners.json').read_bytes())['bolts']}
    taps={a['key']:a for a in json.loads((E/'leg-tap.json').read_bytes())}
    targets=[a for key,a in taps.items() if 'Disc' in key]
    neighbors={'HPivot':(16,'P14_Hub'),'KPivot':(16,'P15_Crank'),
               'UAxle':(16,'P08_Link109'),'LAxle':(14,'P08_Link109'),'Toe':(8,'P19_Sole')}
    gears={'G_HSector','G_KSector'}
    names=gears|{'B_'+a['key'] for a in targets}|{
        'P05_Thigh','P14_Hub','P15_Crank','P20_HCover','P21_KCover','P17_Cowl'}
    for key,(_,part) in neighbors.items():
        names.update(['B_'+key,part,taps[key]['part']])
    def mesh(path,target):
        return {b['name']:CachedMesh(b,path).real() for b in bodies(E/path) if b['name'] in target}
    pilot=mesh('leg-pilot.json',gears)
    post=mesh('leg.json',names)
    assert len(targets)==8 and set(post)==names
    rows=[]
    for a in targets:
        key=a['key'];h=key[0]=='H'
        gear=a['part'];bolt='B_'+key;meta=bolts[bolt]
        plate='P05_Thigh' if h else 'P15_Crank'
        cover='P20_HCover' if h else 'P21_KCover'
        plates=[plate]+(['P14_Hub'] if h else [])
        p=np.array(a['p'],float);d=np.array(a['s'],float);ctr=H0 if h else K0
        assert a['metric']=='M3' and a['kind']=='tap' and a['drill']==2.5
        assert np.allclose(d,[0,1,0]) and meta['length']==(20 if h else 14)
        assert np.allclose(p,meta['top']+d*(meta['head_height']+a['grip']),rtol=0,atol=1e-6)
        x,z=p[[0,2]]-ctr
        angle=(0 if h else 30)+90*(int(key[-1])-1)
        r=math.hypot(x,z)
        assert abs(r-8.2)<1e-6 and abs(math.remainder(math.degrees(math.atan2(z,x))-angle,360))<1e-6
        seat=-a['grip'];end=a['depth']
        def cyl(i,j,R):return probe(p,d,i,j,R)
        def stock(part,i,j,R0,R1):
            ring=cyl(i,j,R1)-cyl(i-.01,j+.01,R0)
            return abs(ring.volume()-check_intersect(part,ring))
        # Material must surround the entire bore on both versions, and the
        # head needs a complete annular bearing pad for the whole clamp path.
        errors=dict(pilot=check_intersect(pilot[gear],cyl(.02,end-.02,1.20)),
            pilot_stock=stock(pilot[gear],.02,end-.02,1.30,3.05),
            assembly=check_intersect(post[gear],cyl(.02,end-.02,1.48)),
            assembly_stock=stock(post[gear],.02,end-.02,1.57,3.05),
            head_envelope=check_intersect(post[plate],cyl(seat-1.65,seat-.015,3.15)),
            seat=stock(post[plate],seat+.02,seat+(2.38 if h else 5.98),1.76,2.85),
            shank=sum(check_intersect(post[k],cyl(seat+.02,-.02,1.65)) for k in plates),
            screw=sum(check_intersect(post[k],post[bolt]) for k in [*plates,cover,gear]))
        if h:errors['hub_stock']=stock(post['P14_Hub'],-10.08,-.02,1.76,2.85)
        gap=post[bolt].min_gap(post[cover],10.)
        assert max(errors.values())<.001 and gap>.30,(key,errors,gap)
        rows.append(dict(site=key,phase_deg=angle,XZ_mm=p[[0,2]].tolist(),grip_mm=a['grip'],
            engagement_mm=a['engagement'],tip_reserve_mm=round(end-a['penetration'],5),
            cover_gap_mm=round(gap,5),gauge_error_mm3={k:round(v,8) for k,v in errors.items()}))
        print(rows[-1],flush=True)
    adjacent=[]
    for key,(length,part) in neighbors.items():
        a=taps[key];screw=post['B_'+key];b=bolts['B_'+key]
        assert length==a['length']==b['length'] and a['engagement']>=5
        assert np.allclose(a['p'],np.array(b['top'])+np.array(b['axis'])*(b['head_height']+a['grip']))
        err=sum(check_intersect(screw,post[n]) for n in (part,a['part']))
        gap=screw.min_gap(post[part],10.)
        assert err<.001 and (key=='Toe' or gap>.30),(key,err,gap)
        adjacent.append(dict(site=key,length_mm=length,engagement_mm=a['engagement'],
                             adjacent=part,gap_mm=round(gap,5),overlap_mm3=round(err,8)))
    # Bound the larger K hub by its full circular sweep at every crank angle.
    axis=np.array([43.,-96.6,0.]);direction=np.array([0.,-1.,0.])
    cowl=probe(axis,direction,0,8,13.).min_gap(post['P17_Cowl'],5.)
    # Check the K cap against the full eccentric post over the cap thickness.
    center=np.array([43.,-104.6,17.])
    boss=probe(center,direction,0,.8,5.1).min_gap(post['P21_KCover'],1.)
    assert cowl>.3 and boss>.3
    def rocker_gap(q):
        matrix=fk125((0,0,q))['Rocker']
        b,p=(move(matrix,pt(x))[[0,2]] for x in (B,P))
        c=Point(K0)
        return min(c.distance(Point(b))-4.9,c.distance(Point(p))-6.65,
                   c.distance(LineString([b,p]))-2.1,c.distance(Point(H0))-14.05,
                   *(c.distance(LineString([H0,x]))-3.5 for x in (b,p)))-13
    gaps=[rocker_gap(k) for k in np.linspace(-24,39.2,1265)]
    assert min(gaps)>.3
    report=dict(scope='FR representative leg. Assembled and pilot SolidCraft meshes. Radial gauge relief up to 0.06 mm and 0.02 mm end relief for polygonization. No physical fit or strength prediction.',
        sha256={f:digest(E/f) for f in ['leg.json','leg-pilot.json','leg-tap.json','leg-fasteners.json']},
        pcd_mm=16.4,nominal_bearing_web_mm=1.625,nominal_outer_web_mm=1.63,
        circular_K_hub_cowl_gap_mm=round(cowl,5),K_cover_post_gap_mm=round(boss,5),
        K_rocker_2D_min_mm=round(min(gaps),5),K_rocker_range_deg=[-24,39.2],sample_step_deg=.05,
        sites=rows,adjacent=adjacent)
    dest=E/'disc-check-j';dest.mkdir(exist_ok=True)
    (dest/'report.json').write_text(json.dumps(report,indent=1),encoding='utf8')
    print('K cowl, cap-post, rocker',cowl,boss,min(gaps),flush=True)

if __name__=='__main__':run()
