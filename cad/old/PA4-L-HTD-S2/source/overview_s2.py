"""Summarize production files and the S2 test envelope without hand-copying load numbers."""
from load_math import *
def render():
    d=read(OUT/'loads.json');m=read(OUT/'s2-margin.json')
    verify=read(OUT/'virtual-work.json')
    precedent=(PREV/'PROJECT.md').read_text('utf-8-sig')
    steps=precedent[precedent.index('## 구조와 기준면'):precedent.index('## 검증 범위')]
    steps=steps.replace('K 주혼과 P15, 반대편 혼과 P24를 조립하고 가로보에 M3×8 두 개로 체결한다.','K 주혼과 P15, 반대편 혼과 P24를 조립하고 안쪽 가로보의 KTie0에 M3×8을 넣는다. KTie1은 아래의 인장축 자리다.').replace('P05 가로보와 M3×8 두 개로 연결한다.', 'P05 가로보의 HTie1에 M3×8을 체결한다. [인장축 조립 순서](print/TENSION.md)에 따라 HTie0와 KTie1에는 M3×20을 쓰고 두 축을 연결하는 KSSC 2167을 건다.').replace('스프링을 빼고 혼을 맞출 때는','벌림축 단독으로 스프링을 빼고 혼을 맞출 때는')
    tr=[]
    for i,n in enumerate(['벌림 R','허벅지 H','무릎 구동 K']):
        S=m['old'][i];T=m['new'][i];x=d['modes']['walk']
        tr.append(f"|{n}|{S:.3f}|{T:.3f}|{LIMIT-T:+.3f}|{x['axisPeaks'][i]:.3f}|{LIMIT-x['axisPeaks'][i]:+.3f}|")
    html=f"""# PA4-L-HTD-S2 · 벌림과 허벅지 동시 보조

[전신 보행](Robot.html#walk) · [개선 전후](Robot.html#margins) · [허벅지 인장 스프링](Robot.html#tension) · [벌림축 캠](Robot.html#spring) · [오른앞 다리](Leg.html#spring)

[전신 SolidCraft](PA4-L-HTD-S2.sc) · [전신 STEP](PA4-L-HTD-S2.step) · [오른앞 SolidCraft](FR.sc) · [부품표](BOM.csv) · [K1 Max 베드 배치](print/README.md) · [토크 상세](TORQUE.md)

![전신 조립체](viewer/whole/Whole.png)

외장, 다리 길이, 12개의 HTD-45H 및 두 혼으로 지지하는 구성을 유지했다. 총 {d['kg']:.3f} kg은 배터리·보드·기구부·스프링과 체결품을 포함한 추정치다. 이전 S 모델은 별도 폴더에 보존했다.

## 변경한 부품과 동작

- P10의 캠 반지름을 8에서 6 mm로 바꾸고 P28 받침 두께를 2.5에서 2 mm로 줄였다. KSSC 1143의 중립 설치 길이는 40에서 42.5 mm로 늘었다. 공중에 뜬 다리의 벌림축에 걸리는 반대 방향 토크가 줄어든다. [−6°](Cartridge/S-closed.sc) · [중립](Cartridge/S-neutral.sc) · [+6°](Cartridge/S-open.sc).
- P23·P24 안쪽 기존 나사 두 개를 M3×20과 부싱으로 교체했다. H와 K의 두 지지 암 사이에 KSSC 2167 한 개를 걸어 서로 반대 방향으로 받는 토크를 함께 줄인다. 전신에는 두 종류의 스프링이 네 개씩 들어간다. 새로 튀어나오는 외장 장식은 없다.
- 전진·후진은 한 주기 52 mm, 전진은 기존 4초를 유지했다. 두 발의 간격은 20 mm 좁히고 몸통을 이동량에 맞춰 기울인다. 옆걸음과 회전은 주기당 각각 14 mm와 5°로 조정했다. 인사와 긁기 동작도 새 연결부의 간섭을 피하도록 조정했다.
- 전신 및 오른앞 SolidCraft에 새 구조와 보행 각도를 반영했다. 스프링과 받침은 네이티브 조립도의 중립 참조 형상이다. CAD 구동 중에는 코일이 늘어나지 않는다. [HTML](Robot.html#tension)에서 양쪽 핀을 따라 인장 스프링이 움직이고 벌림축 캠과 받침도 함께 움직인다.

## 토크 결과

토크는 N·m이며 기본 동작 27종과 전진의 최대 절댓값을 나눠 표시했다. 11.1 V 구속 토크의 30%인 {LIMIT:.4f} N·m를 기존과 같은 임시 비교선으로 썼다.

|축|기존 S 최대|S2 최대|S2 여유|전진 최대|전진 여유|
|---|---:|---:|---:|---:|---:|
{chr(10).join(tr)}

[접지와 지그, 무거운 조건, 힘 편차 검토](TORQUE.md)에서 축별 비교를 확인한다. 제어기·배선·전원, 충격과 발열은 검증하지 않았다. 연속 구동 가능 여부는 하중을 지지한 시험대에서 확인해야 한다.

![허벅지와 크랭크를 잇는 KSSC 2167](viewer/whole/Tension.png)

## 첫 출력과 조립

1. [오른쪽 시험판 R-01](print/R/plates/R-01.3mf)은 4벽·상하 각 5층·채움 35%의 순중량 추정으로 87.26 g이다. [벌림축 조립](print/CARTRIDGE.md)에 따라 P10, P28을 짝으로 바꾸고 P27에서 받침이 걸리지 않는지 본다.
2. [구조물 9종 설정](print/Balance/README.md)과 [외장 설정](print/Light/README.md)을 구분한다. 오른쪽 H와 K까지 조립할 때 R-02, R-03의 지지 암과 크랭크 등도 필요하다. [인장 스프링 설치](print/TENSION.md) 전에 스프링 없이 나사 물림과 고리 여유를 확인한다. 금속 스페이서의 실제 지름과 길이 및 코일 양끝 형상을 측정한다. 이전 S에 조립된 부품을 쓴다면 형상 변경 부품은 P10·P28이고 나머지 경량화는 출력 설정 차이이므로 질량을 다시 재야 한다.
3. 2167은 무릎과 허벅지가 동시에 움직인다. 전원 분리 후 두 관절을 구속하고 보호구와 고정구를 사용한다. 공중에서 과신장되는 조합을 피하기 위해 K축을 −24~39.2°로 두며 H가 10°를 넘으면 K 하한을 연동해 높인다. 수동 조작은 고리 길이 66.1~100 mm도 함께 지켜야 한다. 관절을 직접 움직이는 네이티브 CAD에는 두 축의 조합 제한이 강제로 걸리지 않는다.

"""
    more=f"""
## 검증 자료

- [SolidCraft 전신 검증](evidence/full-build.json)에서 솔리드 1,344개, STEP 형상 1,344개, 구동 12축 및 들기·앉기·보행 195개 자세를 확인했다.
- [가상일 검산](evidence/virtual-work.json)에서 두 핀이 움직일 때 저장 에너지의 미분과 인장력의 모멘트를 비교했다. {verify['legs']:,}개 다리 자세, 최대 차이 {verify['peak_error']:.2e} N·m다.
- [스프링 축](evidence/cartridge.json) · [조립 경로](evidence/mount-spring.json) · [공구 경로](evidence/driver.json) · [단일 다리](evidence/leg-fit.json) · [전신](evidence/body-fit.json) · [최대 부하 단일 다리](evidence/peak-leg.json) · [최대 부하 전신](evidence/peak-body.json). 동심 구멍의 면 분할 오차와 실제 체적 겹침을 구분했다. 메시 표본 사이 연속 구간이나 출력 수축 및 인서트 장착 오차까지 보장하지 않는다.
- [뷰어 검사](viewer/whole/qa.json) · [구동 계산 대조](evidence/loads-check.json). 실제 인쇄 및 하중 시험 전이다. 현장 시험에서 원래 부품과 다른 힘, 체결 불량, 마찰이나 과열이 보이면 구동을 멈춘다.
"""
    (ROOT/'PROJECT.md').write_text(html+steps+more,'utf8')
if __name__=='__main__':render()

