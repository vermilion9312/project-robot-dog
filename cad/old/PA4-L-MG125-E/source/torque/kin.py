"""B05 kinematic reference, mm, deg. +X forward, +Y port, +Z up."""
from math import *
import numpy as np
from numpy.linalg import norm
def vec(a,b):return np.subtract(a,b)
RAT=np.array([3.,3.6,2.4])
CENT=[(0.,-27.8,0.),(-17.5,0.,sqrt(28.4**2-17.5**2)),(17.5,0.,sqrt(37.6**2-25.5**2))]
H0=(0,0);K0=(43,0);P=(-27,20);Q=(-78,20-sqrt(109**2-51**2));N=(-57,-99)
A=(43,17);B=(17,26)
FOOT=(50,-126.1,-168)
LINK=109.
groups=['Base','Hip','Thigh','Shin','Crank','Coupler','Rocker','Link','RInput','HInput','KInput']
def rot(a,x=False):
    c,s=cos(radians(a)),sin(radians(a))
    return np.array([[1,0,0],[0,c,-s],[0,s,c]]) if x else np.array([[c,0,s],[0,1,0],[-s,0,c]])
def pt(p):return np.array([p[0],0,p[1]],float)
def aff(r,t=(0,0,0)):return np.column_stack((r,t))
def move(t,p):return t[:,:3]@p+t[:,3]
def theta(v,w):return degrees(atan2(v[2]*w[0]-v[0]*w[2],v@w))
def solution(angles,L=LINK):
    r,h,k=angles;rx=rot(r,True);rh=rot(h);rk=rot(k)
    n=rh@pt(N);aa=pt(K0)+rk@(pt(A)-pt(K0))
    t=np.linalg.norm(aa);u=aa/t
    a=(pt(B)@pt(B)+t*t-norm(vec(A,B))**2)/(2*t)
    bb=a*u+sqrt(pt(B)@pt(B)-a*a)*np.array([-u[2],0,u[0]])
    rr=rot(theta(pt(B),bb));rc=rot(theta(pt(B)-pt(A),bb-aa))
    assert abs(norm(bb-aa)-norm(vec(A,B)))<1e-6
    p=rr@pt(P)
    d=p-n;t=np.linalg.norm(d);u=d/t
    b=pt(Q)-pt(N);a=(b@b+t*t-L*L)/(2*t)
    v=np.array([-u[2],0,u[0]])
    q=n+a*u+sqrt(b@b-a*a)*v
    ph=theta(b,q-n);th=theta(pt(Q)-pt(P),q-p);s=rot(ph);l=rot(th)
    assert abs(np.linalg.norm(p-q)-L)<1e-6
    t={'Base':aff(np.eye(3)),'Hip':aff(rx),'Thigh':aff(rx@rh),'Rocker':aff(rx@rr),'Coupler':aff(rx@rc,rx@(aa-rc@pt(A))),'Crank':aff(rx@rk,rx@(pt(K0)-rk@pt(K0))),
       'Shin':aff(rx@s,rx@(n-s@pt(N))),'Link':aff(rx@l,rx@(p-l@pt(P)))}
    center=np.array([0.,-72.,0.])
    off=center-rx@center
    for g in t:
        if g!='Base':t[g][:,3]+=off
    for i,tag in enumerate('RHK'):
        pivot=np.array(CENT[i])
        mat=t['Base' if i==0 else 'Hip']
        M=mat[:,:3]@rot((1 if i==1 else -1)*RAT[i]*angles[i],i==0)
        t[tag+'Input']=aff(M,move(mat,pivot)-M@pivot)
    return t,ph,th,abs(np.cross(p,(q-p)/L)[1]),abs(np.cross(q-n,(q-p)/L)[1])
def fk(a):return solution(a)[0]
def state(v):return {k:np.array([ps[coord] for coord in ('x','y','z','origin')]).T for k,ps in v.items()}
TRACK=[(0,0,0),(0,2,-6),(-1,5,-13),(-2,8,-19),(-3,10,-24),(-2,6,-19),(-1,2,-12),(0,0,-5),(0,0,0)]
LIMITS=[(-6,6),(-7,32),(-24,39.2)]
def sample(t):
    i=min(7,int(t//4));u=(t-i*4)/4
    return [(1-u)*a+u*b for a,b in zip(TRACK[i],TRACK[i+1])]
