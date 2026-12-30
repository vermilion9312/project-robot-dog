from outlines import *
from PIL import Image,ImageDraw,ImageFont
from shapely.ops import polylabel
ink='#1e2b37'; muted='#55626c'; red='#b83029'
def font(h):return ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf',h)
groups={'FR01':'#ad392b','FR02':'#086860','FR03':'#35495b','FR04':'#35495b','FR05':'#758493'}
names={'G_RPinion':'R20','G_HPinion':'H20','G_KPinion':'K20','G_RSector':'R60','G_HSector':'H72','G_KSector':'K48'}
def name(n):return names.get(n,n[:3])
def draw():
 s=get();bed=read(D/'checks/bed.json')
 W=1800
 im=Image.new('RGB',(W,W),'#f3f4f1')
 d=ImageDraw.Draw(im)
 for i in range(0,1801,150):
    d.line((i,0,i,1800),fill='#d6dcdb',width=2)
    d.line((0,i,1800,i),fill='#d6dcdb',width=2)
 d.rectangle((2,2,1798,1798),outline='#9da9a9',width=5)
 def coords(x,y):return (int(round(6*x)),1800-int(round(6*y)))
 labels={};locs={}
 scene=tm.load_scene(D/'checks/MG125-H-FR-24.3mf')
 for p in bed['items']:
    k=p['id'];c=groups[p['group']]
    a=place(s[k],p['rotation'],p['x'],p['y'])
    q=polylabel(a,tolerance=.22)
    m=scene.geometry[k]
    vv=m.vertices[:,:2]*np.array([6,-6])+np.array([0,1800])
    norm=m.face_normals
    uv=np.rint(vv).astype(int)[m.faces]
    order=np.argsort(m.triangles_center[:,2])
    d.polygon([coords(x,y) for x,y in a.exterior.coords],fill='#e4e9e7')
    rgb=np.array(bytes.fromhex(c[1:]).hex())
    rgb=np.array(tuple(bytes.fromhex(c[1:])))
    pal=[tuple(np.minimum(255,rgb*i/20).astype(int))for i in range(35)]
    for t in order[norm[order,2]>1.e-6]:
        f=uv[t].flatten().tolist()
        d.polygon(f,fill=pal[int(17+norm[t,2]*4+norm[t,0]*-6+norm[t,1]*7)])
    d.line([coords(x,y)for x,y in a.exterior.coords],fill=ink,width=2)
    center=coords(q.x,q.y)
    if k.startswith('G_') and k.endswith('Pinion') or k.startswith(('P20','P21','P14')):
        center=coords(p['x']+p['width']/2,p['y']+p['depth']/2)
    labels[k]=(center,c);locs[k]=dict(x=center[0],y=center[1],name=name(k),title=src[k]['name'],color=c)
 for k,((x,y),c) in labels.items():
    d.rounded_rectangle((x-44,y-23,x+44,y+23),radius=11,fill='#ffffff',outline=c,width=4)
    d.text((x,y-1),name(k),font=font(29),fill=ink,anchor='mm')
 im.save(D/'views/Plate.png')
 store(D/'checks/map.json',locs)
if __name__=='__main__': draw()
