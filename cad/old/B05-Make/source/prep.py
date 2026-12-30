from pathlib import Path
import json,csv,os,hashlib,shutil,zipfile
D=Path(__file__).resolve().parents[1];os.chdir(D)
def cp(f,to=None):
 p=Path(to or f);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(Path('../B05')/f,p)
def edit(p,pairs):
 p=Path(p);s=p.read_text('utf8')
 for a,b in pairs:s=s.replace(a,b)
 p.write_text(s,'utf8')
for f in ['Assembly.md','BOM.csv','Load.md','PCB.md','Hero.png','Detail.png','Electronics.png','evidence/loadcase.json','evidence/track.csv','evidence/electronics-pnp.json','evidence/bolts.csv','evidence/inserts.csv','source/loadcase.py','source/requirements.txt','hardware/Stack.svg','hardware/Routing.svg','hardware/Neutral.svg','hardware/Sleeve.step','hardware/Collar.step','hardware/Mini.step']:
 cp(f)
cp('Start.html','Robot.html')
edit('Assembly.md',[('Start.html','Robot.html'),('../B04/print/','print/gauges/')])
edit('PCB.md',[('Start.html','Robot.html')])
edit('Load.md',[('[계산 코드](source/loadcase.py)','B05 원본의 계산 코드')])
Path('source/loadcase.py').unlink(missing_ok=True)
trials=[]
for folder,desc in [('01-G01-05','MG996R · 혼 · 625ZZ · 인서트'),('02-G06','저널 · 로커 · 623ZZ'),('03-J01','109 mm 연결봉 정렬 지그')]:
 p=Path('print/trial')/folder
 path,=p.glob('*.gcode')
 target=p/('B05_'+folder+'_K1Max_04_HyperPLA_HT.gcode')
 if path!=target:path.rename(target)
 x=json.loads((p/'check.json').read_text());y=json.loads((p/'slice.json').read_text());z=json.loads((p/'layer-review.json').read_text())
 assert x['sha256']==hashlib.sha256(target.read_bytes()).hexdigest()==y['gcode_sha256']==z['gcode_sha256']
 assert x['status']=='file_checks_passed' and z['status']=='sampled_layers_match' and x['nozzle_C']==220 and x['bed_C']==50
 assert not y['estimate_only']
 trials.append(dict(folder=folder,desc=desc,gcode=target.as_posix(),**x))
(p.parent/'manifest.json').write_text(json.dumps(trials,ensure_ascii=False,indent=2),'utf8')
for n in ['jig','g06']:(Path('print/gauges')/n/'slice.json').unlink(missing_ok=True)
cp('print/README.md')
q=Path('print/README.md')
s=q.read_text('utf8').split('## 재생성')[0].replace('../../B04/print/','gauges/').replace('공통 시편은 이전 개정의','공통 시편은 B05 조립에 쓰는')
i=s.index('4. TPU 판');j=s.index('## 출력판',i)
s=s[:i]+'''4. [맞춤 시편 기록장](gauges/fit/guide.html)에서 먼저 실물 일치 여부를 기록한다. [슬라이싱 결과](body/README.md)의 시간과 재료량은 추정치다. 본체용 3MF는 형상과 배치를 담고 있다. 자동 지지재, 브림과 노즐 경로를 확인한 뒤 Creality Print에서 본체 G-code를 내보낸다. 프린터로 파일을 보내거나 기기를 가동한 이력은 없다.
5. 아래 시험용 G-code 3개만 기본 K1 Max · 0.4 mm · 1.75 mm Hyper PLA · High Temp Plate 설정으로 제공한다. 220 °C와 50 °C, 0.2 mm, 벽 4줄, 상하 각 5층, 채움 20%다. 노즐, 판, 재료, 시작 매크로가 다르면 G-code를 재사용하지 않는다. 완전히 식혀 한 번에 하나씩 맞춰 보고, 갈라짐·억지 끼움·흔들림·전선 눌림이 있으면 본체 출력을 보류한다.

'''+'\n'.join('- ['+v['folder']+' '+v['desc']+']('+v['gcode'][6:]+') · [단면 검토](trial/'+v['folder']+'/layers.png) · [검사](trial/'+v['folder']+'/check.json)' for v in trials)+'\n\n'+s[j:]
q.write_text(s,'utf8')
guide=Path('print/gauges/fit/guide.html')
shutil.copyfile('../B04/print/fit/guide.html',guide)
edit(guide,[('B04','B05'),('B05-FIT.','B04-FIT.'),('../trial-B05-K1MAX-0.4-HyperPLA-HighTemp/','../../trial/01-G01-05/'),('K1MAX_HYPER_FIT.gcode',Path(trials[0]['gcode']).name),('B03에서 사용한 공통 시편입니다.','B05에서 재사용하는 공통 시편입니다. 원본 시험판의 이름 B04-FIT는 유지했습니다.')])
for k,g in [(1,'g06'),(2,'jig')]:
 target=Path(trials[k]['gcode'])
 edit(guide,[(f'<div class="filelist"><a href="../{g}/',f'<div class="filelist"><a href="../../trial/{target.parent.name}/{target.name}" download>{target.parent.name} G-code</a><a href="../{g}/')])
print("3 prints verified",sum(v['through_regions'] for v in trials))

