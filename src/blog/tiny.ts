// The homepage picture in miniature. No stored images: the pebbles are worked out live from a few points.
// The four numbers in `set` are the sliders in the blog post.
// smin: Inigo Quilez (iquilezles.org/articles/smin). hash: Dave Hoskins, MIT (shadertoy.com/view/4djSRW).
export type Settings = { count: number; melt: number; pull: number; lines: number };

const MAX = 60, W = 820, H = 330;
const TALL = '1.9'; // pebbles lie flat: wider than they are tall
const PAINT = ['#ee9654', '#fcf6e6', '#d95f1e', '#fcf6e6', '#8caae1', '#fcf6e6', '#c8281e', '#dba51f', '#f3dd9a'];

const VERT = `#version 300 es
in vec2 q; void main(){ gl_Position = vec4(q, 0., 1.); }`;

const FRAG = `#version 300 es
precision highp float;
uniform vec4 pebble[${MAX}];   // where it is now (xy), its size (z) and how far the mass spreads around it (w)
uniform vec4 paint[${MAX}];    // colour, and which marks it carries
uniform int count; uniform float scale, seed, melt, lines; uniform vec3 finger; out vec4 o;
const vec3 INK = vec3(.09, .07, .06);
float smin(float a, float b, float k){ float h = max(k - abs(a - b), 0.) / k; return min(a, b) - h * h * k * .25; }
float smax(float a, float b, float k){ return -smin(-a, -b, k); }
float hash(vec2 p){ vec3 k = fract(vec3(p.xyx) * .1031); k += dot(k, k.yzx + 33.33); return fract((k.x + k.y) * k.z); }
vec2 bend(vec2 p){ return p + 30. * vec2(sin(p.y * .012 + seed), sin(p.x * .0105 + seed * 1.7)) + 9. * vec2(sin(p.y * .031 - seed), sin(p.x * .027 + seed)); }

void main(){
  vec2 p = vec2(gl_FragCoord.x, ${H}. * scale - gl_FragCoord.y) / scale, b = bend(p);
  // 1. which point is nearest? Bigger points reach further.
  float d[${MAX}], best = 1e5; int me = 0;
  for (int i = 0; i < count; i++) { d[i] = length((b - bend(pebble[i].xy)) * vec2(1., ${TALL})) - pebble[i].z; if (d[i] < best) { best = d[i]; me = i; } }
  // 2. the outline of the whole mass, then a wall halfway to every neighbour. Melting pushes the walls away.
  vec2 m = p - finger.xy; float soft = melt * finger.z * exp(-dot(m, m) / 4900.);
  float edge = best - pebble[me].w, dome = edge;
  for (int i = 0; i < count; i++) if (i != me) { float wall = (best - d[i]) * .42 + 1.6 - soft * 60.; edge = smax(edge, wall, 9.); dome = smax(dome, wall, 26.); }
  // 3. inside means below zero
  float body = clamp(.5 - edge * scale, 0., 1.);
  // 4. flat marks that belong to the pebble: dots, stripes, rings or grain
  vec3 colour = paint[me].rgb; vec2 h = p - pebble[me].xy; float mark = 0., kind = paint[me].a;
  if (kind == 1.) { vec2 g = mod(vec2(h.x + 4.5 * mod(floor(h.y / 7.8), 2.), h.y), vec2(9., 7.8)) - vec2(4.5, 3.9); mark = clamp((1.25 - length(g)) * scale + .5, 0., 1.); }
  if (kind == 2.) { float g = abs(mod(h.x * .8 + h.y * .6 + 5. * sin(h.y * .09), 11.) - 5.5); mark = clamp((g - 3.4) * scale + .5, 0., 1.); }
  if (kind == 3.) { float g = abs(mod(-dome, 5.5) - 2.75); mark = clamp((.55 - g) * scale + .5, 0., 1.); }
  if (kind == 4.) mark = step(hash(floor(p / 1.5)), .07);
  mark *= step(edge, -2.);
  // 5. engraved lines: thicker on the side that faces away from the light
  vec2 slope = vec2(dFdx(dome), -dFdy(dome)); float dark = clamp(.25 + .9 * dot(slope, vec2(.6, .8)) / (length(slope) + 1e-4), 0., 1.);
  float shade = pow(clamp(1. + dome / 24., 0., 1.), 1.3) * dark * .66 * lines;
  float f = mod(p.x * .23 + p.y * .97 + 5. * sin((p.x * .97 - p.y * .23) / 38.), 4.2), gap = abs(f - shade * 2.1); gap = min(gap, 4.2 - gap);
  float line = clamp((shade * 2.1 - gap) * scale + .5, 0., 1.) * smoothstep(.08, .16, shade);
  line = max(max(line, mark), clamp((.8 + edge) * scale + .5, 0., 1.));
  o = vec4(mix(colour, INK, line) * body, body);
}`;

export function tiny(canvas: HTMLCanvasElement, set: Settings) {
  const gl = canvas.getContext('webgl2', { antialias: false });
  if (!gl) return null;
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const program = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, VERT], [gl.FRAGMENT_SHADER, FRAG]] as const) {
    const shader = gl.createShader(type)!;
    gl.shaderSource(shader, source); gl.compileShader(shader); gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program) ?? 'shader');
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const q = gl.getAttribLocation(program, 'q');
  gl.enableVertexAttribArray(q); gl.vertexAttribPointer(q, 2, gl.FLOAT, false, 0, 0);
  const u = (name: string) => gl.getUniformLocation(program, name);
  const at = { pebble: u('pebble'), paint: u('paint'), count: u('count'), scale: u('scale'), seed: u('seed'), melt: u('melt'), lines: u('lines'), finger: u('finger') };

  type Pebble = { hx: number; hy: number; x: number; y: number; vx: number; vy: number; r: number; k: number; phase: number };
  let pebbles: Pebble[] = [], seed = 0, time = 0, last = 0, running = false, visible = false, touched = -9;
  const finger = { x: W / 2, y: H / 2, toX: W / 2, toY: H / 2, on: false, wet: 0 };
  const data = new Float32Array(MAX * 4), paint = new Float32Array(MAX * 4);

  /** New random points inside a lying oval, kept apart by their size. */
  function shuffle() {
    seed = Math.random() * 6; pebbles = [];
    const lean = (Math.random() - .5) * .5, squeeze = Number(TALL);
    for (let tries = 0; pebbles.length < MAX && tries < 9000; tries++) {
      const a = Math.random() * 7, d = Math.sqrt(Math.random()), x = Math.cos(a) * d * 300, y = Math.sin(a) * d * 92, r = 2 + 34 * Math.random() ** 3;
      const hx = W / 2 + x, hy = H / 2 + y + x * lean * .3, room = 44 - tries / 260;
      if (pebbles.every((p) => Math.hypot(p.hx - hx, (p.hy - hy) * squeeze) > room + (p.r + r) * .5)) pebbles.push({ hx, hy, x: hx, y: hy, vx: 0, vy: 0, r, k: 26 + Math.random() * 20, phase: Math.random() * 7 });
    }
    const shift = Math.floor(Math.random() * PAINT.length);
    pebbles.forEach((_, i) => { const c = parseInt(PAINT[(i * 2 + shift) % PAINT.length].slice(1), 16); paint.set([(c >> 16) / 255, (c >> 8 & 255) / 255, (c & 255) / 255, Math.random() < .5 ? 0 : 1 + Math.floor(Math.random() * 4)], i * 4); });
    wake();
  }

  function step(dt: number) {
    time += dt;
    const ox = finger.x, oy = finger.y;
    finger.x += (finger.toX - ox) * Math.min(1, dt * 14); finger.y += (finger.toY - oy) * Math.min(1, dt * 14);
    const speed = Math.hypot(finger.x - ox, finger.y - oy) / dt;
    finger.wet = Math.max(finger.wet * Math.exp(-dt / 1.6), finger.on ? Math.min(1, speed / 160) : 0); // fades by itself
    for (const p of pebbles) {
      const dx = finger.x - p.hx, dy = finger.y - p.hy, far = Math.hypot(dx, dy) || 1;
      const pull = finger.on ? set.pull * Math.min(30, far * .5) * Math.exp(-((far / 120) ** 2)) : 0;
      const c = 2 * Math.sqrt(p.k); // critical damping: arrives without wobbling
      p.vx += ((p.hx + dx / far * pull - p.x) * p.k - p.vx * c) * dt; p.x += p.vx * dt;
      p.vy += ((p.hy + dy / far * pull - p.y) * p.k - p.vy * c) * dt; p.y += p.vy * dt;
    }
  }

  function draw() {
    const count = Math.min(set.count, pebbles.length);
    pebbles.forEach((p, i) => data.set([p.x, p.y, p.r + (calm ? 0 : 1.6 * Math.sin(time * .9 + p.phase)), Math.min(70, 25 * Math.sqrt(MAX / count))], i * 4));
    gl!.viewport(0, 0, canvas.width, canvas.height);
    gl!.uniform4fv(at.pebble, data); gl!.uniform4fv(at.paint, paint); gl!.uniform1i(at.count, count);
    gl!.uniform1f(at.scale, canvas.width / W); gl!.uniform1f(at.seed, seed); gl!.uniform1f(at.melt, set.melt); gl!.uniform1f(at.lines, set.lines);
    gl!.uniform3f(at.finger, finger.x, finger.y, finger.wet);
    gl!.drawArrays(gl!.TRIANGLES, 0, 3);
  }

  function frame(now: number) {
    const busy = time - touched < 4;
    if (!visible || (calm && !busy)) { running = false; return; }
    requestAnimationFrame(frame);
    if (!busy && now - last < 45) return; // nobody is touching it: fewer frames
    const dt = Math.min(.04, (now - last) / 1000 || .016); last = now;
    step(dt); draw();
  }
  function wake() { touched = time; if (!running && visible) { running = true; last = performance.now(); requestAnimationFrame(frame); } }

  const move = (event: PointerEvent) => {
    const box = canvas.getBoundingClientRect();
    finger.toX = (event.clientX - box.left) / box.width * W; finger.toY = (event.clientY - box.top) / box.height * H;
    if (!finger.on) { finger.x = finger.toX; finger.y = finger.toY; finger.on = true; }
    wake();
  };
  canvas.addEventListener('pointermove', move); canvas.addEventListener('pointerdown', move);
  for (const name of ['pointerleave', 'pointercancel'] as const) canvas.addEventListener(name, () => { finger.on = false; });
  const fit = () => { canvas.width = Math.min(1640, Math.round(canvas.clientWidth * devicePixelRatio)); canvas.height = Math.round(canvas.width * H / W); draw(); };
  shuffle();
  new ResizeObserver(fit).observe(canvas);
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; wake(); }).observe(canvas);
  return { shuffle, wake };
}
