# The look the user picked: one floating body of packed pebbles, ONE engraving, ONE long sweep, ONE bare branching line, ONE level line, and mostly empty paper.
# H=1040 python3 pebbles.py trout|water|blow|green
import os, sys
WHICH = sys.argv[1]; os.environ['SEED'] = os.environ.get('SEED', dict(trout='7', water='23', blow='41', green='58')[WHICH])
exec(open('kit.py').read())
hot = [(o1,r1,r1),(o2,o3,o4),(o3,o4,o5),(o4,o5,o6),(o5,ye,yl),(s2,s4,s5),(s4,paper,paper)]
wet = [(b1,b2,b3),(b2,b3,b4),(b3,b4,b5),(s2,s4,s5),(s4,paper,paper),(s4,paper,paper),(o3,o4,o5),(o5,ye,yl)]
grn = [(g1,g2,g2),(g1,g2,g3),(g2,g3,g3),(o5,ye,yl),(s2,s4,s5),(s4,paper,paper),(s4,paper,paper),(o3,o4,o5)]
if WHICH == 'trout':        # the approved test print, call for call
    e, m = envelope([(1300,520,700,330)]); tissue(m, 60, 3, pull=170, lo=44, hi=230, stretch=2.7)
    put('veil', 1500, 500, 500, 10, (yl,o6,paper)); root(800, 500, 2.9, 20, 3, o4, 1)
    one_worm([(500,800),(900,700),(1300,800),(1900,500)], (4,30,34,4), (o4,)); open_up(); rule(0, 2000, 300, ink, 1)
def body(blobs, strays):      # the main mass, plus a few small loose pockets; nothing that the page edge would cut flat
    e, m = envelope(blobs); lab, n = nd.label(m); size = np.bincount(lab.ravel()); size[0] = 0; out = lab == size.argmax()
    flat = set(np.unique(lab[[36, 37, H-37, H-36]]))
    ok = [i for i in np.argsort(size) if i and i != size.argmax() and i not in flat and 900 < size[i] < 30000]
    for i in ok[-strays:] if strays else []: out |= lab == i
    return out
def pockets(spots_):          # small loose pebbles, placed by hand: (x, y, rx, ry)
    m = np.zeros((H, W), bool)
    for x, y, rx, ry in spots_: m |= ((X-x+22*F3)/rx)**2+((Y-y+16*F1)/ry)**2 < 1
    return m
if WHICH == 'water':        # sandtrout close round the water; the little maker lies in it
    m = body([(1500,560,480,250),(1130,470,250,130)], 0) | pockets([(2210,330,62,44),(2330,420,30,24),(560,760,46,60)]); tissue(m, 84, 5, pull=170, fam=wet, lo=26, hi=230, stretch=1.6)
    put('maker', 1500, 540, 400, 62, (b4,b5,paper), t=.27, soft=.35); root(1960, 520, -.3, 17, 3, b3, 4)
    one_worm([(700,170),(860,560),(1330,850),(1960,800)], (3,18,28,4), (o4,)); open_up(); rule(900, 2640, 700, ink, 3)
if WHICH == 'blow':         # a spice blow thrown up and to the right; a scavenger bird over it
    m = body([(1080,640,360,190),(1430,470,330,190),(1750,330,230,120)], 0) | pockets([(2080,200,54,40),(2190,140,26,20),(2280,250,18,15),(480,470,44,58)]); tissue(m, 92, 9, pull=180, fam=hot, lo=24, hi=200, stretch=2.0)
    put('vulture', 1370, 420, 400, 0, (o6,s5,paper)); root(800, 700, 2.7, 17, 3, r1, 6)
    one_worm([(2240,900),(1840,690),(1300,820),(820,960)], (4,30,20,3), (o4,)); open_up(); rule(200, 1700, 330, ink, 5)
if WHICH == 'green':        # Kynes's planting takes hold; roots go down into the sand
    m = body([(1240,420,470,190),(1580,590,300,160)], 0) | pockets([(2160,640,58,46),(2270,720,26,30),(520,300,50,38),(610,380,20,16)]); tissue(m, 84, 12, pull=170, fam=grn, lo=26, hi=210, stretch=2.1)
    put('fern', 1290, 430, 440, -24, (g3,yl,paper), t=.4); root(1590, 690, 1.4, 19, 3, g2, 8)
    one_worm([(700,840),(1080,640),(1560,480),(1960,120)], (3,20,30,4), (o4,)); open_up(); rule(0, 1500, 560, ink, 7)
os.makedirs('out', exist_ok=True); small(f'out/{WHICH}-small.png'); os.environ.get('BIG') and save(f'out/{WHICH}.png')
