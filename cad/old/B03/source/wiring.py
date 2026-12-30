"""Nominal plug insertion and cover installation. Clearances are sampled CAD distances."""
from verify import *
def main():
    m=Machine().assembly()
    focus=[k for k,p in m.meta.items() if p['group'] in ['Base','Hip'] or k.startswith(('K_','H_'))]
    scene={k:obj(p,f) for k,p,f in meshdata() if k in focus}
    def gap(a,b,d=12):return round(scene[a].min_gap(scene[b],d),5)
    def check(tool,targets):
        t=bbox(tool)
        hits=[]
        for name in targets:
            b=scene[name];q=bbox(b)
            if (t[:3]<q[3:]-1e-6).all() and (t[3:]>q[:3]+1e-6).all():
                v=(tool^b).volume()
                if v>1e-7:hits.append((name,v))
        return hits
    routing={}
    for tag,x in [('H',19.5),('K',23.5)]:
        # Conservative rectangular swept volume. Rear plate and saddle are installed first.
        path=Manifold.cube((3,72,8)).translate((x-1.5,-109.1,28.8))
        old=[n for n in scene if m.meta[n]['group']=='Hip' and m.meta[n]['step']==3]
        routing[tag]=dict(exit_x=x,wire_outer_width=1.7,depth=5,plug=[3,8,14],
            cradle_gap=gap(tag+'_Lead','P02_Cradle'),rear_gap=gap(tag+'_Elbow','P02_Cradle'),
            shield_gap=gap(tag+'_Lead','P22_Liner'),plug_gap=gap(tag+'_Plug','P02_Cradle'),
            feed_intrusions=check(path,old),plug_sweep_cradle_gap=round(path.min_gap(scene['P02_Cradle'],5),5))
    cover=[n for n in scene if n.startswith(('P17','P22','P23','P24')) or 'Shield' in n]
    target=[n for n in scene if m.meta[n]['step'] in (3,4)]
    # Slide the two-piece cover horizontally before the bridge, arms and linkages go on.
    slide=[]
    for off in range(-60,1,2):
        hits=[]
        for n in cover:
            for k,v in check(scene[n].translate((0,off,0)),target):hits.append([n,k,v])
        slide.append(dict(offset=off,hits=hits))
    result=dict(cables=routing,slide=slide,
          wire_pair_gap=gap('H_Lead','K_Lead'),plug_pair_gap=gap('H_Plug','K_Plug'),
          P22_to_H_case=gap('P22_Liner','H_Servo'),P22_to_K_case=gap('P22_Liner','K_Servo'),
          upper_lip_allowance=.65,lower_tray_to_cradle=gap('P22_Liner','P02_Cradle'),
          clear=not any(x['hits'] for x in slide) and not any(q['feed_intrusions'] for q in routing.values()))
    dump('evidence/wiring.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='slide'},indent=1))
    print([x for x in slide if x['hits']][:2]);assert result['clear']
if __name__=='__main__':main()
