"""Regenerate smaller SolidCraft sub-models, then combine native timelines."""
from leg import *
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib,copy,re
os.environ.setdefault("RAYON_NUM_THREADS","2")
def emit(x,names,part):
    cmds=[];prev=[]
    for z in x.cmds:
        p=z['params'];op=z['command']
        if op.startswith('sketch.'):prev.append(z);continue
        if op=='solid.move':
            ns=[n for n in p['bodies'] if n in names]
            if ns:cmds.append(dict(command=op,params=dict(p,bodies=ns,name='Turn_'+part)))
        elif (p.get('body_name') or p.get('body') or p['targets'][0]) in names:cmds+=prev+[z]
        prev=[]
    v=CAD()
    v.meta={n:x.meta[n] for n in names}; v.finish()
    cmds+=[z for z in v.cmds if z['command']=='appearance.assign' or part=='Skin']
    if part=='Skin':joints(v);cmds+=[z for z in v.cmds if z['command'] in ('joint.create','motion.study')]
    cmds.append(dict(command='document.inspect',params=dict(measure=True)))
    # Automatic feature labels include a global command index. Ignore these
    # suffixes in cache signatures so that edits to unrelated bodies are local.
    def stable(c):
        p=c['params']
        n=p.get('name','')
        n=re.sub(r'^([LS])\d+_',r'\1_',n)
        n=re.sub(r'(_c|_)\d+$',r'\1',n)
        return dict(c,params=dict(p,name=n))
    sig=hashlib.sha256(json.dumps(list(map(stable,cmds))).encode()).hexdigest()
    folder=OUT/'segments';folder.mkdir(exist_ok=True)
    root=folder/part
    record=root.with_suffix('.info')
    if record.exists() and json.loads(record.read_text())['sig']==sig:
        print('cached',part,flush=True);return json.loads(record.read_text())
    print('create',part,len(cmds),len(names),time.ctime(),flush=True)
    path=root.with_suffix('.sc')
    try: doc=sc(cmds,'--save',path)[-1]
    except Exception as e:
        a=re.search('step (\\d+)',str(e))
        if a:print(str(cmds[max(0,int(a[1])-5):int(a[1])])[-950:])
        raise
    issues=[p for p in doc['timeline'] if p.get('error') or p.get('warning')]
    if issues:print(str(issues)[:720],flush=True)
    assert not issues,issues[:1]
    bad=[f for f in doc['sketches'] if not f['wires_ok'] or f['dof'] or f['status']!='solved']
    assert not bad,str(bad[:1])[:350]
    b={x['name']:dict(box=x['bbox'],volume=x['volume_mm3'],closed=x['closed']) for x in doc['bodies']}
    assert b.keys()==set(names) and all(x['closed'] and x['volume']>0 for x in b.values())
    subprocess.run(['solidcraft-cli','export-snapshot',str(path),'--tolerance','.015','--out',str(root.with_suffix('.json'))],check=True)
    r=dict(sig=sig,bodies=b,sketches=len(doc['sketches']))
    record.write_text(json.dumps(r))
    return r

def prepare():
    x=Machine().blanks()
    sets=defaultdict(list)
    for n,m in x.meta.items():
        if n in x.axes:m['axis']=list(x.axes[n])
        cat=m['category']
        what='Skin' if cat=='print' else 'Motor' if cat in ['servo','horn','wire','oem'] else 'Insert' if cat=='insert' else 'Pin' if cat=='bolt' else 'Axle'
        sets[what].append(n)
    dump('evidence/meta.json',x.meta)
    dump('evidence/features.json',dict(commands=Machine().assembly().cmds))
    dump('evidence/hardware.json',dict(inserts=x.inserts,bolts=x.bolts))
    data={}
    for part in ('Skin','Motor','Pin','Insert','Axle'):
        data.update(emit(x,sets[part],part)['bodies'])
    dump('evidence/unit.json',data)
    with (OUT/'mesh.json').open('w',encoding='utf8') as o:
        o.write('{"bodies":[')
        comma=''
        for part in sets:
            t=(OUT/'segments'/(part+'.json')).read_text('utf8')
            t=t[t.index('[',t.index('"bodies"'))+1:]
            d=json.JSONDecoder();i=0
            while i<len(t):
                while t[i] in ' ,\t\r\n':i+=1
                if t[i]==']':break
                row,end=d.raw_decode(t,i);o.write(comma+t[i:end]);comma=',';i=end
        o.write(']}')
    print('Ready',len(data),flush=True)
if __name__=='__main__':prepare()

