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
    existing=P/'C/catalog.json'
    if existing.exists():
        current=read(existing)
        if current['rear_sha256']==h(OUT/'rear.json') and len(current['parts'])==17:
            for r in current['plates']:
                assert h(P/'C'/r['file'])==r['sha256'] and h(P/'C'/r['model3mf'])==r['sha256_3mf']
            current['revision']='PA4-L-HTD-S3'
            dump(existing,current)
            return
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
    m.update(rear_sha256=h(src),revision='PA4-L-HTD-S3')
    dump(dest/'catalog.json',m)
    shutil.copyfile(OLD/'print/F09.svg',dest/'F09.svg')
def kit():
    body()
    lines=['# PA4-L HTD-45H S3 · K1 Max 출력 배치','','몸통 C는 각 판을 한 번, 오른쪽 R과 왼쪽 L은 앞·뒤용으로 각 판을 두 번 출력한다. R-01 일곱 부품을 먼저 조립해 혼 간격과 나사 높이를 확인한다. 같은 판의 개별 STL은 교체용이다. 뒤쪽 바닥 PA4L-C02는 HTD-45H 고정대와 맞도록 보강부 안쪽 두 곳을 수정했다. 이전 버전의 동명 파일과 섞지 않는다. P22는 하단 받침이 먼저 베드에 닿으므로 넓은 하향면의 지지재와 제거 경로를 슬라이서에서 점검한다.','','[오른쪽 배치와 하향면](R/index.html) · [왼쪽 배치와 하향면](L/index.html) · [전면 광학창 본](C/F09.svg)','','|판|소재|수량|반복|부품|배치|하향면|','|---|---|---:|---:|---|---|---|']
    lines[2:2]=['[벌림축 조립](CARTRIDGE.md) · [인장축 조립](TENSION.md) · [구매·출력 부품표](../BOM.csv) · [한쪽 다리 체결표](../evidence/bolts.csv)','',
        '## S3 출력 조건','',
        '- R-01·L-01은 [4벽·채움 35%](R/Roll-4W.json) 기준이다. 위아래 각 5층으로 설정한다. S3의 P01은 압축 스프링 윗자리를 3 mm 더 깊게 했다. P10 캠·P27 가이드·P28 받침과 M3×60 심재는 S2와 같다. P27은 굵은 쪽이 아래로 향하고 브림을 권장한다.',
        '- R·L 03의 P06 정강이와 07의 P19 발바닥은 접지면을 안쪽으로 33 mm 옮긴 S3 전용이다. 두 부품은 세트로 교체한다. P06은 무릎과 인레이가 있는 넓은 면을 베드로 두고 아치와 인서트 입구가 위를 향하도록 배치했다. 인레이 홈·베어링 좌면이 막히는지 확인한다. TPU P19는 머리 자리와 고정 탭을 아래로 둔다.',
        '- 한 다리부터 시험한다. P06 아치 뿌리의 적층선과 나사 구멍 주위를 육안으로 확인한다. 전원을 끄고 다리 한 개를 고정한 상태로 패드 양쪽 끝에 차례로 하중을 걸어 본다. 층간 벌어짐, 백화, 잔류 휨, 인서트 들뜸 또는 패드 회전이 보이면 보행 시험을 중단한다. 토크 계산과 별도로 출력 강도와 반복 수명의 실물 검증이 필요하다.',
        '- 양쪽 다리 02~06과 몸통 C01·C02·C03·C08은 [Balance 설정](Balance/README.md)으로 슬라이싱한다. 3벽, 위아래 각 4층, Grid 15%를 쓴다. 06판은 슬라이서가 보고한 전체 평면 크기에 최대 0.16 mm 차이가 있어 배치와 외곽을 먼저 확인한다.',
        '- 몸통 C04·C05·C06·C07·C09는 [경량 외장 설정](Light/README.md)으로 슬라이싱한다. 다리 07은 TPU 95A 전용으로 별도 설정한다.',
        '- 인장 스프링은 P05와 P15의 기존 체결점 두 곳을 사용한다. HTie0과 KTie1에 M3×20을 쓰고 HTie1과 KTie0에는 기존 M3×8을 유지한다. 한쪽 다리를 먼저 조립해 머리와 고리, 리턴 암의 통과 공간을 확인한다.',
        '',
        '## 구매품과 조립 차이','',
        '벌림축에는 [KSSC 1143](https://kr.misumi-ec.com/vona2/detail/221000746899/?HissuCode=1143), 허벅지와 무릎 구동축 사이에는 [KSSC 2167](https://kr.misumi-ec.com/vona2/detail/221000746901/?HissuCode=2167)을 각각 한 개씩 쓴다. [압축 스프링 표](https://www.kssc.co.jp/catalog/K_a_pack.html)와 [인장 스프링 표](https://www.kssc.co.jp/catalog/K_h_pack.html)에서 형번과 치수를 확인한다. 국내 실시간 재고와 포장 수량은 주문 전에 확인한다.',
        '',
        '인장축 한 곳의 조립 순서는 리턴 암 → 일반 와셔 0.5 mm → 길이 6 mm 부싱 → 대형 와셔 1 mm → 스프링 고리를 두른 길이 3 mm 부싱 → 대형 와셔 1 mm → M3×20 머리다. 대형 와셔의 외경은 10 mm다. 부싱이 고정되고 고리는 돌아야 한다. 인서트에 들어가는 설계 나사 길이는 5.05 mm다. 두 축에 필요한 길이별 부싱은 다리당 각 2개다. 인장축에 볼트를 짧게 바꾸거나 너트와 별도 심으로 조임량을 보완하지 않는다.',
        '', '## 판별 배치','']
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
    n20=count(lambda n,v:v['category']=='bolt' and v.get('length')==20)
    assert n20==8 and {k[3:] for k,v in data.items() if v['category']=='bolt' and v.get('length')==20}=={'B_HTie0','B_KTie1'}
    assert count(lambda n,v:n.endswith('_HK_Coil'))==4
    assert count(lambda n,v:n.endswith(('_HK_HLower','_HK_HUpper','_HK_KUpper','_HK_KLower')))==16
    assert count(lambda n,v:n.endswith(('_HK_HBase','_HK_KBase')))==8
    assert count(lambda n,v:n.endswith(('_HK_HPin','_HK_KPin')))==8
    assert count(lambda n,v:v['category']=='washer' and ('평와셔' in v['name'] and '대형' not in v['name']))==178
    assert n2+n8+n12+n20==count(lambda n,v:v['category']=='insert')==310
    assert n2==96 and n8==154 and n12==52
    assert sum(1 for k in data if k.endswith('_R_Coil'))==4 and sum(1 for k,v in data.items() if v['category']=='guide')==12
    rows=[
      ['보조','KSSC 2167 인장 스프링',4,'외경 10 · 선경 1.2 · 자유장 65.3 · 39.5권','리턴 암 사이 · 초기장력 8.82 N','https://kr.misumi-ec.com/vona2/detail/221000746901/?HissuCode=2167'],
      ['보조','M3×20 둥근머리',n20,'ISO 7380-1','HTie0 · KTie1','다리마다 기존 M3×8 두 자리 교체'],
      ['보조','금속 부싱 3.2×6×6',8,'내경 3.2 · 외경 6 · 길이 6','인장축 받침','일반 와셔와 첫 대형 와셔 사이'],
      ['보조','금속 부싱 3.2×6×3',8,'내경 3.2 · 외경 6 · 길이 3','인장축 고리 지지','대형 와셔 2개 사이'],
      ['보조','KSSC 1143 압축 스프링',4,'외경 12 · 선경 1.4 · 자유장 57 · 18권','중립 45.5 mm · 1.735 N/mm','https://kr.misumi-ec.com/vona2/detail/221000746899/?HissuCode=1143'],
      ['보조','M3×60 육각 소켓 볼트',4,'DIN 912 형상 · 머리 Ø5.5×3','가이드 심재','머리 아래부터 길이 60 mm'],
      ['보조','M3 대형 평와셔',20,'내경 3.2 × 외경 10 × 두께 1','R 하단 4개와 H·K 인장축 16개','두께 실측 필요'],
      ['보조','M3 나일론 풀림방지 너트',4,'대변 5.5 × 높이 4','가이드 고정','실물 너트 높이와 나일론 링 관통 확인'],
      ['구동','HTD-45H',12,'11.1 V · TTL UART','본체 64 g 기준','구동 혼과 보조 혼 및 중앙 나사 동봉 여부 확인'],
      ['동봉','플라스틱 혼 세트',12,'주혼 1 + 보조 혼 1','피치원 Ø14 mm','중앙 기계나사와 와셔머리 나사 각 12개'],
      ['체결','M2×8 저두 둥근머리',n2,'머리 Ø3.8 × 1.05 이하','혼당 4개','외함 간섭 확인'],
      ['체결','M3×8 둥근머리',n8,'ISO 7380-1','다리와 몸통','P26 한 개당 2개 포함'],
      ['체결','M3×12 둥근머리',n12,'ISO 7380-1','다리와 몸통',''],
      ['체결','M2 열압입 인서트',n2,'길이 4','포켓 Ø3.2','시편 확인'],
      ['체결','M3 열압입 인서트',n8+n12+n20,'길이 5.7','포켓 Ø4.0','양끝 관통형'],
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
