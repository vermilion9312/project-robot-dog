"""Nominal bolt reach from CAD head positions. Do not apply thread torque from this table."""
from leg import *
import csv
def main():
    m=Machine().assembly();b=read('evidence/fastening.json')
    inserts={x['id']:x for x in b['inserts']}
    assert len(inserts)==33 and len(b['bolts'])==43
    def out(file,titles,rows):
        with (D/file).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(titles);w.writerows(rows)
    table=[]
    for x in b['bolts']:
        n=x['id'];s=x['axis'];top=x['top'];L=x['length']
        k=x['receiver']
        if k in inserts:
            p=inserts[k]['p'];dep=5.7;assert inserts[k]['s']==s
            assert all(abs(a-b)<1e-6 for a,b,h in zip(p,top,s) if not h)
        else:
            a={'H':H,'R':R,'K':K}[k[0]]
            i=int(n[-1])-1;p=pos(a.ax,a.h(FACE),plus(a.p(0,0))[i]);dep=2.5
            assert all(abs(a-b)<1e-6 for a,b,h in zip(p,top,s) if not h)
        stack=round(sum(a*b for a,b in zip(s,vec(top,p)))-3,3)
        engage=round(L-stack,3)
        assert 0<engage<=dep and engage in (4.9,5.,2.,5.5)
        table.append([n,m.meta[n]['name'],L,'W_'+n[2:] if 'W_'+n[2:] in m.meta else '',k,stack,engage,round(dep-engage,3),round(7.2-engage,3) if k in inserts else '해당 없음',' '.join(map(str,s))])
    out('evidence/bolts.csv',['볼트 ID','용도','머리 밑 길이','와셔 ID','암나사 ID','통과 mm','물림 mm','암나사 잔여 mm','구멍 바닥 여유 mm','삽입 방향 XYZ'],table)
    rows=[[v['id'],v['name'],1,v['material'],'print/'+v['file']] for v in read('parts.json')]
    rows.extend([
      ['R/H/K_Servo','MG996R 위치형',3,'25T · 연속회전형 제외','G01과 실측'],
      ['R/H/K_Horn','원판형 알루미늄 혼',3,'25T · 외경20 · PCD14 · 4×M3 암나사 · t2.5 가정','G02와 실측'],
      ['R/H/K_OEM','서보 동봉 중앙 나사',3,'동봉품 실측','혼 1개당 1'],
      ['R/N/U/L_Outer + Inner','625ZZ',4,'5 × 16 × 5','G03 · 외륜과 내륜이 한 개'],
      ['R/N/U/L_Sleeve','황동 슬리브',4,'4.98 × 3.2 × 4.90','buy/Stack.svg · 선삭'],
      ['R/N/U/L_Spacer','황동 내륜 칼라',4,'7 × 3.2 × 1.50','buy/Stack.svg · 선삭'],
      ['B_*Ear* + B_RDisc* + B_KDisc*','M3×8',20,'원통머리 육각홈 · 대변 2.5','귀에만 와셔'],
      ['A/B_Outer + Inner','623ZZ',2,'3 × 10 × 4','G06 · 외륜과 내륜이 한 개'],
      ['A/B_Mini1 + Mini2','소형 황동 칼라',4,'4.2 × 3.2 × 1.50','buy/B03-Mini.step'],
      ['B_HDisc*','M3×20',4,'원통머리 육각홈 · 대변 2.5','저널 관통 · 와셔 없음'],
      ['B_Roof*','M3×14',2,'원통머리 육각홈 · 대변 2.5','상부 브리지'],
      ['B_*Axle + B_RD? + B_RS? + B_Toe + B_Shield*','M3×12',13,'원통머리 육각홈 · 대변 2.5','피벗 6, 브래킷 4, 발 1, 어깨 커버 2'],
      ['B_Back*','M3×16',4,'원통머리 육각홈 · 대변 2.5','연결 블록 · 2개 J01 먼저 사용'],
      ['W_*','M3 평와셔',29,'외경7 · 내경3.2 · 두께0.50','혼 12곳과 623ZZ 축 2곳 제외'],
      ['I_*','M3 황동 열압입 인서트',33,'CNC Kitchen 표준 Ø4.6 L5.7','G01 G04 G05 · 시험분 최대 10개 별도'],
      ['M3Rod','스테인리스 전산볼트',1,'M3×0.5 · 길이 77','양 끝 5씩 삽입'],
      ['JamU + JamL','M3 육각너트',2,'대변 5.5 · 두께 2.4','조정 후 고정 · J01용 너트 2개 별도'],
      ['AlTube','알루미늄 보호관',1,'외경 6 · 내경 4 · 길이 61','옵션 · 축하중 전달 제외'],
      ['P18','이종재료용 접착제',1,'금속–PLA 적합성 시편 시험','장식용'],
      ['P20/P21','탈부착 양면테이프',1,'0.2~0.3 · 캡 둘레에 사용','시험 가동 때 캡 생략'],
      ['P12/P13','PLA 접착용 양면재 또는 접착제',1,'완성 두께 0.2 목표','장식 부품과 함께 생략 가능'],
      ['외부 지그','M6 관통볼트 세트',2,'수직판 두께에 맞게 선정','너트 2개 및 양면 와셔 4개 필요'],
      ['G01–G05','시편 세트',1,'Hyper PLA 1판','print/fit/B03-FIT.3mf'],
      ['G06','저널과 623ZZ 시험편',1,'Hyper PLA','print/g06/G06.3mf'],
      ['J01','109 mm 맞춤 지그 세트',1,'선택 출력 · M3 너트 2개 포함','print/jig/J01.stl']])
    out('BOM.csv',['모델 ID','품목','소요 수량','사양 mm','위치 또는 비고'],rows)
    print(len(table),'M3 bolts',len(rows),'BOM rows')
if __name__=='__main__':main()
