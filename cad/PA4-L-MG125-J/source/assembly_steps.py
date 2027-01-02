"""Assembly script shared by the interactive viewer and paper instructions."""
from pathlib import Path
import json,re
p=Path(__file__).resolve().parents[1]/'evidence'
leg,frame=(json.loads((p/(k+'-meta.json')).read_bytes()) for k in ['leg','frame'])
steps=[]
def add(title,text,parts,hardware='',tap='',note='',camera='leg',focus='',group='FR'):
    prefix=group+'_' if group else ''
    def match(s):
        out=[]
        for name in s.split():
            found=[prefix+n for n in (leg if group else frame) if re.fullmatch(name,n)]
            assert found,(title,name)
            out+=found
        return out
    d=dict(title=title,text=text,parts=match(parts),camera=camera)
    if hardware:d['hardware']=hardware
    if tap:d['tap']=tap
    if note:d['note']=note
    if focus:d['focus']=d['parts']+match(focus)
    steps.append(d)
add('오른쪽 앞다리 준비','부품을 분리한 상태에서 다리 한 개당 42곳에 M3×0.5 손탭을 냅니다. P01 바닥의 Mount 네 곳에는 황동 인서트를 수직으로 넣어 표면과 맞춥니다.','P01_Dock I_Mount.*','손탭 Ø2.50 · 인서트 M3×5×4.2 4개','P01_Dock','인서트 자리는 Ø4 깊이 6 mm이며 뒤쪽은 Ø3.4입니다. 금속 혼과 축 부싱, 볼트 통과 구멍은 가공하지 않습니다.',camera='base')
add('벌림 모터 R 고정','세 모터의 무부하 중립과 회전 방향을 확인하고 전원을 분리합니다. P03을 열어 둔 채 R을 P01에 끼우고 배선을 빼낸 뒤 양쪽 귀를 번갈아 조입니다.','R_(Servo|Ear.|Boss|Spline) B_REar.','MG996R 1개 · M3×8 4개','P01_Dock','혼과 피니언은 다음 덮개를 닫은 뒤에 장착합니다.',focus='P01_Dock')
add('벌림축 앞판 닫기','P03의 개구에 R축을 맞추고 아래에서 두 나사를 조입니다. 전선 피복이 눌리지 않는지 확인합니다.','P03_Flank B_Flank.','M3×8 2개','P03_Flank','구멍 깊이 7.15 mm에 나사가 6.31 mm 들어갑니다. 바닥에 닿으면 멈춥니다.','base','P01_Dock R_Servo')
add('R 혼과 피니언','스플라인과 중립 표시를 맞춰 금속 혼과 외경 24.20 mm 피니언을 조립합니다. 혼 중앙은 모터에 맞는 전용 나사로, 둘레는 PCD 14 mm의 기존 금속 나사산에 고정합니다.','R_(Neck|Horn|OEM) G_RPinion B_RPin.','금속 혼 1개 · 중앙 나사 1개 · M3×8 4개',note='뒤로 나온 나사 끝이 케이스에 닿지 않아야 합니다.',camera='front',focus='P03_Flank')
add('허벅지 H와 무릎 K','별도로 P02에 두 모터를 세웁니다. 케이스가 아래로 향하고 축이 오른쪽 외측을 향하도록 합니다. 출력축은 같은 높이로 중심 간격 35 mm입니다.','P02_Cradle [HK]_(Servo|Ear.|Boss|Spline) B_[HK]Ear.','MG996R 2개 · M3×8 8개','P02_Cradle','각 귀의 밑구멍은 분리 상태에서 뒤쪽으로 접근할 수 있습니다.','right')
add('H·K 혼과 피니언','H에는 외경 26.40 mm, K에는 23.25 mm 피니언을 씁니다. 각각 혼 중앙과 둘레 네 곳을 먼저 고정하고 볼트 머리 높이를 확인합니다.','[HK]_(Neck|Horn|OEM) G_[HK]Pinion B_[HK]Pin.','금속 혼 2개 · 중앙 나사 2개 · M3×8 8개',note=' H 내접 섹터를 끼우면 피니언 나사에 접근하기 어렵습니다.',camera='right',focus='P02_Cradle')
add('벌림 양쪽 지지축','R 섹터와 P04에 각각 625ZZ를 넣고 안쪽에 Ø7×0.5 심 세 장, 내륜에 3×5×4 부싱, 바깥에 평와셔를 댑니다. 양쪽 암을 P02에 두 곳씩 연결하고 축을 고정합니다.','G_RSector P04_Idler R[DS]_.* [WB]_R[DS]Pivot B_R[DS][12]','625ZZ 2개 · M3×14 2개 · M3×8 4개','P02_Cradle','R 섹터 축은 P03에, 반대편 P04 축은 P01에 체결합니다.',focus='P02_Cradle P01_Dock')
add('H·K 섹터 안착','각 축에 안쪽 3×6×1 심, MR105ZZ 두 개와 3×5×8 부싱, 바깥 3×6×0.2 심 순으로 조립하고 P02에 잠급니다. 중립에서 치형을 맞추고 내륜만 고정합니다.','G_[HK]Sector [HK]_(Outer.|Inner.|Sleeve|Shim2?) B_[HK]Pivot','MR105ZZ 4개 · M3×16 2개','P02_Cradle','H 피니언 볼트 머리와 섹터 사이 설계 틈은 0.44 mm입니다. 외륜이 걸리거나 판이 닿으면 중단합니다.','right','G_[HK]Pinion')
add('보조 스프링 받침','H와 K 섹터의 M3 자리에는 각각 길이 5.10 mm 띄움 부싱, Ø12×0.5 아래 와셔, Ø6×2 걸이 부싱, 위 와셔를 댑니다. 고리는 무부하 확인 후 끼웁니다.','[HK]Tie_.* B_[HK]Tie','M3×16 2개','G_HSector','지금은 핀 위치와 도구 접근만 확인합니다. 각 섹터의 출력 나사 네 곳와 구분합니다.',focus='G_[HK]Sector')
add('벌림 스프링 받침','P01의 RTie에는 11 mm, P04의 RLever에는 3.05 mm 띄움 부싱을 맞춥니다. Ø10×0.5 와셔 두 장 사이에 Ø6×2 걸이 부싱이 들어갑니다.','RTie_.* RLever_.* B_RTie B_RLever','RTie M3×20 1개 · RLever M3×14 1개','P01_Dock','RTie는 나사 진입면에서 짧은 선단의 마무리 탭으로 가공합니다.','rear','P01_Dock P04_Idler')
add('상부 커버와 브리지','P17과 P11을 배선과 기어가 닿지 않게 맞추고 위에서 P02에 고정합니다. 선이 당겨지지 않도록 회전 여유를 남깁니다.','P17_Cowl P11_Bridge B_Roof.','M3×8 2개','P02_Cradle','Roof 구멍 두 곳은 깊이 7.15 mm입니다.','top','P02_Cradle')
add('허벅지와 로커','P14 허브에 P07을 먼저 끼웁니다. P05와 P14를 H 섹터에 맞추고 Ø16.4 볼트 원의 네 나사를 대각선 순서로 조입니다. P07이 따로 회전하는지 봅니다.','P14_Hub P07_Rocker P05_Thigh B_HDisc.','M3×20 4개','G_HSector','M3 탭은 H 섹터에만 냅니다. P05와 허브는 통과 구멍입니다.','right','G_HSector')
add('무릎 크랭크','P15를 K 섹터의 중립 각도에 맞춥니다. A축과 30° 회전된 구멍 배열을 맞춘 후 Ø16.4 볼트 원의 네 곳을 조입니다.','P15_Crank B_KDisc.','M3×14 4개','G_KSector',camera='right',focus='G_KSector')
add('연결봉 A와 B','P16의 양 끝에 MR105ZZ와 3×5×3 부싱을 넣고 각 베어링 양쪽에 3×6×1.5 심을 한 장씩 댑니다. A는 P15, B는 P07에 연결합니다.','P16_Coupler [AB]_(Outer|Inner|Sleeve|Thin.) B_[AB]Axle','MR105ZZ 2개 · A M3×16 · B M3×14','P15_Crank','B 구멍은 P07을 끼우기 전에 뒷면에서 탭을 냅니다.',focus='P07_Rocker P15_Crank')
add('무릎 회전축 N','P06에 625ZZ와 3×5×4 부싱을 넣습니다. 안쪽 Ø7×0.5 심 세 장과 바깥 Ø6×0.2 심을 맞추고 P05에 체결합니다.','P06_Shin N_.* [BW]_NAxle','625ZZ 1개 · M3×16 1개','P05_Thigh','볼트를 조였을 때도 종아리가 걸리지 않아야 합니다.',focus='P05_Thigh')
add('긴 링크 U와 L','P08 양쪽에 A·B와 같은 베어링, 부싱과 심을 넣습니다. 위쪽 U는 P07의 깊이 12 mm 구멍에 9 mm 들어갑니다. 아래쪽 L은 P06의 입구 단차 2 mm 뒤로 5 mm 물립니다.','P08_Link109 [UL]_.* B_[UL]Axle','MR105ZZ 2개 · U M3×16 · L M3×14','P07_Rocker','U축은 막힌 구멍입니다. L의 Ø4 입구를 깊게 깎지 않습니다.',focus='P07_Rocker P06_Shin')
add('발바닥 별도 장착','모터 조립만 할 때는 이 단계를 건너뜁니다. 별도로 준비한 P19 TPU 패드에 평와셔를 대고 P06에 고정합니다.','P19_Sole [BW]_Toe','M3×8 1개 · 평와셔 1개','P06_Shin','TPU 패드는 별도 부품입니다. 패드 없이 지면 보행을 시험하지 않습니다.',focus='P06_Shin')
add('무부하 확인과 스프링','다리를 받친 상태에서 먼저 스프링 없이 모터 한 대씩 저속으로 시험하고 전원을 분리합니다. 지그로 양 끝을 받치고 스프링 고리를 각 Ø6 핀의 두 와셔 사이에 걸어 고정합니다.','Roll_.* Knee_.*','R AWU10-50 1개 · H–K AWU12-80 1개',note='조립 중에도 권장 신장량 R 18.41 mm, H–K 34.79 mm를 넘지 않게 합니다. 핀 기울어짐과 고리 걸림이 있으면 멈춥니다.',focus='RTie_Pin RLever_Pin HTie_Pin KTie_Pin')
add('한 다리 마감','먼저 P09·P12·P13과 P20·P21을 가조립합니다. 피니언 볼트, 링크, 배선과 간섭이 없는지 본 뒤 마감합니다. 한 다리만 시험할 때는 여기서 마칩니다.','P09_ThighInlay P12_Bezel P13_Inlay P20_HCover P21_KCover',note='감속기와 링크에 저항이 있으면 전원으로 밀어붙이지 않습니다. 실물 조립과 하중 시험은 별도로 필요합니다.',camera='right',focus='P05_Thigh P06_Shin')
steps.append(dict(title='나머지 세 다리',text='왼쪽 앞다리, 오른쪽 뒷다리, 왼쪽 뒷다리에도 앞 단계를 반복합니다. 좌측은 Y축 대칭으로 만들고 앞뒤 무릎의 굽힘 방향은 같게 맞춥니다. 케이블에 다리와 축 이름을 표시합니다.',parts=[side+'_'+n for side in ['FL','RR','RL'] for n in leg],hardware='MG996R 9개 · 다리 부품 3세트',note='좌우 서보 중립과 명령 방향은 각각 확인합니다.',camera='hero'))
def body(title,text,parts,*args,**kw):
    if len(args)<4:kw.setdefault('camera','hero')
    add(title,text,parts,*args,group='',**kw)
body('전후 바닥 연결','F07 뒤쪽 여섯 곳을 포함해 몸통 22곳에 손탭을 내고 인서트 24개를 각 부품에 먼저 설치합니다. F19에 8개, F01·F02에 각 4개, F03·F04·F07·F08에 각 2개입니다. F01과 F02의 분할선을 맞추고 F19를 댑니다. 아래에서 와셔를 넣은 나사 여덟 개를 대각선 순서로 조입니다.','F01_Front F02_Rear F19_Keel I_Splice.* I_Crown.* [BW]_Splice.*','M3×8 8개 · 평와셔 8개','F19_Keel','바닥 두께 1.2 mm인 부분을 누르지 말고 리브를 받칩니다. 기판 받침은 F01 여섯 곳과 F02 두 곳에만 탭을 냅니다.','base')
body('네 다리 고정','네 모듈의 P01을 바닥 안착면에 맞추고 한 다리에 네 곳씩 아래에서 체결합니다. 배선은 몸통 안으로 먼저 빼고 굴곡 여유를 줍니다.','[BW]_Dock.*','M3×8 16개 · 평와셔 16개',note='P01에 설치한 인서트 16곳에 체결합니다. 볼트가 알맞게 물리고 바닥에 걸리지 않는지 확인합니다.',camera='base',focus='F01_Front F02_Rear')
body('양쪽 외장 장착','F03과 F04를 양쪽에 대고 모터 케이블을 안쪽으로 정리합니다. 아래에서 고정한 다음 F05·F06의 위치를 맞춥니다.','F0[3-6]_.* I_Wing.* [BW]_Wing.*','M3×8 4개 · 평와셔 4개','F03_Right',camera='base')
body('헤드 기판과 고정판',
     'XIAO에 안테나와 사용할 microSD를 먼저 장착하고 USB를 위로 둡니다. 핀 헤더 없이 낮게 배선합니다. F07 뒤에서 청색 OLED는 4핀을 위로, 하단 FPC 홈을 아래로 맞춥니다. 검정 VL53L1X는 6핀을 아래로 두고 양쪽 귀의 구멍을 돌기에 끼웁니다.\n'
     '오른쪽 F20은 Optic1·2, 중앙 F21은 3·4, 왼쪽 F20은 5·6에 맞춰 뒤에서 교대로 조입니다. 렌즈와 센서 창을 비우고 F09와 F18을 앞에 붙입니다.',
     'F07_Bow F18_Chin F09_Optic F20_Eye_[LR] F21_Centre B_Optic[1-6] I_EndF.* PCB_(OLED.*|ToF.*|Range.*|Cam.*|Barrel|Rim|Lens|Pupil|Pixels.*)',
     'M3×8 6개 · XIAO ESP32S3 Sense 1개 · I²C OLED 2개 · VL53L1X 3개',
     'Optic1','고정판이 F07 나사 받침에 닿으면 멈춥니다. 유리와 하단 플렉스 케이블, 렌즈와 전선이 눌리지 않는지 확인합니다.','back')
body('앞뒤 범퍼 체결','전면 케이블을 안쪽으로 보낸 뒤 앞 범퍼와 F08·F10 후면 모듈을 바닥에 맞춥니다. 아래에서 각 두 곳을 체결합니다.','F08_Stern F10_Service I_EndR.* [WB]_End.*','M3×8 4개 · 평와셔 4개','F07_Bow',camera='base',focus='F07_Bow F01_Front F02_Rear')
body('통합 기판 고정','배터리와 F13을 장착하기 전에 168×90×1.6 mm 통합 기판을 위에서 내립니다. 양옆 홈을 어깨 지지대에, Ø13 구멍 두 개를 상판 기둥에 맞춥니다. F01 여섯 곳과 F02 두 곳에 기판이 평평하게 닿으면 대각선 순서로 조입니다.',
     'PCB_Unified B_PCB(Main|Head)[1-4]','M3×8 8개','PCBMain1',
     '기판의 Ø3.56 구멍은 볼트 통과용입니다. Ø13 구멍과 기존 후방 전원 보드 자리에는 나사를 넣지 않습니다.','board')
body('실장 높이와 배선 확인','기판 실장은 장착 전에 마칩니다. 표시된 부품은 공간 확인용입니다. 전면 카메라·화면·거리 센서와 모터의 배선을 연결하고 회전부에서 떨어뜨립니다.',
     'PCB_(CPU|PWM|Port.*|Loom|Vision|FFC.*|Fin.*|Bus)',
     note='배터리 아래는 기판 윗면에서 6.5 mm 이하를 권장합니다. 높은 부품은 앞쪽 73 mm 구역에 두고 플러그와 전선이 덮개에 눌리지 않는지 확인합니다.',
     camera='board',focus='PCB_Unified')
body('중앙 프레임 고정','정비할 수 있도록 커넥터와 배선을 정리합니다. F13을 좌우 측면 상부에 올려 각 두 곳씩 고정합니다.','F13_Spine B_Spine.*','M3×8 4개','F04_Left',camera='top')
body('상부 외장 닫기','F11·F12를 전후로 올리고 F14·F15에 평와셔를 넣습니다. 나사 머리가 오목한 자리 안에 있는지 확인합니다.','F11_Hood F12_Trunk F14_TrussF F15_TrussR [WB]_Crown.*','M3×14 8개 · 평와셔 8개','F01_Front',camera='top')
body('배터리 가조립','전원을 분리한 상태로 79×33×26 mm 팩을 놓고 15 mm 스트랩을 고정합니다. 커넥터가 덮개나 팩을 누르지 않게 합니다.','BAT_.*','3S 팩 1개 · 스트랩 1개',note='3S 팩을 서보에 직접 연결하지 않습니다. 서보용 별도 전원과 보호 회로, 전선 정격을 먼저 검증합니다.',camera='top',focus='F13_Spine')
body('해치와 최종 점검','F16과 F17을 맞춰 F13에 고정합니다. 몸통을 받친 채 한 축씩 중립과 동작 방향을 확인합니다. 균열, 나사 풀림, 과열, 전압 강하와 치면 걸림이 없을 때만 다음 시험으로 넘어갑니다.','F16_Hatch F17_Grip B_Hatch.*','M3×8 4개','F13_Spine','화면 동작은 시뮬레이션입니다. 출력물의 나사 강도와 실제 보행은 검증되지 않았습니다.')
allparts=[n for s in steps for n in s['parts']]
expected=set(frame)|{k+'_'+n for k in ['FR','FL','RR','RL'] for n in leg}
assert len(steps)==31 and steps[23].get('tap')=='Optic1'
assert set(steps[25]['parts'])=={'PCB_Unified'}|{'B_PCB'+g+str(i) for g in ('Main','Head') for i in range(1,5)}
assert len(expected)==len(allparts) and set(allparts)==expected,(len(allparts),expected-set(allparts))
(p/'assembly-steps.json').write_text(json.dumps(steps,ensure_ascii=False,indent=2),encoding='utf8')
print(len(steps),len(allparts))
