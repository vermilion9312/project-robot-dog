"""S2 torque report. Includes passive forces and their uncertainty separately from the active demand."""
from load_math import *
def render(d,details,names):
    M=d['modes'];old=read(PREV/'evidence/loads.json');key=['벌림 R','허벅지 H','무릎 구동 K']
    def extremes(x):return np.array([max(t['axisPeaks'][j] for t in x.values()) for j in range(3)])
    S=extremes(old['modes']);T=extremes(M)
    S2=extremes({k:m for k,m in M.items() if not m['fixture']})
    stress={};aw=[];tr=[];sp=[];sim=[];maxerr=0.
    for k,m in M.items():
        assert m['invalid']==0
        fs=m['frames']
        ts=np.array([f['torque'] for f in fs]).reshape(-1,4,3)
        spring=np.array([[f[x] for x in ['assist','hkH','hkK']] for f in fs]).transpose(0,2,1)
        raw=ts+spring
        for f in fs:
            for j,L in enumerate(f['hkLength']):
                sp.append([L,f['hkForce'][j]])
        def peak(t):return np.max(abs(t),axis=(0,1))
        a=peak(ts)
        assert max(abs(a-m['axisPeaks']))<1e-8
        # Force tolerance is varied in either direction, all axes checked.
        band=peak(abs(ts)+.1*abs(spring))
        stress[k]=dict(active=a.tolist(),withoutSprings=peak(raw).tolist(),assistError10=band.tolist())
        tr.append('|'+names[k]+'|'+('지그' if m['fixture'] else '접지')+'|'+ '|'.join(f'{x:.3f}' for x in [*a,LIMIT-max(a),max(band)])+'|')
        for j in range(3):
            if abs(a[j]-T[j])<1e-9:
                i,b=map(int,np.unravel_index(np.argmax(abs(ts[:,:,j])),ts[:,:,j].shape))
                aw.append((j,names[k],i,KEYS[b],raw[i,b,j],spring[i,b,j],ts[i,b,j]))
        if k in ['walk','left','right','wave','scrape','sit','turnleft','back','roll']:
            sim.append('|'+names[k]+'|'+'|'.join(f'{z:.3f}' for z in [*old['modes'][k]['axisPeaks'][:2],*a[:2]])+'|')
    sp=np.array(sp);band=extremes({k:dict(axisPeaks=m['assistError10']) for k,m in stress.items()})
    ground={k:m for k,m in M.items() if not m['fixture']}
    st=min(m['minSupport'] for m in ground.values())
    r0=max(m['rigid']['peak'] for m in ground.values());r1=max(m['heavy']['peak'] for m in M.values())
    display=['|'+key[j]+'|'+'|'.join(f'{x:.3f}' for x in [S[j],T[j],LIMIT-T[j],S2[j],band[j]])+'|' for j in range(3)]
    hot=['|'+key[j]+'|'+name+' · '+str(i)+' · '+leg+'|'+'|'.join(f'{v:+.3f}' for v in [raw,passive,active])+'|' for j,name,i,leg,raw,passive,active in sorted(aw)]
    doc=f"""# PA4-L-HTD-S2 · 두 스프링과 보행 자세

[전신 동작](Robot.html#walk) · [인장 스프링 확대](Robot.html#tension) · [축별 비교](Robot.html#margins) · [27개 동작 표](evidence/loads-modes.csv) · [프레임별 반력과 스프링 힘](evidence/loads-frames.csv)

기존 S와 같은 [HTD-45H](https://www.hiwonder.com/products/htd-45h) 12개를 사용한다. 11.1 V에서 구속 토크 45 kgf·cm의 30%인 **{LIMIT:.4f} N·m**를 비교선으로 유지했다. 이 값은 제조사가 보장한 연속 운전 정격이 아니다.

## 축별 최대 절댓값과 여유

모든 토크는 N·m이며 앞의 두 열은 지그 시험을 포함한 27개 기본 동작의 각 축 전체 최댓값이다. 마지막 열은 각 스프링 힘이 공칭에서 ±10% 달라지는 경우의 불리한 쪽이다. 실제 부품 허용오차를 뜻하지 않는다.

|축|이전 S|S2|S2 여유|접지 동작만|힘 ±10%|
|---|---:|---:|---:|---:|---:|
{chr(10).join(display)}

### 같은 프레임에서의 부하 분해

모터 토크는 스프링이 없을 때 필요한 값에서 해당 방향의 스프링 토크를 뺀 값이다. 프레임 번호는 0부터 센다. 접지와 공중에서 부호가 바뀔 수 있다.

|축|최대 부하 자세|스프링 힘 제외|스프링|모터|
|---|---|---:|---:|---:|
{chr(10).join(hot)}

### 동작별 변경 전후

|동작|기존 R|기존 H|S2 R|S2 H|
|---|---:|---:|---:|---:|
{chr(10).join(sim)}

전진·후진은 한 주기 52 mm를 유지한다. 몸통 좌우 기울기를 이동량과 연동하고 양쪽 발을 10 mm씩 안으로 디딘다. 옆걸음은 주기당 24 mm에서 14 mm로, 회전은 7°에서 5°로 줄였다. 앞발 흔들기와 땅 긁기도 끝점에서 코일이 닿지 않게 조정했다. 자세와 하드웨어가 함께 변경된 결과다.

## 힘과 변위

- [KSSC 1143](https://www.kssc.co.jp/catalog/K_a_pack.html)은 P01과 P10 사이에서 작동한다. 캠 반지름 6 mm, 받침 두께 2 mm, 중립 길이 42.5 mm다. 벌림각 r에서 L = 42.5 + 26 sin r + 13 (cos r − 1) mm, F = 1.735 (57 − L) N, 보조 토크 = F (26 cos r − 13 sin r) / 1000이다.
- [KSSC 2167](https://www.kssc.co.jp/catalog/K_h_pack.html)은 H와 K의 안쪽 리턴 암을 당긴다. 다리 좌표에서 H축과 K축 기준 핀 위치는 각각 (−23,−46)과 (5.5,−26.1) mm이고 K축은 43 mm 앞에 있다. 핀 중심 간격에 받침 지름 6 mm를 더해 고리 내측 기준 길이를 근사했다. 인장력은 8.82 + 0.6527 (L − 65.3) N이다. 두 핀을 잇는 단위 방향벡터와 각 회전축의 지레팔로 토크를 구했다. 인장 코일 질량은 양끝에 절반씩 분배했다.
- 기본 동작 {len(sp):,}개 다리 자세에서 인장 길이는 {sp[:,0].min():.2f}~{sp[:,0].max():.2f} mm, 힘은 {sp[:,1].min():.2f}~{sp[:,1].max():.2f} N이다. 제조사 허용 길이는 104.6 mm, 허용 하중은 34.496 N이다. 고리의 실제 간격·방향 및 초기 장력은 실물로 측정해야 한다. 자유장보다 짧거나 코일이 걸리는 자세는 구동하지 않는다.

## 질량과 모델의 한계

- 배터리와 기판을 포함해 {old['kg']:.3f} → **{d['kg']:.3f} kg**으로 추정했다. [9개 판의 동일 형상 비교](print/Balance/README.md)에서는 출력 설정 변경으로 100.03 g을 절감했다. 기존의 체적 기반 추정에서 슬라이싱 결과로 보정한 차이 68.03 g, 바뀐 시험판과 추가 스프링·체결품도 전신에 반영됐다. 부품별 무게는 판별 순중량에 CAD 체적 비율을 적용한 값이다.
- 접지 동작의 최소 지지 다각형 여유는 {st:.2f} mm다. 수직 반력과 중력에 대한 준정적 평형만 계산했다. 네 발 접지는 최소 제곱 반력을 썼다. 실제 한 발에 하중이 몰리면 값이 달라진다. 바닥 접점을 TPU 메시 최저점으로 바꾸면 접지 동작 최대 {r0:.3f} N·m, 플라스틱 +20%·전장 +40% 가정은 최대 {r1:.3f} N·m다.
- 속도, 가속도, 착지 충격, 축 마찰, 발 미끄러짐, 전압 강하, 모터 발열과 피로는 미반영이다. 지그에서는 몸통을 지지하고 발의 지면반력은 0으로 뒀다. 사용자 수동 자세는 아래 27개 기본 동작의 범위에 포함되지 않는다. 실제 걷기는 전류·온도와 발 접촉을 측정해 확인해야 한다.

## 기본 동작 전체

|동작|조건|R|H|K|최소 여유|힘 ±10% 최대|
|---|---|---:|---:|---:|---:|---:|
{chr(10).join(tr)}
"""
    (ROOT/'TORQUE.md').write_text(doc,encoding='utf8')
    (OUT/'s2-margin.json').write_text(json.dumps(dict(source=digest(OUT/'loads.json'),old=S.tolist(),new=T.tolist(),ground=S2.tolist(),limit=LIMIT,gap=(LIMIT-T).tolist(),sensitivity=band.tolist(),cases=stress),indent=1),'utf8')
    print('S2',T,'headroom',LIMIT-T,'10pct',band,'mesh',r0,'heavy',r1,flush=True)

