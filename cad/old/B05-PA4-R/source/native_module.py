from leg import *
m=Machine().blanks()
m.c('document.inspect',measure=True)
print('starting Module',time.ctime(),flush=True)
r=sc(m.cmds,'--save',D/'Module.sc')[-1]
print('Module',len(r['bodies']),[f for f in r['timeline'] if f.get('warning') or f.get('error')],set(x['name'] for x in r['bodies'])-m.meta.keys(),flush=True)
assert len(m.meta)==len(r['bodies'])
assert not any(f.get('warning') or f.get('error') for f in r['timeline'])
assert all(b['closed'] for b in r['bodies'])
dump('evidence/module-native.json',{x['name']:dict(box=x['bbox'],volume=x['volume_mm3'],closed=x['closed']) for x in r['bodies']})
