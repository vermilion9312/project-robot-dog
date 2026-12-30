"""Low-commit CPU fallback for verify.py --locate. No browser UI tests here.

Read the actual draft, run its FK and rasterizer in Node, then encode the three
stills. The production HTML still carries the original full-resolution CAD.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import base64, hashlib, json, mmap, subprocess, zlib

V=Path(__file__).resolve().parent
CACHE=V/'.cache'
def sha(name):
    with name.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def extract(d):
    # Do not allocate Unicode copies of the whole viewer or either payload.
    with (CACHE/'Locator.html').open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as src:
        first=b'const DATA='
        middle=b";\nlet binary='"
        start=src.find(first)+len(first)
        end=src.find(middle,start)
        packed=end+len(middle)
        stop=src.find(b"';",packed)
        assert len(first)<start<end<packed<stop and (stop-packed)%4==0
        with (d/'model.json').open('wb') as dst:
            for i in range(start,end,262144):dst.write(src[i:min(end,i+262144)])
        decoder=zlib.decompressobj(31)
        with (d/'cad.bin').open('wb') as dst:
            for i in range(packed,stop,262144):
                dst.write(decoder.decompress(base64.b64decode(src[i:min(stop,i+262144)],validate=True)))
            dst.write(decoder.flush())
            assert decoder.eof and not decoder.unused_data
        def module(path):
            code=(V/path).read_text('utf-8-sig')
            assert src.find(code.encode('utf8'),stop)!=-1,'Rebuild draft first: '+path
            return code
        # Retain the exact camera, scene, mesh, masking, motion, and validation
        # functions. Studio mode hides the interactive annotations.
        render=module('render.js').split('function overlay(){')[0]
        raw='let raw=await inflateCAD(binary,DATA.bytes);binary=null;'
        assert render.count(raw)==1
        render=render.replace(raw,'let raw=readBuffer(DATA.bytes);')
        render=render.replace('const lite=lowCost?await inflateCAD(DATA.mobile.packed,DATA.mobile.bytes):null;',
                              'if(lowCost)throw Error("Full mesh required");const lite=null;')
        panel=module('panel.js').split('function choose(id)')[0]
        blocks=[render,module('software.js'),module('face.js'),panel,module('motion.js'),
                'const loads=DATA.loadData;',module('../source/torque/manual.js'),module('capture.js')]
        (d/'modules.js').write_text('\n'.join(blocks),'utf8')

def encode(d,key,cam):
    from PIL import Image
    w,h=cam['width'],cam['height']
    m=cam['matrix']
    assert len(m)==16 and abs(m[15]-1)<1e-10,m
    fg=Image.frombytes('RGBA',(w*2,h*2),(d/(key+'.rgba')).read_bytes())
    fg=fg.resize((w,h),Image.Resampling.LANCZOS)
    assert fg.getchannel('A').getextrema()==(0,255)
    bg=Image.radial_gradient('L').resize((w,h)).convert('L')
    bg=Image.composite(Image.new('RGB',(w,h),'#f1ebe1'),Image.new('RGB',(w,h),'#fffdf9'),bg)
    # Ground falloff uses the same projected centres and radii as render.js.
    def xy(x,y,z=-168.3):
        return (1+m[0]*x+m[4]*y+m[8]*z+m[12])*w/2,(1-m[1]*x-m[5]*y-m[9]*z-m[13])*h/2
    for x,y,a,b,alpha in [(-16,0,295,193,.18),(-18,-10,211,151,.11)]:
        u,v=xy(x,y)
        A,B=xy(x+a,y);C,D=xy(x,y+b)
        A-=u;B-=v;C-=u;D-=v
        s=128/(A*D-B*C)
        inv=(D*s,-C*s,128+(C*v-D*u)*s,-B*s,A*s,128+(B*u-A*v)*s)
        # PIL's radial ramp reaches ~181 at the edge and 255 at the corner.
        # End the shadow inside the radius to avoid clipping it to a rectangle.
        mask=Image.radial_gradient('L').point([round(255*alpha*max(0,1-r/179)**1.36) for r in range(256)])
        mask=mask.transform((w,h),Image.Transform.AFFINE,inv,Image.Resampling.BILINEAR)
        bg.paste((55,39,29),(0,0,w,h),mask)
    bg.paste(fg,(0,0),fg)
    name='Hero.png' if key=='hero' else 'section-'+key+'.png'
    bg.save(d/name)
    cam['imageHash']=sha(d/name)

def main():
    with TemporaryDirectory(dir=CACHE) as path:
        d=Path(path)
        extract(d)
        subprocess.run(['node','--expose-gc','--max-old-space-size=160','--optimize-for-size',
                        str(V/'locate_cpu.cjs'),str(d)],check=True)
        checks=json.loads((d/'results.json').read_text('utf8'))
        cams=checks.pop('cameras')
        assert checks['loads']==sha(V.parent/'evidence/loads.json')
        for key in ('hero','overview','detail'):encode(d,key,cams[key])
        del cams['hero']
        (d/'section-cameras.json').write_text(json.dumps(cams,indent=2),'utf8')
        (d/'locator-checks.json').write_text(json.dumps(checks,indent=2),'utf8')
        for f in ['Hero.png','section-overview.png','section-detail.png','section-cameras.json']:
            (d/f).replace(V/f)
        (d/'locator-checks.json').replace(CACHE/'locator-checks.json')
        print('Full mesh CPU locator',checks,flush=True)

if __name__=='__main__':main()
