"""Log all STEP reader messages. Assert closed solid counts and recovered volumes."""
from cad import *
import re
def roundtrip():
    src=D/'B05-PA3.step'
    proc=subprocess.run(['solidcraft-cli','run','-','--in',str(src),'--results','--validation','off','--param-check','strict'],input=json.dumps({'commands':[dict(command='document.inspect',params=dict(measure=True))]}),capture_output=True,encoding='utf8')
    (OUT/'step-reader.txt').write_text(proc.stderr.replace(str(src),'B05-PA3.step'),'utf8')
    print('status',proc.returncode,len(proc.stderr.splitlines()),flush=True)
    if proc.returncode:raise RuntimeError(proc.stderr[-1000:])
    b=json.loads(proc.stdout)[0]['bodies']
    a=read('evidence/native.json')
    err=max(abs(p-q) for p,q in zip(sorted(i['volume_mm3'] for i in b),sorted(i['volume'] for i in a.values())))
    report=dict(bodies=len(b),closed=all(x['closed'] for x in b),volume_difference=err,warnings=len(proc.stderr.splitlines()),affected=sorted(set(re.findall(r"solid '([^']+)'",proc.stderr))))
    print(report,flush=True);dump('evidence/step-import.json',report)
    assert len(b)==len(a) and report['closed'] and err<.015
if __name__=='__main__':roundtrip()
