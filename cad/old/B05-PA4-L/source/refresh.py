from pathlib import Path
import json,shutil,os,hashlib,sys,subprocess,time
os.chdir(Path(__file__).resolve().parents[1])
p=Path('print/body/estimates');p.mkdir(parents=True,exist_ok=True)
ref=Path('../B05-Make/print/body/estimates')
while not Path('print/catalog.json').is_file():time.sleep(3)
time.sleep(1)
cat=json.loads(Path('print/catalog.json').read_text('utf8'))
print(cat['revision'],len(cat['plates']),flush=True)
for plate in cat['plates']:
 f=ref/(plate['id']+'.json')
 h=hashlib.sha256((Path('print')/plate['file']).read_bytes()).hexdigest()
 assert h==plate['sha256']
 r=json.loads(f.read_text('utf8'))
 if h==r['sha256'] and bool(plate['manualSupport'])==r['support']:shutil.copyfile(f,p/f.name)
 else:print('updated',f.name,flush=True)
for file in ['body_slice.py','body_report.py','plan.py']:subprocess.run([sys.executable,'-B','-X','utf8','source/'+file],check=True)
