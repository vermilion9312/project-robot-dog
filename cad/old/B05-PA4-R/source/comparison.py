"""PA4 to PA4-L volume comparison, at the same equivalent printed densities."""
from pathlib import Path
import json,csv
D=Path(__file__).resolve().parents[1]
def run():
    base=D.parent/'B05-PA4'
    rows=[]
    def parts(p):return {q['id']:q for q in json.loads((p/'parts.json').read_text('utf8'))}
    v,w=parts(base),parts(D)
    assert v.keys()==w.keys()
    total=0.;changed=0
    for n,q in w.items():
        old=v[n];assert q['quantity']==old['quantity']
        diff=old['volume']-q['volume'];qty=q['quantity']
        tag=n.split('_')[-2] if n[0] in 'RL' else n.split('_')[0]
        core=tag in ('F01','F02','F03','F04','F05','F06','F13','F16')
        state='새 규격' if core else '경량화' if abs(diff)>.15 else '동일 설계'
        if state!='동일 설계':changed+=qty
        dm=diff*(.000835 if q['hand']=='C' else .00084)*qty
        total+=dm
        rows.append([n,q['name'],qty,state,round(old['volume']/1000,3),round(q['volume']/1000,3),round(dm,3),q['file']])
    with (D/'print'/'changes.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['ID','부품','전신 수량','PA4 대비','이전 개당 cm³','현재 개당 cm³','전신 기준 감량 g','STL']);w.writerows(rows)
    print('Changed',changed,'parts',total,'g')
    assert changed==31 and abs(total-365.17)<.1
if __name__=='__main__':run()
