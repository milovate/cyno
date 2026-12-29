# Things from the book, each drawn in its own space around (0,0), about 200 units in every direction, so they can be turned, sized and mixed.
from paint import *
CX, CY = W//2, H//2
S = lambda p: [(a+CX, b+CY) for a, b in p]
Bl = lambda *p: blob(*S(p)); Po = lambda *p: poly(S(p)); D = lambda x, y, r, ry=None: disc(CX+x, CY+y, r, ry); R = lambda a, b, c, d: rect(CX+a, CY+b, CX+c, CY+d)
Ln = lambda p, c=ink, w=2: line(S(p), c, w); Rg = lambda x, y, r, *a, **k: ring(CX+x, CY+y, r, *a, **k)
Cv = lambda p, c=ink, w=2: line(curve(S(p)), c, w); Rb = lambda p, rad, cols, cuts, w=2: ribbon(S(p), rad, cols, cuts, w)
def flat(p, cols, dx, dy, w=3): m = Bl(*p); cel(m, cols, dx, dy, w); return m
