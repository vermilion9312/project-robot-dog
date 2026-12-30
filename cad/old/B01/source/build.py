from leg import *
import hashlib
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def build():
    m=Machine().assembly()
    print('Build',len(m.cmds),len(m.meta),flush=True)
    m.c('document.inspect',measure=True)
    dump('evidence/features.json',dict(commands=m.cmds))
    start=time.monotonic()
    r=sc(m.cmds,'--save',D/'B01.sc','--out',D/'B01.step')[-1]
    print('Saved',len(r['bodies']),len(r['timeline']),round(time.monotonic()-start,2),flush=True)
    assert all(not f.get('warning') and not f.get('error') for f in r['timeline']),[f for f in r['timeline'] if f.get('warning') or f.get('error')]
    assert all(f['wires_ok'] and not f['dof'] and f['status']=='solved' for f in r['sketches'])
    r2=sc([dict(command='document.inspect',params=dict(measure=True)),dict(command='joint.list',params={}),dict(command='motion.export',params=dict(study='Lift',samples=33))],'--in',D/'B01.sc')
    b={x['name']:dict(box=x['bbox'],volume=x['volume_mm3'],closed=x['closed']) for x in r2[0]['bodies']}
    assert b.keys()==m.meta.keys()
    assert all(attr['closed'] and attr['volume']>0 for attr in b.values())
    for item in r['bodies']:
        n=item['name']
        assert abs(b[n]['volume']-item['volume_mm3'])<.015,n
    for n,vol in m.known.items():assert abs(b[n]['volume']-vol)<.01,(n,b[n]['volume'],vol)
    joints=r2[1];assert len(joints['joints'])==6 and not any(joints[key] for key in ('floating','errors','conflicts'))
    pos=[{v['occurrence'].split(':')[0]:v['pose'] for v in f['positions']} for f in r2[2]['samples']]
    assert len(pos)==33 and len(pos[0])==6
    dump('evidence/geometry.json',b);dump('evidence/poses.json',pos);dump('evidence/joints.json',joints)
    dump('evidence/build.json',dict(bodies=len(b),solved_profiles=len(r['sketches']),features=len(r['timeline']),analytical_volumes=len(m.known),warnings=0,errors=0,closed=True,reopened=True,sc=digest(D/'B01.sc'),step=digest(D/'B01.step')))
    dump('evidence/fastening.json',dict(inserts=m.inserts,bolts=m.bolts))
    print('Reopen ok',len(pos),len(b),len(m.known),flush=True)
def import_step():
    x=sc([dict(command='document.inspect',params={'measure':True})],'--in',D/'B01.step','--fail-on-import-warnings')[0]
    b=x['bodies'];v=read('evidence/geometry.json')
    assert len(b)==len(v) and all(i['closed'] for i in b)
    e=max(abs(p-q) for p,q in zip(sorted(i['volume_mm3'] for i in b),sorted(i['volume'] for i in v.values())))
    assert e<.015
    dump('evidence/step-import.json',dict(imported=len(b),closed=sum(bool(i['closed']) for i in b),max_sorted_volume_difference_mm3=e))
def photo():
    cam=dict(target=[-26,-65,-58],yaw=-.42,pitch=.24,distance=445,fov=.68)
    subprocess.run(['solidcraft-cli','snapshot',str(D/'B01.sc'),'--width','960','--height','1050','--camera',json.dumps(cam),'--no-grid','--no-axes','--out',str(D/'Preview.png')],check=True)
def mesh():
    subprocess.run(['solidcraft-cli','export-snapshot',str(D/'B01.sc'),'--tolerance','.015','--out',str(D/'mesh.json')],check=True)
def gif():
    c=dict(target=[-26,-65,-58],yaw=-.42,pitch=.21,distance=445,fov=.68)
    m=sc([dict(command='motion.export_animation',params=dict(study='Lift',path=str(D/'Motion.gif'),camera=c,width=600,height=690,samples=49,fps=12,axes=False,grid=False))],'--in',D/'B01.sc')[0]
    print(m,flush=True);assert m['frames']==49
if __name__=='__main__':
    for action in sys.argv[1:] or ['build','photo','mesh','gif']:globals()[action]()
