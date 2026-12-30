"""Offline Creality Print estimates for the five selected exterior plates only.

Uses the installed mechanism-builder K1 Max settings and verifies each temporary
slicer output. All toolpaths are discarded. Re-slice with supports before printing.
"""
from pathlib import Path
import sys, os, tempfile, json, hashlib, importlib.util, re
from types import SimpleNamespace
from cad import D, OUT, read, dump
sys.dont_write_bytecode = True
TOOLS = Path.home()/'.codex'/'skills'/'mechanism-builder'/'scripts'
sys.path.insert(0,str(TOOLS))
import slice_k1 as tool
spec=importlib.util.spec_from_file_location('copy_driver',D.parent/'B05-PA4-L/source/body_driver.py')
helper=importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)
tool.os=helper.CopyFiles()
EXE,=(Path(os.environ['ProgramFiles'])/'Creality').glob('Creality Print 7*/CrealityPrint.exe')
TARGET=D/'print/Light'
PRESET=TARGET/'PA4-L-HTD-S-Light.json'
BASE=D/'print/C'
CODES=['PA4L-C%02d'%i for i in (6,4,7,5,9)]
OPTIONS=dict(wall_loops='2', top_shell_layers='3', bottom_shell_layers='3',
             top_shell_thickness='0.6',bottom_shell_thickness='0.6',
             sparse_infill_density='8%',enable_support='0')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):
    p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
def profiles(work):
    opts=SimpleNamespace(walls=2,infill=8,support=False)
    tool.profile_files(EXE,work,opts)
    p=work/'process.json'
    v=read(p)
    v.update(OPTIONS)
    v.update(name=PRESET.stem,print_settings_id=PRESET.stem,filename_format='{input_filename_base}.gcode')
    v['from']='User'
    v.pop('setting_id',None)
    write(p,v)
    return v
def estimate(row):
    plate=BASE/row['file']
    assert row['id'] in CODES and sha(plate)==row['sha256']
    with tempfile.TemporaryDirectory(prefix='HTD-light-') as d:
        w=Path(d)
        assert profiles(w)==read(PRESET)
        result=tool.plate(plate,w/'plate.stl')
        assert result['components']==row['quantity']
        g=tool.run_cli(EXE,w)
        result.update(tool.measure(g,result['bounds_mm']))
        with g.open('rb') as f:
            f.seek(-min(g.stat().st_size,140000),2)
            tail=f.read().decode('utf8','replace')
        used=dict(re.findall(r'^; (\w+) = ([^\r\n]+)',tail,re.MULTILINE))
        actual={k:used.get(k) for k in OPTIONS}
        assert all(actual[k] is not None and float(v.rstrip('%'))==float(actual[k].rstrip('%')) for k,v in OPTIONS.items()),actual
        result.update(id=row['id'],parts=[r['id'] for r in row['items']],material=row['material'],
                      volume_mm3=row['volume_mm3'],verified_settings=actual,estimate_only=True,support=False,
                      preset_sha256=sha(PRESET))
        write(OUT/('light-'+row['id']+'.json'),result)
        print('done',row['id'],result['filament_g'],result['time'],flush=True)
        return result
def main():
    TARGET.mkdir(parents=True,exist_ok=True)
    rows={p['id']:p for p in read(BASE/'catalog.json')['plates']}
    with tempfile.TemporaryDirectory(prefix='HTD-settings-') as d:
        process=profiles(Path(d))
        write(PRESET,process)
    results={}
    for key in CODES:
        p=OUT/('light-'+key+'.json')
        if (p.exists() and read(p)['sha256']==sha(BASE/rows[key]['file'])
                and read(p).get('preset_sha256')==sha(PRESET) and '--fresh' not in sys.argv):
            results[key]=read(p)
            continue
        print('slice',key,flush=True)
        for retry in range(2):
            try:
                results[key]=estimate(rows[key])
                break
            except Exception as e:
                print('failed',key,e,flush=True)
                if retry: raise
    assert len(results)==5 and sum(len(r['parts']) for r in results.values())==12
    total=sum(r['filament_g']for r in results.values())
    vol=sum(r['volume_mm3']for r in results.values())
    write(OUT/'light-slice.json',dict(plates=results,total_g=round(total,3),volume_mm3=vol,
        g_per_mm3=total/vol,printer=tool.PRINTER,material=tool.FILAMENT,process=tool.PROCESS,
        support=False,estimate_only=True,settings=OPTIONS, preset=PRESET.relative_to(D).as_posix(),
        preset_sha256=sha(PRESET),program_folder=EXE.parent.name, tool_sha256=sha(TOOLS/'slice_k1.py'),
        note='Offline estimate only. Re-slice the unchanged plates with reviewed supports before printing.'))
    print('net grams',total,flush=True)
if __name__=='__main__':main()

