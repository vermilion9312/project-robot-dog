"""Fast native check of a selected subset of assembly solids by name."""
from build import Assembly
from pose import *
import re
def subset(machine,names):
    out=[]; pending=[]
    for cmd in machine.cmds:
        op=cmd['command']; p=cmd['params']
        if op.startswith('sketch.'):
            pending.append(cmd);continue
        assert op.startswith('solid.')
        k=p.get('body_name') or p.get('body') or p['targets'][0]
        if k in names:out+=pending+[cmd]
        pending=[]
    assert not pending
    return out
def check(which):
    m=Assembly().geometry()
    names=[n for n in m.meta if re.fullmatch(which,n)]
    assert names,which
    print('probe',names,flush=True)
    commands=subset(m,names)+[dict(command='document.inspect',params=dict(measure=True))]
    j=sc(commands,'--save',OUT/'test.sc')[-1]
    print('warnings and errors',[(i.get('name'),i.get('warning'),i.get('error')) for i in j['timeline'] if i.get('error') or i.get('warning')])
    print('results',[(i['name'],i['closed'],round(i['volume_mm3'],2))for i in j['bodies']])
    dump('evidence/probe-inspect.json',j)
    subprocess.run(['solidcraft-cli','export-snapshot',str(OUT/'test.sc'),'--tolerance','.028','--out',str(OUT/'test.json')],check=True)
if __name__=='__main__':check(sys.argv[1])
