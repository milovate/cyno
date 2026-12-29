# Dune (1965) in pebble pictures. Engine: the homepage pebbles (kit.py, paint.py, motifs.py).
# python3 story.py ornithopter|waterrings|mouse|knives   -> out/<nn>-<scene>-small.png   (BIG=1 also saves the full size)
import os, sys
SCENE = sys.argv[1]; ORDER = 'handbox crawler tooth ornithopter hawk waterrings mouse littlemaker knives'.split(); N = ORDER.index(SCENE)+1
os.environ.setdefault('H', '1040'); os.environ.setdefault('SEED', str([7,23,58,14,41,31,77,62,105][N-1]))
exec(open('kit.py').read())
hot = [(o1,r1,r1),(o2,o3,o4),(o3,o4,o5),(o4,o5,o6),(s4,paper,paper),(s4,paper,paper)]
spice = [(o3,o4,o5),(o4,o5,o6),(o5,ye,yl),(o5,ye,yl),(s2,s4,s5),(s4,paper,paper)]
gas = [(g1,g2,g3),(g2,g3,g3),(o5,ye,yl),(s4,paper,paper),(s4,paper,paper),(s4,paper,paper)]
storm = [(s1,s2,s3),(s2,s3,s4),(s2,s4,s5),(b3,b4,b5),(s4,paper,paper),(s4,paper,paper),(o3,o4,o5)]
wet = [(b1,b2,b3),(b2,b3,b4),(b3,b4,b5),(b3,b4,b5),(s4,paper,paper),(s4,paper,paper)]
moon = [(o5,ye,yl),(s3,yl,s5),(s2,s4,s5),(s4,paper,paper),(s4,paper,paper),(b3,b4,b5)]
life = [(b1,b2,b3),(b2,b3,b4),(o1,v1,v2),(o1,v1,v2),(s4,paper,paper),(s4,paper,paper)]
grn = [(g1,g2,g2),(g1,g2,g3),(g2,g3,g3),(s4,paper,paper),(s4,paper,paper)]
def along(pts, rad, n=26):
    p = curve(pts, n=40); i = np.linspace(0, len(p)-1, n).astype(int); r = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(rad)), rad); return [(p[k,0], p[k,1], q, q) for k, q in zip(i, r)]
def body(blobs, wob=1.):      # one floating mass with a softly uneven edge; no arms the story did not ask for
    e = np.min([np.hypot(X-x, Y-y)-.86*r for x, y, r, _ in blobs], 0)+wob*(13*F1+11*F3); lab, n = nd.label((nd.gaussian_filter(e, 6) < 0) & (Y > 30) & (Y < H-30)); z = np.bincount(lab.ravel()); z[0] = 0; return lab == z.argmax()
def pockets(sp):
    m = np.zeros((H, W), bool)
    for x, y, rx, ry in sp: m |= ((X-x+22*F3)/rx)**2+((Y-y+16*F1)/ry)**2 < 1
    return m
def ringm(x, y, r, w): d = np.hypot(X-x+16*F1, (Y-y+14*F2)); return abs(d-r) < w/2
_put = put
def put(*a, **k):
    global PRE, AL; PRE = C.copy(); AL = _put(*a, **k); return AL
def tuck(region):      # whole pebbles that lie in this region come back over the object, so it sits inside the mass and nothing is cut
    lab, n = nd.label(PRE != ground); size = np.bincount(lab.ravel()); up = np.zeros((H, W), bool)
    for i, (cy, cx) in enumerate(nd.center_of_mass(np.ones_like(lab), lab, range(1, n+1)), 1):
        if size[i] > 500 and region[int(cy), int(cx)]: up |= lab == i
    C[nd.binary_dilation(up, iterations=4) & AL] = ground; C[up] = PRE[up]; AL[up] = False
def no_blue(to): C[AL & np.isin(C, (b3, b4, b5))] = to
if SCENE == 'ornithopter':   # into the storm: two arms of a whirl, the machine in the middle
    a = [(1320+(110+95*t)*1.5*np.cos(t+.3), 520+(110+95*t)*.72*np.sin(t+.3)) for t in np.linspace(.6, 4.4, 9)]; b = [(2640-x, 1040-y) for x, y in a]
    m = body(along(a, (80,150,165,120,44), 34)) | body(along(b, (80,150,165,120,44), 34))
    tissue(m, 120, 7, pull=120, fam=storm, lo=22, hi=150, stretch=1.7)
    put('ornithopter', 1320, 500, 600, -16, (b4,b5,paper,o5), t=.5); tuck((np.hypot((X-1320)/1.6, Y-520) > 225) & (((X < 1000) & (Y > 420)) | ((X > 1640) & (Y < 620)))); open_up(.7); cloud(1800, 700, 330, .05, s2, 5)
if SCENE == 'waterrings':    # a dead man's water, counted out in rings
    m = ringm(760,600,150,96) | ringm(1130,430,210,120) | ringm(1650,560,270,140) | ringm(2090,390,110,74) | pockets([(2290,560,34,34),(520,430,26,26)])
    tissue(m, 105, 5, pull=90, fam=wet, lo=22, hi=130, stretch=1.2)
    put('waterrings', 1385, 520, 860, 0, (ye,yl,s5,paper), t=.5); tuck((X > 1400) & (X < 1560) & (Y > 560)); open_up(.7); rule(0, 900, 800, ink, 3)
if SCENE == 'mouse':         # the mouse under the moon that carries its shape
    m = (np.hypot(X-1240+12*F1, Y-470+12*F2) < 385) & (np.hypot(X-1440+10*F2, Y-350) > 210) | pockets([(1850,250,40,30),(1930,310,18,16)])
    tissue(m, 85, 12, pull=170, fam=moon, lo=26, hi=200, stretch=1.6)
    put('mouse', 1540, 610, 560, 0, (s4,yl,paper,o6), t=.5); tuck((X < 1290) & (Y > 560)); open_up(.8); no_blue(s4); rule(1200, 2640, 880, ink, 7)
if SCENE == 'knives':        # two sides meet at the blades
    L = body(along([(580,270),(880,400),(1300,560)], (110,220,90), 20)); R = body(along([(2060,770),(1760,650),(1330,520)], (110,220,90), 20)) & ~nd.binary_dilation(L, iterations=8)
    tissue(L, 60, 3, pull=150, fam=grn, lo=26, hi=190, stretch=1.7); tissue(R, 60, 6, pull=150, fam=hot, lo=26, hi=190, stretch=1.7)
    put('knives', 1320, 520, 720, 0, (paper,s5,b5,o5), t=.5); tuck((X < 1090) & (Y > 380) | (X > 1600)); open_up(.7); rule(1500, 2640, 230, ink, 8)
os.makedirs('final', exist_ok=True); small(f'final/{N:02d}-{SCENE}-small.png', 1320); os.environ.get('BIG') and save(f'final/{N:02d}-{SCENE}.png')
