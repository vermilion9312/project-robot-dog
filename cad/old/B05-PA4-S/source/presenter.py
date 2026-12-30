from leg import *
steps=[
('고정판과 벌림축','P01에 5개 인서트를 넣고 나사를 시험합니다. M6 두 세트로 수직 지그에 고정합니다. 피치 64 mm입니다.'),
('벌림 모터','단독으로 중립을 확인한 뒤 전원을 분리합니다. 전선만 홈에 눕히고 모터 귀를 M3×8과 와셔 4세트로 조입니다. 정면을 향한 출력축에 혼을 답니다.'),
('어깨 프레임','P02의 인서트 14개와 P03·04의 안쪽 인서트 4개를 설치합니다. P10을 P02 뒤에 M3×12와 와셔 4세트로 조입니다.'),
('피치 모터 두 개','다리 모듈은 작업대 위에서 조립합니다. 허벅지와 로커용 서보의 플러그를 한 개씩 중앙 창에 먼저 통과시킵니다. 선을 하단 홈에 눕히고 귀 8곳을 체결한 뒤 금속 혼과 중앙 나사를 설치합니다.'),
('가드와 브리지','P17과 P22는 M3×8 둥근머리로, P11은 M3×12 둥근머리로 고정합니다.'),
('허벅지와 로커','P15에 M3×8 네 개를 씁니다. H 혼 위에 P14의 넓은 턱, P07, P05 순으로 놓고 M3×12 네 개로 조입니다. P07이 독립 회전해야 합니다.'),
('짧은 링크와 무릎','P16에 MR105ZZ, 길이 3 부싱, 내륜 양쪽에 각각 ZC-A3615 심 한 개를 씁니다. P06 무릎에는 625ZZ와 길이 4 부싱을 넣습니다. Ø7 평와셔를 머리 쪽 한 개, 반대쪽 세 개로 조립합니다. 실드가 눌리면 중단합니다.'),
('발과 장식','끼워 본 뒤 P12와 P13을 소량의 적합한 접착제로 고정합니다. 기구 시험 중에는 생략해도 됩니다. P19의 고정 탭을 P06에 M3×8와 와셔로 고정합니다.'),
('77.88 mm 일체형 링크','P08 두 자리 모두 포켓의 큰 입구가 바깥을 향하게 합니다. 625ZZ와 길이 4 부싱을 넣고, 각각 Ø7 와셔 1개와 3개로 내륜을 받칩니다. M3×12로 위는 P07에 아래는 P06에 연결합니다.'),
('벌림축에 조립','모듈을 받치고 P03을 벌림 혼과 P10 앞쪽에, P04를 반대편 625ZZ 축과 P10 뒤쪽에 고정합니다. 배선과 자유 회전을 확인한 후 시험을 마치고 전원을 끈 뒤 P20과 P21을 탈부착 테이프로 고정합니다.')]
from build import *
steps[0]=('몸통 결합과 벌림축','인서트를 먼저 넣습니다. F01·02 사이에 0.44 mm 틈을 두고 F03·04로 두 바닥을 연결합니다. 바닥 체결 28곳은 모두 M3×8 둥근머리와 Ø7×0.5 와셔를 씁니다. 프레임 8곳과 범퍼 4곳을 먼저 체결합니다.')
steps[1]=('벌림 모터','단독으로 중립을 확인하고 전원을 분리합니다. 선을 P01 아래 홈으로 빼고 서보 귀를 M3×8과 와셔 4세트로 조입니다. 전방을 향한 출력축에 혼을 답니다.')
steps[4]=('가드와 브리지','P22 위쪽을 P17의 두 턱 안에 끼우고 Ø7 와셔와 M3×8 둥근머리 두 개를 가드에 넣습니다. 양끝이 열린 5.7 mm 인서트 뒤로 나사 끝이 0.35 mm 지나가도록 구멍 깊이를 확인합니다. P02에 맞춰 몸쪽으로 밀고 P11을 M3×12 둥근머리와 와셔 두 세트로 고정합니다.')
steps[5]=('허벅지와 로커','P15와 P03의 원판 혼에 M3×8 둥근머리를 각각 네 개 사용합니다. 허벅지에는 P14, P07, P05 순으로 놓고 M3×12 둥근머리 네 개로 고정합니다. P07의 회전을 확인합니다.')
steps[6]=('짧은 링크와 무릎','P16은 MR105ZZ와 길이 3 부싱, 양쪽 Ø6×1.5 심을 씁니다. 무릎은 625ZZ와 길이 4 부싱, 안쪽 Ø7×0.5 와셔 세 개와 머리 쪽 Ø6×0.2 심 한 개를 씁니다. 축은 모두 M3×12 둥근머리입니다.')
steps[7]=('발과 기판','P19를 P06에 M3×8 둥근머리와 와셔로 고정합니다. P09·12·13은 접착합니다. 메인 기판은 J9와 J11이 앞쪽을 향하도록 놓고 절연 와셔와 M3×8 둥근머리를 씁니다.')
steps[8]=('77.88 mm 링크와 벌림축','P08 양끝과 P04에는 625ZZ와 길이 4 부싱, M3×12 둥근머리를 씁니다. 내륜에 Ø7×0.5 와셔를 머리 쪽 한 개, 반대쪽 세 개씩 둡니다. 외륜과 실드가 눌리지 않는지 확인합니다.')
steps[9]=('다리 장착','작업대에서 P03을 벌림 혼에, P04를 반대편 625ZZ 축에 먼저 조입니다. P10 안쪽에서 두 브래킷에 각각 M3×8 두 개를 조입니다. 각 다리의 P01을 아래에서 M3×8 둥근머리와 와셔 네 세트로 고정합니다. 바닥면에 자를 대고 돌출을 확인합니다. 가동 시험 후 P20·21을 탈착식 테이프로 고정합니다.')
steps.append(('점검 덮개','배선을 슬롯에 묶고 가동부에 여유를 둡니다. F11·12에 F14·15를 얹고 각각 M3×12 둥근머리 네 개와 와셔로 조입니다. 중앙 F13은 M3×8 둥근머리 네 개를 씁니다.'))
steps.append(('A형 배터리 덮개','몸통 중앙의 F13은 M3×8 네 개, 교환 덮개 F16은 M3×8 두 개로 고정합니다.'))
def motion_data():
    from hashlib import sha256
    data=read('evidence/routines.json')
    report=read('evidence/routine-load.json')
    check=read('evidence/routine-check.json')
    assert check['clear'] and check['motion_sha256']==report['sha256']['routines.json']==sha256((D/'evidence/routines.json').read_bytes()).hexdigest()
    # Linear locomotion is played continuously. Only turns have a finite count.
    for key in ['back','left','right']:
        data[key]['cycles']=None
    loads={}
    for k,a in data.items():
        x=report['routines'][k]['frames']
        assert len(a['frames'])==len(x)
        loads[k]=[[(round(j['nominal']['peak_Nm'],4) if j['nominal']['peak_Nm'] is not None else None),j['nominal']['peak_leg'],j['nominal']['peak_axis']] for j in x]
    for k,x in read('evidence/torque.json')['paths'].items():
        loads[k]=[[round(j['peak_Nm'],4),j['critical_leg'],'RHK'[int(j['critical_axis'])]] for j in x['frames']]
    return dict(routines=data,loads=loads,stall=report['stall_Nm'])

def model():
    m=assembly()
    angles=[sample(i) for i in range(33)]
    dump('model.json',dict(**motion_data(),paths=read('evidence/torque-paths.json'),bodies=list(m.meta.values()),steps=[dict(title=t,text=b) for t,b in steps],samples=[poses(i) for i in range(33)],angles=angles,phi=[solution(t)[1] for t in angles],foot=(stations['FR'][0]+FOOT).tolist()))
    print(len(m.meta),Counter(i['category'] for i in m.meta.values()))
if __name__=='__main__':model()

