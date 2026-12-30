from pathlib import Path
D=Path(__file__).resolve().parents[1]
V=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 630" width="1000" height="630"><rect width="1000" height="630" rx="18" fill="#f1f4f6"/><g font-family="Malgun Gothic, sans-serif">']
def text(x,y,t,size=20,bold=550,c='#182e42',align='start'):
 V.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{align}" fill="{c}" font-weight="{bold}">{t}</text>')
def block(x,y,w,h,color,rad=0):
 V.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rad}" fill="{color}" stroke="#263b49" stroke-width="1.2"/>')
text(36,52,'B05-P   /   관절 체결 단면',29,750)
text(965,51,'바깥쪽  →  몸체     ·     mm',20,500,'#425c73','end')
for i,(a,b,outer,contact,inner,L,n,title,qty) in enumerate([(.5,5,8,3.78,3.86,4,3,'625ZZ   /   R · N · U · L','4개 / 다리'),(1.5,4,5,3.04,3.12,3,1,'MR105ZZ   /   A · B','2개 / 다리')]):
 x=30+i*485
 V.append(f'<rect x="{x}" y="79" width="455" height="490" fill="white" rx="14"/>')
 text(x+22,121,title,22,740)
 text(x+432,120,qty,17,600,'#64788a','end')
 ox=x+100;oy=291;scale=16
 def section(t,w,ri,ro,c):
  for y in (-ro,ri):block(ox+t*scale,oy+y*scale,w*scale,(ro-ri)*scale,c)
 def line(x1,y1,x2,y2):
  V.append(f'<path d="M{x1} {y1} L{x2} {y2}" stroke="#627581" stroke-width="1" stroke-dasharray="6 5"/>')
 # A single cross-section through both annuli, flange and fastener.
 section(7,5.7,1.51,2,'#ca8d3a')
 section(7,7.2,2,4.25,'#354856')
 block(ox,oy-1.49*scale,12*scale,2.98*scale,'#a7b8c6')
 block(ox-3*scale,oy-2.75*scale,3*scale,5.5*scale,'#7d94a9',5)
 block(ox-3*scale,oy-1.27*scale,1.48*scale,2.54*scale,'white')
 section(0,a,1.6 if not i else 1.5,3.5 if not i else 3,'#2c99a1')
 section(a,b,inner,outer,'#adbfce')
 section(a,b,2.5,contact,'#52697d')
 section(a+.5,L,1.525,2.475,'#efa82a')
 for j in range(n):section(a+b+1.5*j/n,1.5/n,1.6 if not i else 1.5,3.5 if not i else 3,'#2c99a1')
 line(x+22,oy,x+432,oy)
 text(x+226,453,'Ø7 평와셔 1장   /   내륜   /   평와셔 3장' if not i else 'Ø6 심 1개   /   내륜   /   Ø6 심 1개',20,710,'#12656a','middle')
 text(x+226,493,f'내륜 안쪽    ·    황동 부싱  3 × 5 × {L}',20,690,'#955401','middle')
 text(x+226,534,'M3×12  →  통과 7.0  →  인서트 물림 5.0',18,580,'#374b60','middle')
text(500,608,'부싱은 베어링 폭보다 1 mm 짧습니다. 내륜만 고정하고 실드에 닿지 않는지 확인하세요.',20,610,'#243e58','middle')
V.append('</g></svg>')
(D/'hardware/Stack.svg').write_text(''.join(V),'utf8')
