"""Recombine the two SolidCraft feature histories and the existing B05 joint layout.
No B-rep or display caches are copied. Load the new feature list with the SolidCraft CLI to verify it.
Used only for low-memory builds of this specific revision."""
from cad import *
from zipfile import ZipFile,ZIP_DEFLATED
import re,hashlib
def design(p):
    with ZipFile(p) as z:return json.loads(z.read('document.json'))
def join():
    src=design(D.parent/'B05'/'B05.sc');l=design(D/'Module.sc');f=design(OUT/'deck.sc' if '--deck' in sys.argv else D/'Chassis.sc')
    assert src['format']==l['format']==f['format']=='solidcraft/102'
    names=set(read('evidence/unit.json'))
    def maps(x,string):
        if isinstance(x,dict):return {k:maps(v,string) for k,v in x.items()}
        if isinstance(x,list):return [maps(y,string) for y in x]
        return string(x) if isinstance(x,str) else x
    leg=maps(l['features'],lambda s: 'FR_'+s if s in names else s)
    def shifted(features,base):
        def sub(x):
            match=re.fullmatch('d([0-9]+)',x)
            if match:return 'd'+str(base+int(match[1]))
            return re.sub('F([0-9]+):',lambda m:'F'+str(base+int(m[1]))+':',x)
        q=maps(features,sub)
        for t in q:
            if 'id' in t:t['id']+=base
            if isinstance(t.get('sketch'),int):t['sketch']+=base
            if t.get('sections'):
                for z in t['sections']:z['sketch']+=base
        return q
    from build import assembly
    import copy
    model=assembly().meta
    place=copy.deepcopy([v for v in src['features'] if v['name'] in ['Starboard_fore','Starboard_aft','Port_pair']])
    assert len(place)==3
    place[0]['translate']=['140','0','0']
    place[1]['translate'][0]='-244'
    from build import hinges
    test=CAD();hinges(test)
    pins={d['params']['name']:d['params'] for d in test.cmds if d['command']=='joint.create'}
    for joint in src['assembly']['joints']:
        for side in ('a','b'):
            joint[side]['snap']['point']=pins[joint['name']][side]['point']
    order=sorted(names)
    ids=lambda k:[k+'_'+x for x in order]
    place[0]['bodies']=ids('FR')
    place[1]['bodies']=ids('FR')
    place[1]['copy_frames']=[place[1]['copy_frames'][0]]*len(order)
    place[1]['requested_body_names']=place[1]['body_names']=ids('RR')
    place[2]['bodies']=ids('FR')+ids('RR')
    place[2]['requested_body_names']=place[2]['body_names']=ids('FL')+ids('RL')
    template=next(v for v in src['features'] if v['type']=='body_transfer')
    colors=src['appearances']['bodies']
    palette={tuple(v['color']):v for v in colors.values()}
    newcolors={}
    comp={v['name']:v['id'] for v in src['components']}
    assign=[]
    for i,(n,obj) in enumerate(model.items(),1):
        gid=comp[obj['group']]
        assign.append(dict(template,id=7200+i,bodies=[n],name='BodyTransfer'+str(i),component=gid,to=gid))
        rgb=tuple(bytes.fromhex(obj['color'].strip('#')))
        newcolors[n]=palette.get(rgb,dict(next(iter(palette.values())),color=list(rgb)))
    src['appearances']['bodies']=newcolors
    assert len(assign)==len(model)
    # All transfers originate at the root with an identical transform. Move
    # each set into its owner together, retaining the existing joint ids.
    grouped={}
    for transfer in assign:
        compid=transfer['component']
        if compid not in grouped:grouped[compid]=dict(transfer,bodies=[])
        grouped[compid]['bodies'].extend(transfer['bodies'])
    assign=list(grouped.values())
    assert len(assign)==29 and sum(len(x['bodies']) for x in assign)==len(model)
    src['features']=leg+shifted(f['features'],3200)+place+assign
    for v in src['features']:v.pop('edge_names',None)
    src['params']=l['params']+shifted(f['params'],3200)
    src['next_id']=max(t['id'] for t in src['features'])+1
    from kin import LIMITS
    paths=read('evidence/torque-paths.json')
    drives={}
    for j in src['assembly']['joints']:
        suffix=j['name'].split('_')[-1]
        if suffix not in ('HAA','HFE','KFE'):continue
        i=('HAA','HFE','KFE').index(suffix)
        j['limits']=[[radians(v) for v in LIMITS[i]]]
        drives[j['id']]=(j['name'][:2],i)
    assert len(drives)==12
    for kind in ('sit','walk'):
        frames=paths[kind]
        controls=[dict(index=0,joint=j,points=[[float(i),radians(f['q'][loc][axis])] for i,f in enumerate(frames)]) for j,(loc,axis) in drives.items()]
        src['assembly']['studies'].append(dict(id=src['next_id'],name=kind.title(),steps=len(frames)-1,keys=controls))
        src['next_id']+=1
    src['name']='B05-PA4-S'
    assert len(src['features'])==len({t['id'] for t in src['features']})
    p=D/'evidence'/'assembly-draft.sc'
    with ZipFile(p,'w',compression=ZIP_DEFLATED) as z:
        z.writestr('document.json',json.dumps(src,ensure_ascii=False,separators=(',',':')))
        z.writestr('container.json','{"format":"solidcraft-container/1"}')
    return p
if __name__=='__main__':print(join())

