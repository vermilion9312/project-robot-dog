from pathlib import Path
import zipfile,hashlib,json,re
D=Path(__file__).resolve().parents[1]
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def data(k):return json.loads((D/'checks'/(k+'.json')).read_bytes())
m,=D.glob('*.3mf')
g,=D.glob('*.gcode')
a=data('verified')
assert a['status']=='file_checks_passed' and sha(m)==a['model_3mf']==data('project')['sha256']
assert sha(g)==a['sha256']==data('deposition')['sha256']
assert len(data('deposition')['parts'])==24 and data('deposition')['unmatched']==0
assert all(r['core_check']=={'model':0,'removable':0}for r in data('clearance').values() if 'core_check'in r)
for p in D.glob('*.md'):
 for l in re.findall(r'\]\((.*?)\)',p.read_text()):
    if not l.startswith('http'):assert (D/l.split('#')[0]).is_file()
files=[m,g]+list(D.glob('*.html'))+list(D.glob('*.md'))+list(D.glob('*.csv'))+list(D.glob('*.svg'))+[D/'views/Plate.png']+list((D/'views').glob('Layer-*.png'))+[D/'checks'/(name+'.json')for name in ('project','verified','deposition','clearance')]
manifest=D/'SHA256SUMS.txt'
manifest.write_text(''.join(f'{sha(f)}  {f.relative_to(D).as_posix()}\n'for f in sorted(files)),encoding='utf8')
files.append(manifest)
zipname=D.parent/'PA4-L-MG125-G-FR-One.zip'
with zipfile.ZipFile(zipname,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5)as z:
 for f in files:z.write(f,f.relative_to(D.parent).as_posix())
with zipfile.ZipFile(zipname)as z:
 assert z.testzip() is None and len(z.namelist())==len(files)
 for f in files:assert hashlib.sha256(z.read(f.relative_to(D.parent).as_posix())).hexdigest()==sha(f)
 print(zipname,zipname.stat().st_size,len(files),a['estimated_time'],a['filament_g'])
