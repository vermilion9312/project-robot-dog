"""Measure net PLA for the cartridge and a conventional comparison build."""
from light_slice import tool, EXE, sha, write, read, OUT, D, SimpleNamespace
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
def measure(src,name,walls,infill):
    target=OUT/(name+'.json')
    if target.exists() and read(target).get('sha256')==sha(src) and '--redo' not in sys.argv:return read(target)
    with TemporaryDirectory(prefix='HTDS-plate-') as tmp:
        w=Path(tmp)
        tool.profile_files(EXE,w,SimpleNamespace(walls=walls,infill=infill,support=False))
        report=tool.plate(src,w/'plate.stl')
        if name=='cartridge-net':
            p=read(w/'process.json')
            p['name']='PA4-L-HTD-S2 Roll 4W'
            p['print_settings_id']=p['name']
            p['from']='User'
            p.pop('setting_id',None)
            write(w/'process.json',p)
        g=tool.run_cli(EXE,w)
        report.update(tool.measure(g,report['bounds_mm']))
        report.update(walls=walls,infill=infill,top=5,bottom=5,support=False,estimate_only=True)
        write(target,report)
        print(name,report['filament_g'],report['time'],flush=True)
        if name=='cartridge-net':
            write(D/'print/R/Roll-4W.json',p)
        return report
if __name__=='__main__':
    if '--stock' in sys.argv:
        out={}
        for i in [6,4,5,7,9]:
            code='PA4L-C%02d'%i
            out[code]=measure(D/'print/C/plates'/(code+'.stl'),'normal-'+code,3,20)
        write(OUT/'normal-slice.json',dict(plates=out,total_g=round(sum(t['filament_g'] for t in out.values()),3)))
    else:
        out=measure(D/'print/R/plates/R-01.3mf','cartridge-net',4,35)
        assert out['components']==7
        print('S2 R-01 verified',out['filament_g'],flush=True)
