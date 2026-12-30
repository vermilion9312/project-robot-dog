"""Section comparison for neutral P05/P06, reading only C and H SolidCraft snapshots.
Run with Python and NumPy. No geometry or slicer exports. All dimensions are mm.
"""
from pathlib import Path
import hashlib, json, mmap
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
REVS = {r: (ROOT.parent if r=='H' else ROOT.parent/'old') / ('PA4-L-MG125-' + r) / 'evidence' / 'leg.json' for r in ('C', 'H')}
AXES = {'P05_Thigh': ((0.,0.),(-57.,-99.)), 'P06_Shin': ((-57.,-99.),(50.,-155.))}

def read_part(path, part):
    """Extract a single tessellated body to avoid decoding hundreds of unrelated parts."""
    mark = ('{"name":"' + part + '","material":').encode()
    with path.open('rb') as fp, mmap.mmap(fp.fileno(),0,access=mmap.ACCESS_READ) as buf:
        a = buf.find(mark)
        b = buf.find(b'{"name":"', a+len(mark))
        assert a >= 0 and b > a and buf.find(mark, b) < 0
        body = json.JSONDecoder().raw_decode(buf[a:b].decode('utf8'))[0]
    assert body['closed'] and body['name'] == part
    v = np.asarray(body['positions'],float)
    f = np.concatenate([np.asarray(face['triangles'],np.int32).reshape(-1,3) for face in body['faces']])
    return v, f

def prepare(path, part):
    v, f = read_part(path, part)
    p,q = np.asarray(AXES[part])
    e = (q-p)/np.linalg.norm(q-p)
    dx = v[:,[0,2]] - p
    # Columns: station as a fraction, transverse distance in XZ, centred Y.
    uvw = np.column_stack((dx@e/np.linalg.norm(q-p), dx@[-e[1],e[0]], v[:,1]-v[:,1].mean()))
    tr = uvw[f]
    return tr,tr[:,:,0].min(axis=1),tr[:,:,0].max(axis=1)

def cut(b, t):
    tri,lower,upper = b
    tr = tri[(lower<t)&(t<=upper)]
    # Split every oriented triangle at the plane. The increasing and decreasing
    # crossings inherit boundary orientation, also for ribs, holes and disjoint loops.
    a = tr.reshape(-1,3)
    h = tr[:,[1,2,0]].reshape(-1,3)
    def interp(ix):
        i,j=a[ix],h[ix]
        return i[:,1:] + (j[:,1:]-i[:,1:])*((t-i[:,0])/(j[:,0]-i[:,0]))[:,None]
    p=interp((a[:,0]<t)&(t<=h[:,0]))
    q=interp((h[:,0]<t)&(t<=a[:,0]))
    # Every directed segment end must be paired with a start.
    def ordered(r):
        x=np.round(r,6)
        return x[np.lexsort((x[:,1],x[:,0]))]
    assert np.allclose(ordered(p),ordered(q),atol=2e-6,rtol=0),t
    x,y=p.T
    u,v=q.T
    z=x*v-u*y
    if z.sum()<0: z=-z
    area=z.sum()/2.
    assert area>1.
    cx,cy=np.sum(z*(x+u))/(6*area),np.sum(z*(y+v))/(6*area)
    ix=np.sum(z*(y*y+y*v+v*v))/12.-area*cy**2
    iy=np.sum(z*(x*x+x*u+u*u))/12.-area*cx**2
    ixy=np.sum(z*(2*x*y+x*v+u*y+2*u*v))/24.-area*cx*cy
    imin,imax=np.linalg.eigvalsh([[ix,-ixy],[-ixy,iy]])
    assert imin>0.
    return np.array([np.ptp(x),np.ptp(y),area,imin,imax])

KEYS = ['width_mm','depth_mm','area_mm2','Imin_mm4','Imax_mm4']
def values(x):
    return dict(zip(KEYS,map(float,np.round(x,5))))

def compare(x,y):
    return {'C':values(x),'H':values(y),'H_over_C':values(y/x)}

def compare_part(part):
    c,d = [prepare(p,part) for p in REVS.values()]
    # A single centre cut can go directly through a transverse rib.
    stations = np.linspace(.35,.65,121)
    x,y = (np.array([cut(shape,t) for t in stations]) for shape in [c,d])
    points={str(t):compare(cut(c,t),cut(d,t)) for t in [.35,.4,.45,.5,.55,.6,.65]}
    return {'axis_XZ_mm':AXES[part], 'sections_by_fraction':points,
            'band_mean':compare(x.mean(axis=0),y.mean(axis=0)),
            'band_min_by_property':compare(x.min(axis=0),y.min(axis=0)),
            'minimum_I_station':{r:float(stations[l[:,3].argmin()]) for r,l in zip(REVS,[x,y])},
            'minimum_paired_H_over_C_ratio':values((y/x).min(axis=0))}

def sha(path):
    with path.open('rb') as fp:
        return hashlib.file_digest(fp,'sha256').hexdigest()

def main():
    digests={r:sha(p) for r,p in REVS.items()}
    report={
      'source_sha256': digests, 'input':'PA4-L-MG125-{C,H}/evidence/leg.json',
      'method':'Neutral right-leg CAD display triangles. Cuts normal to the XZ chord at stated fractions, spanning Y. Signed boundary moments include voids and ribs. Imin and Imax are centroidal principal second moments of area. Width is transverse in XZ. Depth is the Y extent.',
      'band':'121 equally spaced sections over 35 to 65% of the chord, inclusive. Each property in band_min_by_property is minimized independently, unlike the paired ratios. All ratios are dimensionless.',
      'limits':'Separate P05 and P06 shells only. No inlays, hardware, material properties, toolpaths, supports, stress concentration, loading, buckling, fatigue or layer effects. Display meshes approximate curved CAD. Minima refer to sampled cuts only.',
      'parts':{part:compare_part(part) for part in AXES}}
    assert digests=={r:sha(p) for r,p in REVS.items()}
    (ROOT/'evidence'/'section-diff.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n','utf8')
    for part,r in report['parts'].items():
        print(part,r['sections_by_fraction']['0.5'])
        print('mean',r['band_mean'])
        print('min',r['band_min_by_property'])
        print('minimum paired',r['minimum_paired_H_over_C_ratio'])

if __name__=='__main__': main()
