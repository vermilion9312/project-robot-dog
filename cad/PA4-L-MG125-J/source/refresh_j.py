"""Refresh the J mass ledger, all motion and load calculations and viewer.
--ensure is the viewer preflight; --mass reweighs changes in CAD/plate geometry.
Directly measured grams in the ledger are honored unless --mass is requested.
"""
import os,sys,json,hashlib,subprocess
from pathlib import Path
D=Path(__file__).resolve().parents[1]
S=D/'source';E=D/'evidence';stamp=E/'mass-torque-j.json'
os.environ.update(PYTHONUTF8='1',OPENBLAS_NUM_THREADS='1',RAYON_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_bytes())
def hashes(paths):return {Path(os.path.relpath(p,D)).as_posix().replace('../PA4-L-MG125-H/','../old/PA4-L-MG125-H/'):digest(p) for p in paths}
def run(n):
    p=S/(n+'.py')
    log=E/(p.stem+'.log')
    print(p.name,flush=True)
    with log.open('wb') as f:
        job=subprocess.run([sys.executable,'-B',str(p)],cwd=D,stdout=f,stderr=subprocess.STDOUT)
    if job.returncode:
        print(log.read_text(encoding='utf8',errors='replace')[-1600:],flush=True)
        raise RuntimeError('Check '+str(log))
def inputs():
    return hashes([E/n for n in ['leg-meta.json','frame-meta.json','leg-grams.json','left-grams.json','frame-grams.json','mass-method.json','leg.json','frame.json','routines.json','torque-paths.json']]+sorted((S/'torque').glob('*.py'))+[S/'member_check.py',S/'straight_check.py'])
def main():
    from mass_j import H
    sources=['leg-pilot-inspect.json','frame-pilot-inspect.json']
    geometry=[E/n for n in sources]+[S/'mass_j.py']+[H/n for n in sources+['leg-grams.json','left-grams.json','frame-grams.json','loads-mass.json','mass-method.json']]
    geom=hashes(geometry)
    old=read(stamp) if stamp.exists() else {}
    if '--mass' in sys.argv or geom!=old.get('geometry'):
        run('mass_j')
    load=inputs()
    if '--ensure' in sys.argv and load==old.get('inputs') and all((D/f).exists() and digest(D/f)==q for f,q in old.get('results',{}).items()):
        print('Mass and torque inputs match the verified J report.',flush=True)
        return
    for n in ['section_diff','torque/loads','torque/verify','straight_check','torque/robust_m','torque/spring_measure','torque/link_check','member_check']:run(n)
    result=[E/n for n in ['loads.json','loads-mass.json','loads-validation.json','straight-check.json','torque.csv','robust-m.json','link-loads.json','member-check.json']]+[D/'TORQUE.md',D/'Spring-Check.md',D/'Spring-Test.html']
    assert load==inputs() and hashes(geometry)==geom,'Input changed during calculation'
    w=read(E/'loads.json')['kg']
    for p in ['loads-validation.json','straight-check.json','link-loads.json']:assert abs(w-read(E/p)['kg'])<1e-8
    stamp.write_text(json.dumps(dict(kg=w,geometry=geom,inputs=load,results=hashes(result)),indent=2),'utf8')
    print('Updated mass and 34 motion results',w,flush=True)
    if '--html' in sys.argv:
        for args in (['--pack'],[]):subprocess.run([sys.executable,str(D/'viewer/assemble.py'),*args],check=True,cwd=D)
if __name__=='__main__':main()
