# Everything needed for a Dune picture in this style. In a variant: exec(open('kit.py').read()), then draw into C, then small(...) or save(...).
# Run from this folder with H=1040 in the environment. Canvas is W=2640 by H=1040 units.
from motifs import *
import sys
SEED = int(os.environ.get('SEED', 7)); g = np.random.default_rng(SEED); HEX_GROUND = (248,242,224) if os.environ.get('GROUND') == 'paper' else (255,255,255); PAL[paper] = (252,249,238)
ground = len(PAL); PAL = np.vstack([PAL, [HEX_GROUND]]).astype(np.uint8); import paint; paint.PAL = PAL; C[:] = ground
F1, F2, F3 = noise(260, SEED+1), noise(260, SEED+2), noise(120, SEED+3)


def brush(pts, w, c, taper=True, n=50):      # a pen line that swells and thins
    p = curve(pts, n=n); t = np.linspace(0, 1, len(p)); r = w*(np.sin(np.pi*t)**.6 if taper else np.ones_like(t))*(1+.35*np.sin(t*23)); im = Image.fromarray(C); d = ImageDraw.Draw(im)
    for (x, y), q in zip(p, r): d.ellipse([x-q, y-q, x+q, y+q], fill=int(c))
    for a, b in zip(p, p[1:]): d.line([tuple(a), tuple(b)], fill=int(c), width=1)
    C[:] = np.array(im)
def loops(x, y, r, n, k, c, w=1, seed=0, sq=.6):      # one line that wanders in loops: walking without rhythm
    q = np.random.default_rng(seed); a = np.cumsum(q.uniform(.7, 1.5, n)); R = r*q.uniform(.35, 1, n); return brush(np.c_[x+k*np.linspace(-1, 1, n)+R*np.cos(a), y+sq*R*np.sin(a)], w, c, w > 1)
def cloud(x, y, r, dens, c, seed=0, core=0):          # blown pigment
    q = np.random.default_rng(seed).random((H, W)); d = np.hypot(X-x, Y-y)/r; C[q < dens*np.clip(1-d, 0, 1)**1.5+core*(d < .35)] = c
def put(name, x, y, h, ang=0, body=(s5,), fl=False, t=.5, soft=.55, halo=1, scale=70):      # an engraving, hand-coloured in uneven patches
    src = 'cuts/'; keep = C.copy(); al = cutout(name, x, y, h, ink, body[0], ang, fl, t, soft, None, src, True); K = C.copy(); C[:] = keep
    C[nd.binary_dilation(al, iterations=halo)] = ink; q = (noise(scale, int(x*7+y))+noise(24, int(x))*.35); col = np.array(body)[np.clip(((q+1.1)/2.2*len(body)).astype(int), 0, len(body)-1)]; C[al] = np.where(K == ink, ink, col)[al]; return al
def sketch(name, x, y, h, ang, c, t=.34):
    src = 'cuts/'; cutout(name, x, y, h, c, None, ang, False, t, .3, None, src, True)
def root(x, y, a, w, n, c, seed, L=95, spread=.7):      # a body that splits, and splits again
    q = np.random.default_rng(seed)
    def go(x, y, a, w, n, L):
        b = a+q.normal()*.5; e = a+q.normal()*.7; p1 = (x+L*.5*np.cos(b), y+L*.5*np.sin(b)); p2 = (p1[0]+L*.6*np.cos(e), p1[1]+L*.6*np.sin(e)); 
        for k in range(2 if q.random() < .8 else 3 if n else 0):
            if n: go(p2[0]-6*np.cos(e), p2[1]-6*np.sin(e), e+(k-.5)*spread*2*q.uniform(.6,1.2), w*.62, n-1, L*q.uniform(.7,1.05))
        ribbon([(x,y),p1,p2] if n else [(x,y),p1,p2,(p2[0]+L*.3*np.cos(e+q.normal()),p2[1]+L*.3*np.sin(e))], (w,w*.86,w*.66) if n else (w,w*.7,w*.4,.6), [c,c], (0,))
    go(x, y, a, w, n, L)
def rule(x0, x1, y, c, seed, w=1):      # a construction line: long, level, broken where the pencil lifted
    q = np.random.default_rng(seed); x = x0
    while x < x1:
        L = q.uniform(60, 420); C[y:y+w, int(max(x,0)):int(max(min(x+L, x1), 0))] = c
        if q.random() < .3: line([(x, y-5), (x, y+6)], c, 1)
        if q.random() < .22: C[y+3:y+4, int(max(x,0)):int(max(min(x+L*.4, x1), 0))] = c
        x += L+q.uniform(4, 40)
def smear(x0, x1, y, h, c, seed, d=.75, left=True):      # graphite dragged sideways
    q = np.random.default_rng(seed); r = np.repeat(q.random((h, W//5+1)), 5, 1)[:, :W]*.6+q.random((h, W))*.4; t = (np.arange(W)-x0)/(x1-x0); t = 1-t if left else t; m = (r < np.clip(t, 0, 1)*d*np.repeat(q.uniform(.35, 1, h//3+1), 3)[:h, None]) & (t > 0) & (t < 1); C[y:y+h][m] = c
def zig(x, y, n, st, amp, c, seed): q = np.random.default_rng(seed); line([(x+j*st, y+(q.uniform(.2,1)*amp if j % 2 else -q.uniform(0,.4)*amp)) for j in range(n)], c, 1)
def tissue(region, n, seed, pull=120, fam=None, gap=.7, skip=.0, sm=.10, lo=30, hi=130, stretch=1.5):
    q = np.random.default_rng(seed); U = X+pull*F1+26*F3; V = (Y+pull*F2-22*F3)*stretch; ys, xs = np.where(region); k = q.choice(len(xs), n*14); P = np.c_[U[ys[k], xs[k]], V[ys[k], xs[k]]]; keep = []; big = lo+(hi-lo)*q.random(len(P))**2.2
    for j, (a, b) in enumerate(zip(P, big)):
        if all((a[0]-c[0])**2+(a[1]-c[1])**2 > ((b+d)*.62)**2 for c, d in keep): keep.append((a, b))
        if len(keep) >= n: break
    c0 = np.array([a for a, b in keep]); w0 = np.array([b for a, b in keep]); st = 1.0
    tree = cKDTree(c0); d, i = tree.query(np.c_[U[region], V[region]], k=min(6, len(c0))); j = np.argmin(d-w0[i]*.62, 1); lab = np.zeros((H, W), int); lab[region] = i[np.arange(len(j)), j]+1
    fill(region, ground)
    for v, s in enumerate(nd.find_objects(lab), 1):
        if s is None: continue
        z = tuple(slice(max(a.start-3, 0), a.stop+3) for a in s); a = np.pad(lab[z] == v, 14); 
        if a.sum() < 160: continue
        sig = np.clip(np.sqrt(a.sum())*sm, 2, 17); a = (nd.gaussian_filter(a.astype(float), sig) > .54) & (nd.distance_transform_edt(a) > gap); a = a[14:-14, 14:-14]; m = np.zeros((H, W), bool); m[z] = a
        if a.sum() < 60: continue
        cy, cx = nd.center_of_mass(a); cy += z[0].start; cx += z[1].start; t = F1[int(cy), int(cx)]*.5+q.normal()*.75+(.4 if cx < 700 else 0)
        if q.random() < skip: fill(m, ground); continue
        if fam: pal = fam[q.integers(len(fam))]
        elif cx > 1960 and q.random() < .42: pal = (g1,g2,g3)
        elif t < -1.1: pal = (b1,b2,b3)
        elif t < -.85: pal = (b2,b3,b4)
        elif t < -.3: pal = (o1,o2,o3)
        elif t < .15: pal = (o3,o4,o5)
        elif t < .45: pal = (o4,o5,o6)
        elif t < .75: pal = (o5,ye,yl)
        elif t < 1.35: pal = (s2,s4,s5)
        else: pal = (s4,paper,paper)
        e = max(3, int(sig*.75)); a0 = q.uniform(0, 6.28); cel(m, pal, int(round(e*np.cos(a0))), int(round(e*np.sin(a0))), 0); r = q.random(); inn = m & nd.binary_erosion(m, iterations=3); size = np.sqrt(m.sum())
        if r < .16: spots(inn, ink, int(size*.5), .8, 2.2, v)
        elif r < .28: stripes(inn, pal[0], int(q.integers(5, 10)), 1, q.uniform(0, 180), 12, v)
        elif r < .38: stripes(inn, ink, int(q.integers(8, 15)), int(q.integers(2, 5)), q.uniform(0, 180), 14, v)
        elif r < .46: topo(inn, pal[0], 26, .5, v)
        elif r < .53: speckle(inn, ink, .06, v, 2)
        elif r < .60: cells(inn, pal[0], int(size/3)+4, v, 1.2)
        elif r < .74: dots(inn, pal[2] if pal[2] != paper else s3, 7, 1.7)
        elif r < .80: dither(inn & shift(m, int(e*1.5), int(e)), pal[0], .22)
def crest(pts, cols, dx, dy, tex, seed=0):      # one big dune, one kind of wind on it
    m = blob(*pts); cel(m, cols, dx, dy, 1); i = nd.binary_erosion(m, iterations=3) & shift(m, dx*2, dy*2)
    if tex == 'ripple': stripes(i, ink, 9, 1, 12, 26, seed)
    if tex == 'contour': topo(i, cols[0], 90, .22, seed)
    if tex == 'grain': k = np.random.default_rng(seed).random((H, W)); d = nd.distance_transform_edt(m); C[i & (k < np.clip(.42-d/150, .015, 1))] = cols[0]
    if tex == 'terrace': stripes(i, cols[0], 26, 9, -14, 34, seed)
    return m
def one_worm(pts, rad, pal, L=15):
    p, r, t, u = tube(pts, rad)
    for k in range(int(u[-1]/L)):
        i = (u >= k*L-6) & (u <= (k+1)*L); sl, m, uu, q, sd = near(p[i], r[i], t[i], u[i]); c = np.full(m.shape, o4); v = (uu-k*L)/L; sh = np.clip((-q+.25)/1.25, 0, 1)**1.3*.62+np.clip(.35-v, 0, 1)*.5; ang = q*r[i][0]
        c[((ang+uu*.35) % 4.2 < sh*4.2) & (sh > .1)] = ink; c[(sd < 1.6) & (v > .45)] = ink; C[sl][m] = c[m]
def circuit(x, y, n, c, seed):
    q = np.random.default_rng(seed); p = [(x,y)]
    for i in range(n): s = q.integers(20, 110)*(1 if q.random() < .7 else -1); p.append((p[-1][0]+(s if i % 2 == 0 else 0), p[-1][1]+(0 if i % 2 == 0 else s*.6)))
    line(p, c, 2); [fill(rect(int(a)-4,int(b)-4,int(a)+5,int(b)+5), c) for a, b in p[::2]]
def bars(x0, y0, x1, y1, c, seed, horiz=True):
    q = np.random.default_rng(seed); z = np.repeat(q.random(3000) < .55, q.integers(1, 5, 3000)); m = rect(x0,y0,x1,y1); C[m & (z[Y-y0 if horiz else X-x0])] = c
def envelope(blobs, wob=.13, cut=.12):      # blobs: (x, y, rx, ry); returns the ragged region the tissue will fill
    e = np.zeros((H, W))
    for x, y, rx, ry in blobs: e = np.maximum(e, 1-np.hypot((X-x)/rx, (Y-y)/ry))
    e += wob*F1+.10*F3; m = (e > cut) & (Y > 34) & (Y < H-34); return e, nd.gaussian_filter(m.astype(float), 14) > .5
def open_up(level=.52, keep=None):      # colour runs across edges, and about a third goes back to bare drawing. lower level = more bare. keep = mask to leave alone
    keep = np.zeros((H, W), bool) if keep is None else keep
    raw = C.copy(); K1, K2 = noise(170, SEED+81), noise(150, SEED+82); near_ink = C == ink
    light = np.isin(C, (s4,s5,paper,yl,o6)); C[light & (K1 > .95)] = o5; C[light & (K1 < -1.15)] = b4; C[np.isin(C, (s3,s4,s5,o5,o6,b3,b4)) & (K2 > 1.35)] = ye; C[np.isin(C, (o3,o4,o5)) & (K2 < -1.3)] = s4
    edge = np.zeros((H, W), bool); edge[:, 1:] |= raw[:, 1:] != raw[:, :-1]; edge[1:] |= raw[1:] != raw[:-1]
    U = noise(185, SEED+90)+.45*noise(42, SEED+91); bare = (U > level) & ~keep
    fade = np.random.default_rng(8).random((H, W)) < np.clip((U-level+.22)/.22, 0, 1)**2; body_ = C != ground; big_ = nd.uniform_filter((raw == ink).astype(float), 7) > .8
    C[(bare | (fade & ~keep)) & (raw != ink) & body_] = ground; C[bare & edge & (raw != ground) & (nd.uniform_filter(edge.astype(float), 5) < .55)] = ink; C[bare & big_ & (BAYER < .55)] = ground
def small(out, w=1400): i = Image.fromarray(PAL[smooth2(C)]); i.resize((w, w*H//W), Image.LANCZOS).save(out)
