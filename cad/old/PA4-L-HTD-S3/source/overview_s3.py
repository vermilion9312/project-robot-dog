"""Build the S3 index from the checked assembly, print and load records."""
from load_math import *
from load_text import NAMES
def render():
    d=read(OUT/'loads.json')
    r=read(OUT/'s3-margin.json')
    c=read(OUT/'edge-crosscheck.json')
    a=read(OUT/'landing.json')
    motion=read(OUT/'virtual-work.json')
    geo=read(OUT/'full-build.json')
    assert c['hashes']['loads']==r['source']==digest(OUT/'loads.json')
    assert geo['sha256']['PA4-L-HTD-S3.sc']==digest(ROOT/'PA4-L-HTD-S3.sc')
    source=(PREV/'PROJECT.md').read_text('utf8')
    keep=source[source.index('## 구조와 기준면'):source.index('## 검증 자료')]
    keep=keep.replace('M3×60 심재','M3×60 심재').replace('P19, P12','[P19를 나사로 체결](print/ANKLE.md)하고 P12')
    keep=keep.replace('[스프링 받침과 연결부 확대](viewer/whole/Spring-kit.png)','[스프링 받침과 연결부 확대](Robot.html#spring)')
    stress=c['rollSensitivity']
    peak=stress['nominal_all_reactions_105']['peak']
    gross=stress['heavy_all_reactions_105']['peak']
    force=stress['nominal_extreme_force']['peak']
    def entry(k):
        m=d['modes'][k]
        row=m['edge']['axisPeaks']
        return '|'+NAMES[k]+'|'+'|'.join(f'{x:.3f}' for x in [*row,LIMIT-row[0]])+'|'
    chart=chr(10).join(entry(k) for k in ['walk','crawl','back','left','right','turnleft','turnright'])
    msg=f"""# PA4-L-HTD-S3 · 모서리 하중과 낮은 포복

[전진 자동 반복](Robot.html) · [낮은 포복](Robot.html#crawl) · [발 접점 확대](Robot.html#ankle) · [벌림축 최악 자세](Robot.html#critical) · [토크 비교](Robot.html#margins)

[SolidCraft 전신](PA4-L-HTD-S3.sc) · [전신 STEP](PA4-L-HTD-S3.step) · [오른앞 다리](FR.sc) · [다리 뷰어](Leg.html) · [부품표](BOM.csv) · [K1 Max 출력](print/README.md) · [계산 및 민감도](TORQUE.md)

![PA4-L-HTD-S3 전신](viewer/whole/Whole.png)

HTML을 처음 열면 전진 동작이 반복 재생된다. 발끝 경로선은 처음에 꺼져 있다. 별도 프로그램 설치나 인터넷 연결 없이 직접 열 수 있다. 동작 시험은 운동학 미리보기이며 서보로 명령을 보내지 않는다.

## S2에서 전환하기

- HTD-45H 12개, 두 혼 지지, 차체 외장, 링크 길이와 KSSC 스프링 두 종류를 유지했다. 완성 질량은 {d['kg']:.3f} kg으로 추산했다. 중량 상한 감도는 {d['heavyKg']:.3f} kg이다.
- **바뀐 출력물은 각 다리 P01·P06·P19**다. 좌우의 01·03·07 배치를 확인한다. 기존 부품을 쓸 때는 해당 세 부품만 골라 앞뒤 좌우 각 한 세트씩 출력한다. 새로 살 연장 볼트나 기계 가공물은 없다.
- [P06과 TPU 패드](print/ANKLE.md)의 접지 중심이 한쪽당 33 mm 안으로 들어갔다. 몸통과 다리의 외측 실루엣은 유지한다. 보행 중 가로 지지폭은 줄어들며 바닥이 기울면 한쪽으로 넘어지기 쉽다.
- [P01의 압축 스프링 홈](print/CARTRIDGE.md)은 상부에 3 mm 더 들어가 있다. P10, P27, P28, M3×60 심재와 하단 풀림방지 너트는 S2와 같다. 코일 길이는 중립 45.5 mm다. [−6°](Cartridge/S-closed.sc) · [중립](Cartridge/S-neutral.sc) · [+6°](Cartridge/S-open.sc)
- [허벅지 인장 스프링](print/TENSION.md)의 양끝 길이는 {motion['min']:.2f} ~ {motion['max']:.2f} mm다. 검토한 제어 범위는 66.1 ~ 100 mm다. 수동 조작에서는 H가 10°를 넘을 때 K 하한이 함께 올라가야 한다. CAD의 개별 관절 한계만으로 두 축의 연동 제한이 보장되지는 않는다.

![받침과 발 접점](viewer/whole/Ankle.png)

## 보행과 토크

일반 전진과 포복 모두 4초에 52 mm 전진한다. 포복은 일반 전진보다 몸통을 24 mm 낮추고 발을 최대 8 mm 든다. 옆걸음은 14 mm, 회전은 5°이며 한 주기는 3.8초다.

|양쪽 모서리 조건|벌림 R|허벅지 H|무릎 K|R 여유|
|---|---:|---:|---:|---:|
{chart}

모두 N·m 단위다. 벌림축의 최대값은 S2 접지 16종 {r['old'][0]:.3f}, 포복을 포함한 S3 접지 17종 {r['new'][0]:.3f}이다. {c['count']:,}개 모서리 조합에서 최소 지지 여유는 {r['minSupport']:.2f} mm다. 기준 {LIMIT:.4f} N·m는 11.1 V 최대 토크의 30%로 정한 개발 목표다. 제조사가 정한 연속 정격이 아니다.

네 발의 가능한 하중 편중까지 포함하면 벌림축 {r['extreme'][0]:.3f} N·m이다. 여기에 스프링 힘 ±10%와 지면반력 5% 증가를 동시에 적용하면 {peak:.3f} N·m이며, 같은 조건에서 질량까지 상한으로 올리면 {gross:.3f} N·m이다. 허벅지축은 편중 조건에서 {r['extreme'][1]:.3f} N·m이므로 여유가 {LIMIT-r['extreme'][1]:+.3f} N·m다. 극단적인 하중 분배에서 이 축을 우선 점검한다.

## 확인한 범위

- SolidCraft에서 전신을 다시 생성해 닫힌 솔리드 {geo['bodies']:,}개, 관절 {geo['joints']}개, 구동축 {geo['drive_axes']}개와 STEP 솔리드 수를 대조했다. 네이티브 조립체의 스프링은 중립 참조 형상이다. 동작에 따른 변형은 HTML과 계산에서 확인한다.
- [일반·포복·관절 한계](evidence/body-fit.json)와 [토크 최대 자세](evidence/peak-body.json)는 표본 기반 기하 검사다. [벌림 스프링 49개 각도](evidence/cartridge.json), [예압 조립](evidence/mount-spring.json), [공구 진입](evidence/driver.json), [크랭크 가드](evidence/guard-gap.json) 검사를 별도로 수행했다. 일반 검사 36자세와 피크 검사 96개 항목에는 중복 자세가 있다. 모든 중간 자세의 무간섭을 보증하지 않는다.
- [발바닥 검사](evidence/landing.json)에서 접지 다리 {a['analysed']:,}개 표본의 경질 부품과 평면 사이 최솟값은 {a['minHard']:.2f} mm, 금속 부품은 {a['minMetal']:.2f} mm다. TPU 변형 전의 값이다. 편중 한계에서 한 발의 최대 수직반력은 {force:.2f} N이다. 받침 이동 33 mm로 생기는 추가 굽힘 모멘트 규모는 최대 {force*.033:.3f} N·m이다. 받침 뿌리, 적층 방향과 탭 강도는 시편 검증이 필요하다.
- 프린터 출력, 실물 하중·발열·마찰·피로와 낙하 시험은 수행하지 않았다. 하중을 지지하고 오른쪽 앞다리부터 조립해 접지와 공중 동작을 각각 확인한다.

{keep}
## 자료 사용

전신과 오른쪽 앞다리 HTML은 오프라인 파일이다. 데스크톱과 모바일에서 로컬 파일 열기를 지원하는 브라우저로 확인한다. SolidCraft 네이티브 파일과 STEP, 출력할 STL·3MF는 독립 파일이다. 계산을 처음부터 재생성할 때는 원래 작업공간의 B05-PA4-L, PA4-L-HTD-S2 등 앞선 설계 자료와 SolidCraft CLI가 필요하다.
"""
    (ROOT/'PROJECT.md').write_text(msg,'utf8')
if __name__=='__main__':render()
