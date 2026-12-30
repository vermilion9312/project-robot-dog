"""Preload path from below. P10 presses on the shoe while a fixture supports P01."""
from check import *
from cartridge_check import installed
from balancer import NAMES
def run():
    src=OUT/'mesh.json'
    fixed=['P01_Dock','P03_Drive','P04_Idler','P27_Guide','R_Stud']
    move=['P28_Shoe','P10_Saddle','P02_Cradle']
    p={n:make(v,f) for n,v,f in snapshot(src) if n in fixed+move}
    assert len(p)==len(fixed+move)
    report={'source':digest(src),'fixed':fixed,'moved':move,'hits':[],'travel_mm':[i/2 for i in range(24)],'tests':0}
    # The complete free spring volume includes all installed-length envelopes.
    for n in fixed:
        q=(installed(-11.5)^p[n]).volume()
        if q>1e-5:report['hits'].append(['coil',n,q])
    for dz in report['travel_mm']:
        for m in move:
            moving=p[m].translate((0,0,-dz))
            for n in fixed:
                a,b=bbox(moving),bbox(p[n])
                if np.any(a[3:]<=b[:3]+1e-6) or np.any(b[3:]<=a[:3]+1e-6):continue
                report['tests']+=1
                v=(moving^p[n]).volume()
                if v>1e-5:report['hits'].append([m,n,dz,v])
    print(report['tests'], report['hits'][:4],flush=True)
    dump('evidence/mount-spring.json',report)
    assert not report['hits']
if __name__=='__main__':run()

