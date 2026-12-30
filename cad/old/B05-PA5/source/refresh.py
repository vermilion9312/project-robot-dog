"""Incremental native rebuild for a low-commit Windows host."""
from history import *
from reducer import *
from shutil import copyfile
def update():
    path=D/'Module.sc'
    a=design(path)
    m=Machine();base(m)
    m.c('document.inspect',measure=True)
    out=OUT/'mount.sc'
    report=sc(m.cmds,'--save',out)[-1]
    assert len(m.meta)==len(report['bodies']) and all(x['closed'] for x in report['bodies'])
    f=a['features']
    i=next(i+1 for i,v in enumerate(f) if v['name']=='Raised_R')
    j=next(i for i,v in enumerate(f) if v['name'].endswith('_P10_Saddle'))
    b=design(out)
    a['features']=f[:i]+shifted(b['features'],1300)+f[j:]
    for v in a['features']:v.pop('edge_names',None)
    a['next_id']=max(v['id'] for v in a['features'])+1
    dead={k for v in f[i:j] for k in v.get('param_names',[])}
    a['params']=[v for v in a['params'] if v['name'] not in dead]+shifted(b['params'],1300)
    a['name']='PA5 Right leg'
    trial=OUT/'updated.sc'
    with ZipFile(trial,'w',compression=ZIP_DEFLATED) as z:
        z.writestr('document.json',json.dumps(a,ensure_ascii=False,separators=(',',':')))
        z.writestr('container.json','{"format":"solidcraft-container/1"}')
    print('Mount complete',len(m.meta),'Timeline',len(a['features']),flush=True)
    result=sc([dict(command='document.inspect',params=dict(measure=True))],'--in',trial)[0]
    bad=[f for f in result['timeline'] if f.get('warning') or f.get('error')]
    print('Errors',str(bad)[:320],flush=True)
    assert not bad and all(f['wires_ok'] and not f['dof'] and f['status']=='solved' for f in result['sketches'])
    geo={x['name']:dict(box=x['bbox'],volume=x['volume_mm3'],closed=x['closed']) for x in result['bodies']}
    assert geo.keys()==Machine().blanks().meta.keys() and all(v['closed'] and v['volume']>0 for v in geo.values())
    print('Verified',len(geo),flush=True)
    dump('evidence/unit.json',geo);copyfile(trial,path)
    subprocess.run(['solidcraft-cli','export-snapshot',str(path),'--tolerance','.015','--out',str(D/'unit.json')],check=True)
if __name__=='__main__':update()
