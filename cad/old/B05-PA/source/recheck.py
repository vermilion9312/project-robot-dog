from collisions import *
m,u,sig=loadUnit()
for name in ['trim','collisions']:
    p='evidence/'+name+'.json'
    r=read(p)
    assert sig==r['unit_snapshot_sha256']==r['local']['snapshot_sha256']
    assert digest(D/'frame.json')==r['frame_snapshot_sha256']
    q=qualify(u,m,r['local'],'Module')
    r['local']=q
    z=r['global_checks']
    r['clear']=q['clear'] and z['clear']
    r['unresolved']=q['unresolved']+z['unresolved']
    print(name,r['sample_count'],r['clear'],str(r['unresolved'])[:320])
    if name=='collisions':dump('evidence/collisions-leg.json',q)
    dump(p,r)
    if name=='collisions':write_report(r)
