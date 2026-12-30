from leg import *
steps=[
('고정판과 벌림축','P01에 5개 인서트를 넣고 나사를 시험합니다. M6 두 세트로 수직 지그에 고정합니다. 피치 64 mm입니다.'),
('벌림 모터','단독으로 중립을 확인한 뒤 전원을 분리합니다. 전선만 홈에 눕히고 모터 귀를 M3×8과 와셔 4세트로 조입니다. 정면을 향한 출력축에 혼을 답니다.'),
('어깨 프레임','P02의 인서트 14개와 P10의 측면 인서트 4개를 설치합니다. P10을 P02 뒤에 M3×16과 와셔 4세트로 조입니다.'),
('피치 모터 두 개','다리 모듈은 작업대 위에서 조립합니다. 허벅지와 로커용 서보의 플러그를 한 개씩 중앙 창에 먼저 통과시킵니다. 선을 하단 홈에 눕히고 귀 8곳을 체결한 뒤 금속 혼과 중앙 나사를 설치합니다.'),
('가드와 트러스','P22 위쪽을 P17의 두 턱 안에 끼운 다음 P23·24에 와셔와 M3×12 두 세트를 체결합니다. 하판과 윗턱을 P02에 맞춰 바깥에서 몸쪽(+Y)으로 수평으로 밀고 P11을 M3×14와 와셔 두 세트로 고정합니다.'),
('허벅지와 로커','P15에 M3×8 네 개를 씁니다. H 혼 위에 P14의 넓은 턱, P07, P05 순으로 놓고 M3×20 네 개로 조입니다. P07이 독립 회전해야 합니다.'),
('짧은 링크와 무릎','P16 양끝에 623ZZ를 넣고 각 내륜 양쪽에 소형 칼라 하나씩 대고 P15와 P07에 M3×12로 조입니다. P06 레버 끝에 인서트를 넣습니다. 무릎에 625ZZ, 슬리브, 칼라를 맞춰 M3×12와 와셔로 P05에 연결합니다. 실드를 누르지 않아야 합니다.'),
('발과 장식','끼워 본 뒤 P12와 P13을 소량의 적합한 접착제로 고정합니다. 기구 시험 중에는 생략해도 됩니다. P19의 고정 탭을 P06에 M3×12와 와셔로 고정합니다.'),
('109 mm 연결봉','보호관 중앙에 P18을 고정하고 양쪽 로드 엔드에 너트와 전산볼트를 조립합니다. J01로 축간 109 mm를 맞춥니다. 위는 P07에, 아래는 P06에 칼라를 대고 M3×12와 와셔로 고정합니다.'),
('벌림축에 조립','모듈을 받치고 P03을 벌림 혼과 P10 앞쪽에, P04를 반대편 625ZZ 축과 P10 뒤쪽에 고정합니다. 배선과 자유 회전을 확인한 후 시험을 마치고 전원을 끈 뒤 P20과 P21을 탈부착 테이프로 고정합니다.')]
def model():
    m=Machine().assembly()
    states=read('evidence/poses.json')
    angles=[sample(i) for i in range(33)]
    dump('model.json',dict(bodies=list(m.meta.values()),steps=[dict(title=t,text=b) for t,b in steps],
        samples=states,angles=angles,phi=[solution(t)[1] for t in angles],foot=FOOT))

def meshdata(path=D/'mesh.json'):
    # Decode one SolidCraft body at a time, keeping peak memory low.
    text=Path(path).read_text('utf8')
    ix=text.index('[',text.index('"bodies"'))+1
    decoder=json.JSONDecoder()
    while True:
        while text[ix] in ' \r\n\t,':ix+=1
        if text[ix]==']':break
        v,ix=decoder.raw_decode(text,ix)
        yield v['name'],np.asarray(v['positions'],float),np.asarray([t for f in v['faces'] for t in f['triangles']],dtype=np.int32)
def stl():
    import trimesh
    m=Machine().assembly()
    geom=read('evidence/geometry.json')
    p=D/'print'/'parts';p.mkdir(exist_ok=True,parents=True)
    report=[]
    for n,v,f in meshdata():
        if n not in m.axes:continue
        if n.startswith('P18'):
            v=v@rot(degrees(atan2(51,P[1]-Q[1])))
        a,d=m.axes[n]; meta=m.meta[n]
        i='XYZ'.index(a);q=v[:,[(i+1)%3,(i+2)%3,i]].copy()
        q[:,1:3]*=d
        q-=q.min(0)
        obj=trimesh.Trimesh(q,f,process=True)
        if obj.volume<0:obj.invert()
        path=p/(n+'.stl')
        obj.export(path)
        test=trimesh.load_mesh(path)
        err=abs(test.volume/geom[n]['volume']-1)
        assert test.is_volume and test.body_count==1 and err<.003,(n,test.is_volume,test.body_count,err)
        report.append(dict(id=n,name=meta['name'],material='TPU 95A' if n.startswith('P19') else 'Hyper PLA',color=meta['color'],file='parts/'+path.name,volume=geom[n]['volume'],dimensions=test.extents.tolist(),rotation_y_deg=degrees(atan2(51,P[1]-Q[1])) if n.startswith("P18") else 0,axis=a,sign=d,error_pct=100*err))
        print(n,np.round(test.extents,3),round(err*100,4),flush=True)
    assert len(report)==24
    dump('parts.json',sorted(report,key=lambda x:x['id']))
if __name__=='__main__':
    for f in sys.argv[1:] or ['model','stl']:globals()[f]()
