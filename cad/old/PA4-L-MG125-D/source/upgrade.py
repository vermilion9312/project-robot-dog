from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from hashlib import sha256
import csv,json
D=Path(__file__).resolve().parents[1]
def read(path):return json.loads(path.read_text('utf8'))
def make():
    todo=[];records=[]
    for folder,name,repeats in [('printFrame','Body',1),('printLeg','Right',2),('printLeft','Left',2)]:
        m=read(D/folder/'summary.json')
        for n,h in m['input_sha256'].items():assert sha256((D/'evidence'/n).read_bytes()).hexdigest()==h
        base=read(D.parent/'PA4-L-MG125-M'/folder/'summary.json')
        old={p['id']:p for p in base['parts']}
        for p in m['parts']:
            f=D/folder/p['file']
            assert sha256(f.read_bytes()).hexdigest()==p['sha256']
            changed=old[p['id']]['sha256']!=p['sha256']
            records.append((name,p['id'],p['name'],'교체' if changed else '유지',repeats,p['material'],old[p['id']]['net_g'],p['net_g'],folder+'/'+p['file']))
            if changed:todo.append((f,name+'/'+f.name))
    with (D/'Changes.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp);w.writerow(['위치','ID','부품','MG125-M 대비','총 수량','소재','기존 g','현재 g','파일']);w.writerows(records)
    bundle=D/'PA4-L-MG125-D-Upgrade.zip'
    with ZipFile(bundle,'w',compression=ZIP_DEFLATED) as z:
        for f,n in todo:z.write(f,n)
        for n in ['Changes.csv','Spring-Mount.svg','Hardware.csv','Fasteners.csv','ASSEMBLY.md','Spring-Check.md','Spring-Test.html','Layout.html']:z.write(D/n,n)
        z.writestr('README.txt',"""PA4-L MG125-M → MG125-D
인서트가 없는 미스미 스프링 버전 MG125-M과 STL 해시가 다른 부품을 모았습니다. B05-P에 바로 장착할 수 없습니다.
Right는 오른쪽 앞뒤, Left는 왼쪽 앞뒤입니다. 다리는 각 파일 두 개씩, 몸통 Body는 한 개씩 출력합니다.
전신용 K1 Max 묶음에 전체 배치와 출력 정보가 있습니다. 현행 부품표는 전신 합계입니다.
H와 K 모터의 방향 및 피니언 위상이 바뀌었습니다. 구형과 혼용하지 마세요. 기판과 전장 위치는 별도 확인해야 합니다.
기준 스프링은 AWU10-50 및 AWU12-80입니다.
""".encode('utf-8-sig'))
    with ZipFile(bundle) as z:assert not z.testzip() and sum(n.endswith('.stl') for n in z.namelist())==len(todo)
    print('changed',len(todo),sum(x[4] for x in records if x[3]=='교체'),[n for f,n in todo])
if __name__=='__main__':make()
