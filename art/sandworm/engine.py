"""Line-first drawing engine. Order: big curves -> bodies -> pockets that follow the curves -> black corners -> interruptions -> grain.
Everything is hard-edged: 1px pencil, flat fills, no blur, no transparency."""
import numpy as np, cv2, os
from scipy import ndimage as nd
from scipy.spatial import cKDTree
HERE=os.path.dirname(os.path.abspath(__file__))
hx=lambda s:np.array([int(s[i:i+2],16) for i in (1,3,5)],np.uint8)
INK=hx('#050505'); WHITE=hx('#ffffff')

class Page:
    def __init__(s,W,H,paper,seed=1):
        s.W,s.H,s.paper=W,H,hx(paper); s.img=np.empty((H,W,3),np.uint8); s.img[:]=s.paper
        s.L=np.zeros((H,W),bool); s.own=np.zeros((H,W),np.int32); s.n=0; s.r=np.random.default_rng(seed); s.big=[]; s.Y,s.X=np.mgrid[:H,:W]
    def noise(s,scale,seed):
        q=np.random.default_rng(seed); h,w=int(s.H/scale)+4,int(s.W/scale)+4
        z=cv2.resize(q.normal(size=(h,w)).astype(np.float32),(int(w*scale),int(h*scale)),interpolation=cv2.INTER_CUBIC)[:s.H,:s.W]; return (z-z.mean())/z.std()
    # ---- masks
    def tube(s,p,r):
        m=np.zeros((s.H,s.W),np.uint8); p=np.asarray(p); r=np.broadcast_to(r,len(p))
        for (x,y),q in zip(p,r):
            if q>=.6: cv2.circle(m,(int(round(x)),int(round(y))),int(round(q)),1,-1)
        return m>0
    def poly(s,p): m=np.zeros((s.H,s.W),np.uint8); cv2.fillPoly(m,[np.round(p).astype(np.int32)],1); return m>0
    def box(s,m,pad=3):
        ys=np.flatnonzero(m.any(1)); xs=np.flatnonzero(m.any(0))
        if not len(ys): return None
        return np.s_[max(ys[0]-pad,0):ys[-1]+pad+1,max(xs[0]-pad,0):xs[-1]+pad+1]
    # ---- one shape: cut, fill flat, second tone, texture, pencil edge, white sliver
    def shape(s,m,tones,tex=None,shade=(3,4),behind=False,bare=False,sliver=.35,edge=True,**k):
        if behind: m=m&(s.own==0)
        b=s.box(m)
        if b is None or m.sum()<30: return m
        s.n+=1; M=m[b]; I=s.img[b]; T=[hx(t) if isinstance(t,str) else t for t in tones]
        s.own[b][M]=s.n; s.L[b][M]=False; I[M]=s.paper if bare else T[1]
        if not bare:
            dx,dy=shade; sh=nd.shift(M.astype(np.uint8),(-dy,-dx),order=0)>0; I[M&~sh]=T[0]
            if len(T)>2:
                d=cv2.distanceTransform(M.astype(np.uint8),cv2.DIST_L2,5); hi=d>d.max()*.52; hi=nd.shift(hi.astype(np.uint8),(-dy,-dx),order=0)>0; I[hi&M]=T[2]
                if len(T)>3: hi=nd.shift((d>d.max()*.76).astype(np.uint8),(-dy*1.6,-dx*1.6),order=0)>0; I[hi&M]=T[3]
        if tex: tex(s,b,M,I,T,**k)
        if edge:
            e=M&~nd.binary_erosion(M); 
            if sliver:
                w=nd.shift(e.astype(np.uint8),(-2,2),order=0)>0; z=s.sl[b]; w&=M&(z>1.05-sliver); I[w]=WHITE; I[nd.shift(w.astype(np.uint8),(0,1),order=0).astype(bool)&M]=WHITE
            if bare: e&=s.br[b]>-1.0
            I[e]=INK; s.L[b][e]=True
        return m
    def line(s,p,c=INK,w=1,struct=False,dash=None,only=None):
        m=np.zeros((s.H,s.W),np.uint8); cv2.polylines(m,[np.round(p).astype(np.int32)],False,1,w,cv2.LINE_8); m=m>0
        if dash: m&=s.br>dash
        if only is not None: m&=only
        s.img[m]=c if not isinstance(c,str) else hx(c)
        if struct: s.L|=m
    # ---- the direction everything grows in
    def set_curves(s,curves):
        P=np.concatenate(curves); T=np.concatenate([np.gradient(c,axis=0) for c in curves]); T/=np.linalg.norm(T,axis=1)[:,None]+1e-9; s.tree=cKDTree(P); s.P,s.T=P,T
        s.sl=s.noise(26,91); s.br=s.noise(9,92)
    def flow(s,p,ref=None,swirl=0.):
        d,i=s.tree.query(p,k=24); w=1/(d+20)**2; t=s.T[i]; t=t*np.sign((t@(t[0] if ref is None else ref)))[:,None]; v=(t*w[:,None]).sum(0); v/=np.linalg.norm(v)+1e-9
        a=swirl; return np.array([v[0]*np.cos(a)-v[1]*np.sin(a),v[0]*np.sin(a)+v[1]*np.cos(a)])
    # ---- fill the gaps: each pocket grows along the flow and is only as fat as its gap allows
    def pockets(s,region,n,pick,rmin=5,rmax=46,length=(60,420),gap=1.5,bare=.4,swirl=None):
        sw=s.noise(230,77)*.45 if swirl is None else swirl; made=0
        free=region&(s.own==0)
        for k in range(n):
            d=cv2.distanceTransform(free.astype(np.uint8),cv2.DIST_L2,5)
            if d.max()<rmin: break
            c=np.argwhere(d>max(rmin,d.max()*s.r.uniform(.35,.95))); y,x=c[s.r.integers(len(c))]
            R=min(rmax*s.r.uniform(.45,1),d[y,x]); want=s.r.uniform(*length)*(.5+R/rmax); path=[]
            for sg in (1,-1):
                p=np.array([x,y],float); v=None; q=[]
                for j in range(int(want/6)):
                    v=s.flow(p,v,sw[int(p[1]),int(p[0])]) if v is not None else s.flow(p,None,sw[y,x])*sg
                    p=p+v*3
                    if not(3<p[0]<s.W-3 and 3<p[1]<s.H-3) or d[int(p[1]),int(p[0])]<2.6: break
                    q.append(p.copy())
                path=q if sg==1 else q[::-1]+[np.array([x,y],float)]+path
            path=np.array(path)
            if len(path)<8: free[max(y-3,0):y+4,max(x-3,0):x+4]=False; continue
            t=np.linspace(0,1,len(path)); a=s.r.uniform(.35,.9); prof=(np.sin(np.pi*t**a)**s.r.uniform(.4,.9)); 
            r=np.minimum(R*prof,d[path[:,1].astype(int),path[:,0].astype(int)]-gap); r=nd.gaussian_filter1d(np.clip(r,.8,None),2.5)
            m=s.tube(path,r)&free
            if m.sum()<90: free&=~m; continue
            pick(s,m,path,r,float(np.median(r)),bare); free&=~nd.binary_dilation(m); made+=1
        return made
    def cells(s,m,pals,n,rmax=22,bare=.12,tex=None,length=(40,260),swirl=None):
        """subdivide a shape: pockets inside it, so nothing big is ever left plain"""
        ids=s.own.copy(); z=nd.binary_erosion(m,iterations=5); s.own[z]=0
        def pk(s,mm,path,r,R,b_):
            p=pals[s.r.integers(len(pals))]; t=tex if R>5 and s.r.random()<.55 else bands(path,int(s.r.integers(8,15)),2,'tone',s.r.uniform(-8,8)) if R>6 and s.r.random()<.5 else None
            s.shape(mm,p[:3] if R>9 else p[:2],t,behind=True,bare=s.r.random()<bare,shade=(2+R*.1,2+R*.14),sliver=.3)
        s.pockets(z,n,pk,rmin=3.5,rmax=rmax,length=length,gap=1.2,swirl=swirl); k=s.own==0; s.own[k]=ids[k]
    # ---- black collects in every sharp corner between lines
    def corners(s,r_out=7,r_in=2.6,thin=3.2):
        d=cv2.distanceTransform((~s.L).astype(np.uint8),cv2.DIST_L2,5)
        def pool(r): core=d>r; far=cv2.distanceTransform((~core).astype(np.uint8),cv2.DIST_L2,5); return (d>0)&(far>r)
        near=nd.uniform_filter((s.own>0).astype(np.float32),41)>.35
        g=(np.where(s.noise(140,63)>.25,pool(r_out),pool(thin))&(s.own==0)&near)|(pool(r_in)&(s.own>0)&(s.sl>-.2)); s.img[g]=INK; return g
    # ---- your assets, three ways
    def load(s,name):
        a=cv2.imread(f'{HERE}/assets/{name}.png',cv2.IMREAD_UNCHANGED); return (a[...,:3].max(2),a[...,3]>120) if a.ndim==3 and a.shape[2]==4 else (a if a.ndim==2 else a[...,0],np.ones(a.shape[:2],bool))
    def wrap(s,name,p,r,tones,crop=(0,1,0,1),tile=1.6,contrast=0,cut=.5,front=True,flat=False,u0=0):
        """skin: bend an engraving along a curve, mirrored end to end so there is no seam"""
        g,al=s.load(name); h,w=g.shape; g=g[int(crop[2]*h):int(crop[3]*h),int(crop[0]*w):int(crop[1]*w)]; g=cv2.createCLAHE(3,(6,6)).apply(g); h,w=g.shape
        m=s.tube(p,r)
        if not front: m&=s.own==0
        if flat:                                                      # cut the round ends off, so a piece reads as a ring of plates
            ys,xs=np.nonzero(m); _,i=cKDTree(p).query(np.c_[xs,ys]); z=i<=0 if flat=='start' else i>=len(p)-1 if flat=='end' else (i<=0)|(i>=len(p)-1); m[ys[z],xs[z]]=False
        ys,xs=np.nonzero(m); d,i=cKDTree(p).query(np.c_[xs,ys]); T=np.gradient(p,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-9; v=((xs-p[i,0])*-T[i,1]+(ys-p[i,1])*T[i,0])/np.maximum(np.asarray(r)[i],1)
        u=np.cumsum(np.r_[0,np.linalg.norm(np.diff(p,axis=0),axis=1)/(np.maximum((r[1:]+r[:-1]),2))])[i]*w/tile+u0*h; u=np.abs((u+h)%(2*h)-h); V=g[np.clip(u,0,h-1).astype(int),np.clip((v+1)/2*w,0,w-1).astype(int)].astype(float)/255
        T_=[hx(t) for t in tones]; s.shape(m,[T_[0],T_[1]],sliver=0); lum=V+contrast; vv=v+.25*s.noise(60,5)[ys,xs]
        c=np.where((vv>.35)[:,None],T_[0],np.where((vv<-.3)[:,None],T_[2],T_[1])); q=lum<cut-.12*(vv<-.3)+.10*(vv>.5); c[q]=INK; e=s.L[ys,xs]; c[e]=INK; s.img[ys,xs]=c; return m
    def stamp(s,name,x,y,h,ang=0,tones=None,cut=.5,flip=False,ghost=False,front=True,scale=90,box=None):
        """body: an engraving coloured in loose patches that ignore its edges. ghost: only its lines, no colour"""
        g,al=s.load(name)
        if box: H_,W_=g.shape; z=np.s_[int(box[2]*H_):int(box[3]*H_),int(box[0]*W_):int(box[1]*W_)]; g,al=g[z],al[z]
        g=cv2.createCLAHE(2.5,(5,5)).apply(g)
        if flip: g,al=g[:,::-1].copy(),al[:,::-1].copy()
        k=h/g.shape[0]; M=cv2.getRotationMatrix2D((g.shape[1]/2,g.shape[0]/2),ang,k); M[:,2]+=[x-g.shape[1]/2,y-g.shape[0]/2]
        if k<1: g=cv2.GaussianBlur(g,(0,0),.32/k)
        G=cv2.warpAffine(g,M,(s.W,s.H),flags=cv2.INTER_LINEAR); A=cv2.warpAffine(al.astype(np.uint8),M,(s.W,s.H))>0; lab,n=nd.label(A)
        if n>1: sz=np.bincount(lab.ravel()); sz[0]=0; A=sz[lab]>max(60,sz.max()*.01)
        if not front: A&=s.own==0
        dark=A&(G<cut*255)
        if ghost: s.img[dark&(s.own==0 if not front else True)]=INK if ghost is True else hx(ghost); return A
        s.n+=1; s.own[A]=s.n; s.L[A]=False; q=s.noise(scale,int(x+y)); T=[hx(t) for t in tones]; b=np.clip(((q+1.3)/2.6*len(T)).astype(int),0,len(T)-1); s.img[A]=np.array(T)[b][A]; s.img[dark]=INK
        e=A&~nd.binary_erosion(A); s.img[e]=INK; s.L[e]=True; return A
    # ---- interruptions that ignore the drawing underneath
    def spray(s,x,y,r,c,dens=.7,seed=0,on=None):
        q=np.random.default_rng(seed).random((s.H,s.W)); d=np.hypot(s.X-x,s.Y-y)/r; m=q<dens*np.clip(1-d,0,1)**1.3
        s.img[m if on is None else m&on]=hx(c)
    def slip(s,x0,y0,x1,y1,dx,dy=0): a=s.img[y0:y1,x0:x1].copy(); s.img[y0+dy:y1+dy,x0+dx:x1+dx]=a
    def wire(s,x,y,n,c,w,seed,step=(14,90)):
        q=np.random.default_rng(seed); p=[(x,y)]; dirs=[(1,0),(0,1),(1,1),(1,-1),(0,-1),(1,0)]
        for i in range(n): d=dirs[q.integers(6)]; L=q.integers(*step); p.append((p[-1][0]+d[0]*L*(1 if q.random()<.7 else -1),p[-1][1]+d[1]*L))
        s.line(np.array(p,float),hx(c),w)
    def glyphs(s,n,seed,c=INK,on=None):
        q=np.random.default_rng(seed)
        for _ in range(n):
            x,y=q.integers(8,s.W-14),q.integers(8,s.H-14)
            if on is not None and not on[y,x]: continue
            g=q.random((3,3))<.5; k=q.choice([1,1,2]); z=np.kron(g,np.ones((k,k),bool)); z&=~nd.binary_erosion(z); s.img[y:y+z.shape[0],x:x+z.shape[1]][z]=c
    def star(s,x,y,r,c=INK):
        a=np.linspace(0,2*np.pi,9)[:-1]; q=np.where(np.arange(8)%2,r*.16,r); m=s.poly(np.c_[x+q*np.sin(a),y-q*np.cos(a)]); s.img[m]=c if not isinstance(c,str) else hx(c); s.line([(x-r*1.9,y),(x+r*1.9,y)]); s.line([(x,y-r*1.6),(x,y+r*1.6)])
    def save(s,out,grain=9,seed=3):
        g=np.random.default_rng(seed).normal(0,grain/2.2,(s.H,s.W)); lit=s.img.max(2)>30; a=s.img.astype(float)+(g*lit)[...,None]; a=np.clip(a,0,255).astype(np.uint8); cv2.imwrite(out,a[...,::-1]); return a

def spline(p,step=2.):
    p=np.asarray(p,float); q=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]); o=[]
    for i in range(1,len(q)-2):
        a,b,c,d=q[i-1:i+3]; t=np.linspace(0,1,40)[:-1,None]; o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t**2+(3*b-a-3*c+d)*t**3))
    o=np.vstack(o+[p[-1:]]); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(o,axis=0),axis=1))]; u=np.arange(0,L[-1],step); return np.c_[np.interp(u,L,o[:,0]),np.interp(u,L,o[:,1])]
def swell(n,*w): return np.interp(np.linspace(0,1,n),np.linspace(0,1,len(w)),w)

# ---- textures: always a darker tone of the same colour, or black. signature (page, box, mask, image, tones)
def grain_lines(gap=6,ang=.6,wob=1.2):
    def f(s,b,M,I,T):
        X,Y=s.X[b],s.Y[b]; z=X*np.cos(ang)+Y*np.sin(ang)+wob*6*s.sl[b]; I[M&((z%gap)<1)&(s.br[b]>-.5)]=T[0]
    return f
def specks(d=.004,size=4,c=None):
    def f(s,b,M,I,T):
        q=np.random.default_rng(int(M.sum())); p=(q.random(M.shape)<d); p=nd.binary_dilation(p,np.ones((size,size-1))); I[p&nd.binary_erosion(M,iterations=4)]=T[0] if c is None else hx(c)
    return f
def rings(gap=9,c=None,w=2):
    def f(s,b,M,I,T):
        d=cv2.distanceTransform(M.astype(np.uint8),cv2.DIST_L2,5)+1.2*s.br[b]; I[M&((d%gap)<w)&(d>4)]=INK if c is None else (T[0] if c=='tone' else hx(c))
    return f
def bands(path,gap=16,w=6,c=None,bend=5):
    tr=cKDTree(path)
    def f(s,b,M,I,T):
        ys,xs=np.nonzero(M); d,i=tr.query(np.c_[xs+b[1].start,ys+b[0].start]); u=i*3+bend*d/10+3*s.br[b][ys,xs]; k=(u%gap)<w; I[ys[k],xs[k]]=INK if c is None else (T[0] if c=='tone' else hx(c))
    return f
def scales(gap=15,c=None):
    def f(s,b,M,I,T):
        X,Y=s.X[b]+4*s.sl[b],s.Y[b]+4*s.br[b]*.4; r=(Y//(gap*.6)).astype(int); u=(X+(r%2)*gap/2)%gap-gap/2; v=Y%(gap*.6); d=np.hypot(u,v-gap*.1); I[M&(abs(d-gap*.48)<.7)&(v>gap*.1)]=T[0] if c is None else hx(c)
    return f
def bubbles(n=30,cols=('#ffe96a','#bc6b01')):
    def f(s,b,M,I,T):
        q=np.random.default_rng(int(M.sum())); d=cv2.distanceTransform(M.astype(np.uint8),cv2.DIST_L2,5); 
        for _ in range(n):
            if d.max()<4: break
            c=np.argwhere(d>max(3.5,d.max()*q.uniform(.4,.9))); y,x=c[q.integers(len(c))]; r=d[y,x]*q.uniform(.7,.92); Y,X=np.ogrid[:M.shape[0],:M.shape[1]]; e=np.hypot(X-x,Y-y); I[e<r]=hx(cols[0]); I[(e<r)&(e>r-1.2)]=INK; I[np.hypot(X-x-r*.1,Y-y+r*.1)<r*.34]=hx(cols[1]); d=np.minimum(d,np.maximum(e-r,0))
    return f
