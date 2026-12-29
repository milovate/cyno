# Turns every pebble into a soft shape a graphics card can melt: its distance field, its flat colour (no hatching: that is redrawn live), and who it touches where.
# H=1040 python3 export_pebbles.py trout|water|blow|green <output folder>
import sys, json, os
OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True); kit = open('kit.py').read(); hook = "if a.sum() < 60: continue\n"; assert kit.count(hook) == 1
kit = kit.replace(hook, hook+"        PEB.append((z, a.copy()))\n")
src = open('pebbles.py').read(); line0 = "exec(open('kit.py').read())"; assert src.count(line0) == 1
layers = '''
PEB = []; DIR = []; LAY = {}; _tissue, _open, _cel, _worm = tissue, open_up, cel, one_worm
def flat(m, cols, dx, dy, *a, **k): DIR.append((dx, dy)); C[m] = cols[-1]
def tissue(*a, **k):
    global cel
    cel = flat; _tissue(*a, **k); cel = _cel; LAY['peb'] = C.copy(); C[:] = ground
def one_worm(pts, rad, pal, L=15): keep = C.copy(); C[:] = ground; _worm(pts, rad, pal, L); LAY['worm'] = C.copy(); LAY['tube'] = tube(pts, rad); C[:] = keep
def open_up():
    k = C.copy(); C[:] = LAY['worm']; m = C != ground; _open(); LAY['worm'] = np.where(m, C, 255).astype(np.uint8); C[:] = k
    LAY['topmask'] = C != ground; _open(); LAY['top'] = C.copy(); C[:] = LAY['peb']; _open(); LAY['peb'] = C.copy(); C[:] = ground
'''
src = src[:src.index("os.makedirs('out'")].replace(line0, "exec(KIT)\n"+layers); KIT = kit; exec(src); assert len(DIR) == len(PEB)
PAD = 16; lab = np.zeros((H, W), np.int32); dirs = []
for (z, a), dr in zip(PEB, DIR):
    l, n = nd.label(a); sz = np.bincount(l.ravel()); big = max(range(1, n+1), key=lambda i: sz[i])
    for i in range(1, n+1):
        if sz[i] < 40 and i != big: l[l == i] = big
    for i in range(1, n+1):
        if (l == i).any(): dirs.append(dr); lab[z][l == i] = len(dirs)
P = LAY['peb']; xs_ = np.linspace(-1, 1, 4001); code = lambda d: np.interp(np.clip(d, -90, 90), 90*(.15*xs_+.85*xs_**3), (xs_+1)*127.5)
big = np.pad(P, PAD, constant_values=ground); bl = np.pad(lab, PAD); items = []
for v, s in enumerate(nd.find_objects(lab), 1):
    y0, x0, y1, x1 = s[0].start, s[1].start, s[0].stop+2*PAD, s[1].stop+2*PAD; k = bl[y0:y1, x0:x1] == v; c = big[y0:y1, x0:x1]
    inn = nd.distance_transform_edt(k); d = nd.gaussian_filter(nd.distance_transform_edt(~k)-inn, .8)+.0; clean = k & (c != ink) & (inn > 1.5); clean = clean if clean.any() else k
    i = nd.distance_transform_edt(~clean, return_distances=False, return_indices=True); near_ = c[tuple(i)]; isbare = nd.gaussian_filter((near_ == ground).astype(float), 2.5)
    out = np.where(k & (inn > 2.2), c, near_); ys, xs = np.where(k); cx, cy = xs.mean(), ys.mean()
    b = ((np.arctan2(ys-cy, xs-cx)/(2*np.pi) % 1)*24).astype(int) % 24; r = np.zeros(24); np.maximum.at(r, b, np.hypot(xs-cx, ys-cy)); r = np.where(r == 0, np.median(r), r)
    q = np.cov(np.c_[xs, ys].T) if len(xs) > 3 else np.eye(2); ev, ec = np.linalg.eigh(q)
    items.append(dict(sdf=code(d), bare=isbare*255, col=smooth2(out.astype(np.uint8)), info=[round(x0-PAD+cx, 1), round(y0-PAD+cy, 1), round(cx, 1), round(cy, 1), int(k.sum()), [int(t)+1 for t in r], round(float(inn.max()), 1), round(float(np.arctan2(dirs[v-1][1], dirs[v-1][0])), 3), round(float(np.arctan2(ec[1, 1], ec[0, 1])), 3)]))
AW = 2000; order = sorted(range(len(items)), key=lambda i: -items[i]['sdf'].shape[0]); x = y = row = 0; at = {}
for i in order:
    h, w = items[i]['sdf'].shape
    if x+w+2 > AW: x = 0; y += row+2; row = 0
    at[i] = (x, y, w, h); x += w+2; row = max(row, h)
AH = y+row+2; S1 = np.zeros((AH, AW, 3), np.uint8); S1[..., 0] = 255; S2 = np.full((AH*2, AW*2), ground, np.uint8)
for i, (x, y, w, h) in at.items(): S1[y:y+h, x:x+w, 0] = np.round(items[i]['sdf']); S1[y:y+h, x:x+w, 1] = items[i]['bare']; S2[y*2:(y+h)*2, x*2:(x+w)*2] = items[i]['col']
Image.fromarray(S1).save(f'{OUT}/{WHICH}-sdf.webp', lossless=True, quality=90); Image.fromarray(PAL[S2]).save(f'{OUT}/{WHICH}-col.webp', lossless=True, quality=90)
touch = {}; d = 7
for dx, dy in ((d,0),(0,d),(5,5),(5,-5),(3,0),(0,3)):
    a = lab[max(0,-dy):H-max(dy,0), :W-dx]; b = lab[max(0,dy):H+min(dy,0), dx:]; q = (a > 0) & (b > 0) & (a != b); ys, xs = np.where(q)
    for i, j, u, w in zip(a[q], b[q], xs+dx/2, ys+max(0,-dy)+dy/2): touch.setdefault((min(i,j)-1, max(i,j)-1), []).append((u, w))
n = []
for (i, j), pts in sorted(touch.items()):
    q = np.array(pts); m = q[np.argmin(((q-q.mean(0))**2).sum(1))]; n.append([int(i), int(j), round(float(m[0]), 1), round(float(m[1]), 1), int(max(np.ptp(q[:, 0]), np.ptp(q[:, 1])))])
wp, wr, wt, wu = LAY['tube']; HALF = int(max(wr))+4; sp = wp[np.linspace(0, len(wp)-1, 48).astype(int)]
json.dump(dict(worm=[[round(float(a), 1), round(float(b), 1)] for a, b in sp], wlen=round(float(wu[-1]), 1), half=HALF, wrad=[round(float(wr[i]), 1) for i in np.linspace(0, len(wr)-1, 48).astype(int)], aw=AW, ah=AH, p=[it['info']+list(at[k]) for k, it in enumerate(items)], n=n), open(f'{OUT}/{WHICH}.json', 'w'), separators=(',', ':')); print(WHICH, len(items), 'bubbles', len(n), 'contacts', AH)
CLEAR = 255; LUT = np.zeros((256, 4), np.uint8); LUT[:len(PAL), :3] = PAL; LUT[:len(PAL), 3] = 255; LUT[CLEAR] = (*PAL[ground], 0)
top = np.where(LAY['topmask'], LAY['top'], CLEAR).astype(np.uint8); top[C != ground] = C[C != ground]
Image.fromarray(LUT[smooth2(top)], 'RGBA').resize((3300, 1300), Image.LANCZOS).save(f'{OUT}/{WHICH}-top.webp', lossless=True, quality=90)

# the worm, unrolled into a straight strip so it can be bent along any path
wf = LUT[smooth2(LAY['worm'])].astype(float); wf[..., :3] *= wf[..., 3:]/255; n = min(4000, int(wu[-1]*2)); u = np.linspace(0, wu[-1], n); v = np.linspace(-HALF, HALF, HALF*4)
f = lambda a: np.interp(u, wu, a); px_, py_, tx_, ty_ = f(wp[:, 0]), f(wp[:, 1]), f(wt[:, 0]), f(wt[:, 1]); xx = (px_-ty_*v[:, None])*2; yy = (py_+tx_*v[:, None])*2; strip = np.stack([nd.map_coordinates(wf[..., c], [yy, xx], order=1, cval=0) for c in range(4)], -1); al = np.maximum(strip[..., 3:], 1)/255
strip[np.abs(v)[:, None].repeat(n, 1) > np.interp(u, wu, wr)+1.5] = 0; strip[..., :3] /= al; Image.fromarray(np.clip(strip, 0, 255).astype(np.uint8), 'RGBA').save(f'{OUT}/{WHICH}-worm.webp', lossless=True, quality=90)
