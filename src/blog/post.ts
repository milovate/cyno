// The live figures in "How the homepage picture works".
import { pebbles } from '../home/pebbles.js';
import shape from '../home/pieces/blow.json';
import sdf from '../home/pieces/blow-sdf.webp?url';
import col from '../home/pieces/blow-col.webp?url';
import top from '../home/pieces/blow-top.webp?url';
import wormtex from '../home/pieces/blow-worm.webp?url';
import mouseSdf from '../home/pieces/mouse-sdf.webp?url';
import mouseCol from '../home/pieces/mouse-col.webp?url';
import mouseTop from '../home/pieces/mouse-top.webp?url';

// Extra lines for the homepage's shader: each view paints one of its hidden layers.
const views = {
  head: 'uniform int uView; float skin = 1e3; vec3 plain = vec3(1.);',
  skin: 'skin = D;',
  paint: 'plain = paint;',
  end: `if (uView > 0) {
    float e = skin < 1e3 ? skin : best, rim = 1. - smoothstep(0., px * 1.2, abs(e) - .8);
    vec3 v = vec3(1.);
    if (uView == 1) v = mix(v, plain, cover);
    if (uView == 2) { float ring = abs(fract(e / 8.) - .5) * 8.; v = e < 0. ? mix(vec3(.93, .55, .27), vec3(.55, .17, .07), clamp(-e / 45., 0., 1.)) : mix(vec3(.86, .9, .98), vec3(1.), clamp(e / 60., 0., 1.)); if (best < 60.) v *= 1. - .22 * (1. - smoothstep(0., px, 4. - ring)); v = mix(v, INK, rim); }
    if (uView == 3) { vec2 g = fract(at / ${24}.) * ${24}.; v = mix(vec3(1.), vec3(.886, .404, .102), float(n) / 12.); if (n > 0 && min(g.x, g.y) < px) v = mix(v, vec3(1.), .6); v = mix(v, INK, rim * .8); }
    if (uView == 4) v = mix(mix(vec3(1.), vec3(.08, .2, .65), clamp(F.z / .45, 0., 1.)), INK, rim * .55);
    o = vec4(v, 1.);
  }`,
};

async function picture() {
  const box = document.querySelector<HTMLElement>('.live')!;
  const buttons = document.querySelector<HTMLElement>('.views')!;
  try {
    const live = pebbles({ ...shape, sdf, col, top, wormtex }, { idle: true, views });
    if (!live) return; // no WebGL2: the still picture stays
    live.look(Number(buttons.querySelector<HTMLElement>('[aria-pressed="true"]')!.dataset.view)); // the page opens on this layer
    await live.ready;
    box.replaceChildren(live.canvas);
    live.canvas.addEventListener('webglcontextlost', () => { buttons.hidden = true; });
    buttons.hidden = false;
    buttons.addEventListener('click', (event) => {
      const button = (event.target as Element).closest('button');
      if (!button) return;
      for (const other of buttons.children) other.setAttribute('aria-pressed', String(other === button));
      live.look(Number(button.dataset.view));
    });
  } catch (error) {
    console.warn('blog: the picture stays still', error);
  }
}

// Two pebbles, worked out pixel by pixel with the same formulas as the shader. Drawn only when the slider moves.
function melting() {
  const canvas = document.querySelector<HTMLCanvasElement>('.melt canvas')!;
  const slider = document.querySelector<HTMLInputElement>('.melt input')!;
  const ctx = canvas.getContext('2d')!;
  const { width, height } = canvas;
  const S = 4; // canvas pixels for one unit of the picture
  const clamp = (x: number) => Math.max(0, Math.min(1, x));
  const smin = (a: number, b: number, k: number) => { k = Math.max(k, 1e-3); const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * .25; };
  const smax = (a: number, b: number, k: number) => -smin(-a, -b, k);
  const PAINT = [[238, 150, 84], [252, 246, 230]], INK = [23, 18, 15];
  const disks = [[width / S / 2 - 31, 33, 29], [width / S / 2 + 27, 37, 25]];
  function draw() {
    const melt = Number(slider.value) / 100, image = ctx.createImageData(width, height);
    for (let j = 0; j < height; j++) for (let i = 0; i < width; i++) {
      const x = (i + .5) / S, y = (j + .5) / S;
      const d = disks.map(([cx, cy, r]) => Math.hypot(x - cx, y - cy) - r);
      const a = d[0] < d[1] ? 0 : 1, near = d[a], far = d[1 - a], cut = (near - far) * .5 + .5 - melt * 90;
      const edge = smax(smin(near, far, 30 * melt), cut, 7), soft = smax(smin(near, far, 100 * melt), cut, 7);
      const body = clamp(.5 - edge * S), [cx, cy, r] = disks[a], hx = x - cx, hy = y - cy, len = Math.hypot(hx, hy) + 1e-3;
      const dark = clamp(.25 + .9 * (hx * .6 + hy * .8) / len);
      const shade = clamp(1 + soft / (r * .95 + 4)) ** 1.3 * dark * .62;
      const f = (((hx * .23 + hy * .97 + 5 * Math.sin((hx * .97 - hy * .23) / 38)) % 4.2) + 4.2) % 4.2, half = shade * 2.1;
      let gap = Math.abs(f - half); gap = Math.min(gap, 4.2 - gap);
      const line = Math.max(shade > .1 ? clamp((half - gap) * S + .5) : 0, clamp((.7 + edge) * S + .5));
      const at = (j * width + i) * 4;
      for (let c = 0; c < 3; c++) image.data[at + c] = PAINT[a][c] + (INK[c] - PAINT[a][c]) * line;
      image.data[at + 3] = body * 255;
    }
    ctx.putImageData(image, 0, 0);
  }
  slider.addEventListener('input', draw);
  draw();
}

// The same picture code with other numbers. Each name is a button in the post.
const MIXES: Record<string, Record<string, number>> = {
  homepage: {},
  push: { lean: 120, reach: 420, melt: 0 },
  magnet: { lean: -130, reach: 520, melt: 0 },
  honey: { melt: 1, goo: 70, path: 150, stay: 14 },
  jelly: { lean: 50, bounce: .93, squish: .2, reach: 380, speed: 60, melt: 0 },
};

function playground() {
  const box = document.querySelector<HTMLElement>('.play')!;
  const frame = box.querySelector<HTMLElement>('.live')!;
  const buttons = box.querySelector<HTMLElement>('.views')!;
  const notes = box.querySelectorAll<HTMLElement>('[data-note]');
  const near = new IntersectionObserver(([entry]) => {
    if (!entry.isIntersecting) return;
    near.disconnect();
    start().catch((error) => console.warn('blog: the playground stays still', error));
  }, { rootMargin: '600px' });
  near.observe(box);

  async function start() {
    const shape = (await import('../home/pieces/mouse.json')).default;
    const live = pebbles({ ...shape, sdf: mouseSdf, col: mouseCol, top: mouseTop }, { idle: true });
    if (!live) return;
    await live.ready;
    const { canvas } = live;
    frame.replaceChildren(canvas);
    buttons.hidden = false;

    // After a choice, a made-up cursor crosses the picture once to show it. The real one takes over at any time.
    let turn = 0;
    const show = () => {
      const mine = ++turn, begin = performance.now();
      const point = (type: string, x: number, y: number) => {
        const r = canvas.getBoundingClientRect();
        canvas.dispatchEvent(new PointerEvent(type, { clientX: r.left + x * r.width, clientY: r.top + y * r.height, pointerType: 'mouse' }));
      };
      const move = (now: number) => {
        if (mine !== turn) return;
        const f = Math.min(1, (now - begin) / 2600);
        point('pointermove', .3 + .42 * f, .46 + .2 * Math.sin(f * 9));
        if (f < 1) requestAnimationFrame(move); else point('pointerleave', 0, 0);
      };
      requestAnimationFrame(move);
    };
    for (const type of ['pointermove', 'pointerdown']) canvas.addEventListener(type, (event) => { if (event.isTrusted) turn++; });
    canvas.addEventListener('webglcontextlost', () => { buttons.hidden = true; });

    buttons.addEventListener('click', (event) => {
      const button = (event.target as Element).closest('button');
      if (!button) return;
      const name = button.dataset.mix!;
      for (const other of buttons.children) other.setAttribute('aria-pressed', String(other === button));
      for (const note of notes) note.hidden = note.dataset.note !== name;
      live.tune(MIXES[name]);
      if (!matchMedia('(prefers-reduced-motion: reduce)').matches) show();
    });
  }
}

melting();
void picture();
playground();
