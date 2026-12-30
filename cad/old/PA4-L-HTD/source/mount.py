"""Check the FR assembly and its mounting in the original PA4-L chassis."""
from check import *
def chassis():
    target=D.parent/'B05-PA4-L'
    src=target/'frame.json'
    bounds=read(target/'evidence/frame.json')
    bb=np.array([[-50,-190,-250],[245,44,90]])
    desired={n for n,x in bounds.items() if (np.array(x['box']['min'])<bb[1]).all() and (np.array(x['box']['max'])>bb[0]).all()}
    out={}
    for k,p,f in snapshot(src):
        if k not in desired:continue
        out[k]=make(p-[124,-18,0],f)
        if len(out)==len(desired):break
    assert out.keys()==desired
    return out,digest(src)
def check_mount(M,U,usig,angles):
    frame,sig=chassis()
    blocks=partitions(U,M);F=pack(frame,list(frame));S=Scan()
    for i,a in enumerate(angles):
        S.i=i
        print('chassis',i,'/',len(angles),S.tests,flush=True)
        for b,rel in fk(a).items():
            S.scan('mount','frame',b,F,blocks[b],frame,U,mat(rel))
    result=dict(source_sha256=sig,at=[124,-18,0],frame_parts=len(frame),snapshot_sha256=usig,angles_deg=angles,**S.results())
    dump('evidence/mount.json',result)
    for row in result['unique_hits']:print('MAX',row['a'],row['b'],round(row['max_mm3'],6),row['frames'][:3])
if __name__=='__main__':
    M=Machine().blanks()
    U,sig=bodies('unit',M.meta)
    orders=read('evidence/collision.json')['angles_deg'] if 'quick' not in sys.argv else [sample(0),sample(16),[-6,0,0],[6,0,0]]
    check_mount(M,U,sig,orders)

