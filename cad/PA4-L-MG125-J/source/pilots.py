"""Build genuine pre-tap receiving parts independently of the post-tap assembly envelopes."""
from full_native import *
import leg_sections_e as native
from build import Assembly
from hull import Hull
E=D/'evidence'
def machine(stem):
    if stem=='frame':return Hull(pilot_radius=1.25).geometry()
    m=Assembly();m.pilots=True
    return m.geometry()
def build(stem):
    m=machine(stem)
    a=[k for k,v in m.meta.items()if v['category']=='print']
    if stem=='leg':
        groups=[['P01_Dock','P02_Cradle','P03_Flank'],[k for k in a if k.startswith('G_')]]
    else: groups=[['F01_Front'],['F02_Rear'],['F03_Right','F04_Left','F07_Bow','F08_Stern','F19_Keel']]
    rest=[k for k in a if not any(k in group for group in groups)]
    groups.extend([rest[::2],rest[1::2]])
    path=E/(stem+'-pilot-parts')
    path.mkdir(exist_ok=True)
    native.F=path
    inspect={'bodies':[],'sketches':[],'timeline':[]}
    agg={'schema':1,'unit':'mm','design':stem+'-pilot','parameters':[],'bodies':[],'edits':[],'failures':[]}
    for i,ns in enumerate(groups):
        if '--head-only' in sys.argv:
            # Reuse the two large, unchanged floor jobs only after checking
            # their closed solids against the saved pilot master.
            assert stem=='frame'
            if i<2:
                old=read(E/'frame-pilot-inspect.json')['bodies']
                assert read(path/(str(i)+'.inspect'))['bodies']==[v for v in old if v['name'] in ns]
                prior=read(E/'frame-pilot-parts'/(str(i)+'.inspect'))
                assert all(b['closed'] for b in prior['bodies'])
            else:native.unit(m,i,ns)
        elif "--floor-only" not in sys.argv or i<2:native.unit(m,i,ns)
        v=design(path/(str(i)+'.sc'))
        if i==0:
            model=deepcopy(v);model['name']='MG125-J-'+stem+'-pilot'
            model['features']=[];model['params']=[];model['appearances']['bodies']={}
        f,params=geometry(v,{},i*3000)
        model['features'].extend(f);model['params'].extend(params)
        assert v['next_id']<3000
        model['appearances']['bodies'].update(v['appearances']['bodies'])
        model['next_id']=v['next_id']+i*3000
        rec=read(path/(str(i)+'.inspect'))
        for k in inspect:inspect[k].extend(rec[k])
        agg['bodies'].extend(read(path/(str(i)+'.json'))['bodies'])
    assert {b['name']for b in agg['bodies']}==set(a)
    assert len(set(p['name']for p in model['params']))==len(model['params'])
    write_native(D/(stem+'-pilot.sc'),model)
    for file,data in [('pilot',agg),('pilot-inspect',inspect)]:
        (E/(stem+'-'+file+'.json')).write_text(json.dumps(data,separators=(',',':')),encoding='utf8')
    print('Saved',stem,len(a),len(model['features']),flush=True)
if __name__=='__main__':
    for stem in sys.argv[1:]:
        if not stem.startswith("--"):build(stem)
