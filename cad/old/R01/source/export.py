from leg import *
import numpy as np
steps=[
('P01 지그 고정대','625ZZ 뒤쪽 축과 귀에 M3 인서트를 열압입합니다. 받침을 대고 고정대의 두 구멍을 단단한 수직면에 M6로 고정합니다. 수직 피치는 64 mm입니다.'),
('벌림축 모터','위에서 보아 출력축이 로봇 앞을 보게 합니다. 전선을 먼저 홈으로 통과시킵니다. 귀 4곳에 평와셔와 M3×8을 끼웁니다. 중립 확인 후 혼을 맞춥니다.'),
('P02 허벅지 모터 하우징','작업대 위에서 먼저 조립합니다. 양쪽 가로 인서트 4개, 서보 귀 4개, 축 1개를 확인합니다. 양 옆 채널에서 지지재를 제거합니다.'),
('허벅지 모터','케이블은 창에 넣고 측면 채널을 이용합니다. 플러그와 선이 지나가는 공간은 주황색으로 표시합니다. M3×8 볼트 4개와 와셔로 고정하고 혼을 중립에 맞춥니다.'),
('벌림축 양쪽 암','P04의 원형 홈에 P10을 얹어 M3×8 네 개를 혼에 체결합니다. P05에 625ZZ를 바깥에서 넣고 내륜과 부시, 스페이서를 맞춥니다. 아래 작업은 테이블에서 마치고 마지막에 양쪽 암을 P02에 체결합니다.'),
('P03 무릎 모터 하우징','귀와 뒤쪽 축에 5개, 긴 쪽 받침의 앞뒤에 4개 인서트를 설치합니다. 베어링 쪽 구멍을 확인합니다.'),
('무릎 모터','출력축을 아래로 두고 전선을 측면으로 빼냅니다. 나사와 와셔로 모터를 고정하고 중립에서 혼을 맞춥니다.'),
('허벅지와 무릎 결합','P06과 P11을 허벅지 혼에 고정합니다. P07에 625ZZ를 넣고 반대편 축에 연결합니다. P03 윗부분 양쪽에 M3×12 네 개로 결합합니다. 포크를 벌리거나 볼트로 휨을 잡지 마세요.'),
('P13 발목과 패드','앞뒤 인서트 4개를 설치합니다. 바닥은 지그 고정 후 길이를 확인한 다음 점착 고무를 붙입니다.'),
('종아리 · 최종 결합','P08과 P12를 무릎 혼에 체결합니다. P09에 베어링을 넣고 안쪽 축에 고정한 뒤 양쪽을 발목에 고정합니다. 완성한 다리를 P04와 P05 사이에 끼워 결합하고 선의 움직임을 확인합니다.')]
order=[1,2,3,4,6,7,8,9,10,5]
steps[4]=('벌림축에 다리 모듈 결합','P04와 P10을 벌림축 혼에 체결하고 P02에 연결합니다. P05의 바깥쪽에서 625ZZ를 넣습니다. 스페이서와 슬리브를 맞춰 축을 고정한 뒤 P02에 연결합니다. 전선이 끼지 않는지 확인합니다.')
steps[9]=('종아리와 발 결합','P08과 P12를 무릎 혼에 체결합니다. P09에 베어링을 넣고 반대편 축에 고정한 뒤 양쪽 암을 발목에 고정합니다. M3×12에 와셔를 끼웁니다.')
steps=[steps[j-1] for j in order]
def sample(t):
    i=min(7,int(t//4));u=(t-i*4)/4
    return [(1-u)*a+u*b for a,b in zip(TRACK[i],TRACK[i+1])]
def model():
    m=Machine().assembly()
    for item in m.meta.values():item['step']=order.index(item['step'])+1
    states=read('evidence/poses.json')
    dump('model.json',dict(bodies=list(m.meta.values()),steps=[dict(title=t,text=b) for t,b in steps],samples=states,angles=[sample(t) for t in range(33)]))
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
        report.append(dict(id=n,name=meta['name'],material='Hyper PLA',color=meta['color'],file='parts/'+path.name,volume=geom[n]['volume'],dimensions=test.extents.tolist(),axis=a,sign=d,error_pct=100*err))
        print(n,np.round(test.extents,3),round(err*100,4),flush=True)
    assert len(report)==13
    dump('parts.json',sorted(report,key=lambda x:x['id']))
if __name__=='__main__':
    for f in sys.argv[1:] or ['model','stl']:globals()[f]()
