from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from hashlib import sha256
import json
D=Path(__file__).resolve().parents[1]
changed={'G_HSector','G_RSector','G_KSector','P02_Cradle'}
def read(path):return json.loads(path.read_text('utf8'))
def make():
    todo=[]
    for folder,name in [('printLeg','R'),('printLeft','L')]:
        m=read(D/folder/'summary.json')
        assert m['within_target']
        for n,h in m['input_sha256'].items():assert sha256((D/'evidence'/n).read_bytes()).hexdigest()==h
        base=read(D.parent/'PA4-L-MG125'/folder/'summary.json')
        old={p['id']:p['sha256'] for p in base['parts']}
        assert changed=={p['id'] for p in m['parts'] if old[p['id']]!=p['sha256']}
        for p in m['parts']:
            if p['id'] in changed:
                f=D/folder/p['file']
                assert sha256(f.read_bytes()).hexdigest()==p['sha256']
                todo.append((f,name+'/'+f.name))
    bundle=D/'PA4-L-MG125-M-Upgrade.zip'
    with ZipFile(bundle,'w',compression=ZIP_DEFLATED) as z:
        for f,n in todo:z.write(f,n)
        for n in ['Spring-Mount.svg','Hardware.csv','Fasteners.csv','ASSEMBLY.md','Spring-Check.md','Spring-Test.html']:z.write(D/n,n)
        z.writestr('README.txt',"""PA4-L MG125 → MG125-M
이 묶음은 인서트 없는 MG125에서 바뀐 출력 부품만 담았습니다.
R은 오른쪽 앞뒤, L은 왼쪽 앞뒤입니다. 각 STL을 두 개씩, 총 16개 출력합니다.
K1 Max · 0.4 mm · Hyper PLA · High Temp Plate 기준입니다.
네 부품을 한 세트로 교체하고 어깨 하단 RD1 너트는 기어 조립 전에 넣습니다.
AWU10-50과 AWU12-80을 각 4개 사용합니다. H–K 핀의 띄움 부싱은 5.10 mm, 이탈 방지 와셔는 외경 12 mm입니다.
Spring-Mount.svg와 ASSEMBLY.md에서 장착 방향을 확인하세요. 부품표 수량은 전신 합계입니다.
기존 보행 시험 및 전체 문서 링크는 별도 전신 묶음에 들어 있습니다.
""".encode('utf-8-sig'))
    with ZipFile(bundle) as z:assert not z.testzip() and sum(n.endswith('.stl') for n in z.namelist())==8
    print('upgrade',len(todo),bundle.stat().st_size)
if __name__=='__main__':make()
