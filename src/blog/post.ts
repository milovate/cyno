// The live figures in "How the homepage picture works".
import { pebbles } from '../home/pebbles.js';
import { tiny } from './tiny';
import shape from '../home/pieces/blow.json';
import sdf from '../home/pieces/blow-sdf.webp?url';
import col from '../home/pieces/blow-col.webp?url';
import top from '../home/pieces/blow-top.webp?url';
import wormtex from '../home/pieces/blow-worm.webp?url';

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

// The small version to play with.
function playground() {
  const box = document.querySelector<HTMLElement>('.play')!;
  const inputs = [...box.querySelectorAll<HTMLInputElement>('input')];
  const set = { count: 0, melt: 0, pull: 0, lines: 0 };
  const read = () => { for (const input of inputs) set[input.name as keyof typeof set] = Number(input.value); };
  read();
  const live = tiny(box.querySelector('canvas')!, set);
  if (!live) { box.hidden = true; return; }
  box.addEventListener('input', () => { read(); live.wake(); });
  box.querySelector('button')!.addEventListener('click', live.shuffle);
}

melting();
void picture();
playground();
