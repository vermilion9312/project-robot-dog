"""Measure net PLA for the cartridge and a conventional comparison build."""
from light_slice import tool, EXE, sha, write, read, OUT, D, SimpleNamespace
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,re
def measure(src,name,walls,infill):
    target=OUT/(name+'.json')
    if target.exists() and '--redo' not in sys.argv:
        old=read(target)
        if old.get('sha256')==sha(src) and (old.get('walls'),old.get('infill'))==(walls,infill):
            cfg=D/'print/R/Roll-4W.json'
            if name!='cartridge-net' or (cfg.exists() and old.get('preset_sha256')==sha(cfg) and old.get('revision')=='PA4-L-HTD-S3'):return old
    with TemporaryDirectory(prefix='HTDS-plate-') as tmp:
        w=Path(tmp)
        tool.profile_files(EXE,w,SimpleNamespace(walls=walls,infill=infill,support=False))
        report=tool.plate(src,w/'plate.stl')
        if name=='cartridge-net':
            p=read(w/'process.json')
            p['name']='PA4-L-HTD-S3 Roll 4W'
            p['filename_format']='{input_filename_base}.gcode'
            p['print_settings_id']=p['name']
            p['from']='User'
            p.pop('setting_id',None)
            write(w/'process.json',p)
        for attempt in range(3):
            try:
                g=tool.run_cli(EXE,w)
                break
            except ValueError as exc:
                if attempt>=2 or not str(exc).startswith(('CLI did not retain','Slicer exit code')):
                    print((w/'job.log').read_text('utf8',errors='replace')[-1250:],flush=True)
                    raise
                print('Retry plate after engine exit',attempt+1,exc,flush=True)
        report.update(tool.measure(g,report['bounds_mm']))
        report.update(walls=walls,infill=infill,top=5,bottom=5,support=False,estimate_only=True)
        if name=='cartridge-net':
            with g.open('rb') as f:
                f.seek(-min(g.stat().st_size,150000),2)
                text=f.read().decode('utf8','replace')
            used=dict(re.findall(r'^; (\w+) = ([^\r\n]+)',text,re.MULTILINE))
            keys=('wall_loops','sparse_infill_density','enable_support','top_shell_layers','bottom_shell_layers')
            actual={k:used.get(k) for k in keys}
            assert all(actual[k] is not None and float(p[k].rstrip('%'))==float(actual[k].rstrip('%')) for k in keys),actual
            write(D/'print/R/Roll-4W.json',p)
            report.update(revision='PA4-L-HTD-S3',verified_settings=actual,preset_sha256=sha(D/'print/R/Roll-4W.json'))
        write(target,report)
        print(name,report['filament_g'],report['time'],flush=True)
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
        print('S3 R-01 verified',out['filament_g'],flush=True)
