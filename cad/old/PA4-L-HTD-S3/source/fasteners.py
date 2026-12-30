from leg import *
import csv
def out(p,headers,rows):
    with (D/p).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(headers);w.writerows(rows)
def run():
    m=Machine().blanks()
    v=read('evidence/unit.json')
    assert set(v)==set(m.meta)
    bolts=[]; inserts={q['id']:q for q in m.inserts}
    for b in m.bolts:
        nr=b['id'];s=b['axis'];top=np.array(b['top']);recv=b['receiver'];L=b['length']
        j=inserts[recv];u=j['p']
        assert s==j['s']
        h=np.dot(np.array(u)-top,s)
        assert np.linalg.norm(top+np.asarray(s)*h-u)<.0001
        stack=round(h-b['head_height'],3)
        reach=round(L-stack,3)
        small=nr[3:].startswith(('Seat','Disc'))
        assert reach>=3.8 and reach <= (4.1 if small else 6.9),(nr,reach)
        bolts.append([nr,m.meta[nr]['name'],L,'W_'+nr[2:] if 'W_'+nr[2:] in m.meta else '',recv,j['part'],stack,min(reach,4 if small else 5.7),*s])
    assert set(inserts)=={r[4] for r in bolts}
    hooks={x[0]:x for x in bolts if x[2]==20}
    assert set(hooks)=={'B_HTie0','B_KTie1'}
    for name,hook in hooks.items():
        assert abs(hook[7]-5.05)<.01
        k='HK_'+name[2]
        hook[3]=' / '.join([hook[3],k+'Base',k+'Lower',k+'Pin',k+'Upper'])
        assert all(n in m.meta for n in hook[3].split(' / '))
    st=v['R_Stud']['box'];nut=v['R_Nut']['box'];stop=v['R_Stop']['box']
    through=round(st['max'][2]-3.-nut['max'][2],3)
    engaged=round(nut['max'][2]-nut['min'][2],3)
    assert abs(60-through-engaged-.5)<.001 and abs(stop['min'][2]-nut['max'][2])<.001
    shaft=['R_Stud',m.meta['R_Stud']['name'],60,'R_Stop','R_Nut','P27_Guide',through,engaged,0,0,-1]
    out('evidence/bolts.csv',['나사','용도','길이 mm','와셔·부싱 (부품에서 머리 쪽 순서)','인서트·너트','압입·지지 부품','통과 mm','물림 mm','방향 X','Y','Z'],bolts+[shaft])
    m2=sum(1 for r in bolts if r[1].startswith('M2'))
    cnt=Counter(x[2] for x in bolts if x[1].startswith('M3'))
    print('M2',m2,'M3',cnt,'shims',[t for t in m.meta if m.meta[t]['category']=='washer'])
    purchased=[['서보','Hiwonder HTD-45H',3,'3개 각각 기본 혼 2개와 중앙 나사 필요'],['기본 혼','플라스틱 주혼 + 보조 혼',3,'서보에 동봉, 1세트에 2개'],['중앙나사','M3×6 기계나사와 M3×5 와셔머리 태핑나사',3,'동봉, 보조축의 자유회전 확인'],['케이블','PH2.0-3P',3,'동봉 20cm 기준. 전원 분배와 최종 경로에 따라 변경'],
    ['볼트','M2×8 저두 둥근머리',m2,'머리 외경 3.8 이하, 높이 1.05 이하. 구동·보조 혼 각 4개'],
    ['인서트','M2 L4',m2,'Ø3.2 파일럿 대응 황동 열압입형, 시험편 확인'],
    *[['볼트','M3×%d 둥근머리'%x,cnt[x],'ISO 7380-1. 바닥 장착용 4개 포함' if x==8 else 'ISO 7380-1'] for x in sorted(cnt)],
    ['인서트','M3 L5.7',sum(cnt.values()),'Ø4.0 파일럿 기준'],['와셔','M3 3.2×7×0.5',sum(t.startswith('W_') and t!='W_NAxle' or '_Shim' in t for t in m.meta),'좌면과 피벗 간격'],
    ['베어링','625ZZ 5×16×5',3,'N·U·L'],['베어링','MR105ZZ 5×10×4',2,'A·B'],
    ['부싱','d3 D5 L4',3,'기성품, 내외경 실측'],['부싱','d3 D5 L3',2,'기성품, 내외경 실측'],
    ['심','3×6×1.5',4,'A·B 축 양면'],['심','3×6×0.2',1,'무릎 바깥'],['점착재','양면테이프 0.2 mm','소량','장식과 캡 임시 고정. 고정판 유격 조정용 PET 심 별도']]
    purchased += [['스프링','KSSC 1143',1,'Ø12 × 선경 1.4 × 자유장 57, 중립 45.5 mm'],['가이드','M3×60 육각 소켓 볼트',1,'나사 머리 Ø5.5×3, 길이는 머리 아래'],['가이드','M3 대형 평와셔',5,'3.2 × 10 × 1, 벌림 가이드 1개와 인장축 4개'],['가이드','M3 풀림방지 너트',1,'나일론, 대변 5.5, 높이 4']]
    purchased += [['스프링','KSSC 2167',1,'Ø10 × 선경 1.2 × 자유장 65.3, HTie0·KTie1 연결'],
                  ['인장축','금속 부싱 3.2×6×6',2,'축 바닥의 일반 와셔와 첫 대형 와셔 사이'],
                  ['인장축','금속 부싱 3.2×6×3',2,'두 대형 와셔 사이, 스프링 고리를 끼움']]
    assert cnt[20]==2 and m2==24
    out('evidence/leg-BOM.csv',['분류','부품','수량','비고'],purchased+[['출력',n,1,x['name']]for n,x in sorted(m.meta.items()) if x['category']=='print'])
if __name__=='__main__':run()

