from pose import *
import csv,hashlib
from zipfile import ZipFile,ZIP_DEFLATED
def bom():
 meta=read('evidence/meta.json')
 w=read('print/summary.json')
 rows=[['분류','명칭','규격 또는 위치','개수','부품 ID / 주의사항']]
 for item in w['parts']:
  rows.append(['출력',item['name'],item['plate']+' · '+item['material'],1,item['id']+' · %.3f g'%item['net_g']])
 for category,name,spec,count,note in [
 ('서보','TowerPro MG996R','6 V 위치제어형',3,'중립·회전 범위·외함 및 장착 귀 확인, 중앙 나사 포함'),
 ('혼','알루미늄 원판 혼','25T 가정 · Ø20 × 2.5 · PCD14 M3 4홀',3,'기어 장착면과 보스까지의 배면 이격 확인'),
 ('인서트','M3 관통형 황동','Ø4.6 × L5.7 · Ø4.0 × 7.2 포켓',38,'P01 바닥 고정용 4개 포함'),
 ('인서트','M2 관통형 황동','L4 · 권장 홀 Ø3.22 · 포켓 깊이 4.42',8,'H·K 각 4. 널링 외경은 홀보다 커야 함. CAD는 삽입 후 코어만 표현'),
 ('베어링','MR105ZZ','5×10×4',8,'H·K 각 2, A·B·U·L 각 1'),
 ('베어링','625ZZ','5×16×5',3,'R 전후, 무릎 N'),
 ('부싱','황동 또는 강','3×5×8',2,'H·K 내륜용'),
 ('부싱','황동 또는 강','3×5×4',3,'R 전후, N'),
 ('부싱','황동 또는 강','3×5×3',4,'A·B·U·L'),
 ('와셔','심','3×6×1.5',8,'A·B·U·L 각 2'),
 ('와셔','심','3×6×1',2,'H·K 내측'),
 ('와셔','심','3×6×0.2',3,'H·K·N 바깥쪽'),
 ('와셔','M3 평와셔','3.2×7×0.5',12,'R 8, N 3, 발탭 1'),
 ('스프링','R 인장 스프링','중립 눈 중심 58.86 mm · 약 16.8 N',1,'목표치. 실물 선정 전. 외경 10 이하'),
 ('스프링','H–K 인장 스프링','중립 눈 중심 74.22 mm · 약 12.06 N',1,'목표치. 실물 선정 전. 외경 10 이하'),
 ('와셔','스프링 이탈 방지','3.2×10×0.5',8,'스프링을 거는 4곳 각 2'),
 ('부싱','스프링 핀','3×6×2',4,'스프링 고리 안지름 6.3 이상'),
 ('부싱','스프링 스페이서','3×6, L11 / 3.05 / 4.6 / 4.6',4,'RTie / RLever / HTie / KTie. 표준 심과 스페이서 적층'),
 ('부자재','얇은 양면테이프·고정용 심','인레이와 캡 국부 고정',1,'필요량. 기구 회전면에는 적용하지 않음')]:
  rows.append([category,name,spec,count,note])
 kinds=defaultdict(list)
 for k,v in meta.items():
  if v['category']=='bolt':kinds[v['name'].split(' · ')[0]].append(k)
 for q,v in sorted(kinds.items()):rows.append(['볼트',q,'M3 머리 Ø5.7×1.65 이하 또는 M2 머리 Ø3.8×1.05 이하',len(v),' '.join(v)])
 assert sum(map(len,kinds.values()))==54
 with (D/'BOM.csv').open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(rows)
 print(w['net_g'],w['filament_g'],len(rows)-1,'lines')
def evaluate():
 path=read('evidence/poses.json')
 trace={}
 for name,s in path.items():
  rows=[]
  for q in s:
   t=fk125(q);c=[]
   for label,ax,a,b,y,g0,g1 in springs:
    P0=move(t[g0],np.array(pos(ax,y,a)));P1=move(t[g1],np.array(pos(ax,y,b)))
    c.append(np.linalg.norm(P0-P1))
   rows.append([*q,*c])
  v=np.array(rows)
  trace[name]=dict(n=len(v),low=v.min(0).tolist(),high=v.max(0).tolist())
 lengths=[np.linalg.norm(np.subtract(a,b)) for _,_,a,b,*_ in springs]
 print('neutral springs',lengths)
 report=read('evidence/audit-all.json')
 meta=read('evidence/meta.json')
 def group(n):return meta[n].get('anim',meta[n]['group'])
 dynamic=[k for k in report['intersections'] if len({group(q)for q in k.split(' / ')})!=1]
 largest=max(x[0] for x in report['intersections'].values())
 out=dict(samples=len(report['poses']),tested=report['pairs'],dynamic=dynamic,same_group=len(report['intersections'])-len(dynamic),max_intersection_mm3=largest,single_piece_errors=report['split'],neutral_springs_mm=lengths,fields=['R','H','K','Roll_mm','Knee_mm'],motions=trace)
 print(str(out)[:290]);dump('evidence/check-summary.json',out)
 assert not dynamic and largest<.020 and not report['split']
def archive():
 name='PA4-L-MG125-FR'
 def keep(f):return f.is_file() and '__pycache__' not in f.parts and '.work-' not in str(f)
 kit=[p for p in (D/'print').rglob('*') if keep(p)]+[D/'BOM.csv',D/'ASSEMBLY.md']
 allfiles=kit+[D/p for p in [name+'.sc',name+'.step','Robot.html','PROJECT.md']]
 for sub in ['source','viewer']:allfiles+=[p for p in (D/sub).rglob('*') if keep(p)]
 allfiles+=[OUT/s for s in ['poses.json','audit-all.json','check-summary.json','native.json','tooth.json','volume.json','meta.json','hardware.json','motion.json','ratios.json']]
 for stem,files in [(name+'-K1-Max',kit),(name,allfiles)]:
  with ZipFile(D/(stem+'.zip'),'w',ZIP_DEFLATED,compresslevel=6) as z:
   for p in files:z.write(p,str(p.relative_to(D)))
  with ZipFile(D/(stem+'.zip')) as z:
   assert z.testzip() is None
   print(stem,len(z.namelist()),'files')
 with (D/'SHA256SUMS.txt').open('w',encoding='utf8')as f:
  for p in sorted(allfiles+list(D.glob('*.zip'))):f.write(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(D).as_posix()+'\n')
if __name__=='__main__':
 bom();evaluate()
 if '--archive' in sys.argv:archive()

