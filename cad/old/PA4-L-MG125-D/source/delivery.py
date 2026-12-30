from cad import *
import csv
def manifest():
 rows=[];detailed=[];items=Counter()
 for src,count in [('frame',1),('leg',4)]:
  j=read('evidence/'+src+'-meta.json')
  h=read('evidence/'+src+'-fasteners.json')
  assert not any(r['category']=='insert' for r in j.values())
  active=set()
  for b in h['bolts']:
   n=b['id'];m=j[n];r=b['receiver'];k=m['name'].split(' · ')[0]
   typ='부품에 직접 M3 탭' if r in h['tapped'].values() else '25T 금속 혼' if '금속 혼' in r else '육각너트'
   detailed.append(['차체' if count==1 else '다리당',n,k,count,r,typ,m['name'].split(' · ')[-1]])
   items[k]+=count
   if typ=='육각너트':
    if '_N_Mount' in r:r=r[3:]
    active.add(r)
  for n,m in j.items():
   if m['category']=='nut':items[m['name'].split(' · ')[0].replace('기판 ','')]+=count
   if m['category']=='spacer':items[m['name']]+=count
   if m['category']=='washer':
    key=m['name'].split(' · ')[0]
    if '무릎 평와셔' in key or 'M3 평와셔' in key:key='3×7×0.5 심'
    if '무릎 외측' in key:key='3×6×0.2 심'
    if key=='높이 조절 부싱':
     key+=' d3.06 D6 L'+dict(RTie='11.0',RLever='3.05',HTie='5.1',KTie='5.1')[n.split('_')[0]]+' mm'
    if key=='스프링 걸이 부싱':key+=' d3.06 D6 L2'
    if key=='스프링 이탈 방지 와셔':key+=' d3.06 D'+('12' if n.startswith(('KTie','HTie')) else '10')+' t0.5'
    items[key]+=count
   if m['category']=='bearing':
    key=m['name']
    if '내륜' in key:continue
    if '부싱' in key:key={'N_Sleeve':'3×5×4 부싱'}.get(n,key)
    if '외륜' in key:key=key.split()[0].replace('무릎','625ZZ')
    items[key]+=count
 assert sum(v for k,v in items.items() if '육각너트' in k)==188
 with (D/'Fasteners.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['단위','볼트 ID','규격','총수량','상대 부품','체결','용도']);w.writerows(detailed)
 items.update({'MG996R 6V':12,'25T 금속 혼 PCD14 M3 4홀 및 전용 고정나사':12,'R 벌림 MISUMI AWU10-50':4,'H-K 연동 MISUMI AWU12-80':4})
 with (D/'Hardware.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['기계부 구매 규격 또는 설계 치수','총수량']);w.writerows(sorted(items.items()))
 for folder,tag,k in [('printFrame','몸통',1),('printLeg','오른쪽 앞뒤',2),('printLeft','왼쪽 앞뒤',2)]:
  info=read(folder+'/summary.json')
  for p in info['parts']:
   rows.append([tag,p['id'],k,p['name'],folder+'/'+p['file'],p['material'],p['color'],round(p['net_g']*k,4)])
 with (D/'Printable.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['위치','ID','총수량','이름','STL','소재','색상','예상 순질량 합계 g']);w.writerows(rows)
 print('Total printed',sum(x[-1] for x in rows),sum(x[2] for x in rows))
if __name__=='__main__':manifest()
