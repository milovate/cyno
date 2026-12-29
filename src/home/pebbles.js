
// Living pebbles: every bubble leans slowly towards the cursor, and bubbles on its path melt together, then separate.
// The numbers in MIX are the picked mix.
// Credits: smin is the polynomial smooth minimum by Inigo Quilez (iquilezles.org/articles/smin);
// hash is from "Hash without Sine" by Dave Hoskins, MIT (shadertoy.com/view/4djSRW).
const CELL = 10, GX = 264, GY = 104, MX = 480, MY = 189, W = 2640, H = 1040, TAU = Math.PI * 2, TILE = 24, TX = Math.ceil(W / TILE), TY = Math.ceil(H / TILE), NEAR = 12, LINKS = 4, ROWS = 5 + LINKS * 2, FAST = 4 + LINKS * 2;
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

// Everything you may want to tune.
const FEEL = {
  width: 2000, sleep: 10, pace: .7, merged: 0, split: 0, hold: [5, 12], join: 2.6, string: 130, worm: 0
};
// the picked mix, 2026-12-28
const MIX = { squish: .15, puff: 0, lean: -34, twist: 0, ripple: 0, cleave: 0, melt: .45, path: 80, stay: 4.5, goo: 30, fill: 0, drip: 0, blend: 0, hover: 0, always: 0, reach: 320, speed: 35, bounce: 0, memory: 0, idle: .3, breath: .5 };

// Changing pictures: a wave crosses the picture. Bubbles in it shrink away like droplets, or grow from nothing.
const CHANGE = { seconds: 1.7, wave: .55, wait: .22, goo: .5 };
const WAVE = `uniform vec4 uShow; float shown(float x){ float f = clamp((uShow.x * (1. + uShow.z) - (uShow.y > 0. ? x : 1. - x)) / uShow.z, 0., 1.); f = f * f * (3. - 2. * f); return uShow.w > .5 ? f : 1. - f; }`;

const VERT = `#version 300 es
in vec2 q; void main(){ gl_Position = vec4(q, 0., 1.); }`;
const FRAG = `precision highp float; precision highp int; precision highp usampler2D;
uniform sampler2D uData, uSdf, uCol, uTop; uniform usampler2D uTiles; uniform vec2 uSize, uAtlas; uniform float uT, uIdle, uAll; uniform vec4 uGoo; uniform sampler2D uFlow; out vec4 o;
${WAVE}
/*view:head*/
const vec3 INK = vec3(23., 18., 15.) / 255.;
float smin(float a, float b, float k){ k = max(k, 1e-3); float h = max(k - abs(a - b), 0.) / k; return min(a, b) - h * h * k * .25; }
float smax(float a, float b, float k){ return -smin(-a, -b, k); }
vec4 row(int i, int r){ return texelFetch(uData, ivec2(i, r), 0); }
vec2 local(int i, vec2 p, out vec4 A){ A = row(i, 0); vec2 v = p - A.xy; vec4 F = row(i, ${FAST}); vec2 w = vec2(dot(v, F.xy), dot(v, vec2(-F.y, F.x))); w *= vec2(1. / F.z, F.z); v = F.xy * w.x + vec2(-F.y, F.x) * w.y; float c = cos(A.z), s = sin(A.z); return vec2(c * v.x + s * v.y, c * v.y - s * v.x); }
float field(vec4 B, vec4 D, vec2 q){                         // distance to the bubble's edge, minus is inside
  vec2 u = q + B.zw, c = clamp(u, vec2(1.), D.xy - 1.); float x = texture(uSdf, (B.xy + c) / uAtlas).r * 2. - 1.; return 90. * (.15 * x + .85 * x * x * x) + length(u - c);
}
float bubble(int i, vec2 p, out vec2 q){
  vec4 A; q = local(i, p, A); vec4 B = row(i, 1), D = row(i, 2), E = row(i, 3); float sz = min(1., D.z / 22.);
  q += 2.6 * uIdle * sz * vec2(sin(q.y * .035 + uT * .8 + E.z), cos(q.x * .035 + uT * .65 + E.z * 1.7));      // the skin is never still
  float s = D.w;
  if (s < .002) return field(B, D, q) - A.w;
  vec2 ax = vec2(cos(E.y), sin(E.y)), pr = vec2(-ax.y, ax.x); float c = dot(q, ax) + 4. * sin(dot(q, pr) * .09 + E.z);
  q -= ax * clamp(c / 7., -1., 1.) * (3. + D.z * .16) * smoothstep(.35, 1., s);
  float d = field(B, D, q) - A.w, deep = clamp(-d / D.z, 0., 1.);
  return smax(d, (2.4 + D.z * .05) * (2.3 * s - 1.25 * deep) - abs(c), 3. + D.z * .5 * s);                // pinched from the outside in
}
float seg(vec2 p, vec2 a, vec2 b){ vec2 v = b - a; return length(p - a - v * clamp(dot(p - a, v) / max(dot(v, v), 1e-3), 0., 1.)); }
vec4 flow(vec2 p){                                           // smooth (bicubic) read of the liquid grid: xy = where this bit of liquid came from, z = how melted
  vec2 n = vec2(${GX}., ${GY}.), x = p / ${CELL}. - .5, f = fract(x), i = floor(x); vec2 f2 = f * f, f3 = f2 * f, w0 = (1. - f) * (1. - f) * (1. - f) / 6., w1 = (4. - 6. * f2 + 3. * f3) / 6., w3 = f3 / 6., w2 = 1. - w0 - w1 - w3, a = w0 + w1, b = w2 + w3, u = (i + w1 / a - .5) / n, v = (i + 1.5 + w3 / b) / n;
  return a.y * (a.x * texture(uFlow, u) + b.x * texture(uFlow, vec2(v.x, u.y))) + b.y * (a.x * texture(uFlow, vec2(u.x, v.y)) + b.x * texture(uFlow, v));
}
float hash(vec2 p){ vec3 k = fract(vec3(p.xyx) * .1031); k += dot(k, k.yzx + 33.33); return fract((k.x + k.y) * k.z); }
void main(){
  
  vec2 uv = vec2(gl_FragCoord.x, uSize.y - gl_FragCoord.y) / uSize,
     at = uv * vec2(${W}., ${H}.); vec4 F = flow(at); vec2 p = at - vec2(0., uGoo.w * smoothstep(0., 1., F.z) * (.25 + .75 * pow(.5 + .5 * sin(at.x * .055 + 3. * sin(at.x * .017)), 2.))); float melt = max(smoothstep(.12, .6, F.z), uAll), px = clamp(max(length(dFdx(p)), length(dFdy(p))), .4, 9.); vec3 col = vec3(0.); float cover = 0.;
  ivec2 t = ivec2(p / ${TILE}.); int id[${NEAR}]; float d[${NEAR}]; vec2 q[${NEAR}]; int n = 0, a = -1; float best = 1e5;
  for (int k = 0; k < ${NEAR}; k++) {
    int v = int(texelFetch(uTiles, ivec2(t.x * ${NEAR / 4} + k / 4, t.y), 0)[k % 4]); if (v == 0) break;
    id[k] = v - 1; d[k] = bubble(v - 1, p, q[k]); if (d[k] < best) { best = d[k]; a = k; } n++;
  }
  if (a >= 0 && best < 70.) {
    int ia = id[a]; float D = best, S = best, cut = -1e5, mixer = 0.; int other = a; float glue = melt;
    for (int k = 0; k < n; k++) {
      if (k == a) continue; float ml = glue;
      for (int j = 0; j < ${LINKS}; j++) {
        vec4 L = row(ia, 4 + j * 2); if (L.y < .002 || int(L.x) != id[k]) continue;
        vec4 G = row(ia, 5 + j * 2); float far = length(G.zw - G.xy), e = seg(p, G.xy, G.zw), thin = max(0., 1. - far / L.w);
        ml = max(ml, smoothstep(0., 1., (L.y * (L.z * .65 + 26.) - e) / 13.) * thin);                                // the opening starts at one point and widens
        float r = min(L.z * .35 + 3., 15.) * L.y * thin * thin;
        if (r > .3) { D = smin(D, e - r, 14. * L.y); S = smin(S, e - r, 14. * L.y); }
      }
      if (ml > 0.) { D = smin(D, d[k], uGoo.x * ml); S = smin(S, d[k], 100. * ml); float w = uGoo.y > 0. ? .5 * ml * (1. - smoothstep(0., uGoo.y, d[k] - best)) : 0.; if (w > mixer) { mixer = w; other = k; } }
      cut = max(cut, (best - d[k]) * .5 + .5 - ml * 90.);                                                 // bubbles that are not joined press flat against each other
    }
    D -= uGoo.z * melt; S -= uGoo.z * melt; D = smax(D, cut, 7.); S = smax(S, cut, 7.); /*view:skin*/
    float body = clamp(.5 - D / px, 0., 1.);
    if (body > 0.) {
      int c = hash(floor(p / 1.6)) < mixer ? other : a; int ic = id[c]; vec4 B = row(ic, 1), Z = row(ic, 2), E = row(ia, 3), Za = row(ia, 2), Ba = row(ia, 1);
      vec2 u = (B.xy + clamp(q[c] + B.zw, vec2(1.), Z.xy - 1.)) / uAtlas; vec3 paint = textureLod(uCol, u, max(0., log2(px * 2.) - .35)).rgb; float bare = texture(uSdf, u).g, fill = row(ic, 3).w, lim = (1. - fill) * Z.z * 1.08 + (hash(floor(p / 1.6) + 7.) - .5) * min(9., Z.z * .35) * step(fill, .985);
      if (fill < .985 && -d[c] < lim) { bare = 1.; paint = mix(vec3(.988, .976, .933), INK, smoothstep(.62, .3, dot(paint, vec3(.33))) * step(paint.b, .22) * step(paint.r, .3)); }   // the colour sac has shrunk: only the engraving is left here
      vec2 dir = vec2(cos(E.x), sin(E.x)), h = q[a]; vec2 g = vec2(field(Ba, Za, h + vec2(3., 0.)) - field(Ba, Za, h - vec2(3., 0.)), field(Ba, Za, h + vec2(0., 3.)) - field(Ba, Za, h - vec2(0., 3.)));
      float RR = Za.z, dark = clamp(.25 - .9 * dot(g, dir) / (length(g) + 1e-3), 0., 1.), sh = pow(clamp(1. + S / (RR * .95 + 4.), 0., 1.), 1.3) * dark * .62;
      float an = E.x + .5; vec2 f1 = vec2(cos(an), sin(an)), f2 = vec2(-f1.y, f1.x); float f = mod(dot(h, f1) + 5. * sin(dot(h, f2) / 38.), 4.2), hf = sh * 2.1, dd = abs(f - hf); dd = min(dd, 4.2 - dd);
      float line = sh > .1 ? clamp((hf - dd) / px + .5, 0., 1.) : 0.;                                       // the engraver's lines, redrawn for the new shape
      line = max(line, step(.5, bare) * clamp((1.5 + D) / px + .5, 0., 1.));
      col = mix(paint, INK, line) * body; cover = body; /*view:paint*/
    }
  }
  vec4 T = texture(uTop, at / vec2(${W}., ${H}.)) * shown(uv.x); o = vec4(col * (1. - T.a) + T.rgb, cover * (1. - T.a) + T.a);
  /*view:end*/
}`;

const ease = x => x * x * (3 - 2 * x), rnd = (a, b) => a + Math.random() * (b - a);

// idle: keep breathing while on screen. Otherwise it only moves when touched.
// views: extra shader code by place ({ head, skin, paint, end }), so the blog post can show the layers underneath. The homepage passes none.
export function pebbles(data, { idle = false, views = null } = {}) {
  const SET = { ...MIX };                                                   // this picture's own numbers, see tune()
  const canvas = document.createElement('canvas'), gl = canvas.getContext('webgl2', { antialias: false, alpha: true });
  canvas.setAttribute('aria-hidden', 'true'); if (!gl) return null;
  const P = data.p.map(([x, y, ox, oy, area, reach, R, dir, axis, ax, ay, w, h], i) => {
    const size = Math.sqrt(area);
    return { i, hx: x, hy: y, x, y, vx: 0, vy: 0, a: 0, va: 0, ox, oy, size, reach, R, dir, axis, ax, ay, w, h, links: [], split: 0, splitTo: 0, splitEnd: 0, m: [0, 0, 0, 0, 0, 0], e1: 0, e2: 0, v1: 0, v2: 0, puff: 0, vpuff: 0, puffTo: 0, stay: 0, sx: 0, sy: 0,
      fill: 1, band: 0, mate: null, st: 1, dirx: 1, diry: 0, late: Math.random(), wx: rnd(-1, 1), wy: rnd(-1, 1), light: Math.min(1.6, Math.max(.6, 70 / (size + 12))), k: rnd(14, 34), c: rnd(4.5, 7), f: rnd(.75, 1.3), ph: rnd(0, TAU), ph2: rnd(0, TAU) };
  });
  const pairs = data.n.map(([i, j, x, y, L]) => ({ a: P[i], b: P[j], ax: x - P[i].hx, ay: y - P[i].hy, bx: x - P[j].hx, by: y - P[j].hy, L: Math.min(L, 70), m: 0, to: 0, end: 0, by_: 0 }));
  const all = pairs.slice(); for (const l of pairs) { l.a.links.push(l); l.b.links.push(l); }
  let t = rnd(0, 50), nextM = 0, nextS = 0, last = 0, visible = false;
  const mid = P.reduce((m, p) => [m[0] + p.hx * p.size, m[1] + p.hy * p.size, m[2] + p.size], [0, 0, 0]), cx = mid[0] / mid[2], cy = mid[1] / mid[2];
  const mouse = { on: false, x: 0, y: 0, cx: 0, cy: 0, vx: 0, vy: 0 }; let busy = -99;
  // ---- the worm: it never leaves its line, it only ripples, and a slow bulge travels down it ----
  const R0 = data.worm, SEG = 150; let spine = [], fat = [], owed = 0;
  const rest = f => { const x = f * (R0.length - 1), i = Math.max(0, Math.min(R0.length - 2, Math.floor(x))), k = x - i; return [R0[i][0] + (R0[i + 1][0] - R0[i][0]) * k, R0[i][1] + (R0[i + 1][1] - R0[i][1]) * k]; };
  function worm() {
    if (!R0) return;                                                        // some pictures have no worm
    const on = calm ? 0 : FEEL.worm, amp = 15 + 11 * Math.sin(t * .13), slide = on * .018 * Math.sin(t * .31), base = []; spine = []; fat = [];
    for (let i = 0; i <= SEG; i++) base.push(rest(i / SEG + slide));
    for (let i = 0; i <= SEG; i++) { const a = base[Math.max(0, i - 1)], b = base[Math.min(SEG, i + 1)], d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, f = i / SEG, s = on * amp * Math.sin(f * 9 - t * .7) * (.3 + .7 * Math.abs(2 * f - 1)); spine.push([base[i][0] - (b[1] - a[1]) / d * s, base[i][1] + (b[0] - a[0]) / d * s]); fat.push(1 + on * .2 * Math.pow(Math.max(0, Math.sin(f * 13 - t * 1.1)), 2)); }
  }
  const active = p => p.links.reduce((n, l) => n + (l.to > 0 || l.m > .01), 0);
  const join = (l, sec) => { if (l.to > 0) { l.end = Math.max(l.end, t + sec); return true; } if (l.m < .01 && (active(l.a) >= LINKS || active(l.b) >= LINKS)) return false; l.to = 1; l.end = t + sec; return true; };
  const cleave = (p, sec) => { p.splitTo = 1; p.splitEnd = t + sec; if (p.split < .01) p.axis += rnd(-.3, .3); };
  const big = P.filter(p => p.R > 13);

  const inside = (p, x, y, pad = 2) => { const dx = x - p.x, dy = y - p.y, r = Math.hypot(dx, dy), a = ((Math.atan2(dy, dx) - p.a) / TAU % 1 + 1) % 1; return r < p.reach[Math.floor(a * 24) % 24] + pad; };
  const find = (x, y, not) => { let best = null, d = 1e9; for (const p of P) { if (p === not) continue; const q = Math.hypot(x - p.x, y - p.y) / p.size; if (q < d && inside(p, x, y, 3)) { d = q; best = p; } } return best; };
  const world = (p, x, y) => { const c = Math.cos(p.a), s = Math.sin(p.a); return [p.x + c * x - s * y, p.y + s * x + c * y]; };

  function step(dt) {
    t += dt; worm();
    if (!calm) {
      if (t > nextM) { nextM = t + .22; if (pairs.filter(l => l.to > 0).length < pairs.length * FEEL.merged) join(pairs[Math.random() * pairs.length | 0], rnd(...FEEL.hold)); }
      if (t > nextS && big.length) { nextS = t + .5; if (big.filter(p => p.splitTo > 0).length < big.length * FEEL.split) cleave(big[Math.random() * big.length | 0], rnd(...FEEL.hold)); }
    }
    for (const l of all) {
      if (l.to && t > l.end) l.to = 0;
      const A = world(l.a, l.ax, l.ay), B = world(l.b, l.bx, l.by); l.A = A; l.B = B; l.far = Math.hypot(A[0] - B[0], A[1] - B[1]);
      if (l.far > FEEL.string) { l.to = 0; l.m = 0; }
      l.m += Math.sign(l.to - l.m) * Math.min(Math.abs(l.to - l.m), dt / FEEL.join);
    }
    for (let i = all.length; i-- > pairs.length;) if (all[i].m <= 0 && all[i].to === 0) { const l = all[i]; all.splice(i, 1); l.a.links.splice(l.a.links.indexOf(l), 1); l.b.links.splice(l.b.links.indexOf(l), 1); }
    for (const p of P) {
      if (p.splitTo && t > p.splitEnd) p.splitTo = 0; p.split += Math.sign(p.splitTo - p.split) * Math.min(Math.abs(p.splitTo - p.split), dt / .7);
      const ratio = 1 - .87 * SET.bounce, sk = SET.speed * p.f, sc = 2 * Math.sqrt(sk) * ratio; let tx = p.hx, ty = p.hy, ta = 0;
      if (!calm) { const m = (p.links.length ? 4 : 9) * SET.idle; tx += m * Math.sin(t * .5 * p.f + p.ph); ty += m * Math.sin(t * .43 * p.f + p.ph2); ta = .03 * SET.idle * Math.sin(t * .37 * p.f + p.ph2); }
      let q1 = 0, q2 = 0, lx = 0, ly = 0, tw = 0, pf = 0, rip = 0;                                       // what the cursor asks of this bubble right now
      if (mouse.on) {
        const dx = p.x - mouse.cx, dy = p.y - mouse.cy, r = Math.hypot(dx, dy) || 1, ang = ((Math.atan2(-dy, -dx) - p.a) / TAU % 1 + 1) % 1, edge = p.reach[Math.floor(ang * 24) % 24], gap = Math.max(0, r - edge) / SET.reach, w = Math.exp(-gap * gap * 2);
        if (w > .01) {
          const side = Math.min(1, r / (edge + 1)), v = Math.hypot(mouse.vx, mouse.vy), a = side * side, b = (1 - a * .6) * Math.min(1, v / 700), ux = dx / r, uy = dy / r, mx = mouse.vx / (v || 1), my = mouse.vy / (v || 1);
          q1 = -w * (a * (ux * ux - uy * uy) + b * (mx * mx - my * my)); q2 = -w * (a * 2 * ux * uy + b * 2 * mx * my); const g = SET.squish / Math.max(1, Math.hypot(q1, q2)); q1 *= g; q2 *= g;
          const far = SET.lean < 0 ? Math.min(-SET.lean, r * .5) * -1 : SET.lean; lx = ux * w * side * far; ly = uy * w * side * far;
          pf = SET.puff * w * Math.min(16, p.R * .4); rip = SET.ripple * w * Math.min(12, p.R * .4) * Math.sin(r * .022 - t * 4.2); tw = SET.twist * w;
          if (SET.cleave && r < edge && p.R > 9 && (v > 40 || p.splitTo)) { if (!p.splitTo) cleave(p, SET.cleave); else p.splitEnd = t + SET.cleave; }
        }
      }
      const keep = SET.memory ? Math.exp(-dt / SET.memory) : 0, hold = (n, x) => p.m[n] = Math.abs(x) >= Math.abs(p.m[n]) * keep ? x : p.m[n] * keep;                         // dough keeps the dent for a while
      { const now = Math.hypot(q1, q2), old = Math.hypot(p.m[0], p.m[1]) * keep; if (now >= old) { p.m[0] = q1; p.m[1] = q2; } else { p.m[0] *= keep; p.m[1] *= keep; } q1 = p.m[0]; q2 = p.m[1]; }
      { const now = Math.hypot(lx, ly), old = Math.hypot(p.m[2], p.m[3]) * keep; if (now >= old) { p.m[2] = lx; p.m[3] = ly; } else { p.m[2] *= keep; p.m[3] *= keep; } tx += p.m[2]; ty += p.m[3]; }
      ta += hold(4, tw); pf = hold(5, pf) + rip;
      p.vx += ((tx - p.x) * sk - p.vx * sc) * dt; p.vy += ((ty - p.y) * sk - p.vy * sc) * dt; p.va += ((ta - p.a) * sk - p.va * sc) * dt;
      p.v1 += ((q1 - p.e1) * sk - p.v1 * sc) * dt; p.v2 += ((q2 - p.e2) * sk - p.v2 * sc) * dt; p.e1 += p.v1 * dt; p.e2 += p.v2 * dt; p.vpuff += ((pf - p.puff) * sk - p.vpuff * sc) * dt; p.puff += p.vpuff * dt;
    }
    for (const l of all) if (l.m > .05 && l.far > 1) {                     // melted bubbles pull on each other
      const f = l.m * 22, dx = l.B[0] - l.A[0], dy = l.B[1] - l.A[1]; { l.a.vx += dx * f * l.a.light * dt; l.a.vy += dy * f * l.a.light * dt; } { l.b.vx -= dx * f * l.b.light * dt; l.b.vy -= dy * f * l.b.light * dt; }
    }
    for (const p of P) { p.x += p.vx * dt; p.y += p.vy * dt; p.a += p.va * dt; const e = Math.min(.65, Math.hypot(p.e1, p.e2)), h = Math.atan2(p.e2, p.e1) / 2; p.st = Math.exp(e); p.dirx = Math.cos(h); p.diry = Math.sin(h); }

  }

  // ---- drawing ----
  const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s)); return s; };
  const pr = gl.createProgram(); gl.attachShader(pr, sh(gl.VERTEX_SHADER, VERT)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, '#version 300 es\n' + FRAG.replace(/\/\*view:(\w+)\*\//g, (_, place) => views?.[place] ?? ''))); gl.bindAttribLocation(pr, 0, 'q'); gl.linkProgram(pr); if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(pr)); gl.useProgram(pr);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); const loc = gl.getAttribLocation(pr, 'q'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  const wp = gl.createProgram(); gl.attachShader(wp, sh(gl.VERTEX_SHADER, `#version 300 es
in vec4 q; uniform sampler2D uFlow; out vec2 v; out float x; void main(){ v = q.zw; x = q.x / ${W}.; vec2 p = q.xy; gl_Position = vec4(p.x / ${W / 2}. - 1., 1. - p.y / ${H / 2}., 0., 1.); }`)); gl.attachShader(wp, sh(gl.FRAGMENT_SHADER, `#version 300 es
precision highp float; uniform sampler2D uWorm; in vec2 v; in float x; out vec4 o; ${WAVE} void main(){ o = texture(uWorm, v) * shown(x); }`)); gl.linkProgram(wp); if (!gl.getProgramParameter(wp, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(wp));
  const wv = gl.createVertexArray(), wb = gl.createBuffer(), mesh = new Float32Array((SEG + 1) * 8); gl.bindVertexArray(wv); gl.bindBuffer(gl.ARRAY_BUFFER, wb); const wq = gl.getAttribLocation(wp, 'q'); gl.enableVertexAttribArray(wq); gl.vertexAttribPointer(wq, 4, gl.FLOAT, false, 0, 0); gl.bindVertexArray(null); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  const wt = gl.createTexture(); gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, wt); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  gl.useProgram(wp); gl.uniform1i(gl.getUniformLocation(wp, 'uWorm'), 5); gl.useProgram(pr);
  const u = n => gl.getUniformLocation(pr, n), tex = (unit, name, min, mag) => { const x = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, x); gl.uniform1i(u(name), unit); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, min], [gl.TEXTURE_MAG_FILTER, mag], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); };
  tex(0, 'uData', gl.NEAREST, gl.NEAREST); tex(1, 'uTiles', gl.NEAREST, gl.NEAREST); tex(2, 'uSdf', gl.LINEAR, gl.LINEAR); tex(3, 'uCol', gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR); gl.uniform1i(u('uFlow'), 6); tex(4, 'uTop', gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR);
  gl.uniform2f(u('uAtlas'), data.aw, data.ah); const uAll = u('uAll'), uGoo = u('uGoo'), uIdle = u('uIdle'), uT = u('uT'), uSize = u('uSize'), uView = u('uView'), N = P.length, buf = new Float32Array(N * ROWS * 4), tiles = new Uint16Array(TX * TY * NEAR), dist = new Float32Array(TX * TY * NEAR);

  gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float');
  const make = (w, h) => { const x = gl.createTexture(), f = gl.createFramebuffer(); gl.activeTexture(gl.TEXTURE8); gl.bindTexture(gl.TEXTURE_2D, x); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, w, h, 0, gl.RGBA, gl.HALF_FLOAT, null); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, x, 0); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); return { x, f, w, h }; }, two = (w, h) => [make(w, h), make(w, h)];
  const state = two(GX, GY); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  const HEAD = `#version 300 es
precision highp float; uniform sampler2D a, b, c; uniform vec4 uFrom, uPull; uniform float dt, uT; uniform vec3 uSet; out vec4 o; const vec2 G = vec2(${GX}., ${GY}.), WH = vec2(${W}., ${H}.); vec2 ex = vec2(1. / ${GX}., 0.), ey = vec2(0., 1. / ${GY}.);
float edge(vec2 q){ vec2 k = min(q, G - q); return step(1., min(k.x, k.y)); }
float finger(vec2 p){ vec2 v = uFrom.zw - uFrom.xy; vec2 d = p - uFrom.xy - v * clamp(dot(p - uFrom.xy, v) / max(dot(v, v), 1.), 0., 1.); return exp(-dot(d, d) / uSet.x); }
`, pass = code => { const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, VERT)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, HEAD + code)); gl.bindAttribLocation(p, 0, 'q'); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(p)); const L = {}; for (const n of ['a', 'b', 'c', 'uFrom', 'uPull', 'dt', 'uT', 'uSet']) L[n] = gl.getUniformLocation(p, n); return { p, L }; };
  const F = n => Number(n).toFixed(4);
  // the only thing kept on the grid is z: how melted each spot is
  const ride = pass(`void main(){ vec2 u = gl_FragCoord.xy / G, p = u * WH; float m = texture(a, u).z; o = vec4(0., 0., max(m * exp(-dt / uSet.y), min(1., finger(p) * 1.25) * uPull.w * uSet.z), 0.); }`);
  const go = (q, to, A, B, C, set) => { gl.useProgram(q.p); [A, B, C].forEach((x, i) => { if (!x) return; gl.activeTexture(gl.TEXTURE8 + i); gl.bindTexture(gl.TEXTURE_2D, x.x); gl.uniform1i(q.L['abc'[i]], 8 + i); }); set && set(q.L); gl.bindFramebuffer(gl.FRAMEBUFFER, to.f); gl.viewport(0, 0, to.w, to.h); gl.drawArrays(gl.TRIANGLES, 0, 3); };
  function liquid(dt) {
    const ox = mouse.cx, oy = mouse.cy; let vx = 0, vy = 0, wet = 0; if (mouse.on) { mouse.cx += (mouse.x - ox) * .4; mouse.cy += (mouse.y - oy) * .4; vx = (mouse.cx - ox) / dt; vy = (mouse.cy - oy) / dt; const v = Math.hypot(vx, vy), k = Math.min(1, 1900 / (v + 1)); vx *= k; vy *= k; wet = Math.max(SET.hover, Math.min(1, v / 420)); if (v > 8 || SET.ripple || SET.hover) busy = t; } mouse.vx += (vx - mouse.vx) * .25; mouse.vy += (vy - mouse.vy) * .25;
    if (t - busy > FEEL.sleep) return; gl.disable(gl.BLEND);
    const cur = L => { gl.uniform1f(L.dt, dt); gl.uniform1f(L.uT, t); gl.uniform3f(L.uSet, SET.path ** 2, SET.stay * .55, SET.melt); gl.uniform4f(L.uFrom, ox, oy, mouse.cx, mouse.cy); gl.uniform4f(L.uPull, vx, vy, wet > .02 ? 1 : 0, wet); };
    go(ride, state[1], state[0], null, null, cur); state.reverse(); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }
  const flowUnit = () => { gl.activeTexture(gl.TEXTURE6); gl.bindTexture(gl.TEXTURE_2D, state[0].x); };
  // k runs from 0 to 1 while a picture arrives (or leaves)
  const change = { k: 1, dir: 1, arriving: true, wait: 0 }, moving = () => change.k < 1;
  const shown = x => { const f = ease(Math.max(0, Math.min(1, (change.k * (1 + CHANGE.wave) - (change.dir > 0 ? x : 1 - x)) / CHANGE.wave))); return change.arriving ? f : 1 - f; };
  const showWave = p => gl.uniform4f(gl.getUniformLocation(p, 'uShow'), change.k, change.dir, CHANGE.wave, change.arriving ? 1 : 0);
  function draw() {
    buf.fill(0); tiles.fill(0); dist.fill(1e9); const put = (i, r, a, b, c, d) => { const k = (r * N + i) * 4; buf[k] = a; buf[k + 1] = b; buf[k + 2] = c; buf[k + 3] = d; };
    for (const p of P) {
      const here = shown(Math.max(0, Math.min(1, p.hx / W + (p.late - .5) * .12))); if (here < .003) continue;
      const wave = Math.sin(t * 1.15 * FEEL.pace - p.hx * .0042 + p.ph * .25), own = Math.sin(t * .8 * FEEL.pace * p.f + p.ph), b = (calm ? 0 : (wave * .6 + own * .7) * Math.min(6.5, 1 + p.R * .17) * SET.breath) + p.puff - (1 - here) * (p.R * 1.15 + 9);
      put(p.i, 0, p.x, p.y, p.a, b); put(p.i, 1, p.ax, p.ay, p.ox, p.oy); put(p.i, 2, p.w, p.h, p.R, ease(p.split)); put(p.i, 3, p.dir, p.axis, p.ph, p.fill); put(p.i, FAST, p.dirx, p.diry, p.st, 0);
      const gr = 14 + Math.max(0, b) + (SET.melt || SET.always ? SET.fill * 1.6 + Math.max(0, SET.goo - 30) * .5 : 0) + (p.st - 1) * p.size; let x0 = p.x - p.ox - gr, x1 = p.x - p.ox + p.w + gr, y0 = p.y - p.oy - gr, y1 = p.y - p.oy + p.h + gr, n = 0;
      for (const l of p.links) if (l.m > .002 && n < LINKS) {
        const me = l.a === p, o = me ? l.b : l.a; put(p.i, 4 + n * 2, o.i, ease(l.m), l.L, FEEL.string); put(p.i, 5 + n * 2, l.A[0], l.A[1], l.B[0], l.B[1]); n++;
        if (l.far > 8) { x0 = Math.min(x0, l.A[0] - 20, l.B[0] - 20); x1 = Math.max(x1, l.A[0] + 20, l.B[0] + 20); y0 = Math.min(y0, l.A[1] - 20, l.B[1] - 20); y1 = Math.max(y1, l.A[1] + 20, l.B[1] + 20); }
      }
      if (x1 < 0 || y1 < 0) continue;
      for (let ty = Math.max(0, y0 / TILE | 0); ty <= Math.min(TY - 1, y1 / TILE | 0); ty++) for (let tx = Math.max(0, x0 / TILE | 0); tx <= Math.min(TX - 1, x1 / TILE | 0); tx++) {
        const dx = (tx + .5) * TILE - p.x, dy = (ty + .5) * TILE - p.y, a = ((Math.atan2(dy, dx) - p.a) / TAU % 1 + 1) % 1, d = Math.hypot(dx, dy) - p.reach[Math.floor(a * 24) % 24], o = (ty * TX + tx) * NEAR;
        let k = NEAR - 1; if (d >= dist[o + k]) continue; while (k > 0 && dist[o + k - 1] > d) { dist[o + k] = dist[o + k - 1]; tiles[o + k] = tiles[o + k - 1]; k--; } dist[o + k] = d; tiles[o + k] = p.i + 1;
      }
    }
    gl.activeTexture(gl.TEXTURE0); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, N, ROWS, 0, gl.RGBA, gl.FLOAT, buf);
    gl.activeTexture(gl.TEXTURE1); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16UI, TX * NEAR / 4, TY, 0, gl.RGBA_INTEGER, gl.UNSIGNED_SHORT, tiles);
    flowUnit(); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.useProgram(pr); gl.disable(gl.BLEND); gl.uniform1f(uT, calm ? 0 : t); gl.uniform1f(uIdle, SET.idle); gl.uniform1i(uView, view); gl.uniform1f(uAll, Math.max(SET.always, moving() ? Math.sin(change.k * Math.PI) * CHANGE.goo : 0)); showWave(pr); gl.uniform4f(uGoo, SET.goo, SET.blend, SET.fill, SET.drip); gl.uniform2f(uSize, canvas.width, canvas.height); gl.viewport(0, 0, canvas.width, canvas.height); gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (!R0 || view) return;
    for (let i = 0; i <= SEG; i++) { const a = spine[Math.max(0, i - 1)], b = spine[Math.min(SEG, i + 1)], d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, w = data.half * fat[i], nx = -(b[1] - a[1]) / d * w, ny = (b[0] - a[0]) / d * w; mesh.set([spine[i][0] - nx, spine[i][1] - ny, i / SEG, 0, spine[i][0] + nx, spine[i][1] + ny, i / SEG, 1], i * 8); }
    gl.useProgram(wp); showWave(wp); gl.enable(gl.BLEND); gl.bindVertexArray(wv); gl.bindBuffer(gl.ARRAY_BUFFER, wb); gl.bufferData(gl.ARRAY_BUFFER, mesh, gl.DYNAMIC_DRAW); gl.drawArrays(gl.TRIANGLE_STRIP, 0, (SEG + 1) * 2); gl.bindVertexArray(null);
  }
  let view = 0, watching = [], closed = false, loaded = false, running = false, playing = true; const awake = () => !closed && visible && (playing || moving()) && ((idle && !calm) || moving() || t - busy < FEEL.sleep);
  function frame(now) {
    if (!awake()) { running = false; return; } requestAnimationFrame(frame); if (!moving() && t - busy > FEEL.sleep && now - last < 38) return;      // nobody touching it: slow, light drawing
    const dt = Math.min(.05, (now - last) / 1000 || .016); last = now; step(dt); if (moving()) { if (change.wait > 0) change.wait -= dt; else change.k = Math.min(1, change.k + dt / CHANGE.seconds); } owed = Math.min(owed + dt, 2.01 / 60); while (owed >= 1 / 60) { liquid(1 / 60); owed -= 1 / 60; } draw();
  }
  const kick = () => { if (!running && awake()) { running = true; last = performance.now(); requestAnimationFrame(frame); } };

  // ---- the cursor is a finger pressing on jelly ----
  const at = e => { const r = canvas.getBoundingClientRect(); return [(e.clientX - r.left) / r.width * W, (e.clientY - r.top) / r.height * H]; };
  const move = e => { [mouse.x, mouse.y] = at(e); if (!mouse.on) { mouse.cx = mouse.x; mouse.cy = mouse.y; mouse.on = true; } busy = t; kick(); };
  canvas.addEventListener('pointermove', move); canvas.addEventListener('pointerdown', move);
  for (const n of ['pointerleave', 'pointercancel']) canvas.addEventListener(n, () => { mouse.on = false; }); canvas.addEventListener('pointerup', e => { if (e.pointerType !== 'mouse') mouse.on = false; });

  const load = async (unit, src, mip, pre) => { const im = new Image(); im.src = src; await im.decode(); gl.activeTexture(gl.TEXTURE0 + unit); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, pre); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, im); if (mip) gl.generateMipmap(gl.TEXTURE_2D); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); };
  const fit = () => { canvas.width = Math.min(FEEL.width, Math.round(canvas.clientWidth * devicePixelRatio)); canvas.height = Math.round(canvas.width * H / W); };
  const ready = Promise.all([load(2, data.sdf, false, false), load(3, data.col, true, false), load(4, data.top, true, true), R0 && load(5, data.wormtex, true, true)]).then(() => {
    for (let i = 0; i < 540; i++) step(1 / 90); fit(); loaded = true; draw(); if (closed) return; const size = new ResizeObserver(() => { fit(); step(0); draw(); }); size.observe(canvas);
    const seen = new IntersectionObserver(([e]) => { visible = e.isIntersecting; kick(); }); seen.observe(canvas); watching = [size, seen];
  });
  return { canvas, ready,
    // change some numbers while it runs; the others go back to MIX
    tune: mix => { Object.assign(SET, MIX, mix); busy = t; kick(); },
    look: n => { view = n; if (loaded) draw(); },
    // gives the graphics memory back
    close: () => { closed = true; for (const w of watching) w.disconnect(); gl.getExtension('WEBGL_lose_context')?.loseContext(); },
    // dir: 1 sweeps left to right, -1 right to left, 0 changes at once
    play: (on, dir = 0) => {
      playing = on; if (!on) mouse.on = false;
      const cut = !dir || calm, turned = moving();
      change.arriving = on; change.dir = dir || 1; change.k = cut ? 1 : turned ? 1 - change.k : 0; change.wait = cut || !on || turned ? 0 : CHANGE.wait;
      if (cut && loaded) draw(); kick();
    } };
}
