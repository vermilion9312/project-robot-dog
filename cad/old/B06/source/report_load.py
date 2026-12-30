from cad import *
from loadcase import cases
def report():
    d=read('evidence/loadcase.json')
    def cm(parts):return sum(x['volume']*x['quantity'] for x in read(parts))*.001
    volume=cm('parts.json');base=2362.415999192922
    def vals(q):return ' / '.join(f'{abs(t):.2f}' for t in q)
    table='\n'.join(f"| {a['added_g']} g | {vals(a['R_Nm'])} | {vals(b['R_Nm'])} |" for a,b in zip(d['est'],d['trim']))
    z=d['est'][1]['R_Nm'][0]
    s=f"""# B06 무게와 구동축 검토

**실물 시험은 몸통을 지지대에 고정하고 다리를 지면에서 띄운 상태로 시작한다.** 외피를 바꾼 전신 출력물의 설계 체적은 약 {volume:,.0f} cm³다. B05의 {base:,.0f} cm³ 대비 {100*(volume/base-1):+.1f}%다. 설계 체적과 필라멘트 사용량은 다르다.

[계산 코드](source/loadcase.py)와 [결과](evidence/loadcase.json)는 시제품을 만들기 전의 추정치다. B04에서 슬라이스한 몸통 756.8 g 및 다리 4개의 PLA 1,034 g에 각 부품군의 체적 변화율을 적용했다. 형상에 따른 벽 비율, 지지재와 내부 채움이 달라 오차가 생긴다. 서보 한 개는 55 g, 볼트와 황동 부품은 재질과 형상으로 계산했다. 기판, 전원, 배선류를 더하기 전의 추정 질량은 {d['est'][0]['kg']:.2f} kg이다.

## 뒷다리 하나에 필요한 정적 토크

R은 벌림축, H는 허벅지축, K는 무릎 구동축이다. 네 발이 수평면에서 모두 접지하고 좌우가 대칭이며 수직 반력만 있다고 가정했다. 앞뒤 발 위치와 질량중심으로 하중을 분배했다. 아래 표의 단위는 N·m다.

| 몸통 중앙의 추가 질량 | 중립 0°, 0°, 0°의 R / H / K | 비교 자세 +5°, +12°, +8°의 R / H / K |
|---|---|---|
{table}

[제조사 MG996R 사양](https://towerpro.com.tw/product/mg996r/)의 6 V 정지 토크 11 kgf·cm는 약 1.08 N·m다. 이는 연속 유지 가능한 토크를 보장하지 않는다. 중립에서 300 g을 더한 조건의 뒷다리 벌림축은 약 {abs(z):.2f} N·m가 필요하다. 두 자세 모두 자립이나 보행을 보증할 수 없다.

실측 중립, 실제 질량과 무게중심, 배선 간섭과 전원 분배, 과열과 인서트 인발을 확인한다. 출력 변형, 패드 접촉점 변화, 충격과 가속, 마찰, 전압 강하, 피로와 보행 안정성은 계산에서 제외했다. [기본 궤적](evidence/track.csv)에는 몸통을 지지한 상태의 각도와 자중에 의한 토크를 담았다.
"""
    (D/'Load.md').write_text(s,'utf8')
if __name__=='__main__':
    cases();report()
