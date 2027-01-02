"""Installed EasyEDA Pro CLI adapter; persist responses for reproducibility."""
import json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).parent
EXE='C:/Program Files/easyeda-pro/easyeda-pro.exe'
def call(args, timeout=90):
    r=subprocess.run([EXE]+args,capture_output=True,timeout=timeout)
    raw=r.stdout.decode('utf-8','replace').strip()
    j=json.loads(raw)
    if not j.get('ok'): raise RuntimeError(json.dumps(j,ensure_ascii=False))
    return j
def invoke(code, label='invoke'):
    state=json.loads((ROOT/'session.json').read_text(encoding='utf-8'))
    path=ROOT/'automation'/f'{label}.js';path.parent.mkdir(exist_ok=True);path.write_text(code,encoding='utf-8')
    j=call(['invoke','--session',state['sessionId'],'--code-file',path.as_posix(),'--timeout','120000'],150)
    (ROOT/'automation'/f'{label}.result.json').write_text(json.dumps(j,ensure_ascii=False,indent=2),encoding='utf-8')
    return j['value']
if __name__=='__main__':
    if sys.argv[1]=='invoke':
        path=Path(sys.argv[2]); print(json.dumps(invoke(path.read_text(encoding='utf-8'),path.stem),ensure_ascii=True))
    else:
        print(json.dumps(call(sys.argv[1:]),ensure_ascii=True))
