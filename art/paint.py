# A small flat-colour painter: a fixed palette, crisp edges, no shading. Every tool writes palette numbers into C.
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.spatial import cKDTree
import os
W, H = 2640, int(os.environ.get('H', 880))   # drawing units; saved at 2x with rounded edges
HEX = dict(ink='#17120f', paper='#fdfdfb',
  o1='#4d130b', o2='#86260f', o3='#bd3c14', o4='#d65f22', o5='#e48a3c', o6='#efb673',      # spice
  s1='#6e4a22', s2='#a8793a', s3='#d6a562', s4='#ecca8b', s5='#fbeecb',                    # sand
  b1='#0a1750', b2='#1433a6', b3='#2b5fc4', b4='#8badd8', b5='#d5e0ea',                    # water, spice eyes
  g1='#0f4742', g2='#1f8b78', g3='#8bd0a9', ye='#dfb63a', yl='#efd992', r1='#bf2c1d', v1='#6d2350', v2='#c4607f')
NAMES = list(HEX); globals().update({k: i for i, k in enumerate(NAMES)})
PAL = np.array([[int(h[i:i+2], 16) for i in (1, 3, 5)] for h in HEX.values()], np.uint8)
C = np.full((H, W), paper, np.uint8)
Y, X = np.mgrid[0:H, 0:W]
B8 = np.array([[0]]); 
for _ in range(3): B8 = np.block([[4*B8, 4*B8+2], [4*B8+3, 4*B8+1]])
BAYER = np.tile((B8+.5)/64, (H//8+1, W//8+1))[:H, :W]

def noise(scale, seed):               # worked out at a quarter of the size, then stretched: much faster, looks the same
    r = np.random.default_rng(seed); a = r.normal(size=(int(H/scale)+4, int(W/scale)+4)); a = nd.zoom(a, max(scale/4, 1), order=3)[:H//4+1, :W//4+1] if scale >= 8 else nd.zoom(a, scale, order=1)[:H, :W]
    a = np.asarray(Image.fromarray(a.astype(np.float32)).resize((W, H), Image.BICUBIC)); return a/a.std()
def curve(pts, closed=False, n=40):   # smooth line through the points
    p = np.array(pts, float); k = len(p); out = []
    for i in range(k if closed else k-1):
        a, b, c, d = (p[(i+j) % k] if closed else p[min(max(i+j, 0), k-1)] for j in (-1, 0, 1, 2)); t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.concatenate(out+([] if closed else [p[-1:]]))
def poly(pts):
    im = Image.new('1', (W, H)); ImageDraw.Draw(im).polygon([tuple(q) for q in pts], fill=1); return np.array(im)
blob = lambda *p: poly(curve(p, True))
disc = lambda x, y, r, ry=None: ((X-x)/r)**2+((Y-y)/(ry or r))**2 < 1
rect = lambda x0, y0, x1, y1: (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)
def fill(m, c): C[m] = c
def rim(m, w=2): return m & ~nd.binary_erosion(m, iterations=w, border_value=1)
def outline(m, c=ink, w=2): C[rim(m, w)] = c
def shift(m, dx, dy):
    o = np.zeros_like(m); x0, x1, y0, y1 = max(dx, 0), W+min(dx, 0), max(dy, 0), H+min(dy, 0)
    o[y0:y1, x0:x1] = m[y0-dy:y1-dy, x0-dx:x1-dx]; return o
def cel(m, cols, dx, dy, w=2):        # stepped tones: the shape laid over itself, moved each time
    k = m.copy(); fill(m, cols[0])
    for i, c in enumerate(cols[1:], 1): k = k & shift(m, dx*i, dy*i); fill(k, c)
    if w: outline(m, w=w)
def rings(m, cols, widths, warp=0, seed=0, w=2):   # tones that follow the edge inwards
    d = nd.distance_transform_edt(m)+(noise(60, seed)*warp if warp else 0); e = np.cumsum(widths)
    C[m] = np.array(cols)[np.clip(np.digitize(d, e), 0, len(cols)-1)][m]
    if w: outline(m, w=w)
def line(pts, c=ink, w=1):
    im = Image.fromarray(C); ImageDraw.Draw(im).line([tuple(map(float, q)) for q in pts], fill=int(c), width=w); C[:] = np.array(im)
def ring(x, y, r, c=ink, w=1, ry=None, fillc=None):
    im = Image.fromarray(C); ry = ry or r; ImageDraw.Draw(im).ellipse([x-r, y-ry, x+r, y+ry], outline=int(c), width=w, fill=None if fillc is None else int(fillc)); C[:] = np.array(im)
# ---- how everything is shaded: one flat colour, then an engraver's lines that swell on the dark side. No outline, no second tone. ----
def outline(m, c=ink, w=2): pass
def cel(m, cols, dx, dy, w=2, pitch=4.2, depth=.62):
    if not m.any(): return
    s = nd.find_objects(m.astype(int))[0]; s = tuple(slice(max(a.start-2, 0), min(a.stop+2, n_)) for a, n_ in zip(s, (H, W))); k = m[s]; C[s][k] = cols[-1 if cols[-1] != paper else -1]
    if min(k.shape) < 3: return
    d = nd.distance_transform_edt(k); R = d.max(); g0, g1 = np.gradient(nd.gaussian_filter(d, 3)); n = np.hypot(g0, g1)+1e-6; L = np.hypot(dx, dy)+1e-6; dark = np.clip(.25+.9*(g1*dx+g0*dy)/(n*L)*1, 0, 1)
    sh = np.clip(1-d/(R*.95+4), 0, 1)**1.3*dark*depth; yy, xx = np.mgrid[s]; t = np.arctan2(dy, dx)+.5; f = ((xx*np.cos(t)+yy*np.sin(t))+5*np.sin((yy*np.cos(t)-xx*np.sin(t))/38)) % pitch
    C[s][k & (f < sh*pitch) & (sh > .1)] = ink
def rings(m, cols, widths, warp=0, seed=0, w=2): cel(m, [cols[len(cols)//2]], 4, 4)
# ---- textures, always inside a mask ----
def dots(m, c, p=9, r=1.6, stagger=True, fade=None):
    y = Y//p; x = X+(y % 2)*(p//2 if stagger else 0); R = r if fade is None else r*np.clip(fade, 0, 1)
    C[m & (np.hypot(x % p-p/2, Y % p-p/2) < R)] = c
def speckle(m, c, dens, seed=0, size=1):
    r = np.random.default_rng(seed).random((H//size+1, W//size+1)); C[m & (np.kron(r, np.ones((size, size)))[:H, :W] < dens)] = c
def dither(m, c, a): C[m & (BAYER < a)] = c
def stripes(m, c, p=6, w=1, ang=0, warp=0, seed=0):
    a = np.radians(ang); C[m & ((X*np.sin(a)+Y*np.cos(a)+(noise(70, seed)*warp if warp else 0)) % p < w)] = c
def topo(m, c, scale=60, step=.35, seed=0, w=1):   # map contour lines
    q = np.floor(noise(scale, seed)/step); e = np.zeros((H, W), bool); e[:, w:] |= q[:, w:] != q[:, :-w]; e[w:] |= q[w:] != q[:-w]; C[m & e] = c
def cells(m, c, n, seed=0, w=1.5, fills=()):
    if m.sum() < 12: return
    r = np.random.default_rng(seed); ys, xs = np.where(m); k = r.integers(0, len(xs), n); p = np.c_[xs[k], ys[k]]+r.random((n, 2))
    d, i = cKDTree(p).query(np.c_[xs, ys], k=2)
    for f, share in fills: s = r.random(n) < share; z = s[i[:, 0]]; C[ys[z], xs[z]] = f
    z = d[:, 1]-d[:, 0] < w*1.6; C[ys[z], xs[z]] = c
def spots(m, c, n, lo, hi, seed=0, edge=None):
    if m.sum() < 12: return
    r = np.random.default_rng(seed); ys, xs = np.where(m)
    for k in r.integers(0, len(xs), n):
        q = disc(xs[k], ys[k], r.uniform(lo, hi)) & m; fill(q, c)
        if edge is not None: outline(q, edge, 1)
# ---- bodies ----
def tube(path, rad, n=None):          # rad: radius at even steps along the line -> mask, position along, side (-1..1)
    p = curve(path, n=60); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; n = n or int(s[-1]/1.5); u = np.linspace(0, s[-1], n)
    p = np.c_[np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])]; r = np.interp(u/u[-1], np.linspace(0, 1, len(rad)), rad); t = np.gradient(p, axis=0); t /= np.hypot(*t.T)[:, None]
    return p, r, t, u
def near(p, r, t, u):
    x0, y0 = np.maximum(np.floor((p-r[:, None]).min(0)).astype(int)-2, 0); x1, y1 = np.ceil((p+r[:, None]).max(0)).astype(int)+2; x1, y1 = min(x1, W), min(y1, H); x0, y0 = min(x0, W-1), min(y0, H-1); x1, y1 = max(x1, x0+1), max(y1, y0+1)
    yy, xx = np.mgrid[y0:max(y1, y0+1), x0:max(x1, x0+1)]; d, i = cKDTree(p).query(np.c_[xx.ravel(), yy.ravel()]); i = i.reshape(xx.shape); d = d.reshape(xx.shape)
    q = (t[i, 0]*(yy-p[i, 1])-t[i, 1]*(xx-p[i, 0]))/r[i]; return (slice(y0, y0+xx.shape[0]), slice(x0, x0+xx.shape[1])), d < r[i], u[i], q, r[i]-d
def ribbon(path, rad, cols, cuts, w=2):   # a flat ribbon, shaded only by rings of line
    sl, m, u, q, sd = near(*tube(path, rad)); c = np.full(m.shape, cols[len(cols)//2]); sh = np.clip((-q+.15)/1.15, 0, 1)**1.4*.66; c[(u % 4.4 < sh*4.4) & (sh > .08)] = ink; C[sl][m] = c[m]
    full = np.zeros((H, W), bool); full[sl] = m; return full
def star(x, y, r0, r1, n, c1, c2, a0=0., jit=.0, seed=0):    # burst with two-tone spikes
    g = np.random.default_rng(seed)
    for k in range(n):
        a = a0+2*np.pi*k/n; R = r1*(1-jit*g.random()); h = np.pi/n*1.15; P = lambda r, b: (x+r*np.cos(b), y+r*np.sin(b))
        m = poly([P(r0, a-h), P(R, a), P(r0, a+h)]); fill(m, c1); fill(poly([(x, y), P(r0, a+h), P(R, a)]) & m, c2); outline(m, w=1)
def octa(x, y, r, c, edge=ink):
    r = int(r); s = max(1, r//5); xx, yy = (X-int(x))//s, (Y-int(y))//s; m = (np.maximum(abs(xx), abs(yy)) <= r//s) & (abs(xx)+abs(yy) <= int(r//s*1.45)); fill(m, c); outline(m, edge, s); return m
# ---- breaks ----
def bits(x, y, w, h, s, dens, cols, seed=0, fade=None):    # loose square pixels
    r = np.random.default_rng(seed)
    for j in range(h):
        for i in range(w):
            if r.random() < dens*(1 if fade is None else fade(i/w, j/h)): C[max(y+j*s, 0):max(y+j*s+s, 0), max(x+i*s, 0):max(x+i*s+s, 0)] = cols[r.integers(len(cols))]
def checker(m, c1, c2, s=14, ang=0):
    a = np.radians(ang); k = (np.floor((X*np.cos(a)+Y*np.sin(a))/s)+np.floor((Y*np.cos(a)-X*np.sin(a))/s)) % 2; C[m] = np.where(k == 0, c1, c2)[m]
def mosaic(x0, y0, x1, y1, s):        # the picture itself, at a coarser size
    k = C[y0+s//2:y1:s, x0+s//2:x1:s]; k = np.kron(k, np.ones((s, s), np.uint8)); C[y0:y0+k.shape[0], x0:x0+k.shape[1]] = k[:H-y0, :W-x0]
def slip(x0, y0, x1, y1, n, amp, seed=0):   # rows pushed sideways
    r = np.random.default_rng(seed); e = np.sort(r.integers(y0, y1, n-1)); e = np.r_[y0, e, y1]
    for a, b in zip(e, e[1:]): C[a:b, x0:x1] = np.roll(C[a:b, x0:x1], int(r.integers(-amp, amp+1))//4*4, 1)
def glyphs(x, y, cols, rows, s, c, seed=0):      # invented square writing
    r = np.random.default_rng(seed)
    for j in range(rows):
        i = 0
        while i < cols:
            g = r.random((5, 3)) < .5; g[:, 1] |= r.random() < .5; g[2] |= r.random() < .5
            for b, a in zip(*np.where(g)): C[y+(j*7+b)*s:y+(j*7+b+1)*s, x+(i*4+a)*s:x+(i*4+a+1)*s] = c
            i += 1 if r.random() < .8 else 2
def spray(x, y, r, n, c, seed=0, s=1):
    g = np.random.default_rng(seed); q = g.normal(size=(n, 2))*r/2+(x, y)
    for a, b in q.astype(int):
        if 0 <= a < W-s and 0 <= b < H-s: C[b:b+s, a:a+s] = c
def nib(pts, c, a=5, b=2):            # slanted pen, like the calligraphy brush
    for x, y in curve(pts, n=80).astype(int):
        for k in range(-a, a+1): C[np.clip(y-k, 0, H-1), np.clip(slice(x+k, x+k+b).indices(W)[0]+np.arange(b), 0, W-1)] = c
def cutout(name, cx, cy, h, line=ink, body=None, ang=0, flip=False, t=.55, soft=.5, m=None, src='cuts/', norm=False):   # an engraving, crushed to 1 bit
    im = Image.open(src+name+'.png').convert('RGBA')
    if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    im = im.rotate(ang, Image.BICUBIC, expand=True); im = im.crop(im.getchannel('A').getbbox()); w = int(im.width*h/im.height); a = np.asarray(im.resize((w, int(h)), Image.LANCZOS), float)/255
    x0, y0 = int(cx-w/2), int(cy-h/2); full = np.zeros((H, W, 4)); sx, sy = max(0, -x0), max(0, -y0); part = a[sy:H-y0, sx:W-x0]; full[max(y0, 0):max(y0, 0)+part.shape[0], max(x0, 0):max(x0, 0)+part.shape[1]] = part
    al = full[..., 3] > .5; al = al if m is None else al & m; g = full[..., :3].mean(2)
    if norm and al.any(): lo, hi = np.percentile(g[al], (4, 90)); g = (g-lo)/max(hi-lo, .05)
    if body is not None: C[al] = body
    C[al & (g < t+(BAYER-.5)*soft)] = line; return al
def smooth2(a):                        # double the size and round the stair-steps, without inventing colours
    p = np.pad(a, 1, mode='edge'); u, d, l, r = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]; o = np.kron(a, np.ones((2, 2), a.dtype)); ok = (u != d) & (l != r)
    for (j, i), v, h in (((0, 0), u, l), ((0, 1), u, r), ((1, 0), d, l), ((1, 1), d, r)): o[j::2, i::2] = np.where(ok & (v == h), v, a)
    return o
def save(out): Image.fromarray(PAL[smooth2(smooth2(C))]).resize((W*2, H*2), Image.BOX).save(out, optimize=True)
