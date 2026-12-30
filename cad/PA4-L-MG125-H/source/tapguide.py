"""Regenerate the standalone Korean tapping sheet and Excel-friendly CSV from H.
Run python -B source/tap_access_leg.py before this script. No slicing or exports.
"""
from tap_access_leg import *
from full_native import STATIONS
import csv,io,base64
from PIL import Image

SITES={'FR':'오른쪽 앞','FL':'왼쪽 앞','RR':'오른쪽 뒤','RL':'왼쪽 뒤','BODY':'몸통'}
TITLE=dict(P01_Dock='어깨 고정대',P02_Cradle='서보 받침',P03_Flank='어깨 측면판',
    G_HSector='허벅지 섹터 기어',G_KSector='무릎 섹터 기어',P04_Idler='벌림 링크',
    P05_Thigh='허벅지',P06_Shin='정강이',P07_Rocker='로커',P15_Crank='크랭크',
    F01_Front='앞쪽 평바닥',F02_Rear='뒤쪽 평바닥',F03_Right='오른쪽 옆판',F04_Left='왼쪽 옆판',
    F07_Bow='앞 범퍼',F08_Stern='뒤 범퍼',F13_Spine='등판',F19_Keel='바닥 연결대')
def readfile(s):return json.loads((E/(s+'.json')).read_bytes())
def sign(d):
    k=np.argmax(np.abs(d))
    return '+-'[int(d[k]<0)]+'XYZ'[k]
def basis(axis):
    # Observer is looking from outside in the direction of tool travel.
    u,v={'X':([0,1.,0],[0,0,1.]),'Y':([1.,0,0],[0,0,1.]),'Z':([1.,0,0],[0,1.,0])}[axis[1]]
    u=np.array(u);v=np.array(v)
    if axis in ('+X','-Y'):u=-u
    if axis=='+Z':v=-v
    return np.array([u,-v,np.cross(u,v)])
def render(s,axis):
    """Orthographic depth buffer. No images or assets are read from the web."""
    m=s.to_mesh64()
    raw=np.asarray(m.vert_properties,float)[:,:3]@basis(axis).T
    mid=(raw.min(0)+raw.max(0))/2
    scale=min(382/np.ptp(raw[:,0]),222/np.ptp(raw[:,1]))
    W,H=840,500
    xy=(raw[:,:2]-mid[:2])*scale*2+[W/2,H/2]
    pts=np.c_[xy,raw[:,2]]
    tri=pts[np.asarray(m.tri_verts)]
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    tri=tri[n[:,2]<-1.e-9]
    lo=np.ceil(tri[:,:,:2].min(1)-.5).astype(int)
    hi=np.floor(tri[:,:,:2].max(1)-.5).astype(int)+1
    depth=np.full(H*W,-1.e5)
    count=np.prod(np.maximum(hi-lo,0),axis=1)
    ends=np.cumsum(count)
    starts=ends-count
    for first in range(0,ends[-1],125000):
        ix=np.arange(first,min(first+125000,ends[-1]))
        k=ends.searchsorted(ix,side='right')
        y,x=np.divmod(ix-starts[k],hi[k,0]-lo[k,0])
        x+=lo[k,0];y+=lo[k,1]
        a=tri[k,0];b=tri[k,1]-a;c=tri[k,2]-a
        u=x+.5-a[:,0];v=y+.5-a[:,1]
        det=b[:,0]*c[:,1]-b[:,1]*c[:,0]
        r=(u*c[:,1]-v*c[:,0])/det;w=(v*b[:,0]-u*b[:,1])/det
        valid=(r>=-1.e-7)&(w>=-1.e-7)&(r+w<=1.0000001)
        z=a[:,2]+b[:,2]*r+c[:,2]*w
        np.maximum.at(depth,(x+y*W)[valid],z[valid])
    depth=depth.reshape(H,W)
    keep=depth>-9.e4
    assert keep.any()
    from scipy.ndimage import maximum_filter,gaussian_filter
    z=depth.copy();z[~keep]=depth[keep].min()-3
    gy,gx=np.gradient(z)
    shade=110+48*(z-z[keep].min())/max(1,np.ptp(z[keep]))+42*(.9+gy*scale+gx*scale)/(1+(gy**2+gx**2)*(scale*2)**2)**.5
    shade-=44*np.clip(maximum_filter(z,5)-z,0,1)
    shade+=14*np.clip(z-gaussian_filter(z,3),-1,1)
    shade[~keep]=249
    im=Image.fromarray(np.clip(shade,50,249).astype('uint8')).resize((546,325),Image.Resampling.LANCZOS)
    tmp=io.BytesIO();im.save(tmp,format='PNG')
    return dict(png=base64.b64encode(tmp.getvalue()).decode()),mid[:2],scale

def advice(name,v,long,back,short):
    if long:return '도구가 짧으면 주위 벽에 손잡이가 닿습니다. 탭 끝부터 손잡이 아래까지 55 이상, 그 구간 외경 12 이하의 긴 홀더를 쓰세요.'
    if name=='RTie':return '출구에 두께 0.05의 잔여 턱이 있습니다. 볼트 쪽에서 짧은 끝탭으로 6.625까지만 진입합니다. 반대쪽 진입과 완전 관통은 피하세요.'
    if name.startswith('Flank'):return '막힌 바닥까지 계산 여유가 0.215뿐입니다. 실측 깊이와 탭 선단 길이를 먼저 확인하세요. 깊이가 부족하면 중단하세요.'
    if name.startswith('Roof'):return '끝탭 기준 바닥 여유는 0.675입니다. 7.15 깊이에서 멈추면 이미 탭이 바닥에 닿습니다.'
    if name=='UAxle':return '로커 반대편 벽을 보존합니다. 12 깊이의 막힌 구멍입니다. 9.625에서 멈추고 뒤쪽을 뚫지 마세요.'
    if name=='LAxle':return '입구 2는 볼트 여유 구간입니다. 전체 8 중 6만 나사산으로 쓸 수 있고 볼트는 5만 맞물립니다. 첫 2는 그대로 두세요.'
    if name=='RD1':return '받침 8.5에 뒤쪽 리브를 포함한 관통 길이는 12.5입니다. 탭의 굵은 자루가 닿기 전까지 14.5 이상 진입해야 합니다. 반대쪽에는 공구가 걸립니다.'
    if back:return '볼트 반대쪽에서 작업하면 손잡이를 돌리기 쉽습니다. 부품을 장착하기 전에 양쪽 모서리의 버를 제거하세요.'
    if name.startswith('REar'):return '모터를 끼우기 전에 볼트 진입면에서 탭을 냅니다. 뒤쪽은 손잡이가 닿습니다.'
    if v['metric']=='M2':return '출력한 섹터 기어만 M2로 가공합니다. 금속 혼이나 통과 구멍에는 탭을 내지 마세요.'
    if v['penetration']>v['cut_mm']+.001:return f"볼트 끝이 출구로 {v['penetration']-v['cut_mm']:.2f} 나옵니다. 조립 후 인접 부품이 자유롭게 움직이는지 확인하세요."
    if name.startswith('Mount'):return '몸통 통과 구멍은 그대로 두고 이 다리 도크에만 탭을 냅니다. 밑면의 카운터보어에는 와셔와 볼트 머리가 들어갑니다.'
    if name.startswith('PCB'):return '바닥에 붙은 기판 받침에 탭을 먼저 냅니다. 칩을 털어낸 다음 기판을 얹으세요.'
    if name.startswith('Splice'):return '몸통 통과 구멍은 건드리지 마세요. 연결대의 보스에만 탭을 냅니다. 와셔는 바닥 카운터보어에 앉힙니다.'
    if not v['through']:return '막힌 바닥을 보존합니다. 가공 중간에 칩을 빼고 탭 선단의 정지 위치를 확인하세요.'
    return '받는 부품을 분리한 뒤 출구에 공구가 나올 공간을 비워 두세요.'
def fix(x):return round(float(x),4)+0.
def guide():
    checks=readfile('tap-access-leg')
    assert not checks['obstructions'] and all(digest(E/f)==d for f,d in checks['sha256'].items())
    docs={v['key']:v for v in checks['records']}
    maps={};data=[]
    bolts=readfile('frame-fasteners')['bolts']
    # Verify each BOM association and cross-module Dock screw once.
    refs={b['id']:b for b in bolts}
    for station in STATIONS:
        for b in readfile('leg-fasteners')['bolts']:
            if '금속 혼' in b['receiver']:continue
            refs[station+'_'+b['id']]=b
    for stem in ('leg','frame'):
        raw=readfile(stem+'-tap')
        sites=['FR','FL','RR','RL'] if stem=='leg' else ['BODY']
        names={a['part']for a in raw}
        receivers={b['name']:CachedMesh(b,'pilot') for b in bodies(E/(stem+'-pilot.json')) if b['name'] in names}
        cache={}
        for a in raw:
            n=a['part'];key=a['key'];s=receivers[n].real()
            p=np.array(a['p'],float);d=np.array(a['s'],float)
            if stem=='leg':
                rec=docs[key];method=rec['preferred'];tool=rec[method]
            else:
                assert check_intersect(s,probe(p,d,.015,a['cut_mm']-.015,a['drill']/2-.05))<tol
                method='front';tool=access(s,p,d,a)
            back=method=='back';short=method=='front_short'
            long=not tool['accessible']
            if long:
                assert stem=='frame' and key.startswith(('PCBHead','PCBMain'))
                assert tool['wrench_clearance_projection_mm']<55. and not tool['axial_shaft_obstruction_mm3']
                assert check_intersect(s,probe(p,d,-55.,-.03,6.))<tol
            target=tool['penetration_with_lead_mm'];margin=tool['bottom_remaining_mm']
            assert target+1e-5>=a['engagement']+tool['lead_mm']
            entry=np.array(tool['face']);travel=np.array(tool['axis'])
            view=sign(travel);chart=n+view
            if chart not in cache:
                img,mid,scale=render(s,view)
                cache[chart]=mid,scale;maps[chart]=img['png']
            mid,scale=cache[chart]
            loc=(basis(view)[:2]@entry-mid)*scale
            for site in sites:
                frame=site=='BODY'
                off,sig=(np.zeros(3),np.ones(3))if frame else STATIONS[site]
                peg=off+sig*p;world=off+sig*entry;direction=sign(sig*travel)
                mirror=np.rint(np.diag((basis(direction)*sig)@basis(view).T)[:2]).astype(int)
                assert np.all(np.abs(mirror)==1)
                uv=np.array([210,125])+loc*mirror
                bolt=('' if frame else site+'_')+'B_'+key
                if key.startswith('Mount'):
                    hit=[b for b in bolts if b['receiver']==site+'_'+n and np.allclose(b['top'][:2],peg[:2])]
                    assert len(hit)==1
                    bolt=hit[0]['id']
                b=refs.pop(bolt)
                assert b['length']==a['length'] and np.allclose(b['axis'],sig*d if frame or key.startswith('Mount') else d)
                mode='제한 관통' if short else '반대쪽 관통' if back else '관통' if a['through'] else '막힘'
                r=dict(site=site,siteName=SITES[site],part=n,title=TITLE[n],key=key,bolt=bolt,metric=a['metric'],pitch=a['pitch'],
                    drill=a['drill'],length=a['length'],grip=fix(a['grip']),engage=fix(a['engagement']),depth=fix(a['cut_mm']),
                    stock=fix(a.get('thread_stock',a['depth'])),bypass=fix(a.get('lead_clearance',0)),penetration=fix(a['penetration']),
                    mode=mode,side='반대쪽'if back else '볼트 쪽',axis=direction,boltAxis=sign(sig*d),localAxis=view,
                    x=fix(world[0]),y=fix(world[1]),z=fix(world[2]),px=fix(entry[0]),py=fix(entry[1]),pz=fix(entry[2]),
                    lead=fix(tool['lead_mm']),target=fix(target),remain=''if margin is None else fix(margin),
                    reach=tool['wrench_clearance_projection_mm'],holder=55 if long else 40,
                    note=advice(key,a,long,back,short),chart=chart,mx=int(mirror[0]),my=int(mirror[1]),u=fix(uv[0]),v=fix(uv[1]),
                    right=sign(basis(direction)[0]),up=sign(-basis(direction)[1]))
                data.append(r)
    assert not refs and len(data)==228 and len({a['bolt']for a in data})==228
    assert sum(v['metric']=='M2'for v in data)==32 and sum(v['holder']==55 for v in data)==6
    assert sum(v['mode']=='막힘'for v in data)==48
    data.sort(key=lambda a:(list(SITES).index(a['site']),list(TITLE).index(a['part'])))
    return data,maps

FIELDS=dict(site='위치 코드',siteName='위치',part='탭을 낼 부품',title='부위',key='구멍 ID',bolt='볼트 ID',metric='규격',pitch='피치 mm',
    drill='기초홀 지름 mm',length='볼트 길이 mm',grip='통과부 두께 mm',penetration='볼트 진입 mm',engage='유효 물림 mm',depth='기초홀 깊이 mm',
    stock='나사부 기준 두께 mm',bypass='입구 여유부 mm',mode='구멍 유형',side='탭 진입면',axis='탭 진행축',boltAxis='볼트 진행축',
    x='탭 시작 X mm',y='탭 시작 Y mm',z='탭 시작 Z mm',localAxis='원본 탭 진행축',px='원본 X mm',py='원본 Y mm',pz='원본 Z mm',
    lead='선단 길이 가정 mm',target='탭 끝 도달 깊이 mm',remain='선단 잔여 깊이 mm',reach='손잡이 최소 이격 mm',holder='검토한 공구 돌출 mm',note='작업 메모')
PAGE="""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PA4-L H · 손탭 위치와 깊이</title>
<style>
*{box-sizing:border-box}html{--red:#ae2c24;--muted:#58656e;--line:#d7dde0;--ink:#19242a;--paper:#fff;--bg:#f2f4f4;color:var(--ink);background:var(--bg);font:14px/1.5 "Pretendard","Malgun Gothic",system-ui,sans-serif;font-variant-numeric:tabular-nums;word-break:keep-all}
body,h1,h2,h3,p{margin:0}a{color:inherit;text-decoration-color:#a6b5be;text-underline-offset:.21em}button,input,select{font:inherit;color:inherit;border:1px solid #bcc7ce;background:white;border-radius:6px;padding:8px 12px;min-height:39px}button,select{cursor:pointer}button:hover,a:hover{color:var(--red)}:focus-visible{outline:3px solid #1476a2;outline-offset:2px}
main,nav{max-width:1460px;padding:0 clamp(12px,3vw,46px);margin:auto}
header{background:var(--ink);color:white}nav,nav div,.byline,.row,.controls,.links{display:flex;align-items:center;gap:10px;flex-wrap:wrap}nav{justify-content:space-between;min-height:60px;padding-block:12px}nav div{gap:19px;font-size:13px}nav a{color:#e9eff2;text-decoration:none}nav a:hover{color:#ffb4a8}nav b{font:700 15px/1.4 system-ui;letter-spacing:1.4px}nav i{color:#ff8478;font-style:normal}
.byline{justify-content:space-between;margin:25px 0 17px}.byline p{color:var(--muted);font-size:13px}h1{font-size:clamp(23px,2vw,30px);letter-spacing:-1px;margin-bottom:3px}.links{font-weight:700;font-size:14px;align-items:stretch}.links div{padding-inline:16px;border-left:1px solid #c3cdd2}.links strong{font-size:17px;display:block}.links a{font-size:12px;color:var(--muted)}
details,.sheet,aside{background:var(--paper);border:1px solid var(--line);border-radius:9px}details{margin-bottom:15px}summary{padding:12px 16px;font-weight:bold;cursor:pointer}summary span{color:var(--red)}.tips{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;border-top:1px solid var(--line);padding:14px 16px;font-size:13px}.tips b{display:block;margin-bottom:4px}.tips p{color:#40505a}
.controls{margin-bottom:14px;gap:7px}.controls input{min-width:155px;flex:1}.controls button{padding:7px 10px}button[aria-pressed=true]{background:var(--ink);color:white;border-color:var(--ink)}.row{justify-content:space-between}.site{display:flex;gap:4px;flex-wrap:wrap}
.content{display:grid;grid-template-columns:minmax(345px,37fr) minmax(0,63fr);gap:15px;align-items:start}aside{position:sticky;top:10px;overflow:hidden}.aside-head,.detail{padding:14px 17px}.aside-head{display:flex;align-items:center;justify-content:space-between;gap:9px;border-bottom:1px solid var(--line)}
.small{font-size:12px;color:var(--muted)}h2{font-size:19px;letter-spacing:-.4px}h3{font-size:14px}.badge{font-size:12px;font-weight:700;white-space:nowrap;background:#fcece8;color:#95251f;padding:4px 7px;border-radius:4px}
.diagram{background:#f9f9f9;position:relative}.diagram svg{display:block;width:100%;height:clamp(160px,28vh,300px)}.caption{padding:6px 12px 9px;font-size:12px;display:flex;justify-content:space-between;color:#47555d;border-bottom:1px solid var(--line)}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px 12px;margin:9px 0 12px}.val{font-weight:700;font-size:17px}.key{font-size:12px;color:var(--muted);display:block}.note{border-left:3px solid #ba3124;padding:9px 10px;background:#fff2ed;font-size:13px;color:#74221a;margin:11px 0}.coords{font:12px/1.65 Consolas,"Malgun Gothic",monospace;color:#33444f}.detail p{font-size:13px}.sheet{overflow:hidden}.sheet>.row{padding:13px 15px;border-bottom:1px solid var(--line)}#result{font-size:14px}.cols{display:grid;grid-template-columns:minmax(100px,1.45fr) 1fr .7fr .75fr .75fr .75fr;align-items:center;gap:5px}.labels{color:var(--muted);padding:9px 15px;font-size:12px}.labels>span:nth-child(n+3),.tap>span:nth-child(n+3){text-align:right}
.group{padding:9px 14px;background:#e9edef;border-top:1px solid var(--line);border-bottom:1px solid var(--line);font-size:13px;font-weight:700;color:#354650}.group span{font-weight:400;color:var(--muted)}.tap{display:grid;width:100%;border:0;border-radius:0;border-bottom:1px solid #edf0f1;padding:10px 15px;text-align:left;font-size:14px}.tap b{font:700 14px/1.25 Consolas,monospace}.tap small{display:block;font-size:11px;color:var(--muted)}.tap:hover{background:#f8fafb}.tap.active{background:#fff1ec;box-shadow:inset 4px 0 var(--red);color:#95251f}.tap em{font-style:normal;font-weight:700}.muted{color:var(--muted)}footer{margin:20px auto;font-size:12px;color:var(--muted)}.noresult{padding:25px;color:var(--muted)}#empty{padding:20px}
@media(max-width:1100px){.cols{font-size:12px;grid-template-columns:1.45fr 1.1fr .65fr .7fr .75fr .75fr;padding-inline:9px}.tap b{font-size:13px}.content{gap:10px}}
@media(max-width:910px){.content{display:flex;flex-direction:column}.sheet,aside{width:100%}aside{position:static}#panel{display:grid;grid-template-columns:1fr 1fr}#panel[hidden]{display:none}.aside-head{grid-column:1/-1}.diagram{align-self:center}.diagram svg{height:auto;max-height:260px}.caption{border-bottom:0}.byline{margin-top:14px}.links div{padding-inline:9px}.tips{grid-template-columns:1fr}.controls .site{width:100%}}
@media(max-width:650px){html{font-size:13px}.byline{display:block}.byline p{font-size:12px}.links{margin-top:12px;gap:5px}.links strong{font-size:14px}nav div{gap:10px;font-size:12px}nav{gap:7px}.site{display:grid;grid-template-columns:repeat(3,1fr)}.controls input{width:100%;flex-basis:100%}.controls select{flex:1;padding-inline:5px;min-width:0}.controls button{padding-inline:6px}#panel{display:block}.diagram svg{height:190px}.detail,.aside-head{padding:10px 12px}.caption{font-size:11px;padding:3px 10px}.grid{margin-block:7px;gap:3px 8px}.val{font-size:15px}.note,.detail p{font-size:12px}.note{margin:7px 0}.cols{gap:2px;grid-template-columns:1.35fr .94fr .7fr .7fr .78fr .78fr}.group{padding-inline:10px}.group span{display:block}.labels{font-size:11px}.tap b{font-size:12px}.tap small{font-size:10px}.coords{font-size:11px}.sheet>.row{padding-inline:10px}.tap{min-height:51px}.sheet>.row span{font-size:11px}}
@media print{header,.controls,aside,details,footer{display:none}.content{display:block}.sheet{border:none}.group,.tap{break-inside:avoid}.group{break-after:avoid}.tap{height:34px;min-height:0;padding-block:3px}}
</style></head>
<body><header><nav><b>PA4-L &nbsp;/&nbsp; MG125 <i>H</i></b><div><a href="Robot.html#assembly">조립도</a><a href="leg-pilot.sc">다리 기초홀 CAD</a><a href="frame-pilot.sc">몸통 기초홀 CAD</a><a href="Taps.csv" download>전체 CSV ↓</a></div></nav></header>
<main><section class="byline"><div><h1>손탭 위치와 깊이</h1><p>다리 46곳 × 4개 + 몸통 44곳 · 전신 228곳 · 단위 mm</p></div>
<div class="links"><div><strong>M3 × 0.5 &nbsp; 196곳</strong><a href="https://www.haascnc.com/content/dam/haascnc/assets/hfos/2024/shop-notes/24_08_ShopNotes_IMTS.pdf#page=6" target="_blank" rel="noopener">기초홀 Ø2.50 · Haas 표 ↗</a></div>
<div><strong>M2 × 0.4 &nbsp; 32곳</strong><a href="https://www.olympusmachining.com/downloads/olympus-tap-drill-chart.pdf#page=2" target="_blank" rel="noopener">기초홀 Ø1.60 · Olympus 표 ↗</a></div></div></section>
<details><summary><span>가공 전 확인</span> &nbsp; 막힌 구멍 48곳과 RTie 4곳에는 짧은 끝탭을 사용하세요.</summary>
<div class="tips">
<div><b>① 받는 부품만 가공</b><p>기초홀 CAD에서 부품을 찾고 조립 전에 분리한 채 작업하세요. 볼트 통과부와 피벗의 매끈한 부분, 베어링 구멍은 남겨 둡니다. 구매한 금속 혼의 RPin·HPin·KPin 나사 48곳과 서보의 순정 나사산도 그대로 둡니다. 기판은 칩을 모두 제거한 뒤 장착하세요.</p></div>
<div><b>② 정지 깊이는 탭 끝 기준</b><p>탭의 진입면에서 끝까지 거리를 표시하세요. 굵은 자루가 구멍에 닿기 전에 이 깊이까지 들어가는지 확인하세요. 관통은 선단 4피치, 막힘과 RTie는 1.25피치로 계산했습니다. 실제 첫 완전산까지의 길이와 바닥 깊이를 재고 칩을 뺄 여유가 없으면 중단하세요. Flank는 여유가 0.215뿐입니다.</p></div>
<div><b>③ 가공과 체결 강도는 실물 확인</b><p>절삭 손탭 기준입니다. 출력 수축과 타원 변형을 재고 같은 재료의 시험편에서 축과 직경을 확인하세요. 부품을 받쳐 수직으로 가공하고 칩을 비우세요. 보스 균열, 나사산 뭉개짐과 풀림을 확인하세요. 허용 토크와 반복 하중은 검증 전입니다.</p></div>
</div></details>
<section class="controls" aria-label="조회 조건"><div class="site" id="site"></div>
<input type="search" aria-label="구멍이나 부품 찾기" placeholder="부품명, 볼트 ID, 구멍 검색" id="find" autocomplete="off">
<select aria-label="탭 규격" id="thread"><option value="">전체 규격</option><option>M3</option><option>M2</option></select>
<select aria-label="작업 유형" id="mode"><option value="">전체 작업</option><option>막힘</option><option>관통</option><option>반대쪽 관통</option><option>제한 관통</option><option>긴 홀더</option></select>
<button id="reset">초기화</button></section>
<section class="content"><aside id="inspector"><div id="empty" hidden>다른 검색 조건을 선택하세요.</div><div id="panel"></div></aside>
<section class="sheet"><div class="row"><b id="result" aria-live="polite"></b><span class="small">행을 선택하면 진입면이 표시됩니다.</span></div>
<div class="labels cols"><span>구멍 / 규격</span><span>탭 진행</span><span>기초홀<br>깊이</span><span>선단<br>길이</span><span>탭 끝<br>깊이</span><span>볼트<br>물림</span></div>
<div id="list"></div></section></section>
<footer>도면은 SolidCraft 기초홀 모델의 직교 투영도입니다. 전신 좌표는 중립 자세에서 +X가 앞, +Y가 왼쪽, +Z가 위입니다. 원본 좌표는 다리 또는 몸통 기초홀 파일 기준입니다. 다리는 오른쪽 앞 원본을 각 위치로 옮기고 왼쪽은 Y축으로 반사했습니다. 단품별 축과 간격을 계산했으며 완성품에서의 공구 진입이나 실물 강도 시험은 포함하지 않습니다.</footer>
</main><script>
const rows=__ROWS__,imgs=__IMGS__;

const $=id=>document.getElementById(id),nameBySite={'':'전체',FR:'오른쪽 앞',FL:'왼쪽 앞',RR:'오른쪽 뒤',RL:'왼쪽 뒤',BODY:'몸통'};
let site='FR',chosen=0,indices=[];
function dim(x){return Number(x).toFixed(3).replace(/0+$/,'').replace(/[.]$/,'')}
function project(r,i){
  const marks=rows.map((v,j)=>v.site===r.site&&v.chart===r.chart&&j!==i?
    '<circle cx="'+v.u+'" cy="'+v.v+'" r="4.2" fill="#344658" stroke="white" stroke-width="1.4"/>':'').join('');
  const callX=r.u>210?-1:1, callY=r.v>125?-1:1;
  return '<div class="diagram"><svg viewBox="0 0 420 250" role="img" aria-label="'+r.key+' 진입면 위치"><image width="420" height="250" transform="translate('+(r.mx<0?420:0)+' '+(r.my<0?250:0)+') scale('+r.mx+' '+r.my+')" href="data:image/png;base64,'+imgs[r.chart]+'"/>'+marks+
  '<g transform="translate('+r.u+' '+r.v+')"><circle r="9" fill="none" stroke="white" stroke-width="4"/><circle r="9" fill="none" stroke="#d4291b" stroke-width="2.5"/><circle r="3.5" fill="#d4291b" stroke="white"/>'+
  '<g transform="scale('+callX+' '+callY+')"><path d="M7 7 L27 27 H45" fill="none" stroke="white" stroke-width="5"/><path d="M7 7 L27 27 H45" fill="none" stroke="#d4291b" stroke-width="2.5"/></g>'+
  '<g transform="translate('+(callX*86)+' '+(callY*27)+')"><rect x="-43" y="-11" width="86" height="22" rx="4" fill="#ac281d"/><text text-anchor="middle" y="4" font-size="13" font-family="monospace" font-weight="bold" fill="#fff">'+r.key+'</text></g></g></svg>'+
  '<div class="caption"><span>탭 진입면에서 본 모습</span><span>위 '+r.up+' &nbsp; 오른쪽 '+r.right+'</span></div></div>';
}
function selectRow(i,jump){
  chosen=i;
  const r=rows[i];
  document.querySelectorAll('.tap.active').forEach(e=>{e.classList.remove('active');e.setAttribute('aria-pressed','false')});
  const el=$('t'+i);
  if(el){el.classList.add('active');el.setAttribute('aria-pressed','true')}
  $('empty').hidden=!!r;$('panel').hidden=!r;if(!r)return;
  const extra=r.remain!==''?(r.mode==='막힘'?'바닥 여유':'출구 여유')+' '+dim(r.remain):'완전 관통';
  const pair=(a,b)=>'<div><span class="key">'+a+'</span><span class="val">'+b+'</span></div>';
  const cord=(a,b,c)=>[a,b,c].map(e=>Number(e).toFixed(2)).join(' / ');
  $('panel').innerHTML='<div class="aside-head"><div><div class="small">'+r.siteName+' · '+r.part+' · '+r.title+'</div><h2>'+r.key+' &nbsp; '+r.metric+' × '+r.pitch+'</h2></div><div class="badge">'+r.mode+' &nbsp; '+r.axis+'</div></div>'+
    project(r,i)+'<div class="detail"><div class="row"><b>'+r.side+'에서 '+r.axis+' 진행</b><span class="small">'+extra+'</span></div>'+
    '<div class="grid">'+pair('기초홀','Ø'+r.drill.toFixed(2))+pair('구멍 깊이',dim(r.depth))+pair('탭 끝 깊이',dim(r.target))+pair('선단 길이',dim(r.lead))+pair('볼트',r.metric+' × '+r.length)+pair('유효 물림',dim(r.engage))+'</div>'+
    '<p>'+r.bolt+' · 볼트 진입 '+dim(r.penetration)+' · 볼트 축 '+r.boltAxis+'</p><div class="note">'+r.note+'</div>'+
    '<div class="coords">전신 XYZ &nbsp;'+cord(r.x,r.y,r.z)+'<br>원본 XYZ &nbsp;'+cord(r.px,r.py,r.pz)+' · '+r.localAxis+'</div>'+
    '<div class="small">탭 끝부터 손잡이까지 '+r.holder+'로 검토 · 최소 '+dim(r.reach)+'<br>손잡이 회전 지름 110 · 탭 자루 Ø'+(r.metric==='M3'?4:3)+' · 여유 1</div></div>';
  if(jump&&matchMedia('(max-width:910px)').matches)$('inspector').scrollIntoView({block:'start'});
}
function refresh(){
  const keys=$('find').value.toLowerCase().trim().split(' ').filter(Boolean);
  const t=$('thread').value,m=$('mode').value;
  indices=[];let old='',markup='';
  rows.forEach((r,i)=>{
    if(site&&site!==r.site||t&&t!==r.metric||m&&!(m==='긴 홀더'?r.holder===55:m==='관통'?r.mode.includes('관통'):m===r.mode))return;
    const hay=[r.site,r.siteName,r.part,r.title,r.bolt,r.key,r.mode,r.metric,r.axis,r.note,r.site+'_'+r.part].join(' ').toLowerCase();
    if(keys.some(k=>!hay.includes(k)))return;
    indices.push(i);
    const group=r.site+'_'+r.part;
    if(old!==group){markup+='<h3 class="group">'+r.siteName+' · '+r.title+' <span>'+(r.site==='BODY'?r.part:group)+'</span></h3>';old=group}
    markup+='<button class="tap cols" aria-pressed="false" id="t'+i+'" data-row="'+i+'"><span><b>'+r.key+'</b><small>'+r.metric+' · Ø'+r.drill.toFixed(2)+'</small></span><span>'+r.axis+'<small>'+(r.holder===55?'긴 홀더':r.mode)+'</small></span><span>'+dim(r.depth)+'</span><span>'+dim(r.lead)+'</span><span><em>'+dim(r.target)+'</em></span><span>'+dim(r.engage)+'</span></button>';
  });
  $('result').textContent=indices.length+'곳 / 전신 228곳';
  $('list').innerHTML=markup||'<p class="noresult">검색 결과가 없습니다. 적용한 위치와 규격을 확인하세요.</p>';
  document.querySelectorAll('[data-site]').forEach(e=>e.setAttribute('aria-pressed',String(e.dataset.site===site)));
  selectRow(indices.includes(chosen)?chosen:indices[0],false);
}
for(const [k,v] of Object.entries(nameBySite)){
 const b=document.createElement('button');b.dataset.site=k;b.textContent=v;b.onclick=()=>{site=k;refresh()};$('site').appendChild(b);
}
$('list').onclick=e=>{const b=e.target.closest('[data-row]');if(b)selectRow(Number(b.dataset.row),true)};
$('find').oninput=refresh;$('thread').onchange=refresh;$('mode').onchange=refresh;
$('reset').onclick=()=>{site='';$('find').value=$('mode').value=$('thread').value='';chosen=0;refresh()};
refresh();
</script></body></html>"""
if __name__=='__main__':
    rows,images=guide()
    page=PAGE.replace('__ROWS__',json.dumps(rows,ensure_ascii=False,separators=(',',':'))).replace('__IMGS__',json.dumps(images))
    (D/'Taps.html').write_text(page,encoding='utf8')
    with (D/'Taps.csv').open('w',encoding='utf-8-sig',newline='') as h:
        out=csv.writer(h);out.writerow(FIELDS.values())
        for r in rows:out.writerow([r[k]for k in FIELDS])
    print('Taps',len(rows),'locations',len(images),'views',len(page.encode('utf8')),'bytes')


