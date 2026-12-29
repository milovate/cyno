# Cuts an engraving out of its white page. python3 cutout.py drawing.png cuts/<name>.png [ink|solid]
# solid (default): the whole object, white parts inside it included. ink: also opens white holes inside it, such as the gaps in a net.
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd
src, out, mode = sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'solid'
im = Image.open(src).convert('RGBA'); page = Image.new('RGBA', im.size, 'white'); page.alpha_composite(im); g = np.asarray(page.convert('L'))
pad = 20; drawn = nd.binary_closing(np.pad(g < 215, pad), iterations=4)      # closes small gaps in the outline so the page can't leak in
lab, _ = nd.label(~drawn); size = np.bincount(lab.ravel())
off = lab == lab[0, 0]
if mode == 'ink': off |= np.isin(lab, [i for i in range(1, len(size)) if size[i] > lab.size*.0004])
a = ~off[pad:-pad, pad:-pad]; lab, n = nd.label(a); size = np.bincount(lab.ravel()); size[0] = 0
assert n, 'nothing darker than the page was found'
a = np.isin(lab, np.flatnonzero(size > size.max()*.02))                     # drops specks
ys, xs = np.nonzero(a); z = np.s_[ys.min():ys.max()+1, xs.min():xs.max()+1]
Image.fromarray(np.dstack([g[z]]*3+[a[z].astype(np.uint8)*255])).save(out); print(out, g[z].shape[::-1], 'filled', round(float(a[z].mean()), 2))
