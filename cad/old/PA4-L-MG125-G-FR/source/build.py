from platecore import *
E=ROOT.parent/'PA4-L-MG125-G'/'evidence'
FR={
 'FR01':('structure',(4,4,15),[1,2,3]),
 'FR02':('gear',(4,4,25),['RPinion','HPinion','KPinion','RSector','HSector','KSector']),
 'FR03':('structure',(3,3,10),[4,5,6,14,15]),
 'FR04':('link',(5,5,30),[7,8,16]),
 'FR05':('shell',(2,3,6),[9,11,12,13,17,20,21]),
 'FR06':('tpu',(3,4,15),[19])}
def export():
    meta=read(E/'leg-meta.json')
    keep={n for n,r in meta.items() if r.get('category')=='print'}
    assert len(keep)==25
    source=read(E/'native/cross-check.json')['sha256']
    for f in ('leg-meta.json','leg.json','leg-fasteners.json'):assert source[f]==sha(E/f),f
    meta['G_HSector']['axis']=['Y',1] # broad reinforcing web lies on the bed
    meshes={};rows={};notes={}
    hardware=read(E/'leg-fasteners.json')
    for n,v,f in chunks(E/'leg.json',keep):
        raw=tm.Trimesh(v,f,process=False)
        volume=abs(raw.volume)
        v,f=pilot_mesh(n,v,f,hardware)
        mesh,info=mesh_for(n,v,f,meta[n],ROOT)
        meshes[n]=mesh
        rows[n]=info
        if n in hardware['tapped'].values():
            extra=info['volume_mm3']-volume
            print('pilot',n,'added mm3',round(extra,4),flush=True)
            assert 27<extra<39
            notes[n]=dict(extra_mm3=extra)
        print(n,info['axis'],info['size_mm'],info['contact_mm2'],info['downward_mm2'],flush=True)
    assert len(notes)==2 and set(rows)==keep
    items={};done=set()
    for pid,(kind,preset,parts) in FR.items():
        ids=[next(n for n in keep if n.startswith('P%02d_'%i)) if isinstance(i,int) else 'G_'+i for i in parts]
        assert not done.intersection(ids)
        done.update(ids)
        boxes,=list(pack(ids,meshes))
        p,model=plate(ROOT,pid,boxes,meshes,rows)
        p.update(kind=kind,preset=preset,support=any(rows[i]['downward_mm2']>15 for i in ids))
        items[pid]=p
        print(pid,p['size_mm'],p['support'],flush=True)
    assert done==keep
    store(ROOT/'checks/parts.json',dict(source={f:source[f]for f in ('leg-meta.json','leg.json','leg-fasteners.json')},pilots=notes,parts=rows,plates=items))
if __name__=='__main__': export()
