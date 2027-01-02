"""Read the actual EasyEDA top legend into the local viewer and measure its ink.

Run on the work directory produced by check_editor.py --gerber.
Requires Gerbonara. All coordinates in the output are mm, positive Y down.
"""
import csv
import json
import math
import sys
import zipfile
from pathlib import Path
from gerbonara.rs274x import GerberFile
from gerbonara import graphic_primitives as gp
from gerbonara.utils import MM as mm
from integrate import OUT, MM, read


def plot(folder):
    silk = json.loads(((folder if (folder/'silk.json').exists() else OUT)/'silk.json').read_bytes())
    by_center = {(l['text'],l['x'],l['y']): l for l in silk['labels']}
    with zipfile.ZipFile(folder/'Gerber.zip') as z:
        source = z.read('Gerber_TopSilkscreenLayer.GTO').decode()
    raw = GerberFile.from_string(source)
    strokes = [p for o in raw.objects for p in o.to_primitives(unit=mm)]
    if any(not p.polarity_dark or not isinstance(p,(gp.Line,gp.Arc)) or p.width<.15 for p in strokes):
        raise ValueError('Check Gerber primitive, polarity or stroke width')
    # EasyEDA plots free text, designators and footprint outlines in that order.
    records = read(folder/'RobotDog_Main/pcb/PCB1.epcb2')[-1]
    texts = [v for h,v in records if h['type']=='STRING']
    texts += [v for h,v in records if h['type']=='ATTR' and v.get('valueVisible')]
    end = source.split('G04 Text End*')[0].count('D01*')
    rows, paths = [], []
    index = 0

    def position(x,y):
        return f'{round(x,4)} {-round(y,4)}'

    def path(seq):
        result = []
        last = None
        for p in seq:
            if (p.x1,p.y1) != last:
                result.append('M'+position(p.x1,p.y1))
            if isinstance(p,gp.Line):
                result.append('L'+position(p.x2,p.y2))
            else:
                # Pin dots and the reset circle are generated as half arcs.
                radius = math.dist((p.cx,p.cy),(p.x1,p.y1))
                if abs(math.dist((p.x1,p.y1),(p.x2,p.y2))-2*radius)>.0001:
                    raise ValueError('Unexpected silk arc')
                result.append(f'A{radius:.5f} {radius:.5f} 0 0 {int(p.clockwise)} '+position(p.x2,p.y2))
            last = p.x2,p.y2
        return ''.join(result)

    for v in texts:
        x,y = round(v['x']*MM,3),round(-v['y']*MM,3)
        s = v.get('text',v.get('value'))
        label = by_center.pop((s,x,y))
        h,a,w = label['h'],label['a'],label['stroke']
        first = index
        while index < end:
            p = strokes[index]
            dx = max(abs(p.x1-x),abs(p.x2-x))
            dy = max(abs(p.y1+y),abs(p.y2+y))
            if a==90:
                dx,dy = dy,dx
            if dx>.39*len(s)*h+.08 or dy>.475*h or abs(p.width-w)>1e-5:
                break
            index += 1
        if first==index:
            raise ValueError(f'Missing text at {s} {x} {y}')
        seg = strokes[first:index]
        axis = [c for p in seg for c in ((p.x1,p.x2) if a==90 else (p.y1,p.y2))]
        height = round(max(axis)-min(axis)+w,5)
        if height<1 or w<.15:
            raise ValueError(f'Undersized {s} at {x} {y}')
        label['path'] = path(seg)
        rows.append([label['role'],label['ref'],label['pin'],s,x,y,a,h,w,height])
    if index != end or by_center:
        raise ValueError('Legend does not match Gerber')
    for p in strokes[end:]:
        paths.append([p.width,path([p])])
    silk['outlines'] = paths
    (folder/'plotted-silk.json').write_bytes((json.dumps(silk,indent=2)+'\n').encode())
    with (folder/'dfm-text.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['role','reference','pin','label','x_mm','y_mm','angle_deg',
                         'font_size_mm','stroke_mm','gerber_ink_height_mm'])
        writer.writerows(rows)
    print('Top silk:',len(rows),'labels, minimum ink height',min(t[-1] for t in rows),'mm')


if __name__=='__main__':
    plot(Path(sys.argv[1]))
