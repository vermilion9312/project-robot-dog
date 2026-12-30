"""Cross-sections of printed arm webs. Boundary integrals over oriented triangle cuts."""
from export import *
def section(tri,s):
    tri=tri[(tri[:,:,0].min(axis=1)<s)&(tri[:,:,0].max(axis=1)>s)]
    # Each triangle has two crossing edges. Pick their orientations consistently.
    lines=[]
    for k in [1,-1]:
        p,q=tri,np.roll(tri,-1,axis=1)
        i=(k*(p[:,:,0]-s)<0)&(k*(q[:,:,0]-s)>0)
        x,y=p[i],q[i];assert len(x)==len(tri)
        lines.append((x+(y-x)*((s-x[:,0])/(y[:,0]-x[:,0]))[:,None])[:,1:])
    a,b=lines
    c=a[:,0]*b[:,1]-b[:,0]*a[:,1];c*=np.sign(sum(c))
    area=sum(c)*.5
    u,v=a[:,1],b[:,1]
    mean=sum(c*(u+v))/(6*area)
    I=sum(c*(u*u+u*v+v*v))/12-area*mean**2
    return area,I,I/max(abs(u-mean).max(),abs(v-mean).max())
def main():
    rows={}
    for n,p,f in meshdata():
        if n[:3] not in ['P04','P05','P06','P07','P08','P09']:continue
        a=[R,H,K][(int(n[1:3])-4)//2];z='XYZ'.index(a.ax)
        base=np.array(a.p(0,0));v=np.mean(anchors(a),axis=0)-base
        L=np.linalg.norm(v);u=v/L
        q=np.delete(p,z,axis=1)-base
        T=np.column_stack((q@u,q@[-u[1],u[0]],(p[:,z]-p[:,z].min())))[f]
        states=[]
        for s in np.arange(15.261,L-10,.5):
            A,I,W=section(T,s)
            states.append([s,A,I,W])
        mins=np.min(states,axis=0)
        I,W=mins[2:];E=1200.
        rows[n]=dict(L=L,A=mins[1],I=I,W=W,delta=L**3/(3*E*I),stress=L/W,buckling=pi**2*E*I/(2*L)**2,samples=states)
        print(n,*(round(x,3) for x in list(rows[n].values())[:-1]),flush=True)
    dump('evidence/webs.json',rows)
if __name__=='__main__':main()
