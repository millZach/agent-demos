import math
from math import sin,cos,sqrt,pi,tau,asin
import numpy as np
V=lambda *a:np.asarray(a,float)
Z=V(0,0,1); Y=V(0,1,0); X=V(1,0,0)
def unit(p):return p/np.maximum(1e-12,np.linalg.norm(p,axis=-1,keepdims=True))
def length(p):return np.linalg.norm(p)
def sat(x):return min(1.,max(0.,x))
def smooth(x):
    a=sat(x)
    return a*a*(3-2*a)
def S(x,a,b):return smooth((x-a)/(b-a))
def mix(x,y,k):return x+(y-x)*k
def rails(t):
    s,c=np.sin(t),np.cos(t)
    return np.stack((.51*s+2.17*s*c+.08*s*s,2.30*s,.64*c+.44*s*c-.22*s+.15*np.sin(3*t)),axis=-1)
def section(t):
    d=unit(rails(t+.0001)-rails(t-.0001))
    u=unit(np.cross(d,Z))
    v=np.cross(u,d)
    twist=.89*np.sin(2*t+.34)+.48*np.cos(3*t-.47)
    w=np.cos(twist)[...,None];h=np.sin(twist)[...,None]
    a=(.165+.042*np.cos(4*t+.5)+.023*np.sin(t-.44))[...,None]
    b=(.093+.017*np.sin(3*t+.7))[...,None]
    return rails(t),d,(u*w+v*h)*a,(v*w-u*h)*b
def edge(t):
    p,d,u,v=section(t)
    return p-.59*u-1.10*v
TUNES=[[53,55,57,60,62,64,65,67,69,70,72,74],[45,48,50,53,57,60,62,64,65,69,72,74]]
def wire(b,i):
    # Rotational shear across a fan of physical bridges.
    s=1 if b==0 else -1
    f=.245+.0545*i
    skew=.058-.008*i
    right=asin(s*f+skew)
    left=pi-asin(s*f-skew)
    if b:
        left,right=right,left
    a,h=rails(left),rails(right)
    d=unit(h-a)
    normal=unit(np.cross(d,Y))*(-s)
    margin=.207
    return a+margin*d,h-margin*d,normal
def atwire(b,i,f):
    a,h,n=wire(b,i)
    return mix(a,h,f)
def startpos():
    t=.57
    p=edge(t)
    return p, p+V(-.214,-.061,-.247)
