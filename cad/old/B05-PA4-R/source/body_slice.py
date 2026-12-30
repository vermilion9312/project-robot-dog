"""Re-create Creality B05 plate estimates. Never transfers files to a printer."""
import hashlib,json,sys,subprocess,tempfile,os,time,datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1]) if len(sys.argv)>1 else root/'print'
out=root/'print/body'
out.mkdir(parents=True,exist_ok=True)
(out/'estimates').mkdir(exist_ok=True)
skill=Path.home()/'.codex'/'skills'/'mechanism-builder'/'scripts'/'slice_k1.py'
driver=root/'source'/'body_driver.py'
scratch=Path(tempfile.mkdtemp(prefix='B05-K1-batch-'))
def stamp(*x):print(datetime.datetime.now().isoformat(timespec='seconds'),*x,flush=True)
def run(p):
    t=time.monotonic()
    name=p['id']
    result=out/'estimates'/(name+'.json')
    path=src/p['file']
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest==p['sha256']
    if result.exists() and json.loads(result.read_text('utf8'))['sha256']==digest:return
    for k in range(2):
        tmp=scratch/(name+str(k))
        cmd=[sys.executable,'-B','-X','utf8',str(driver),str(skill),str(path),'--out',str(tmp),'--estimate']
        if p['manualSupport']:cmd.append('--support')
        stamp(name,'START',k)
        a=subprocess.run(cmd,encoding='utf8',errors='replace',capture_output=True)
        if not a.returncode:
            r=json.loads((tmp/'slice.json').read_text('utf8'))
            assert r['components']==p['quantity'] and r['sha256']==digest and r['support']==p['manualSupport'] and r['estimate_only']
            result.write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
            stamp(name,r['filament_g'],r['time'],'elapsed',round(time.monotonic()-t))
            return
        stamp(name,'FAILED',a.stdout[-310:],a.stderr[-350:])
    stamp(name,'NEEDS REVIEW')
if __name__=='__main__':
    stamp('scratch',scratch)
    c=json.loads((src/'catalog.json').read_text('utf8'))
    rows=[p for p in c['plates'] if p['material']=='Hyper PLA']
    with ThreadPoolExecutor(1) as pool:list(pool.map(run,sorted(rows,key=lambda p:-p['volume_mm3'])))
