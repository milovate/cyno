# Turns every pebble into a soft shape a graphics card can melt: its distance field, its flat colour (no hatching: that is redrawn live), and who it touches where.
# Same as export_pebbles.py, for the pictures in story.py: no worm, and some pebbles sit in front of the object.
# H=1040 python3 export_story.py ornithopter|waterrings|mouse|knives <output folder>
import sys, json, os
WHICH = sys.argv[1]; OUT = os.path.abspath(sys.argv[2]); os.makedirs(OUT, exist_ok=True); kit = open('kit.py').read(); hook = "if a.sum() < 60: continue\n"; assert kit.count(hook) == 1
kit = kit.replace(hook, hook+"        PEB.append((z, a.copy()))\n")
src = open('story.py').read(); line0 = "exec(open('kit.py').read())"; assert src.count(line0) == 1
layers = '''
PEB = []; DIR = []; LAY = {}; _tissue, _open, _cel = tissue, open_up, cel
def flat(m, cols, dx, dy, *a, **k): DIR.append((dx, dy)); C[m] = cols[-1]
def tissue(*a, **k):
    global cel
    cel = flat; _tissue(*a, **k); cel = _cel; old = LAY.get('peb'); LAY['peb'] = C.copy() if old is None else np.where(C != ground, C, old); C[:] = ground
def open_up(*a):
    LAY['topmask'] = C != ground; _open(*a); LAY['top'] = C.copy(); C[:] = LAY['peb']; _open(*a); LAY['peb'] = C.copy(); C[:] = ground
'''
after = '''
def tuck(region):      # pebbles in front: cut them out of the object, so the living ones show through
    P = LAY['peb']; lab, n = nd.label(P != ground); size = np.bincount(lab.ravel()); up = np.zeros((H, W), bool)
    for i, (cy, cx) in enumerate(nd.center_of_mass(np.ones_like(lab), lab, range(1, n+1)), 1):
        if size[i] > 500 and region[int(cy), int(cx)]: up |= lab == i
    C[nd.binary_dilation(up, iterations=4) & AL] = ground; AL[up] = False
def melt_in(start):    # past this distance from the middle the object keeps only its lines, so the bubbles run on underneath it
    P = nd.binary_closing(LAY['peb'] != ground, iterations=9); near = nd.binary_dilation(AL, iterations=2)
    z = near & P & (np.abs(X-1320)+95*F1+40*F3 > start); C[z & ~(AL & (C == ink))] = ground
def no_blue(to): T = LAY['top']; T[AL & np.isin(T, (b3, b4, b5))] = to
'''
mark = "\nif SCENE == 'ornithopter'"; assert src.count(mark) == 1
if os.environ.get('MELT'):      # MELT=250 blends the wing tips of the ornithopter, a smaller number blends more
    t = "tuck((np.hypot((X-1320)/1.6"; assert src.count(t) == 1; src = src.replace(t, f"melt_in({float(os.environ['MELT'])}); "+t)
src = src[:src.index("os.makedirs('final'")].replace(line0, "exec(KIT)\n"+layers).replace(mark, after+mark); KIT = kit; exec(src); assert len(DIR) == len(PEB)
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
json.dump(dict(aw=AW, ah=AH, p=[it['info']+list(at[k]) for k, it in enumerate(items)], n=n), open(f'{OUT}/{WHICH}.json', 'w'), separators=(',', ':')); print(WHICH, len(items), 'bubbles', len(n), 'contacts', AH)
CLEAR = 255; LUT = np.zeros((256, 4), np.uint8); LUT[:len(PAL), :3] = PAL; LUT[:len(PAL), 3] = 255; LUT[CLEAR] = (*PAL[ground], 0)
top = np.where(LAY['topmask'], LAY['top'], CLEAR).astype(np.uint8); top[C != ground] = C[C != ground]
Image.fromarray(LUT[smooth2(top)], 'RGBA').resize((3300, 1300), Image.LANCZOS).save(f'{OUT}/{WHICH}-top.webp', lossless=True, quality=90)
