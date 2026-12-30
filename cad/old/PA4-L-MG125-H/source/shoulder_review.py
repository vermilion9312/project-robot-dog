"""Render the geometry diagnostic SVG directly, without a browser, for the handoff."""
from pathlib import Path
from math import hypot
from functools import lru_cache
from xml.etree import ElementTree
from PIL import Image, ImageDraw, ImageFont
import re
ROOT=Path(__file__).resolve().parents[1]
S=2
@lru_cache(None)
def font(size,weight):
    return ImageFont.truetype('C:/Windows/Fonts/malgun'+('bd' if weight=='700' else '')+'.ttf',size*S)
def render():
    svg=ElementTree.parse(ROOT/'Shoulder.svg').getroot()
    W,H=map(int,(svg.get('width'),svg.get('height')))
    img=Image.new('RGB',(W*S,H*S),'white');draw=ImageDraw.Draw(img)
    for e in svg:
        tag=e.tag.split('}')[-1]
        def num(key):return float(e.get(key,0))*S
        c=e.get('fill')
        if tag=='rect':
            x,y=num('x'),num('y');w,h=num('width'),num('height')
            draw.rounded_rectangle((x,y,x+w,y+h),num('rx'),fill=c,outline=None if e.get('stroke')=='none' else e.get('stroke'),width=round(num('stroke-width')))
        if tag=='line':
            x,y,u,v=num('x1'),num('y1'),num('x2'),num('y2')
            L=hypot(u-x,v-y);dash=L if e.get('stroke-dasharray')=='none' else num('stroke-dasharray')
            t=0
            def p(d):return x+(u-x)*d/L,y+(v-y)*d/L
            while t<L:
                draw.line([p(t),p(min(L,t+dash))],fill=e.get('stroke'),width=round(num('stroke-width')))
                t+=2*dash
        if tag=='text':
            f=font(int(e.get('font-size')),e.get('font-weight'))
            pos=num('x'),num('y')
            align=dict(start='ls',middle='ms',end='rs')[e.get('text-anchor')]
            l,t,r,b=draw.textbbox(pos,e.text,font=f,anchor=align)
            assert l>=0 and r<=W*S and t>=0 and b<=H*S,(e.text,l,t,r,b)
            draw.text(pos,e.text,fill=c,font=f,anchor=align)
        if tag=='circle':
            x,y,z=num('cx'),num('cy'),num('r')
            draw.ellipse((x-z,y-z,x+z,y+z),fill=c)
        if tag=='path':
            x,y,k=map(float,re.findall(r'[-.0-9]+',e.get('transform')))
            for i,seq in enumerate(re.findall('M([^Z]+)Z',e.get('d'))):
                ring=[list(map(float,u.split(',')))for u in seq.split()]
                draw.polygon([((x+a*k)*S,(y+b*k)*S)for a,b in ring],fill=c if not i else 'white')
    img.resize((W,H),Image.Resampling.LANCZOS).save(ROOT/'Shoulder.png')
    print(f'{W} x {H} diagnostic render')
if __name__=='__main__':render()