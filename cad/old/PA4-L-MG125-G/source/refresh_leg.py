"""Update keyframes only if a path changed after exporting the stationary leg mesh."""
from full_native import *
def refresh():
    v=design(LEG)
    legtracks=read(D/'evidence/qFR.json')
    labels={'crawl':'LowCrawl','gaitCrawl':'Crawl','gaitTrot':'Trot','gaitPace':'Pace'}
    joints={j['id']:j['name'] for j in v['assembly']['joints']}
    changed=[]
    for key,seq in legtracks.items():
        assert seq==[f['FR'] for f in read(POSES)[key]]
        name=labels.get(key,key.title())
        section=next(t for t in v['assembly']['studies'] if t['name']==name)
        assert section['steps']==len(seq)-1
        for channel in section['keys']:
            a=AXES.index(joints[channel['joint']])
            vals=[[float(i),math.radians(q[a])] for i,q in enumerate(seq)]
            if not np.allclose(vals,channel['points'],rtol=0,atol=1e-12):changed.append((key,a))
            channel['points']=vals
    if changed:
        tmp=LEG.with_name('leg-curves.sc')
        write_native(tmp,v)
        tmp.replace(LEG)
    print('Updated right leg motion studies only:',changed)
if __name__=='__main__':refresh()
