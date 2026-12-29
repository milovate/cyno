---
name: living-pebbles
description: Make a new "living pebble" picture like the ones on milovate.com, where an engraving floats in a mass of hatched pebbles that breathe, lean towards the cursor and melt together, and put it on a web page. Use when asked to replicate this effect, add a new picture, change how it moves, or use the picture on another site.
---

# Living pebbles

Python draws the picture once and saves every pebble as a small distance field. The browser moves the pebbles and redraws their engraved lines in one WebGL2 shader.

Run everything from the root of this repo, https://github.com/milovate/cyno. It needs Node and Python 3.

```sh
npm install
python3 -m venv .venv && .venv/bin/pip install -r art/requirements.txt
```

## Pick the smallest job

| Asked for | Do |
| --- | --- |
| A new picture | steps 1 to 6 |
| The effect on another site | "Use it on another page" |
| Different movement | "Change how it moves" |

## 1. Choose one subject

One object, one mass of pebbles around it, a lot of empty paper. Decide what the pebbles are in the story (sand, water, smoke, leaves), and let that choose their colours and shape. Don't add decoration that has no reason.

## 2. Get an engraving

You need black lines on a plain white page, the whole object in view, and at least 1000 pixels on the long side.

- **Public domain:** Wikimedia Commons or the Biodiversity Heritage Library. Check the licence on the file's own page.
- **Image model:** ask for "a 19th-century steel engraving of <subject>, side view, black ink lines only, pure white background, no shadow, no text, no border".

Never trace or cut up a living artist's work. Write the source in `SOURCES.md` now, not later.

```sh
cd art
../.venv/bin/python cutout.py drawing.png cuts/<name>.png        # add "ink" at the end for nets and lace
```

Open the result. White parts inside the object should be filled, and no piece of the page should be left around it.

## 3. Compose the scene

In `art/story.py`:

1. Add `<name>` to the end of the `ORDER` text and a number to the end of the seed list on the next line. Both lists must stay the same length.
2. Add a block just above the `os.makedirs('final'` line:

```python
if SCENE == '<name>':
    m = body(along([(700,640),(1150,520),(1600,560),(2000,400)], (70,190,200,60), 30)) | pockets([(2190,330,34,28)])
    tissue(m, 90, 11, pull=150, fam=life, lo=24, hi=190, stretch=1.7)
    put('<name>', 1350, 520, 560, 0, (s4,yl,paper,o6), t=.5); tuck((X < 1100) & (Y > 560)); open_up(.7); rule(300, 1700, 860, ink, 4)
```

The canvas is 2640 by 1040 units, with `y` going down.

| Call | What it does |
| --- | --- |
| `body(along(points, radii, n))` | the main mass: a soft tube through the points. The radii swell and thin it |
| `pockets([(x, y, rx, ry)])` | a few loose pebbles |
| `tissue(mask, n, seed, ...)` | splits the mask into about `n` pebbles. `lo` and `hi` are their sizes, `stretch` flattens them, `pull` bends them |
| `fam=` | the colours: `hot`, `spice`, `gas`, `storm`, `wet`, `moon`, `life`, `grn`. Each entry is dark, middle, light. Repeat an entry to use it more often |
| `put(cut, x, y, height, angle, colours, t=)` | the engraving, coloured in patches. A higher `t` gives more black |
| `tuck(region)` | brings whole pebbles in that region back in front, so the object sits inside the mass |
| `open_up(level)` | lets some places go back to bare lines. Lower means more bare. Always keep it |
| `rule(x0, x1, y, ink, seed)` | one thin level line |

Keep the order `tissue`, `put`, `tuck`, `open_up`, `rule`. The export step hooks into these calls.

Draw it:

```sh
H=1040 ../.venv/bin/python story.py <name>      # writes final/<number>-<name>-small.png
```

Look at the image, change one thing, and draw it again. Check that:

- the subject reads at once, and its face or main part is not covered
- sizes are mixed: a few big pebbles and many small ones
- roughly half the page or more is empty
- nothing touches the page edge by accident

## 4. Export it

```sh
H=1040 ../.venv/bin/python export_story.py <name> ../src/home/pieces
../.venv/bin/python -c "from PIL import Image; import glob; Image.open(glob.glob('final/*-<name>-small.png')[0]).save('../src/home/pieces/<name>-still.webp', quality=90)"
```

| File | Holds |
| --- | --- |
| `<name>-sdf.webp` | red: distance to the edge. Green: where the colour is bare. Must stay lossless |
| `<name>-col.webp` | flat colour with dots and stripes, twice as large |
| `<name>-top.webp` | the engraving and the level line. They never move |
| `<name>.json` | `p`: one row per pebble. `n`: which pebbles touch, and where |
| `<name>-still.webp` | shown until the moving one is ready, and when there is no WebGL2 |

Don't resize or compress the first three again. That breaks the edges.

## 5. Show it

Add `['<name>', 'Its title']` to `PICTURES` in `src/home/main.ts`. The first one is shown when the page opens, and its still image is also a good fallback for slow connections. Then:

```sh
cd .. && npm run dev
```

## 6. Check it

Open the page in a real browser and look, don't only read the code:

- the console has no shader errors
- the moving picture lines up with the still one when it takes over
- slow cursor: pebbles lean towards it and nothing wobbles
- quick sweep: pebbles melt together, and separate again after about three seconds
- the hatching bends with the melted shape and doesn't smear
- it works on a narrow screen and with reduced motion on

Then run `npm run check && npm run build`. A screenshot can't tell you if the movement feels right. Ask the person.

## Use it on another page

Copy `src/home/pebbles.js`, `pebbles.d.ts` and one picture's files. There are no dependencies.

```js
import { pebbles } from './pebbles.js';

const shape = await (await fetch('/pieces/mouse.json')).json();
const live = pebbles({ ...shape, sdf: '/pieces/mouse-sdf.webp', col: '/pieces/mouse-col.webp', top: '/pieces/mouse-top.webp' }, { idle: true });
if (live) {                       // null when there is no WebGL2: keep the still image
  await live.ready;
  document.querySelector('.picture').replaceChildren(live.canvas);
}
```

```css
.picture { aspect-ratio: 2640 / 1040; }
.picture canvas { display: block; width: 100%; height: 100%; touch-action: pan-y pinch-zoom; }
```

- Pictures made by `export_pebbles.py` also have a `-worm.webp`. Pass it as `wormtex`.
- Load the images from your own site, or with CORS, or WebGL will refuse them.
- `live.play(false, 1)` sends the picture away in a wave and `live.play(true, 1)` brings it in. `live.close()` gives the graphics memory back. Keep only two or three open at once.

## Change how it moves

The numbers are in `MIX` at the top of `src/home/pebbles.js`. Change one at a time. To change them while it runs, call `live.tune({ lean: 120, melt: 0 })`; anything you leave out goes back to `MIX`.

| Number | Now | What it does |
| --- | --- | --- |
| `lean` | -34 | how far a pebble moves. Negative goes towards the cursor, positive away |
| `reach` | 320 | how far away the cursor is felt |
| `melt` | .45 | how strongly a sweep melts |
| `path` | 80 | how wide the melted trail is |
| `stay` | 4.5 | how long it stays melted |
| `goo` | 30 | how far the joins between pebbles reach |
| `breath` | .5 | how much they grow and shrink on their own |
| `idle` | .3 | how much the edges ripple |
| `bounce` | 0 | how springy it is. 0 stops cleanly, .93 wobbles like jelly |

If it feels nervous, lower `lean` and `breath` first. To compare settings, build a small test page with a slider for each number and let the person choose. `MIXES` in `src/blog/post.ts` has five ready sets.

## Rules worth keeping

- Draw the hatching in the shader, never into the colour image.
- One slow, damped spring per pebble. Bounce makes it look like a toy.
- Keep the credits for `smin` (Inigo Quilez) and `hash` (Dave Hoskins, MIT) in the code.
- The code is MIT. The finished pictures in `src/home/pieces/` are not, so make your own.
