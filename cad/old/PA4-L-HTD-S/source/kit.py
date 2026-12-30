"""Whole K1 Max print package and bill of materials."""
import csv,shutil,hashlib,json,os
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from cad import D, OUT, read, dump
from fasteners import out
P=D/'print'
OLD=D.parent/'B05-PA4-L'
def h(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def body():
    m=read(OLD/'print/catalog.json')
    m['parts']=[x for x in m['parts'] if x['hand']=='C']
    m['plates']=[x for x in m['plates'] if x['hand']=='C']
    m.update(runs=len(m['plates']),quantity=len(m['parts']),unique=len(m['parts']))
    assert len(m['parts'])==17
    dest=P/'C'
    for x in m['parts']+m['plates']:
        if x['id'] in ['F02_Rear','PA4L-C02']:continue
        for k in ['file','model3mf','preview','supportPreview']:
            if k not in x:continue
            src=OLD/'print'/x[k];p=dest/x[k]
            p.parent.mkdir(parents=True,exist_ok=True)
            if k in ['model3mf','file']:assert h(src)==x['sha256_3mf' if k=='model3mf' else 'sha256']
            if not p.exists() or h(p)!=h(src):shutil.copyfile(src,p)
    # F02 is the only chassis part that changes. Keep its build orientation and plate ID.
    import htprint as ht
    from check import snapshot
    name='F02_Rear'
    prev=next(x for x in m['parts'] if x['id']==name)
    plate=next(x for x in m['plates'] if x['id']=='PA4L-C02')
    assert plate['items'][0]['id']==name and len(plate['items'])==1
    src=OUT/'rear.json'
    v,f=next((v,f) for n,v,f in snapshot(src) if n==name)
    unit=read('evidence/rear-unit.json')[name]
    mesh,row=ht.make_part(dest,name,v,f,dict(prev,axis=['Z',1]),unit)
    ht.HAND='C'
    plate.update(ht.make_plate(dest,2,plate['items'],{name:mesh},{name:row},pid=plate['id']))
    prev.update(row,error_pct=row['volumeErrorPct'],name='후방 바닥 · HTD 고정대 여유 홈 추가')
    assert not plate['items'][0]['rotation'] or plate['items'][0]['rotation']==90
    if plate['items'][0]['rotation']:mesh.apply_transform(ht.tm.transformations.rotation_matrix(ht.np.pi/2,[0,0,1]))
    mesh.apply_translation(ht.np.array([plate['items'][0][k] for k in ['x','y']]+[0])-mesh.bounds[0])
    mesh.export(dest/plate['file'])
    plate.update(sha256=h(dest/plate['file']),name='뒤쪽 바닥과 기판 지지대 · HTD 전용')
    m.update(rear_sha256=h(src),revision='PA4-L-HTD-S')
    dump(dest/'catalog.json',m)
    shutil.copyfile(OLD/'print/F09.svg',dest/'F09.svg')
def kit():
    body()
    lines=['# PA4-L HTD-45H S · K1 Max 출력 배치','','몸통 C는 각 판을 한 번, 오른쪽 R과 왼쪽 L은 앞·뒤용으로 각 판을 두 번 출력한다. R-01 일곱 부품을 먼저 조립해 혼 간격과 나사 높이를 확인한다. 같은 판의 개별 STL은 교체용이다. 뒤쪽 바닥 PA4L-C02는 HTD-45H 고정대와 맞도록 보강부 안쪽 두 곳을 수정했다. 이전 버전의 동명 파일과 섞지 않는다. P22는 하단 받침이 먼저 베드에 닿으므로 넓은 하향면의 지지재와 제거 경로를 슬라이서에서 점검한다.','','[오른쪽 배치와 하향면](R/index.html) · [왼쪽 배치와 하향면](L/index.html) · [전면 광학창 본](C/F09.svg)','','|판|소재|수량|반복|부품|배치|하향면|','|---|---|---:|---:|---|---|---|']
    total=0;prints=[];catalog=[];runs=0
    for hand in ['R','L','C']:
        group=read(P/hand/'catalog.json')
        for x in group['parts']:
            assert h(P/hand/x['file'])==x['sha256']
            prints.append(['출력',hand+' · '+x['id'],x['quantity'],x['name'],x['material'],'print/'+hand+'/'+x['file']])
        for x in group['plates']:
            f=hand+'/'+x['model3mf'];q=x['quantity'];t=x['repeat'];runs+=t
            assert h(P/f)==x['sha256_3mf']
            with ZipFile(P/f) as z:assert z.testzip() is None
            names=', '.join(k['id'].split('_')[0] for k in x['items'])
            total+=q*t
            lines.append(f"|[{x['id']}]({f})|{x['material']} · {x['colorName']}|{q}|{t}|{names}|[배치]({hand}/{x['preview']})|[점검]({hand}/{x['supportPreview']})|")
            catalog.append([x['id'],f,t,q,q*t,x['material'],names,x['sha256_3mf']])
    assert total==125 and sum(x[2] for x in prints)==125
    out('print/plates.csv',['판','3MF','반복 횟수','판당 수량','합계','소재','부품','SHA256'],catalog)
    lines+=['','[경량 외장 12개 프로파일](Light/README.md) · [벌림축 시험판과 조립 요령](CARTRIDGE.md)','',f'총 {len(catalog)}종의 배치를 {runs}회 출력하면 125개가 된다. 모두 형상과 배치만 담은 3MF다. 슬라이서에서 K1 Max, 0.4 mm, 실제 소재 및 베드를 선택하고 내부 지지재와 인서트·축 구멍을 확인한다. P19는 TPU 95A를 사용한다. 나머지는 Hyper PLA 기준이다. 접지·열변형·끼워맞춤은 실물 검증 전이다.']
    (P/'README.md').write_text('\n'.join(lines)+'\n','utf8')
    data=read('evidence/full-meta.json')
    assert set(k if k[0:1]=='F' and k[:3] not in ['FR_','FL_'] else k[1:] for k,v in data.items() if v['category']=='print')==set(x[1].split(' · ')[-1] if x[1][0]=='C' else x[1][0]+'_'+x[1].split(' · ')[-1] for x in prints)
    def count(fn):return sum(fn(k,v) for k,v in data.items())
    n2=count(lambda n,v:v['category']=='bolt' and v['name'].startswith('M2'))
    n8=count(lambda n,v:v['category']=='bolt' and v.get('length')==8)-n2
    n12=count(lambda n,v:v['category']=='bolt' and v.get('length')==12)
    assert n2+n8+n12==count(lambda n,v:v['category']=='insert')==310
    assert n2==96 and n8==162 and n12==52
    assert sum(1 for k in data if k.endswith('_R_Coil'))==4 and sum(1 for k,v in data.items() if v['category']=='guide')==12
    rows=[
      ['보조','KSSC 1143 압축 스프링',4,'외경 12 · 선경 1.4 · 자유장 57 · 18권','중립 40 mm · 1.735 N/mm','https://kr.misumi-ec.com/vona2/detail/221000746899/?HissuCode=1143'],
      ['보조','M3×60 육각 소켓 볼트',4,'DIN 912 형상 · 머리 Ø5.5×3','가이드 심재','머리 아래부터 길이 60 mm'],
      ['보조','M3 대형 평와셔',4,'내경 3.2 × 외경 10 × 두께 1','하단 스토퍼','두께 실측 필요'],
      ['보조','M3 나일론 풀림방지 너트',4,'대변 5.5 × 높이 4','가이드 고정','실물 너트 높이와 나일론 링 관통 확인'],
      ['구동','HTD-45H',12,'11.1 V · TTL UART','본체 64 g 기준','구동 혼과 보조 혼 및 중앙 나사 동봉 여부 확인'],
      ['동봉','플라스틱 혼 세트',12,'주혼 1 + 보조 혼 1','피치원 Ø14 mm','중앙 기계나사와 와셔머리 나사 각 12개'],
      ['체결','M2×8 저두 둥근머리',n2,'머리 Ø3.8 × 1.05 이하','혼당 4개','외함 간섭 확인'],
      ['체결','M3×8 둥근머리',n8,'ISO 7380-1','다리와 몸통','P26 한 개당 2개 포함'],
      ['체결','M3×12 둥근머리',n12,'ISO 7380-1','다리와 몸통',''],
      ['체결','M2 열압입 인서트',n2,'길이 4','포켓 Ø3.2','시편 확인'],
      ['체결','M3 열압입 인서트',n8+n12,'길이 5.7','포켓 Ø4.0','양끝 관통형'],
      ['체결','M3 평와셔',178,'3.2 × 7 × 0.5','일반 및 피벗',''],
      ['체결','기판용 절연 와셔',12,'3.2 × 6 × 0.8','메인·헤드·전원',''],
      ['피벗','625ZZ',12,'5 × 16 × 5','N·U·L',''],
      ['피벗','MR105ZZ',8,'5 × 10 × 4','A·B',''],
      ['피벗','황동 부싱',12,'3 × 5 × 4','N·U·L',''],
      ['피벗','황동 부싱',8,'3 × 5 × 3','A·B',''],
      ['피벗','심',16,'3 × 6 × 1.5','A·B',''],
      ['피벗','심',4,'3 × 6 × 0.2','무릎','']]
    with (OLD/'BOM.csv').open(encoding='utf-8-sig') as f:
        for row in csv.reader(f):
            if row[0] in ('Main','Head','Power','BAT_Pack','BAT_Strap','Vision','Harness','F09_Optic') or '양면 접착재' in row:rows.append(['참조',row[0],row[2],row[1],row[3],row[4]])
    rows.append(['전장','TTL UART 버스 인터페이스 및 전원 분배부',1,'12축용 설계 필요','배치·질량 예산','전류·배선 규격 미확정'])
    out('BOM.csv',['분류','ID 또는 구매품','개수','사양 또는 이름','용도 또는 소재','비고 또는 경로'],rows+prints)
    print('K1 Max',len(catalog),'plate designs',runs,'runs',total,'parts')
if __name__=='__main__':kit()
