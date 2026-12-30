"""Engineering verification of insert fit, inner sleeves and data on one FR module."""
from leg import *
import csv,hashlib
def audit(p):
    data=read('evidence/'+p+'.json')
    M=Machine().blanks()
    pairs={frozenset([x['part'],x['id']]):x for x in M.inserts}
    for c in ['A','B']:
        for i in range(1,3):pairs[frozenset([c+'_Thin'+str(i),'B_'+c+'Axle'])]=c
    issues=[]; numerical=[]
    for row in data['unique_hits']:
        a,b=row['a'],row['b'];k=frozenset([a,b]);v=row['max_mm3']
        if k in pairs and v<.001:
            detail=pairs[k]
            if isinstance(detail,dict):
                # The same center and axis feed the hole and post-installed brass envelope.
                # Check center alignment at the mounting land from the actual CAD command stream.
                d=detail['id']
                def seek(r):
                    for cmd in M.cmds:
                        if cmd['command']!='solid.cylinder':continue
                        x=cmd['params']
                        if x.get('targets')==[detail['part']] and abs(x['radius']-r)<1e-7:
                            c=x['base'];axis=x['axis']
                            if d in M.rotated: c=[c[0],-c[2],c[1]];axis={'X':'X','Y':'Z','Z':'Y'}[axis]
                            i='XYZ'.index(axis)
                            if abs(detail['s'][i])==1 and max(abs(t-h) for j,(t,h) in enumerate(zip(detail['p'],c)) if j!=i)<1e-6:
                                if min(c[i],c[i]+x['height'])-.001<=detail['p'][i]<=max(c[i],c[i]+x['height'])+.001:return True
                    return False
                small=d[3:].startswith(('Disc','Seat'))
                assert seek(1.6 if small else 2.), d
                note='pilot and installed core, 0.01 mm radial allowance'
            else:note='coaxial M3 shank envelope 2.98 in 3.00 mm shim'
            numerical.append(dict(a=a,b=b,mm3=v,reason=note))
        else:issues.append(row)
    print(p,len(data['angles_deg']),len(numerical),len(issues),flush=True)
    for issue in issues:print(issue['a'],issue['b'],issue['max_mm3'],issue['frames'][:2])
    return dict(samples=len(data['angles_deg']),tests=data['boolean_tests'],coaxial_tessellation=numerical,remaining=issues,spring_envelopes=data.get('spring_envelopes'))
def report():
    mesh=OUT/'mesh.json'
    ms=hashlib.sha256(mesh.read_bytes()).hexdigest()
    M=Machine().blanks()
    v=read('evidence/unit.json')
    printed={n:round(x['volume']/1000,3) for n,x in v.items() if M.meta[n]['category']=='print'}
    bounds=[np.array([x['box'][s]for x in v.values()]) for s in ['min','max']]
    sizes=bounds[1].max(axis=0)-bounds[0].min(axis=0)
    total=dict(mesh_sha256=ms,part_volumes_cm3=printed,print_volume_cm3=round(sum(printed.values()),2),unloaded_dimensions_mm=sizes.round(2).tolist(),numerical_limit_mm3=.001)
    for k in ['collision','mount']:
        assert read('evidence/'+k+'.json')['snapshot_sha256']==ms
        total[k]=audit(k)
    print(total['print_volume_cm3'],total['unloaded_dimensions_mm'])
    dump('evidence/audit.json',total)
    assert not total['mount']['remaining'] and not total['collision']['remaining']
if __name__=='__main__':report()
