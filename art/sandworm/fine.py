"""Draw a layout at his canvas size: positions scale up, pencil lines stay 1px, so every line is finer"""
import numpy as np
from engine import Page, cKDTree
class Fine:
    def __init__(s,W,H,paper,seed=1,Z=3816/2600):
        s.Z=Z; s.R=Page(int(W*Z),int(H*Z),paper,seed); s.X,s.Y=s.R.X/Z,s.R.Y/Z
    def __getattr__(s,k): return getattr(s.R,k)
    def _p(s,p): return np.asarray(p,float)*s.Z
    def noise(s,k,seed): return s.R.noise(k*s.Z,seed)
    def set_curves(s,c): s.R.set_curves([s._p(x) for x in c]); s.tree=cKDTree(np.concatenate(c))
    def flow(s,p,*a,**k): return s.R.flow(s._p(p),*a,**k)
    def tube(s,p,r): return s.R.tube(s._p(p),np.asarray(r)*s.Z)
    def poly(s,p): return s.R.poly(s._p(p))
    def line(s,p,*a,**k): return s.R.line(s._p(p),*a,**k)
    def shape(s,m,*a,shade=(3,4),**k): return s.R.shape(m,*a,shade=tuple(v*s.Z for v in shade),**k)
    def cells(s,m,pals,n,rmax=22,*a,**k): return s.R.cells(m,pals,int(n*1.4),rmax*s.Z,*a,length=(50,360),**k)
    def pockets(s,reg,n,pick,rmin=5,rmax=46,length=(60,420),**k): return s.R.pockets(reg,n,pick,rmin,rmax*s.Z,tuple(v*s.Z for v in length),**k)
    def stamp(s,name,x,y,h,*a,**k): return s.R.stamp(name,x*s.Z,y*s.Z,h*s.Z,*a,**k)
    def wrap(s,name,p,r,*a,**k): return s.R.wrap(name,s._p(p),np.asarray(r)*s.Z,*a,**k)
    def spray(s,x,y,r,*a,**k): return s.R.spray(x*s.Z,y*s.Z,r*s.Z,*a,**k)
    def slip(s,*v): return s.R.slip(*[int(q*s.Z) for q in v])
    def wire(s,x,y,*a,**k): return s.R.wire(x*s.Z,y*s.Z,*a,**k)
    def star(s,x,y,r,*a): return s.R.star(x*s.Z,y*s.Z,r*s.Z,*a)
