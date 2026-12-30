from leg import *
def create(m,n,k):
    m.c('document.inspect',measure=True)
    r=sc(m.cmds,'--save',D/(n+'.sc'))[-1]
    print(n,len(r['bodies']),[f for f in r['timeline'] if f.get('warning') or f.get('error')],set(x['name'] for x in r['bodies'])-m.meta.keys(),flush=True)
    dump('evidence/'+k+'.json',{x['name']:dict(box=x['bbox'],volume=x['volume_mm3'],closed=x['closed']) for x in r['bodies']})
    assert len(r['bodies'])==len(m.meta)
    subprocess.run(['solidcraft-cli','export-snapshot',str(D/(n+'.sc')),'--tolerance','.015','--out',str(D/(k+'.json'))],check=True)
if __name__=='__main__':
    if 'unit' in sys.argv:create(Machine().blanks(),'Module','unit')
    if 'frame' in sys.argv:
        from frame import Frame
        create(Frame().make(),'Chassis','frame')

