"""Exercise the actual support-arm B-rep and five insert pockets, including coupon end points."""
import leg
from leg import *
def inspect(m,part):
    m.c('document.inspect',measure=True)
    v=sc(m.cmds)[-1];b=next(x for x in v['bodies'] if x['name']==part)
    assert b['closed'] and all(not f.get('warning') and not f.get('error') for f in v['timeline'])
    assert all(f['wires_ok'] and not f['dof'] and f['status']=='solved' for f in v['sketches'])
    return b['volume_mm3']
def main():
    info=[];geo=read('evidence/geometry.json')
    for d in [15.98,16.08,16.18]:
        leg.BORE=d;m=Machine();m.rollarm(False)
        n='P04_Idler'
        diff=inspect(m,n)-geo[n]['volume']
        predicted=5*pi*(16.08**2-d**2)/4
        assert abs(predicted-diff)<.01,(predicted,diff)
        info.append(dict(part=n,bearing_d=d,change=diff,analytic=predicted))
        print(n,d,diff,flush=True)
    leg.BORE=16.08
    for d in [3.9,4.,4.1]:
        m=Machine();m.basket(R);n='P01_Dock'
        cuts=[c['params'] for c in m.cmds if c['command']=='solid.cylinder' and c['params']['radius']==2 and c['params']['operation']=='cut']
        assert len(cuts)==5
        for c in cuts:c['radius']=d/2
        diff=inspect(m,n)-geo[n]['volume']
        predicted=5*7.2*pi*(4**2-d**2)/4
        assert abs(predicted-diff)<.01,(predicted,diff)
        info.append(dict(part=n,seat_d=d,change=diff,analytic=predicted))
        print(n,d,diff,flush=True)
    dump('evidence/variants.json',info)
if __name__=='__main__':main()
