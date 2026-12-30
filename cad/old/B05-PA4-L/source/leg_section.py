"""Physical sections of the old and new right leg, with both widths measured normal to the joint chord."""
from delivery import meshdata,D,trimesh,np
import json
from matplotlib import use
use("Agg")
from matplotlib.font_manager import FontProperties
import matplotlib.pyplot as plt
from matplotlib.path import Path as Outline
from matplotlib.patches import PathPatch
from matplotlib.patches import FancyBboxPatch
import os
font=os.path.join(os.environ.get('WINDIR','C:/Windows'),'Fonts','malgun')
reg=FontProperties(fname=font+'.ttf')
bold=FontProperties(fname=font+'bd.ttf')
bg='#f7f5f0';ink='#18232c';dim='#53636f';accent='#cd302b';teal='#08766f'
fig=plt.figure(figsize=(13.2,7.85),dpi=128,facecolor=bg)
def label(x,y,s,sz=12,c=ink,b=True,ha='left'):
    fig.text(x,y,s,fontproperties=bold if b else reg,fontsize=sz,color=c,ha=ha,va='center')
label(.045,.936,'KANGAL    /    B05-PA4',12,accent)
label(.045,.858,'다리 형상과 허벅지 단면',25)
label(.957,.914,'오른쪽 앞다리    ·    단위 mm',11,dim,False,'right')
def slice_at(mesh,point,normal,plane):
    part=mesh.section(plane_normal=normal,plane_origin=point)
    assert part is not None
    return [np.column_stack(plane(loop)) for loop in part.discrete if len(loop)>3]
def paint(ax,pieces,c,ec=None):
    # Wind all boundaries by nesting so the hole remains unpainted.
    from shapely.geometry import Polygon
    polys=[Polygon(p).buffer(0) for p in pieces]
    curves=[]
    for p,b in zip(pieces,polys):
        outer=sum(q.area>b.area and q.contains(b.representative_point()) for q in polys)%2==0
        signed=(p[1:,1]*p[:-1,0]-p[1:,0]*p[:-1,1]).sum()
        v=p if (signed>0)==outer else p[::-1]
        curves.append(Outline(v,closed=True))
    ax.add_patch(PathPatch(Outline.make_compound_path(*curves),facecolor=c,edgecolor=ec or c,linewidth=.7))
def canvas(left,bot,w,h,xlim,ylim):
    ax=fig.add_axes((left,bot,w,h));ax.set(xlim=xlim,ylim=ylim);ax.set_aspect('equal');ax.axis('off');return ax
anchors=[np.array(x,float) for x in [[0,0,0],[-57,0,-99],[50,0,-155]]]
def cross(mesh,i):
    a,b=anchors[i:i+2];n=(b-a)/np.linalg.norm(b-a);u=np.cross(n,[0,1,0])
    mid=(a+b)/2
    loops=slice_at(mesh,mid,n,lambda q:((q-mid)@u,-q[:,1]-(113.6 if i==0 else 124.1)))
    pts=np.vstack(loops);x=pts[:,0].min();y=pts[:,0].max()
    return loops,float(y-x),[mid+u*x,mid+u*y]
results={}
for j,slug in enumerate(('B05-PA3','B05-PA4')):
    root=D.parent/slug
    group={n[:3]:trimesh.Trimesh(v,f,process=False) for n,v,f in meshdata(root/'unit.json') if n[:3] in ['P05','P06','P09','P13']}
    ox=.045+j*.277
    label(ox,.758,slug+'    '+['개방형','일체형'][j],13,[dim,teal][j])
    a=canvas(ox-.018,.132,.264,.565,(-91,80),(-174,26))
    res={}
    for i,key in enumerate(['P05','P06']):
        item=group[key]
        areas,width,ends=cross(item,i)
        res[key]=round(width,4)
        aa=slice_at(item,[0,[-117,-127.7][i],0],[0,1,0],lambda q:(q[:,0],q[:,2]))
        paint(a,aa,['#8c969f','#3e454e'][j],bg)
        stripe=['P09','P13'][i]
        if stripe in group:
            trim=group[stripe]
            cut=slice_at(trim,trim.bounds.mean(0),[0,1,0],lambda q:(q[:,0],q[:,2]))
            paint(a,cut,[dim,accent][j])
        if not i:
            b=canvas(.622,.518-j*.224,.335,.144,(-32,32),(-2,13))
            paint(b,areas,['#8c969f','#3e454e'][j])
            if 'P09' in group:paint(b,cross(group['P09'],0)[0],accent)
            label(.622,.68-j*.224,slug,11,dim)
            label(.956,.68-j*.224,f'{width:.1f} × 10.0',13,[dim,teal][j],True,'right')
        p,q=ends
        a.plot([p[0],q[0]],[p[2],q[2]],lw=1,color='white',ls='--')
        a.scatter([p[0],q[0]],[p[2],q[2]],s=26,color=teal,edgecolors='white',linewidths=1,zorder=4)
        pos=(15,-37) if not i else (-31,-160)
        a.text(*pos,f'{width:.1f}',fontproperties=bold,color=teal,fontsize=13)
    results[slug]=res
label(.622,.758,'허벅지 중앙 가로 단면',13)
label(.622,.238,'관통창을 막고 외측 홈에 P09를 붙인다.',12)
label(.622,.184,'홈 깊이 1.55   ·   빨간 장식 1.25   ·   접착층 0.20',10.5,dim,False)
label(.045,.069,'초록 점은 각 링크의 두 축을 잇는 선의 중간에서 직각으로 잰 폭이다. 옆모습은 링크 단면과 장식만 표시했다.',11,dim,False)
fig.savefig(D/'LegSection.png',facecolor=bg)
(D/'evidence'/'leg-section.json').write_text(json.dumps(results,indent=1),'utf8')
print(results)
