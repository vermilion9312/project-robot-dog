"""A section through FR Foot1 derived from consecutive SolidCraft exports."""
from delivery import *
from matplotlib import use
use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.path import Path as PolyPath
from matplotlib.patches import PathPatch
from matplotlib.ticker import NullLocator
from shapely.geometry import Polygon

ids=['FR_P01_Dock','FR_I_Foot1','F01_Front','FR_W_Foot1','FR_B_Foot1']
old=dict(np.load(OUT/'previous-floor.npz'))
new={}
for k in ('unit','frame'):
    for name,v,f in meshdata(D/(k+'.json')):
        n='FR_'+name if k=='unit' else name
        if n in ids:
            new[n+'_v']=v+stations['FR'][0] if k=='unit' else v
            new[n+'_f']=f
        if all(i+'_v' in new for i in ids if (i.startswith('FR_')==(k=='unit'))):break

def section(data,n):
    obj=trimesh.Trimesh(data[n+'_v'],data[n+'_f'])
    s=obj.section(plane_normal=[0,1,0],plane_origin=[144.2,-9.0004,0])
    loops=[q[:,[0,2]]-[144.2,0] for q in s.discrete]
    assert loops and all(np.linalg.norm(q[0]-q[-1])<.0001 for q in loops)
    poly=[Polygon(q) for q in loops]
    return PolyPath.make_compound_path(*[PolyPath(q if p.exterior.is_ccw==(sum(t.contains(p) for t in poly if t is not p)%2==0) else q[::-1]) for q,p in zip(loops,poly)])

def font(size,bold=False):
    return FontProperties(fname='C:/Windows/Fonts/'+('malgunbd' if bold else 'malgun')+'.ttf',size=size)
ink='#172431';gray='#556875';red='#ba3d2b';teal='#006e5e';white='#ffffff'
fig=plt.figure(figsize=(12.8,5.7),dpi=125,facecolor='#f4f6f7')
def lab(x,y,text,c=ink,s=11,b=False,org=None,align='left'):
    org=fig if org is None else org
    org.text(x,y,text,color=c,fontproperties=font(s,b),va='center',ha=align)
lab(.035,.93,'B05-PA3   /   앞바닥 체결 단면',ink,18,True)
lab(.96,.93,'F01  ×  FR_P01     ·     단위 mm',gray,11,False,None,'right')
colors=['#bcc7cf','#e8b758','#354758','#86b6cc','#d3dce2']
for j,(data,d,h,col) in enumerate([(old,-25.55,-29.05,red),(new,-26.55,-26.1,teal)]):
    x0=.035+.476*j
    ax=fig.add_axes([x0,.185,.45,.599],facecolor=white)
    ax.set_xlim(-10.2,10.2);ax.set_ylim(-31.25,-18.6);ax.set_aspect('equal')
    ax.xaxis.set_major_locator(NullLocator());ax.yaxis.set_major_locator(NullLocator())
    for a in ax.spines.values():a.set_color('#e4e9ed')
    lab(x0,.827,['이전    원통머리 M3×10','수정    둥근머리 M3×8'][j],ink,12,True)
    lab(x0+.45,.827,['턱 3.90 돌출','머리 0.45 매립'][j],col,12,True,None,'right')
    for n,color in zip(ids,colors):
        path=section(data,n)
        ax.add_patch(PathPatch(path,facecolor=color,edgecolor='#253644',linewidth=.8))
    assert abs(data['F01_Front_v'][:,2].min()-[-29.45,-26.55][j])<.001
    assert abs(data['FR_B_Foot1_v'][:,2].min()-h)<.001
    ax.axhline(d,linewidth=1.3,color=col,linestyle=(0,(4,2)))
    lab(-9.65,d+.73,'바닥면',white,10,True,ax)
    lab(-9.65,-20.55,'고정대',gray,10,False,ax)
    lab(.75,-20.55,'',gray,10,False,ax)
    lab(8.05,-23.25,['4.0 T','5.0 T'][j],white,11,True,ax,'center')
    ax.plot([-7.3,-6.4,-2.24],[h,h,h],color=col,lw=1.15)
    ax.scatter([-2.24 if not j else -1.35],[h],color=col,s=12,zorder=4)
    if j:
        ax.plot([-2.24,-1.35],[h,h],color=col,lw=1.15)
    ax.plot([-7.3,-7.3],[h,d],lw=1,color=col)
    ax.plot([-7.55,-7.05],[h,h],color=col,lw=1)
    ax.plot([-7.55,-7.05],[d,d],color=col,lw=1)
    if j:
        ax.plot([-7.3,-7.3,-5.8],[d-.15,-28.35,-28.35],color=col,lw=.9)
        lab(-5.45,-28.35,'0.45',col,11,True,ax)
        ax.plot([3.3,5.75,8.95],[-24.24,-28.3,-28.3],color=gray,lw=1)
        lab(5.9,-29.05,'와셔 0.5',gray,10,False,ax)
    else:
        lab(-9.55,-27.36,'3.50',col,11,True,ax)
        ax.plot([5.8,7.15,9.1],[-28.4,-28.4,-28.4],color=col,lw=1)
        lab(7.7,-27.85,'돌출 턱',col,10,True,ax,'center')
lab(.035,.111,'판 아래로 나사 머리와 원형 받침이 함께 돌출',gray,11)
lab(.511,.111,'자리파기 Ø8.2 × 깊이 2.6     /     잔여 두께 2.4     /     물림 5.1',teal,10.5,True)
lab(.035,.05,'실제 CAD 단면   ·   오른쪽 앞다리 고정부 첫 번째 나사 중심을 통과하는 동일 축척의 단면입니다.',gray,9)
fig.savefig(D/'FlatSection.png')
