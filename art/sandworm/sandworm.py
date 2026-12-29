import sys; from engine import *; from fine import Fine
W,H=2600,1040; P=Fine(W,H,'#ffffff',seed=int(os.environ.get('SEED',4)))
RED=('#c22a06','#fb4f1e','#ff7a45'); ORG=('#d97a06','#fea327','#ffc062','#ffd796'); DEEP=('#5b2a00','#b56200','#d98a1c'); YEL=('#eec33a','#fee985','#fff4b4'); SAND=('#d9b878','#f3dca6','#fdf0cc')
GRN=('#003f19','#018a3a','#2fb457'); LIM=('#93b944','#cfe58d','#e4f3b4'); BLU=('#0d3f8c','#2e86d6','#9bd3f2'); 
# 1. two giant curves: the worm, and the hidden water running against it
worm=spline([(250,770),(395,640),(560,470),(770,350),(1010,395),(1180,560),(1370,700),(1600,690),(1770,540),(1830,370),(1960,240),(2140,235),(2235,350),(2195,480),(2090,500),(2050,430)])
water=spline([(330,300),(560,240),(860,190),(1190,230),(1440,370),(1560,520),(1690,770),(1930,850),(2190,760),(2380,560)])
P.set_curves([worm,water])
rw=swell(len(worm),20,58,88,104,108,104,98,90,82,72,60,48,38,30,20,7)
def fan(base,ang,n,L,w,cols,curl,spread,seed,tex=None):       # tongues growing out of one point, each holding a smaller one
    q=np.random.default_rng(seed)
    for k in np.argsort(-np.abs(np.arange(n)-(n-1)/2)):
        f=k/(n-1)-.5; a=ang+f*spread; l=L*q.uniform(.6,1.25)*(1-.3*abs(f)); c=curl*(f+.15)*2+q.normal()*.15; p=[np.array(base,float)+np.array([np.cos(a+1.57),np.sin(a+1.57)])*f*w*2]
        for j in range(5): p.append(p[-1]+l/5*np.array([np.cos(a),np.sin(a)])); a+=c/5*(1+j*.5)
        s=spline(p); r=swell(len(s),w*.5,w*.62,w*.8,w*.95,w*.8,w*.42,1.2)*q.uniform(.6,1.15)
        for i,c_ in enumerate(cols): 
            e=int(len(s)*(.12*i)); P.shape(P.tube(s[e:max(len(s)-e//2,e+3)],r[e:max(len(s)-e//2,e+3)]*(1-.33*i)),c_,tex=tex if i==0 else None,sliver=.5 if i==0 else 0)
def blob(x,y,rx,ry,rot,wob,seed):
    q=np.random.default_rng(seed); t=np.linspace(0,2*np.pi,90)[:-1]; r=1+sum(wob/k*np.cos(k*t+q.uniform(0,6.3)) for k in (2,3,4)); a=np.c_[rx*r*np.cos(t),ry*r*np.sin(t)]; c,s_=np.cos(rot),np.sin(rot); return a@np.array([[c,s_],[-s_,c]])+[x,y]

# 2. back to front: things that sit behind the worm
P.stamp('spiceblow',700,215,390,6,['#fb4f1e','#fea327','#fee985'],cut=.42)
fan((590,420),-2.5,7,300,15,[RED,ORG,YEL],-2.6,1.3,3,grain_lines(6,1.2))
fan((1800,640),.9,12,360,17,[GRN,LIM],2.4,1.9,8,grain_lines(7,.4))                # first planting
m=P.shape(P.poly(blob(1165,235,235,135,.2,.34,5)),ORG,shade=(8,10)); P.cells(m,[ORG,ORG,DEEP,SAND],46,24,tex=specks(.003,4,'#5b2a00'))   # dunes seen from above
P.shape(P.poly(blob(1120,235,96,60,.3,.2,6)),DEEP,rings(8,'tone',3),shade=(5,6)); P.shape(P.poly(blob(1112,232,66,38,.3,.1,7)),YEL,bubbles(46))
m=P.shape(P.poly(blob(1000,745,275,150,-.3,.42,9)),LIM,specks(.0014,6,'#003f19'),shade=(10,12)); P.cells(m,[LIM,LIM,YEL,GRN],52,26,.2,specks(.004,5,'#003f19'))  # sandtrout, joined over water

m=P.shape(P.poly(blob(1605,300,150,170,.25,.38,12)),YEL,shade=(8,8)); P.cells(m,[YEL,YEL,ORG,RED],44,22,.25,grain_lines(6,.2))
P.stamp('cuts_veil',2010,700,440,14,['#fea327','#fee985','#ffffff','#cfe58d'],cut=.36)
P.stamp('cuts_plank_a',1395,250,390,-20,['#fb4f1e','#fee985','#ffffff'],cut=.40)
P.shape(P.poly(blob(985,790,92,86,-.3,.12,10)),BLU,rings(9,'tone',2),shade=(6,7))
P.stamp('sandtrout',985,790,400,9,['#cfe58d','#fee985','#ffffff','#9bd3f2'],cut=.40,scale=120)
for k,(o,wm,c) in enumerate(((-24,11,BLU),(20,8,BLU),(0,15,BLU),(34,5,GRN))):      # water: strands that part and rejoin
    t=np.linspace(0,1,len(water)); T=np.gradient(water,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; w=water+np.c_[-T[:,1],T[:,0]]*(o*np.sin(t*11+k*1.9)*1.25)[:,None]
    r=wm*(.55+.6*np.abs(np.sin(t*7+k)))*np.sin(np.pi*np.clip(t,.01,.99))**.5; cut=(t>.0)&((t<.42+.1*k)|(t>.55+.06*k)); 
    for part in np.split(np.arange(len(t)),np.flatnonzero(np.diff(cut.astype(int)))+1): 
        if len(part)>20: P.shape(P.tube(w[part],r[part]*np.minimum(1,np.minimum(np.arange(len(part)),np.arange(len(part))[::-1])/40+.05)),c,bands(w[part]*P.Z,13,2,'tone',7) if cut[part[0]] else None,bare=not cut[part[0]],shade=(2,3),sliver=.5)
# 3. the worm: the engraving becomes its skin
def plates(p,r,pals,L,seed):                                  # worm: overlapping drawn plates, tail to mouth
    q=np.random.default_rng(seed); T=np.gradient(p,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; N=np.c_[-T[:,1],T[:,0]]; i=len(p)-4
    while i>6:
        w=r[i]; n=max(4,int(L*(.35+w/110)/2)); v=np.linspace(-1,1,25); j=np.clip(i-(n*1.5*np.sqrt(1-v**2*.96)).astype(int),0,len(p)-1); k=min(i+n,len(p)-1)
        a=p[i]+N[i]*(v*w)[:,None]-T[i]*(n*2.2*np.sqrt(1-v**2*.97)*(1+.12*np.sin(v*9+i)))[:,None]; b=p[k]+N[k]*(v[::-1]*r[k])[:,None]
        c=pals[0] if q.random()<.72 else pals[q.integers(len(pals))]; P.shape(P.poly(np.vstack([a,b])),c,grain_lines(5,np.arctan2(T[i,1],T[i,0])+1.57) if w>22 else None,shade=(3,5),sliver=.45)
        if w>30:
            for u in (-.55,-.2,.2,.55): P.line([p[i]+N[i]*w*u-T[i]*n*1.1,p[i]+N[i]*w*u*.96+T[i]*n*.1])
        i-=n
P.wrap('wormskin',worm,rw,['#e07a1c','#fea327','#ffe3a6'],crop=(.07,.93,.09,.91),tile=1.25,cut=.33)
P.stamp('cuts_medusa_cap',395,560,350,38,['#fb4f1e','#fee985','#fea327'],cut=.36)
def maw(x,y,R,ang):                                               # mouth: rings of crystal teeth, never an eye
    for k,(f,c) in enumerate(((1,DEEP),(.84,RED),(.6,DEEP),(.4,YEL))):
        P.shape(P.poly(blob(x,y,R*f*.72,R*f,ang,.07,40+k)),c,grain_lines(6,ang),shade=(5,6)); n=int(30*f)+6
        for a in np.linspace(0,2*np.pi,n)[:-1]:
            e=lambda s_,o: np.array([x,y])+np.array([[np.cos(ang),-np.sin(ang)],[np.sin(ang),np.cos(ang)]])@np.array([R*.72*s_*np.cos(a+o),R*s_*np.sin(a+o)])
            P.shape(P.poly([e(f*.98,-.09/f**.5),e(f*.98,.09/f**.5),e(f*.72,.05)]),(SAND[1],'#fffdf2'),shade=(1,2),sliver=0)
    P.img[P.poly(blob(x,y,R*.16,R*.24,ang,.2,50))]=INK
def branch(x,y,a,L,w,n,c,q):                                      # roots / sand plankton: a line that keeps splitting
    b=a+q.normal()*.35; p=spline([(x,y),(x+L*.5*np.cos(b),y+L*.5*np.sin(b)),(x+L*np.cos(a),y+L*np.sin(a))])
    if n: [branch(*p[-1],a+s_*q.uniform(.3,.75),L*q.uniform(.62,.85),w*.64,n-1,c,q) for s_ in (-1,1)]
    P.shape(P.tube(p,swell(len(p),w,w*.8,w*.62)),c,shade=(1,2),sliver=.3)
fan((1330,735),1.7,11,290,16,[DEEP,ORG,YEL],2.6,2.3,21,grain_lines(6,.9))
fan((2230,330),-.6,10,270,13,[GRN,LIM,YEL],-2.6,1.9,31)
fan((610,600),1.9,9,250,14,[RED,YEL],-2.4,1.5,33)

P.stamp('ornithopter',1830,190,330,-14,['#9bd3f2','#ffffff','#fee985'],cut=.52)
P.stamp('cuts_vulture',330,235,290,8,['#fb4f1e','#c22a06','#fea327'],cut=.33,flip=True)
P.stamp('stillsuit',2310,720,400,-16,['#fee985','#fea327','#fb4f1e','#ffffff'],cut=.42,flip=False)
# 4. pockets follow the two curves and fill the gaps
d,_=P.tree.query(np.c_[P.X.ravel()[::1],P.Y.ravel()],workers=2); d=d.reshape(P.X.shape); edge=190+75*P.noise(150,8); mid=np.clip(1-np.abs(P.X-1300)/1500,0,1); rag=22*P.noise(34,9); env=(d<edge*(.5+.62*mid)*np.clip((np.minimum(P.Y,H-P.Y)-28)/190,0,1)**.5+rag)&(np.minimum(P.Y,H-P.Y)>30+rag)
Z1,Z2=P.noise(330,41),P.noise(260,42); q=np.random.default_rng(6)
def pick(s,m,path,r,R,bare):
    x,y=path[len(path)//2]; a,b=Z1[int(y),int(x)],Z2[int(y),int(x)]; far=d[int(y),int(x)]/200+abs(x/P.Z-1300)/2600
    if q.random()<bare+.45*(far>.75)*q.random()+.12: s.shape(m,YEL,bare=True,sliver=.2,behind=True,tex=None); return
    pal=GRN if (x/P.Z>1700 and a>.1) else RED if a<-.75 else DEEP if a<-.35 and b>0 else LIM if b>.55 else ORG if a<.45 else YEL if b>-.6 else SAND
    k=q.random(); t=None
    if R>7: t=(bands(path,q.integers(10,20),4,None if k<.12 else 'tone',q.uniform(-8,8)) if k<.34 else specks(.003,4) if k<.5 else rings(8,'tone',2) if k<.62 else grain_lines(6,q.uniform(0,3)) if k<.78 else scales(13) if k<.86 else None)
    s.shape(m,pal[:3] if R>10 else pal[:2],t,behind=True,shade=(2+R*.12,2+R*.16),sliver=.3)
print('pockets',P.pockets(env,int(os.environ.get('N',380)),pick,bare=.34))
print('small',P.pockets(env,220,pick,rmin=3.2,rmax=11,length=(20,120),bare=.2))
# 5. black in the corners
P.corners(10,2.2,4)
out=P.own==0
# 6. loose line, construction, interruptions
q=np.random.default_rng(12)
for i in range(64):                                               # lines that leave the body and keep going
    p=np.array([q.uniform(120,2480),q.uniform(60,H-60)]); v=None; L=[]; sg=q.choice([-1,1])
    for j in range(q.integers(40,230)):
        v=P.flow(p,v,.5*np.sin(j*.02+i)) if v is not None else P.flow(p)*sg; p=p+v*3; L.append(p.copy())
    P.line(np.array(L),INK,1,dash=-1.1,only=out)
for i in range(15): y=int(q.uniform(70,H-70)); x=q.uniform(40,1900); P.line([(x,y),(x+q.uniform(180,760),y)],INK,1,only=out|(P.sl>.9))
for i in range(9): x=int(q.uniform(60,W-60)); y=q.uniform(60,700); P.line([(x,y),(x,y+q.uniform(60,260))],INK,1,only=out)
for x,y,n,am in ((150,900,26,26),(2210,905,20,30),(1500,955,22,18),(120,470,12,20)): P.line([(x+j*9,y+(q.uniform(.2,1)*am if j%2 else -q.uniform(0,.5)*am)) for j in range(n)],INK,1,only=out)
P.line(spline([(20,360),(130,470),(70,640),(210,560),(170,330),(300,120),(470,90),(420,260),(250,480),(60,820)]),'#fb4f1e',5)
P.line(spline([(560,960),(500,640),(690,520),(1000,640),(1420,560),(1800,300),(2240,140)]),INK,3); P.line(spline([(330,520),(480,130),(900,80),(1300,560),(1700,600),(2010,400)]),'#9bd3f2',4)
for x,y,r,w,c in ((770,205,76,4,'#050505'),(1505,610,40,4,'#050505'),(1130,240,150,1,'#050505'),(2300,640,120,1,'#018a3a'),(520,850,90,1,'#050505')): t=np.linspace(0,6.3,140); P.line(np.c_[x+r*np.cos(t),y+r*np.sin(t)],hx(c),w)
P.spray(560,230,150,'#fb4f1e',.55,1); P.spray(860,640,120,'#018a3a',.8,2); P.spray(1500,470,110,'#fee985',.9,3); P.spray(2330,700,140,'#fea327',.6,4); P.spray(1760,470,90,'#2e86d6',.6,5); P.spray(200,650,110,'#fea327',.5,6)
P.wire(1980,960,14,'#fb4f1e',2,7)
b=np.repeat(q.random(400)<.55,q.integers(1,5,400))[:420]; yy=np.clip((P.Y[:,0]-330).astype(int),0,419); P.img[((P.Y>=330)&(P.Y<750)&(P.X>=2440)&(P.X<2478)&b[:420][yy][:,None])]=hx('#018a3a')
c=(((P.X-1700)//9+(P.Y-120)//9)%2==0)&(P.X>1880)&(P.X<1980)&(P.Y>110)&(P.Y<182); P.img[c]=INK
P.slip(1220,520,1500,556,14); P.slip(860,392,1080,410,-18); P.slip(1900,600,2160,618,22); P.slip(560,300,700,318,16)
for x,y,r in ((215,205,13),(1480,880,15),(2390,250,14),(700,945,10),(1700,140,11),(2130,945,12)): P.star(x,y,r)
P.glyphs(330,5,on=out|(P.sl>1)); P.glyphs(70,6,hx('#fb4f1e'),on=out)
WHITE_=(P.img==255).all(2)
OUT=sys.argv[1] if len(sys.argv)>1 else 'out.png'
a=P.save(OUT); a[WHITE_]=255; cv2.imwrite(OUT,a[...,::-1])
print('paper',round(float((P.own==0).mean()),2))
