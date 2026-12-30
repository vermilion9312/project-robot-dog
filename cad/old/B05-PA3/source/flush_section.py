"""Section five real screw assemblies on both sides of the PA to PA3 revision.

Run after prepare.py unit frame. Only the individual subassembly snapshots
are read. Local axes are the same in both revisions. The dashed datum is the
uncut cylindrical (or flat) exterior, not the top of a raised ring.
"""
from pathlib import Path
import ctypes, os, math, json, gc

def free_mb():
    if os.name != 'nt':
        return 99999
    class Mem(ctypes.Structure):
        _fields_=[('length',ctypes.c_uint32),('load',ctypes.c_uint32)]+[
            (i,ctypes.c_uint64) for i in 'total free commit avail virtual remaining ext'.split()]
    s=Mem()
    s.length=ctypes.sizeof(s)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)):
        raise ctypes.WinError()
    return s.avail//1048576

def capacity():
    if free_mb()<=1800:
        raise SystemExit('Defer until more than 1800 MB of commit space is free.')

capacity()
from delivery import meshdata,D
from kin import A,B,N,P,Q
import numpy as np
import trimesh
from matplotlib import use
use('Agg')
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.path import Path as MP
from matplotlib.patches import PathPatch,Rectangle
from shapely.geometry import Polygon

old=D.parent/'B05-PA'
editions=(old,D)
ink='#152c3b'
dim='#526774'
light='#9fb1bd'
green='#007e6e'
red='#b34430'
body='#364c60'
base='#bac8ce'
bolt='#dce7ed'
shim='#79c2cf'
brass='#f5bb62'
outer='#95a5b5'
inner='#c1cfd9'
white='#ffffff'

def joint(key,label,note,skin,substrates,p,q,datum,extra):
    vec=np.array(q,dtype=float)-p
    vec/=np.linalg.norm(vec)
    x,z=vec
    return dict(key=key+'Axle',label=label,note=note,source='unit',
                skin=skin,center=[p[0],0,p[1]],side=[x,0,z],up=[0,-1,0],
                datum=datum,width=0,arc=None,parts={
                    **{n:base for n in substrates},skin:body,key+'_Outer':outer,
                    key+'_Inner':inner,key+'_Sleeve':brass,
                    **{key+'_'+s:shim for s in extra}})

def top(key,label,note,skin,substrates,x,y,zc,r,yc):
    return dict(key=key,label=label,note=note,source='frame' if key.startswith('Post') else 'unit',
                skin=skin,center=[x,y,0],side=[0,1,0],up=[0,0,1],
                datum=(0,0),width=4.05,arc=(zc,r,y-yc),parts={
                    **{n:base for n in substrates},skin:body})

rows=[
    top('PostF3','F14   차체 상부','곡면 브리지  ·  R320','F14_TrussF',
        ['F01_Front','F11_Hood'],78,-37,56.85-320,320,0),
    top('RoofH','P11   어깨 상부','아치 브리지  ·  R76.2','P11_Bridge',
        ['P02_Cradle','P17_Cowl'],0,-64,-19.85,76.2,-87),
    joint('U','P08   긴 링크','U축  ·  625ZZ','P08_Link109',['P07_Rocker'],P,Q,
          (138.6,141.2),['Shim1','Shim2','Shim3']),
    joint('N','P12   무릎 베젤','N축  ·  625ZZ','P12_Bezel',['P05_Thigh','P06_Shin'],N,Q,
          (132.3,132.3),['Shim1','Shim2','Shim3']),
    joint('A','P16   짧은 링크','A축  ·  MR105ZZ','P16_Coupler',['P15_Crank'],A,B,
          (118.6,122.2),['Thin1','Thin2'])]
for row in rows:
    k=row['key']
    row['parts']['I_'+k]=brass
    if k!='AAxle':
        row['parts']['W_'+k]=shim
    row['parts']['B_'+k]=bolt

def level(row,i,x):
    if row['arc']:
        z,r,y=row['arc']
        return z+np.sqrt(r**2-(np.asarray(x)+y)**2)
    return np.zeros_like(x,dtype=float)+row['datum'][i]

def slice_part(row,i,name,v,f):
    side,up=np.array(row['side']),np.array(row['up'])
    normal=np.cross(side,up)
    center=np.array(row['center'])
    # 0.4 micron offset avoids ambiguous coincident edges in the tessellation.
    m=trimesh.Trimesh(v,f,process=True)
    s=m.section(plane_normal=normal,plane_origin=center+.0004*normal)
    assert s is not None,(name,row['key'])
    paths=[]
    for pts in s.discrete:
        pts=(pts-center)@np.stack([side,up],axis=1)
        assert np.linalg.norm(pts[0]-pts[-1])<.001,(name,row['key'])
        if pts[:,0].max()<-14 or pts[:,0].min()>14:
            continue
        paths.append(pts)
    assert paths,name
    polys=[Polygon(q) for q in paths]
    result=[]
    for q,p in zip(paths,polys):
        ccw=sum(b.contains(p) for b in polys if b is not p)%2==0
        result.append(q if p.exterior.is_ccw==ccw else q[::-1])
    return result

def collect(root,i):
    store={r['key']:{} for r in rows}
    for source in ('frame','unit'):
        capacity()
        needed={}
        for r in rows:
            if r['source']==source:
                for n in r['parts']:
                    needed.setdefault(n,[]).append(r)
        for n,v,f in meshdata(root/(source+'.json')):
            for r in needed.pop(n,[]):
                paths=slice_part(r,i,n,v,f)
                store[r['key']][n]=paths
            if not needed:
                break
        assert not needed,list(needed)
        gc.collect()
    return store

def font(s,b=False):
    return FontProperties(fname='C:/Windows/Fonts/'+('malgunbd' if b else 'malgun')+'.ttf',size=s)

def render(data):
    fig=plt.figure(figsize=(14.8,13.0),dpi=140,facecolor='#f3f6f7')
    def txt(x,y,t,col=ink,s=11,b=False,ha='left'):
        fig.text(x,y,t,fontproperties=font(s,b),ha=ha,va='center',color=col)
    def block(x,y,w,h,c):
        fig.add_artist(Rectangle((x,y),w,h,transform=fig.transFigure,fc=c,ec='none',zorder=-3))
    block(0,.902,1,.098,ink)
    block(.03,.934,.004,.037,'#62cfb9')
    txt(.047,.961,'B05-PA3    /    외부 체결부 단면 비교',white,19,True)
    txt(.047,.925,'차체와 오른쪽 앞다리     ·     점선은 원형 턱을 제외한 외판의 연장면입니다.', '#c5d6de',10.6)
    txt(.968,.958,'SolidCraft    /    mm',white,12,True,'right')
    txt(.968,.926,'각 단면의 위쪽이 외부입니다.', '#c5d6de',10.5,False,'right')
    txt(.032,.873,'부위와 기준면',dim,11,True)
    for i,x in enumerate([.224,.607]):
        txt(x,.873,['B05-PA    이전','B05-PA3    수정'][i],[red,green][i],12.5,True)
    summary=[]
    for j,row in enumerate(rows):
        k=row['key']
        y=.703-j*.153
        block(.021,y,.958,.145,white)
        txt(.034,y+.112,'0'+str(j+1),light,9.8,True)
        txt(.034,y+.080,row['label'],ink,13.2,True)
        txt(.034,y+.049,row['note'],dim,10.2)
        txt(.034,y+.021,'매립 기준   '+('입구의 낮은 쪽' if row['arc'] else '인접 평면'),dim,9.2)
        for i,x in enumerate([.224,.607]):
            col=[red,green][i]
            d=data[i][k]
            b=np.vstack(d['B_'+k])
            h=float(b[:,1].max())
            datum=float(level(row,i,0))
            lowest=float(min(level(row,i,np.array([-1,1])*row['width'])))
            clr=lowest-h
            # Check the entered outer surface directly against actual section edges.
            wall=np.vstack(d[row['skin']])
            if i:
                if row['arc']:
                    near=(np.abs(np.abs(wall[:,0])-row['width'])<.05)
                    outer_rim=wall[near & (np.abs(wall[:,1]-level(row,i,wall[:,0]))<.08)]
                    assert len(outer_rim)>0,(k,'no near-surface samples')
                    assert np.abs(outer_rim[:,1].min()-lowest)<.08,(k,outer_rim)
                else:
                    assert abs(wall[:,1].max()-datum)<.002,k
                assert clr>.15,(k,clr)
            summary.append(dict(revision=editions[i].name,bolt='B_'+k,
                    reference_id=row['skin'],normal=row['up'],center_mm=round(datum,5),
                    exterior_head_mm=round(h,5),head_below_center_mm=round(datum-h,5),
                    new_lowest_mouth_setback_mm=round(clr,5) if i else None))
            ax=fig.add_axes((x,y+.008,.36,.127),facecolor='#f7f9fa')
            ax.set_xlim(-18.9,18.9)
            ax.set_ylim(-6.4,5.3)
            ax.set_aspect('equal',adjustable='box')
            ax.set_xticks([]);ax.set_yticks([])
            for sp in ax.spines.values():
                sp.set_visible(False)
            for name,color in row['parts'].items():
                path=MP.make_compound_path(*[MP(q-[0,datum]) for q in d[name]])
                ax.add_patch(PathPatch(path,fc=color,ec=ink,lw=.58))
            xs=np.linspace(-19,19,400)
            ax.plot(xs,level(row,i,xs)-datum,color=col,lw=1.25,ls=(0,(4,2)),zorder=5)
            ax.plot([0,0],[-7,5],color='#68818b',lw=.55,ls=(0,(7,3,1,3)),alpha=.6,zorder=6)
            head=b[np.abs(b[:,1]-h)<.0005]
            at=head[np.argmax(head[:,0])]
            ax.plot([at[0],6.05,11.45],[h-datum,3.95,3.95],lw=1.0,color=col,zorder=7)
            ax.scatter([at[0]],[h-datum],color=col,s=14,edgecolors=white,linewidth=.5,zorder=8)
            value=clr if i else datum-h
            phrase=('매립 ' if value>0 else '돌출 ')+f'{abs(value):.2f}'
            ax.text(11.75,3.95,phrase,ha='left',va='center',fontproperties=font(10.8,True),color=col)
            ax.text(-18.05,3.95,'M3 × '+('14' if not i and j<2 else '12'),va='center',
                    color=dim,fontproperties=font(9.2,True),
                    bbox=dict(facecolor='#f7f9fa',edgecolor='none',pad=2.3))
    for x,c,t in [(.033,body,'외판'),(.121,base,'지지부'),(.221,bolt,'볼트'),(.306,shim,'와셔 · 심'),(.425,outer,'베어링'),(.53,brass,'인서트 · 부싱')]:
        block(x,.066,.011,.012,c)
        txt(x+.017,.072,t,dim,9.7)
    txt(.968,.071,'단면별 축척 동일    /    대표 체결 위치 5곳',dim,9.5,False,'right')
    txt(.033,.035,'이전 수치는 볼트 중심의 외판 연장면에서 잰 돌출량입니다. 수정 수치는 평면 또는 곡면 구멍의 낮은 쪽에서 머리 최상단까지 잰 축 방향 여유입니다.',dim,10.1)
    fig.savefig(D/'FlushSection.png')
    plt.close(fig)
    (D/'evidence'/'sections.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
    print('section gaps',[(r['bolt'],r['new_lowest_mouth_setback_mm']) for r in summary if r['revision']==D.name])

if __name__=='__main__':
    render([collect(root,i) for i,root in enumerate(editions)])
