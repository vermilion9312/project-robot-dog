from outlines import *
from PIL import Image,ImageFont,ImageDraw
from functools import lru_cache
C='#1c2b34';O='#c84b18';T='#055e65';M='#526876';BG='#f2f4f3'
s=2
im=Image.new('RGB',(1600*s,1160*s),BG);dr=ImageDraw.Draw(im)
@lru_cache
def font(sz,bold=True):
 return ImageFont.truetype('C:/Windows/Fonts/malgun'+('bd'if bold else '')+'.ttf',sz*s)
def label(x,y,text,size=22,col=C,bold=True,align='lm'):
 dr.text((x*s,y*s),text,font=font(size,bold),fill=col,anchor=align)
def rect(x,y,w,h,c):
 dr.rounded_rectangle((x*s,y*s,(x+w)*s,(y+h)*s),18*s,c)
def marker(x,y,r):
 b=(x-r,y-r,x+r,y+r)
 for c,w in [('white',6*s),(O,3*s)]:dr.ellipse(b,outline=c,width=w)
 dr.line([x-r*.4,y,x+r*.4,y],fill=O,width=2*s)
 dr.line([x,y-r*.4,x,y+r*.4],fill=O,width=2*s)
data=read(D/'checks/clearance.json')
islands=read(D/'checks/through-support.json')['bores']
assert {k for k,r in islands.items() if r['nominal']['removable']}=={'REar1','REar2','RD1','LAxle'}
parts=tm.load_scene(D/'checks/MG125-H-FR-24.3mf').geometry
def drawview(mesh,entries,axis,cx,cy,width,height):
 m=np.asarray(axis,dtype=float)
 xyz=mesh.vertices@m.T
 xy=xyz[:,:2];origin=(xy.min(axis=0)+xy.max(axis=0))/2
 scale=s*min(width/np.ptp(xy,axis=0)[0],height/np.ptp(xy,axis=0)[1])
 affine=lambda v:(v-origin)*np.array([scale,-scale])+np.array([cx*s,cy*s])
 f=mesh.faces
 uv=affine(xy)[f]
 n=mesh.face_normals@m.T
 mask=n[:,2]>1.e-5
 depth=xyz[f,2].mean(1)
 order=depth.argsort()
 shade=np.clip(.67*n[:,2]+.2*n[:,1]-.2*n[:,0]+.25*(depth-depth.min())/np.ptp(depth),0,1)
 palette=[tuple(int(x) for x in (np.array([25,41,56])+np.array([41,74,76])*q/39))for q in range(40)]
 for i in order[mask[order]]:dr.polygon(uv[i].flatten().tolist(),fill=palette[round(shade[i]*39)])
 for p in entries:
    q=affine((m@np.array(p))[:2])
    marker(*q,max(12*s,2.65*scale))
label(54,48,'KANGAL    /    MG125-H    ·    오른쪽 앞다리',22,O)
label(52,107,'탭 가공 전 확인할 관통 구멍 4곳',40)
label(1540,105,'주황색 원은 가공면에서 본 구멍 입구입니다.',22,M,False,'rm')
label(60,185,'서포트 제거 위치',23,T)
label(810,185,'출력판 위에서 본 위치',23,T,True,'mm')
label(1317,185,'부품을 들어 입구에서 본 모습',23,T,True,'mm')
for idx,(group,n,desc,notes) in enumerate([
 (['REar1','REar2'],'P01_Dock','벌림 모터 장착부',['구멍 두 곳의 출구 쪽을 청소합니다.','뒤쪽의 다른 리브를 건드리지 않도록','공구를 깊이 밀어 넣지 마세요.']),
 (['RD1'],'P02_Cradle','벌림축 전방 체결부',['바깥벽에서 안쪽 리브까지 이어집니다.','입구에서 약 10.6 mm 안쪽까지','서포트 경로가 있습니다.']),
 (['LAxle'],'P06_Shin','종아리 링크 축',['부품을 뒤집고 Ø4 mm 입구의','서포트를 제거합니다. 안쪽 Ø2.5 mm','부분만 M3 나사산으로 가공합니다.'])]):
 y=218+295*idx
 rect(42,y,1516,278,'white')
 label(66,y+43,n[:3]+'   '+desc,26)
 label(66,y+89,'  ·  '.join(group),22,O)
 for j,line in enumerate(notes):label(66,y+137+j*36,line,20,M,False)
 pts=[data[k]['start']for k in group]
 drawview(parts[n],pts,np.eye(3),807,y+136,452,224)
 angle=[[0,1,0],[0,0,1],[1,0,0]]if idx!=2 else [[1,0,0],[0,-1,0],[0,0,-1]]
 drawview(parts[n],pts,angle,1312,y+133,402,202)
 label(1312,y+249,'베드 오른쪽에서 바라봄' if idx!=2 else '부품을 앞뒤로 뒤집어 밑면을 바라봄',17,M,False,'mm')
label(51,1128,'G-code의 압출선 중심을 기준으로 표시했습니다. 나머지 구멍도 실제로 비었는지 확인한 후 탭을 내세요.',19,M,False)
im.resize((1600,1160),Image.Resampling.LANCZOS).save(D/'views/Support-Cleanup.png')
