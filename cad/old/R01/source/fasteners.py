"""Nominal bolt reach from CAD head positions. Do not apply thread torque from this table."""
from leg import *
import csv
def main():
    m=Machine().assembly();b=read('evidence/fastening.json')
    inserts={x['id']:x for x in b['inserts']}
    assert len(inserts)==27 and len(b['bolts'])==39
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
        table.append([n,m.meta[n]['name'],L,'W_'+n[2:] if k in inserts else '',k,stack,engage,round(dep-engage,3),round(7.2-engage,3) if k in inserts else '해당 없음',' '.join(map(str,s))])
    out('evidence/bolts.csv',['볼트 ID','용도','머리 밑 길이','와셔 ID','암나사 ID','통과 mm','물림 mm','암나사 잔여 mm','구멍 바닥 여유 mm','삽입 방향 XYZ'],table)
    rows=[[v['id'],v['name'],1,'Hyper PLA','print/'+v['file']] for v in read('parts.json')]
    rows.extend([
      ['R/H/K_Servo','MG996R 위치형',3,'25T · 연속회전형 제외','G01 및 실측'],
      ['R/H/K_Horn','알루미늄 원판 혼',3,'25T · 외경20 · PCD14 · 4×M3 암나사 · t2.5 가정','G02 · 실측'],
      ['R/H/K_OEM','서보 동봉 중앙 나사',3,'동봉품 실측','혼 1개당 1'],
      ['R/H/K_Outer + Inner','625ZZ',3,'5 × 16 × 5','G03 · 두 모델이 구매품 하나'],
      ['R/H/K_Sleeve','황동 슬리브',3,'4.98 × 3.16 × 4.90','Turned.svg · 가공'],
      ['R/H/K_Spacer','황동 내륜 칼라',3,'6 × 3.2 × 1.50','Turned.svg · 가공'],
      ['B_*Ear* + B_*Disc*','M3×8',24,'원통머리 육각홈 · 대변 2.5','귀에만 와셔 사용'],
      ['B_*Axle + B_*D? + B_*S?','M3×12',15,'원통머리 육각홈 · 대변 2.5','와셔 사용'],
      ['W_*','M3 평와셔',27,'외경7 · 내경3.2 · 두께0.50','혼 12곳 제외'],
      ['I_*','M3 황동 열압입 인서트',27,'CNC Kitchen 표준 Ø4.6 L5.7','G01 G04 G05 · 시험분 최대 10개 별도'],
      ['Grip','미끄럼방지 고무와 접착층',1,'40 × 55 × 2 · R3.2','절단 · 접착층 포함'],
      ['외부 지그','M6 육각볼트',2,'수직판에 맞춰 길이 선정','맞은편 너트 2 + 와셔 4 별도'],
      ['G01–G05','맞춤 시험편 5종',1,'Hyper PLA 1판','print/fit/R01-FIT.3mf']])
    out('BOM.csv',['모델 ID','품목','소요 수량','사양 mm','위치 또는 비고'],rows)
    print(len(table),'M3 bolts',len(rows),'BOM rows')
if __name__=='__main__':main()
