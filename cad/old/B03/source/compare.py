"""Side-projection check. The input anchors are hand readings of the approved image; they are not build dimensions."""
from kin import *
def run():
    h=np.array([350,284]);s=4.08
    pairs={'H':(H0,h),'A':(A,(177,251)),'B':(B,(283,177)),'U':(P,(460,201)),'N':(N,(575,691)),'L':(Q,(666,595)),'F':((50,-168),(143,966))}
    rows={}
    for k,(p,q) in pairs.items():
        projected=h-np.array(p)*s
        rows[k]={'reference_px':list(map(int,q)),'projected_px':np.round(projected,2).tolist(),'difference_px':round(norm(projected-q),2)}
    short=[]
    for k in range(LIMITS[2][0],LIMITS[2][1]+1):
        t=fk((0,0,k))
        a=move(t['Crank'],pt(A));b=move(t['Rocker'],pt(B))
        m=(a-b)/norm(a-b)
        short.append(dict(k=k,arm_K=abs(np.cross(a-pt(K0),m)[1]),arm_H=abs(np.cross(b,m)[1]),rocker=theta(pt(B),b)))
    dump('evidence/comparison.json',dict(anchors=rows,origin_px=h.tolist(),px_per_mm=s,short_link=short))
    print(rows,short[5],min(q['arm_K'] for q in short),min(q['arm_H'] for q in short))
if __name__=='__main__':run()
