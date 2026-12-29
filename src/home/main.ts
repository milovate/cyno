// Homepage: one living picture at a time, with arrows to change it.
import { pebbles } from './pebbles.js';

const PICTURES = [
  ['blow', 'Spice blow'], ['sandworm', 'Sandworm'], ['mouse', 'Desert mouse'], ['water', 'Water'], ['knives', 'Two knives'],
  ['trout', 'Sandtrout'], ['ornithopter', 'Ornithopter'], ['green', 'Planting'], ['waterrings', 'Water rings'],
] as const;
const files = import.meta.glob<string>('./pieces/*.webp', { eager: true, query: '?url', import: 'default' });
const shapes = import.meta.glob<Record<string, unknown>>('./pieces/*.json', { import: 'default' });

// The address is assembled on the client so plain-HTML scrapers don't harvest it.
for (const link of document.querySelectorAll<HTMLAnchorElement>('.email')) link.href = `mailto:${link.dataset.user}@${link.dataset.host}`;

const stage = document.querySelector<HTMLElement>('.stage')!;
const view = document.createElement('div'); // the part that opens up on a tap
view.className = 'view';
stage.append(view);
const caption = document.querySelector<HTMLElement>('.change span')!;

class Picture {
  private box = document.createElement('div');
  private live: ReturnType<typeof pebbles> = null;
  private still = new Image();
  private loading?: Promise<void>;

  constructor(private name: string) {
    this.box.className = 'picture';
    view.append(this.box);
  }

  private file(kind: string) { return files[`./pieces/${this.name}-${kind}.webp`]; }

  /** A still first. The moving picture replaces it once it is ready. */
  load() { return (this.loading ??= this.start()); }

  private async start() {
    const still = this.still;
    still.alt = '';
    still.src = this.file('still');
    this.box.append(still);
    const moving = shapes[`./pieces/${this.name}.json`];
    if (!moving) return; // a finished picture without bubbles
    try {
      const shape = await moving();
      const live = pebbles({ ...shape, sdf: this.file('sdf'), col: this.file('col'), top: this.file('top'), wormtex: this.file('worm') }, { idle: true });
      if (!live) return;
      live.play(false);
      live.canvas.style.visibility = 'hidden';
      this.box.append(live.canvas);
      await live.ready;
      this.live = live;
      live.play(this.box.classList.contains('on'));
      live.canvas.style.visibility = '';
      still.remove();
      live.canvas.addEventListener('webglcontextlost', () => { if (this.live !== live) return; this.live = null; live.canvas.replaceWith(still); this.box.classList.remove('moves'); });
      this.box.classList.add('moves');
    } catch (error) {
      console.warn('home: picture stays still', this.name, error);
    }
  }

  /** Far-away pictures give their graphics memory back; they load again when needed. */
  unload() {
    if (!this.live) return;
    const live = this.live;
    this.live = null;
    this.loading = undefined;
    // hide it at once: without this the still would fade out as a ghost
    this.box.style.transition = 'none';
    this.box.classList.remove('moves');
    void this.box.offsetWidth;
    this.box.style.transition = '';
    live.canvas.replaceWith(this.still);
    live.close();
  }

  /** With a moving picture the bubbles make the change; two stills simply fade. */
  show(on: boolean, direction: number) {
    this.box.classList.toggle('on', on);
    this.live?.play(on, direction);
  }
}

const pictures = PICTURES.map(([name]) => new Picture(name));
let wanted = 0;
let shown = 0;
let changing = false;

function label() { caption.textContent = `${PICTURES[wanted][1]} ${wanted + 1}/${pictures.length}`; }

const beside = (step: number) => (shown + step + pictures.length) % pictures.length;

/** Only the picture on show and its two neighbours stay loaded, so the arrows are always quick. */
async function prepare() {
  for (const i of [shown, beside(1), beside(-1)]) {
    if (changing) return;
    await pictures[i].load();
    await new Promise((done) => setTimeout(done, 400));
  }
  if (changing) return;
  const near = [shown, beside(1), beside(-1)];
  pictures.forEach((picture, i) => { if (!near.includes(i)) picture.unload(); });
}

async function go(step: number) {
  wanted = (wanted + step + pictures.length) % pictures.length;
  label();
  if (changing) return;
  changing = true;
  // quick clicks: wait for the picture, then go straight to the last one asked for
  while (shown !== wanted) {
    const next = wanted;
    await pictures[next].load();
    if (next !== wanted) continue;
    pictures[shown].show(false, step);
    pictures[next].show(true, step);
    shown = next;
    await new Promise((done) => setTimeout(done, 900));
  }
  changing = false;
  // the old picture needs a moment to finish leaving
  setTimeout(() => { if (!changing) void prepare(); }, 1200);
}

for (const button of document.querySelectorAll<HTMLButtonElement>('.change button')) button.addEventListener('click', () => void go(Number(button.dataset.step)));
addEventListener('keydown', (event) => {
  if (event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
  if (isNear()) { if (event.key === 'Escape') zoom(false); return; }
  if (event.key === 'ArrowRight') void go(1);
  if (event.key === 'ArrowLeft') void go(-1);
});

// Touch screens: tap the picture to see it larger, tap again to go back.
const shut = document.createElement('button');
shut.type = 'button';
shut.className = 'shut';
shut.textContent = '×';
shut.setAttribute('aria-label', 'Close the large picture');
shut.hidden = true;
stage.after(shut);

function zoom(open: boolean, x = innerWidth / 2, y = innerHeight / 2) {
  const box = view.querySelector<HTMLElement>('.picture.on')!;
  const from = box.getBoundingClientRect();
  stage.classList.toggle('near', open);
  shut.hidden = !open;
  if (open) {
    // keep the tapped spot in the middle
    view.scrollLeft = (x - from.left) / from.width * box.offsetWidth - view.clientWidth / 2;
    view.scrollTop = (y - from.top) / from.height * box.offsetHeight - view.clientHeight / 2;
  }
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const to = box.getBoundingClientRect();
  box.animate([
    { transformOrigin: '0 0', transform: `translate(${from.left - to.left}px, ${from.top - to.top}px) scale(${from.width / to.width})` },
    { transformOrigin: '0 0', transform: 'none' },
  ], { duration: 380, easing: 'cubic-bezier(.3, 0, .1, 1)' });
}
const isNear = () => stage.classList.contains('near');
view.addEventListener('click', (event) => {
  if (isNear()) return zoom(false);
  const pinched = (window.visualViewport?.scale ?? 1) > 1.01;
  if (matchMedia('(pointer: coarse)').matches && !pinched && !changing) zoom(true, event.clientX, event.clientY);
});
shut.addEventListener('click', () => zoom(false));
// after a pinch, one finger moves around the page in every direction
window.visualViewport?.addEventListener('resize', () => stage.classList.toggle('pinched', window.visualViewport!.scale > 1.01));

label();
pictures[0].show(true, 0);
void prepare();
