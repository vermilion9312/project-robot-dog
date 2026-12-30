"""Conservative pin-distance bounds throughout linear joint interpolation."""
import numpy as np
from load_math import KEYS


def vectors(q,anchors,axis):
    # The common translation and roll cancel in the H-K separation vector.
    (group,a),(other,b)=anchors
    a,b=np.asarray(a,float),np.asarray(b,float)
    if axis=='spring':
        assert (group,other)==('Base','Hip')
        y,z=b[1]+72.,b[2]
        r=q[:,:,0]
        c,s=np.cos(r),np.sin(r)
        v=np.stack((np.zeros_like(r)+b[0]-a[0],y*c-z*s-72.-a[1],y*s+z*c-a[2]),axis=-1)
        curvature=np.hypot(y,z)*np.diff(r,axis=0)**2
    else:
        assert (group,other)==('Thigh','Crank')
        h,k=q[:,:,1],q[:,:,2]
        def turn(p,angle):
            c,s=np.cos(angle),np.sin(angle)
            return np.stack((p[0]*c+p[2]*s,np.zeros_like(c)+p[1],p[2]*c-p[0]*s),axis=-1)
        pivot=np.array([43.,0.,0.])
        v=pivot+turn(b-pivot,k)-turn(a,h)
        curvature=(np.hypot(a[0],a[2])*np.diff(h,axis=0)**2
                   +np.hypot(b[0]-43.,b[2])*np.diff(k,axis=0)**2)
    return v,curvature


def certify(frames,results,assembly):
    # For a twice differentiable vector path S(t), 0<=t<=1, distance from
    # its endpoint chord is <= sup ||S''|| / 8. For a pin rotating at constant
    # angular velocity dtheta on the interval the second derivative magnitude
    # is its pivot radius times dtheta**2. Bound the sum for the two H-K pins.
    q=np.radians([[f['q'][k] for k in KEYS] for f in frames])
    out={}
    for tag,column,force in [('spring','springLength','forceN'),('tension','hkLength','hkForce')]:
        spec=assembly[tag]
        v,accel=vectors(q,spec['anchors'],tag)
        length=np.linalg.norm(v,axis=-1)
        assert np.max(abs(length-[f[column] for f in results]))<1.e-7
        ext=length+spec['pin']-spec['L']
        assert np.max(abs(spec['P']+ext*spec['rate']-[f[force] for f in results]))<1.e-7
        dv=np.diff(v,axis=0)
        u=np.clip(-np.sum(v[:-1]*dv,axis=-1)/np.maximum(1.e-20,np.sum(dv*dv,axis=-1)),0.,1.)
        nearest=np.linalg.norm(v[:-1]+u[:,:,None]*dv,axis=-1)
        lower=nearest-accel/8
        upper=np.maximum(length[:-1],length[1:])+accel/8
        i,j=np.unravel_index(np.argmax(upper),upper.shape)
        mn,mx=lower.min()+spec['pin']-spec['L'],upper.max()+spec['pin']-spec['L']
        limit=spec['xmax']*.70
        out[tag]=dict(minLengthMm=lower.min(),maxLengthMm=upper.max(),
            minExtensionMm=mn,maxExtensionMm=mx,recommendedMm=limit,
            minForceN=spec['P']+mn*spec['rate'],maxForceN=spec['P']+mx*spec['rate'],
            spareMm=limit-mx,utilization=mx/spec['xmax'],maxSampleExtensionMm=ext.max(),
            leg=KEYS[j],fromStep=i,toStep=i+1)
    return out
