// What stands behind the desk: the elevation of the walnut room's wall, object for object at its
// true place, framed as a drawing sheet, with a floor plan of the same room hanging far beyond.
import * as THREE from 'three';
import { V, rng, backdrop, additive, mesh, clock, resolution, DUR, PI2 } from '../common.js';
import { DESK } from '../layout.js';
import { Draft, S, st, C } from './ink.js';
import { gearPts, coilPts } from './wire.js';

const WALL = -5.45;
const mm = (u) => String(Math.round(u * 100));

export function buildSky(scene) {
  backdrop(scene, `
    float h = d.y;
    c = mix(vec3(0.0009,0.0022,0.0085), vec3(0.0017,0.0068,0.027), exp(-pow(h*2.2, 2.0)));
    float blot = fbm(d*3.4);
    c *= 0.62 + 0.8*blot;
    c += vec3(0.0004,0.0016,0.006)*pow(fbm(d*11.0 + 4.0), 3.0)*3.0;
    c += (vnoise(d*520.0) - 0.5)*0.0011;
    c += vec3(0.2,0.36,0.8)*pow(vnoise(d*230.0), 34.0)*0.5;`);

  // the squared paper the room is set out on: floor and wall
  const grid = (axis, k) => additive(new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: { uTime: clock, uK: { value: k }, uRes: resolution },
    vertexShader: `varying vec3 vW; void main(){ vec4 w = modelMatrix*vec4(position,1.0); vW = w.xyz; gl_Position = projectionMatrix*viewMatrix*w; }`,
    fragmentShader: `varying vec3 vW; uniform float uTime, uK; uniform vec2 uRes;
      float grid(vec2 p, float s){ vec2 q = p/s; vec2 w = max(fwidth(q)*max(uRes.y/1080.0, 1.0), vec2(1e-5)); vec2 g = abs(fract(q-0.5)-0.5)/w;
        return (1.0 - min(min(g.x,g.y), 1.0)) * (1.0 - smoothstep(0.16, 0.42, max(w.x,w.y))); }
      void main(){ vec2 p = ${axis === 'xz' ? 'vW.xz' : 'vW.xy'};
        float a = grid(p, 0.2)*0.025 + grid(p, 1.0)*0.085 + grid(p, 5.0)*0.28;
        float r = length(p - vec2(0.0, ${axis === 'xz' ? '2.0' : '3.4'}));
        float ph = fract(r*0.045 - uTime*9.0/${DUR.toFixed(1)});
        a *= exp(-r/34.0) * (1.0 + 1.6*pow(max(0.0, 1.0-abs(ph-0.5)*7.0), 2.0));
        gl_FragColor = vec4(vec3(0.04,0.2,0.9)*uK, a); }`,
  }));
  mesh(scene, new THREE.PlaneGeometry(220, 220), grid('xz', 0.9), { p: [0, DESK.floor, 30], r: [-Math.PI / 2, 0, 0], cast: false });
  mesh(scene, new THREE.PlaneGeometry(220, 120), grid('xy', 0.55), { p: [0, 40, WALL - 0.07], cast: false });
}

export function buildWalls({ scene, ink, solids }) {
  const w = ink.on(V(0, 0, WALL));
  const f = ink.on(V(0, 0, -5.28)); // faces of the things hung on the wall
  const panel = (x, y, ww, hh) => solids.add('panel', new THREE.BoxGeometry(ww, hh, 0.04), { p: [x, y, -5.34], outline: null });

  slats(w);
  trim(w);
  stringLights(f);
  pinboard(f, panel);
  shelf(f, panel);
  pegboard(f, panel);
  prints(f, panel);
  library(f, panel);
  windowView(scene, f, panel);
  floorLamps(ink);
  datums(f);
  border(w);
  underDesk(f, panel);
  farPlan(ink);
}

// acoustic slats behind the desk
function slats(w) {
  const s = st(S.faint, { wave: 0.9 });
  for (let x = -10.5 + 0.14; x < 8.35; x += 0.34) {
    w.line(x - 0.1, -0.92, x - 0.1, 12.4, s);
    w.line(x + 0.1, -0.92, x + 0.1, 12.4, s);
  }
  w.line(-10.57, -0.92, -10.57, 12.4, S.thin).line(-10.43, -0.92, -10.43, 12.4, S.thin);
}

function trim(w) {
  for (const y of [-0.93, -1.27]) w.line(-23, y, 31.5, y, S.med);
  w.line(-23, -1.1, 31.5, -1.1, S.centre);
  for (let x = -23; x < 31.5; x += 0.45) w.line(x, -1.27, x + 0.34, -0.93, S.faint);
}

function stringLights(f) {
  const hooks = [-10.4, -6.1, -2.0, 2.2, 5.3];
  for (let h = 0; h < hooks.length - 1; h++) {
    const a = hooks[h], b = hooks[h + 1];
    const pt = (t) => [a + (b - a) * t, 7.15 - 0.55 * 4 * t * (1 - t)];
    f.path(Array.from({ length: 25 }, (_, i) => pt(i / 24)), S.thin);
    const n = Math.round((b - a) / 0.55);
    for (let i = 0; i < n; i++) {
      const [x, y] = pt((i + 0.5) / n);
      f.box(x, y - 0.045, 0.07, 0.08, S.ext);
      f.ellipse(x, y - 0.15, 0.05, 0.068, S.gold);
      f.ellipse(x, y - 0.15, 0.11, 0.13, S.faint);
    }
    f.circle(a, 7.15, 0.05, S.dim, 8);
  }
}

// little drawings pinned to the board and hung in the frames
const art = {
  gears(d, w, h) {
    const r = Math.min(w, h) * 0.2;
    d.path(gearPts(-r * 0.62, -r * 0.2, r, 18), S.thin, true).path(gearPts(r * 0.94, r * 0.4, r * 0.56, 10, 0.2), S.thin, true);
    for (const [x, y, rr] of [[-r * 0.62, -r * 0.2, r], [r * 0.94, r * 0.4, r * 0.56]]) d.circle(x, y, rr, S.centre).circle(x, y, rr * 0.22, S.med).cross(x, y, rr * 1.25, S.hair);
  },
  iso(d, w, h) {
    const s = Math.min(w, h) * 0.3, c = Math.cos(Math.PI / 6) * s, k = s * 0.5;
    const P = { t: [0, s], tl: [-c, k], tr: [c, k], m: [0, 0], bl: [-c, -k], br: [c, -k], b: [0, -s] };
    d.path([P.t, P.tr, P.br, P.b, P.bl, P.tl], S.med, true).path([P.tl, P.m, P.tr], S.med).path([P.m, P.b], S.med);
    d.path([P.t, P.m], S.hidden).path([P.bl, P.m], S.hidden);
    d.ellipse(0, s * 0.5, s * 0.46, s * 0.26, S.thin);
    d.hatch([P.m, P.tr, P.br, P.b], 60, s * 0.09, S.hair);
  },
  screw(d, w, h) {
    const s = Math.min(w, h) * 0.3;
    const thread = [];
    for (let i = 0; i <= 14; i++) thread.push([(i % 2 ? 0.3 : 0.22) * s, s * 0.55 - i * s * 0.1]);
    for (const sx of [1, -1]) d.path(thread.map(([x, y]) => [x * sx, y]), S.med);
    d.path([[-0.62 * s, 0.55 * s], [-0.45 * s, s], [0.45 * s, s], [0.62 * s, 0.55 * s]], S.med, true);
    d.line(-0.22 * s, -0.85 * s, 0, -1.05 * s, S.med).line(0.22 * s, -0.85 * s, 0, -1.05 * s, S.med);
    d.line(0, -1.2 * s, 0, 1.2 * s, S.centre);
    d.hatch([[-0.62 * s, 0.55 * s], [-0.45 * s, s], [0.45 * s, s], [0.62 * s, 0.55 * s]], 45, s * 0.09, S.hair);
  },
  droste(d, w, h) {
    const W = w * 0.62, H = h * 0.48;
    for (let i = 0; i < 6; i++) {
      const s = Math.pow(0.66, i);
      d.rect(-W / 2 + (W - W * s) * 0.55, -H / 2 + (H - H * s) * 0.55, W * s, H * s, i ? S.thin : S.med);
    }
    for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) d.line((sx * W) / 2, (sy * H) / 2, W * 0.05, H * 0.05, S.hair);
  },
  spiral(d, w, h) {
    let s = Math.min(w, h) * 0.46, x = -s * 0.8, y = -s * 0.5, a = 180;
    let cx = x + s, cy = y;
    for (let i = 0; i < 7; i++) {
      d.arc(cx, cy, s, a, a - 90, S.med);
      d.rect(cx - (i % 4 === 0 || i % 4 === 3 ? s : 0), cy - (i % 4 > 1 ? s : 0), s, s, S.hair);
      const end = ((a - 90) * Math.PI) / 180;
      const ex = cx + Math.cos(end) * s, ey = cy + Math.sin(end) * s;
      s *= 0.618;
      a -= 90;
      cx = ex - Math.cos(end) * s;
      cy = ey - Math.sin(end) * s;
    }
  },
};

function pinboard(f, panel) {
  const x = -7.35, y = 3.75, w = 4.4, h = 4.8;
  panel(x, y, w, h);
  f.rrect(x, y, w, h, 0.12, S.heavy).rrect(x, y, w - 0.3, h - 0.3, 0.05, S.med);
  const R = rng(23), pins = [];
  const card = (px, py, cw, ch, rz, content, title) => {
    const c = Math.cos(rz), s = Math.sin(rz);
    const d = f.ink.on(V(px, py, -5.26 + R() * 0.015), V(c, s, 0), V(-s, c, 0));
    d.rect(-cw / 2, -ch / 2, cw, ch, S.med).rect(-cw / 2 + 0.06, -ch / 2 + 0.06, cw - 0.12, ch - 0.12, S.hair);
    content?.(d.at(0, 0.06), cw, ch);
    if (title) d.text(title, 0, -ch / 2 + 0.11, 0.07, { align: 'c', c: C.pale });
    const pin = [px - s * (ch / 2 - 0.12) + (R() - 0.5) * 0.15, py + c * (ch / 2 - 0.12)];
    pins.push(pin);
    f.circle(pin[0], pin[1], 0.07, S.gold, 14).circle(pin[0] - 0.015, pin[1] + 0.015, 0.025, S.dim, 8);
  };
  const notes = (lines) => (d, cw, ch) => {
    d.line(-cw / 2 + 0.08, ch / 2 - 0.34, cw / 2 - 0.08, ch / 2 - 0.34, S.ext);
    lines.forEach((l, i) => d.text(l, -cw / 2 + 0.11, ch / 2 - 0.28 - i * 0.16, i ? 0.065 : 0.078, { c: i ? C.white : C.pale }));
  };
  card(x - 1.2, y + 1.2, 1.15, 1.34, 0.06, art.droste, 'FIG. 1  NEST');
  card(x + 0.2, y + 1.38, 1.1, 1.28, -0.05, art.screw, 'M6 SCREW');
  card(x + 1.38, y + 0.85, 1.0, 1.17, 0.09, art.gears, 'Z18 / Z10');
  card(x - 1.3, y - 0.36, 1.02, 1.19, -0.08, art.spiral, 'PHI 1.618');
  card(x + 1.15, y - 0.75, 1.15, 1.34, 0.04, art.iso);
  card(x + 0.02, y - 0.02, 1.35, 0.85, 0.03, notes(['TO DO', '1. CHECK RECURSION', '2. SHARPEN 2H', '3. MORE COFFEE']));
  card(x - 0.1, y - 1.02, 0.7, 0.7, 0.12, notes(['IDEA', 'DRAW THE', 'ROOM I AM IN']));
  card(x - 1.45, y - 1.6, 0.74, 0.74, -0.04, notes(['CALL', 'PRINT SHOP', 'A0 × 5']));
  card(x - 0.02, y - 1.78, 1.2, 0.76, -0.1, notes(['SCALE 1:5', 'EACH SCREEN HOLDS', 'THE NEXT SHEET']));
  for (const [a, b] of [[0, 5], [5, 2], [5, 4], [5, 3], [1, 5]]) {
    const p = pins[a], q = pins[b], m = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2 - 0.1];
    f.bez(p, m, m, q, st(S.dim, { c: C.amber }), 16);
  }
  // brass picture light over the board
  f.rrect(x, y + h / 2 + 0.62, 1.9, 0.26, 0.12, S.gold).line(x, y + h / 2, x, y + h / 2 + 0.5, S.gold);
  for (let i = -3; i <= 3; i++) f.line(x + i * 0.25, y + h / 2 + 0.46, x + i * 0.4, y + h / 2 - 0.1, st(S.ext, { dash: 1 }));
  f.dim(x - w / 2, y - h / 2, x + w / 2, y - h / 2, -0.34, '440', 0.19);
}

function succulent(f, x, y, s) {
  f.path([[x - 0.2 * s, y], [x + 0.2 * s, y], [x + 0.28 * s, y + 0.4 * s], [x - 0.28 * s, y + 0.4 * s]], S.med, true);
  f.line(x - 0.26 * s, y + 0.34 * s, x + 0.26 * s, y + 0.34 * s, S.thin);
  for (let i = -4; i <= 4; i++) {
    const a = Math.PI / 2 - i * 0.3, l = (0.34 - Math.abs(i) * 0.02) * s;
    const tx = x + Math.cos(a) * l, ty = y + 0.4 * s + Math.sin(a) * l * 0.9;
    f.bez([x, y + 0.4 * s], [x + Math.cos(a + 0.3) * l * 0.7, y + 0.4 * s + Math.sin(a + 0.3) * l * 0.6], [tx, ty], [tx, ty], S.thin, 8);
    f.bez([x, y + 0.4 * s], [x + Math.cos(a - 0.3) * l * 0.7, y + 0.4 * s + Math.sin(a - 0.3) * l * 0.6], [tx, ty], [tx, ty], S.thin, 8);
  }
}

function shelf(f, panel) {
  const y = 6.28;
  panel(0, y, 7, 0.14);
  f.rect(-3.5, y - 0.07, 7, 0.14, S.heavy);
  for (const x of [-3, 3]) f.path([[x, y - 0.07], [x, y - 0.6], [x - 0.35, y - 0.07]], S.med).circle(x - 0.02, y - 0.5, 0.03, S.dim, 8);
  const top = y + 0.07;
  succulent(f, -2.9, top, 0.85);
  succulent(f, 2.95, top, 0.7);
  const R = rng(33);
  let x = -2.25;
  for (let i = 0; i < 7; i++) {
    const w = 0.13 + R() * 0.13, h = 0.62 + R() * 0.42;
    panel(x + w / 2, top + h / 2, w, h);
    f.rrect(x + w / 2, top + h / 2, w, h, 0.02, S.med);
    for (const k of [0.07, 0.11, h - 0.09]) f.line(x + 0.02, top + k, x + w - 0.02, top + k, S.gold);
    f.rect(x + 0.025, top + h * 0.42, w - 0.05, h * 0.38, S.hair);
    x += w + 0.012;
  }
  // armillary sphere
  const a = [0.35, top + 0.52];
  f.circle(a[0], a[1], 0.34, S.gold).ellipse(a[0], a[1], 0.34, 0.1, S.dim).ellipse(a[0], a[1], 0.12, 0.34, S.dim).circle(a[0], a[1], 0.09, S.med);
  f.line(a[0] - 0.4, a[1] - 0.25, a[0] + 0.4, a[1] + 0.25, S.centre).path([[a[0] - 0.2, top], [a[0] + 0.2, top], [a[0] + 0.04, top + 0.18], [a[0] - 0.04, top + 0.18]], S.gold, true);
  // rangefinder camera
  panel(1.55, top + 0.24, 0.86, 0.46);
  f.rrect(1.55, top + 0.24, 0.86, 0.46, 0.07, S.med).rect(1.12, top + 0.38, 0.86, 0.12, S.thin);
  for (const r of [0.17, 0.145, 0.1, 0.05]) f.circle(1.5, top + 0.21, r, r > 0.15 ? S.heavy : S.thin);
  f.box(1.82, top + 0.54, 0.11, 0.07, S.gold).box(1.27, top + 0.4, 0.16, 0.08, S.thin);
  // bottle of dried grass
  const v = 2.25;
  f.path([[v - 0.15, top], [v + 0.15, top], [v + 0.19, top + 0.12], [v + 0.19, top + 0.36], [v + 0.07, top + 0.52], [v + 0.055, top + 0.72], [v - 0.055, top + 0.72], [v - 0.07, top + 0.52], [v - 0.19, top + 0.36], [v - 0.19, top + 0.12]], S.med, true);
  for (let i = 0; i < 11; i++) {
    const tx = v + (R() - 0.5) * 0.8, ty = top + 1.1 + R() * 0.55;
    f.bez([v, top + 0.5], [v, top + 0.9], [tx, ty - 0.3], [tx, ty], S.thin, 10);
    for (let k = 0; k < 6; k++) f.line(tx, ty - k * 0.05, tx + (k % 2 ? 0.05 : -0.05), ty - k * 0.05 + 0.05, S.dim);
  }
  f.leader(-3.15, y + 0.07, -3.55, y + 0.5, 'SHELF 700 × 95', 0.15, {});
}

function pegboard(f, panel) {
  const x = 6.5, y = 3.55, w = 3.4, h = 4.4;
  panel(x, y, w, h);
  f.rrect(x, y, w, h, 0.18, S.heavy).rrect(x, y, w - 0.12, h - 0.12, 0.14, S.hair);
  for (let i = 0; i < 14; i++) {
    for (let j = 0; j < 18; j++) f.circle(x - w / 2 + 0.2 + (i * (w - 0.4)) / 13, y - h / 2 + 0.2 + (j * (h - 0.4)) / 17, 0.027, S.hair, 6);
  }
  const g = f.at(0, 0, 0.03);
  // headphones on two pegs
  const hx = x - 0.5, hy = y + 0.45;
  for (const dx of [-0.2, 0.2]) g.circle(hx + dx, hy + 0.7, 0.045, S.gold, 10);
  g.arc(hx, hy, 0.79, 0, 180, S.med).arc(hx, hy, 0.72, 0, 180, S.heavy).arc(hx, hy, 0.65, 0, 180, S.thin);
  for (const s of [-1, 1]) {
    g.line(hx + s * 0.76, hy, hx + s * 0.74, hy - 0.45, S.med).line(hx + s * 0.68, hy, hx + s * 0.66, hy - 0.45, S.thin);
    g.rrect(hx + s * 0.74, hy - 0.68, 0.34, 0.76, 0.16, S.heavy).rrect(hx + s * 0.56, hy - 0.68, 0.2, 0.62, 0.1, S.med);
    g.circle(hx + s * 0.76, hy - 0.68, 0.11, S.gold);
    for (let i = -3; i <= 3; i++) g.line(hx + s * 0.48, hy - 0.68 + i * 0.08, hx + s * 0.64, hy - 0.64 + i * 0.08, S.hair);
  }
  // steel rule
  g.circle(x + 0.85, y + 1.85, 0.045, S.gold, 10);
  g.rect(x + 0.74, y - 0.7, 0.22, 2.6, S.med);
  for (let i = 0; i <= 50; i++) g.line(x + 0.74, y - 0.65 + i * 0.05, x + 0.74 + (i % 10 === 0 ? 0.12 : i % 5 === 0 ? 0.09 : 0.05), y - 0.65 + i * 0.05, S.hair);
  for (let i = 0; i <= 5; i++) g.text(String(i * 5), x + 0.93, y - 0.68 + i * 0.5, 0.055, { align: 'r', c: C.pale });
  // tape and cable coil
  g.circle(x + 1.35, y + 0.08, 0.375, S.med).circle(x + 1.35, y + 0.08, 0.185, S.med).circle(x + 1.35, y + 0.08, 0.2, S.hair).circle(x + 1.35, y + 0.42, 0.045, S.gold, 10);
  for (let i = 0; i < 4; i++) g.ellipse(x + 1.2 + (i - 1.5) * 0.02, y + 1.13, 0.36 + (i % 2) * 0.03, 0.4, i % 3 ? S.thin : S.med);
  // ledge with a plant and two tins
  panel(x - 0.1, y - 1.45, 2.4, 0.09);
  g.rect(x - 1.3, y - 1.495, 2.4, 0.09, S.heavy);
  succulent(g, x - 0.9, y - 1.405, 0.9);
  for (const [dx, tall] of [[0.1, 0.55], [0.55, 0.42]]) {
    g.rect(x + dx - 0.19, y - 1.405, 0.38, tall, S.med);
    for (const k of [0.05, tall - 0.05]) g.line(x + dx - 0.19, y - 1.405 + k, x + dx + 0.19, y - 1.405 + k, S.gold);
    g.ellipse(x + dx, y - 1.405 + tall, 0.19, 0.04, S.thin);
  }
  // the clock that says why the coffee
  const cx = x - 0.1, cy = y + h / 2 + 1.1;
  for (const [r, s] of [[0.9, S.heavy], [0.84, S.thin], [0.75, S.gold], [0.7, S.hair]]) g.circle(cx, cy, r, s);
  for (let i = 0; i < 60; i++) {
    const a = (i / 60) * PI2, r0 = i % 5 ? 0.65 : 0.58;
    g.line(cx + Math.sin(a) * r0, cy + Math.cos(a) * r0, cx + Math.sin(a) * 0.69, cy + Math.cos(a) * 0.69, i % 5 ? S.hair : S.dim);
  }
  for (let i = 1; i <= 12; i++) g.text(String(i), cx + Math.sin((i / 12) * PI2) * 0.48, cy + Math.cos((i / 12) * PI2) * 0.48 - 0.045, 0.09, { align: 'c', c: C.pale });
  const hand = (turn, len, s) => g.line(cx - Math.sin(turn * PI2) * 0.1, cy - Math.cos(turn * PI2) * 0.1, cx + Math.sin(turn * PI2) * len, cy + Math.cos(turn * PI2) * len, s);
  hand(2.233 / 12, 0.36, st(S.gold, { w: 0.06 }));
  hand(14 / 60, 0.56, st(S.gold, { w: 0.035 }));
  g.circle(cx, cy, 0.045, S.dim, 12);
  g.leader(cx - 0.65, cy + 0.65, cx - 1.1, cy + 0.9, 'Ø180', 0.17, { sub: '02:14' });
  f.dim(x - w / 2, y - h / 2, x + w / 2, y - h / 2, -0.34, '340', 0.19);
}

function prints(f, panel) {
  const frames = [
    [-5.2, 9.5, 3, 3.8, art.gears, 'FIG. 2  WHEEL TRAIN', 1],
    [3.6, 9.6, 2.6, 3.2, art.spiral, 'GOLDEN SECTION'],
    [-0.9, 10.1, 3.4, 2.9, art.droste, 'THE SHEET WITHIN'],
  ];
  for (const [x, y, w, h, content, title, atHead] of frames) {
    panel(x, y, w + 0.3, h + 0.3);
    f.rect(x - w / 2 - 0.15, y - h / 2 - 0.15, w + 0.3, h + 0.3, S.heavy).rect(x - w / 2, y - h / 2, w, h, S.gold).rect(x - w / 2 + 0.14, y - h / 2 + 0.14, w - 0.28, h - 0.28, S.hair);
    for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) f.line(x + (sx * w) / 2, y + (sy * h) / 2, x + sx * (w / 2 + 0.15), y + sy * (h / 2 + 0.15), S.thin);
    content(f.at(x, y + (atHead ? -0.2 : 0.2)), w, h);
    f.text(title, x, atHead ? y + h / 2 - 0.45 : y - h / 2 + 0.3, 0.14, { align: 'c', c: C.pale });
    // picture light and its fall
    f.rrect(x, y + h / 2 + 0.52, 1.5, 0.18, 0.08, S.gold);
    f.line(x - 0.68, y + h / 2 + 0.43, x - w / 2, y + h / 2 - 0.5, st(S.ext, { dash: 1 })).line(x + 0.68, y + h / 2 + 0.43, x + w / 2, y + h / 2 - 0.5, st(S.ext, { dash: 1 }));
  }
}

function library(f, panel) {
  const R = rng(101);
  const rows = [[-21, -10.9, -0.6], [-21, -10.9, 3.2], [-21, -10.9, 7.4], [-21, -10.9, 11.6], [19.6, 30, -0.6], [19.6, 30, 3.2], [19.6, 30, 7.4], [19.6, 30, 11.6]];
  for (const [x0, x1, y] of rows) {
    panel((x0 + x1) / 2, y, x1 - x0, 0.3);
    f.rect(x0, y - 0.15, x1 - x0, 0.3, S.med);
    for (const sx of [x0, x1]) f.rect(sx - 0.14, y - 0.05, 0.28, 3.9, S.med);
    let x = x0 + 0.3;
    while (x < x1 - 0.6) {
      if (R() < 0.06) {
        if (R() < 0.6) succulent(f, x + 0.55, y + 0.15, 1.6);
        else f.path([[x + 0.25, y + 0.15], [x + 0.85, y + 0.15], [x + 1.01, y + 0.55], [x + 0.95, y + 1.05], [x + 0.7, y + 1.3], [x + 0.75, y + 1.55], [x + 0.35, y + 1.55], [x + 0.4, y + 1.3], [x + 0.15, y + 1.05], [x + 0.09, y + 0.55]], S.med, true);
        x += 1.15;
        continue;
      }
      const w = 0.2 + R() * 0.3, h = 1.7 + R() * 1.3, lean = R() < 0.05 ? 0.16 : 0;
      R(); R();
      const base = y + 0.16, c = Math.cos(lean), s = Math.sin(lean);
      const at = (u, v) => [x + w / 2 + (u * c - (v - h / 2) * s), base + h / 2 + (u * s + (v - h / 2) * c)];
      const gold = R() < 0.14;
      f.path([at(-w / 2, 0), at(w / 2, 0), at(w / 2, h), at(-w / 2, h)], gold ? S.dim : S.thin, true);
      for (const k of [0.12, 0.2, h - 0.22, h - 0.14]) f.path([at(-w / 2, k), at(w / 2, k)], S.hair);
      if (R() < 0.5) f.path([at(-w * 0.3, h * 0.45), at(w * 0.3, h * 0.45), at(w * 0.3, h * 0.78), at(-w * 0.3, h * 0.78)], S.hair, true);
      else f.path([at(0, h * 0.35), at(0, h * 0.75)], S.hair);
      x += w + 0.014 + (lean ? 0.25 : 0);
    }
  }
  f.leader(-11.8, 7.25, -11.2, 6.2, 'LIBRARY', 0.3, { sub: 'BAYS 1010 × 420' });
}

// the night window: city beyond, drawn as a skyline
function windowView(scene, f, panel) {
  const x = 13.7, y = 7.2, w = 8.6, h = 10.5, x0 = x - w / 2, y0 = y - h / 2;
  panel(x, y, w, h);
  for (const [px, py, pw, ph] of [[x, y + h / 2 + 0.17, w + 0.7, 0.34], [x, y0 - 0.2, w + 1, 0.4], [x0 - 0.17, y, 0.34, h], [x0 + w + 0.17, y, 0.34, h], [x, y, 0.16, h], [x, y + 1.6, w, 0.14]]) f.box(px, py, pw, ph, S.med);
  f.rect(x0, y0, w, h, S.heavy);
  const R = rng(47);
  for (let layer = 0; layer < 3; layer++) {
    let px = x0 + 0.05;
    const s = layer === 0 ? S.hair : layer === 1 ? S.thin : S.med;
    while (px < x0 + w - 0.5) {
      const bw = 0.45 + R() * 0.8, top = y0 + (4.4 - layer * 1.3) + R() * 1.6;
      const e = Math.min(px + bw, x0 + w - 0.05);
      f.path([[px, y0 + 0.05], [px, top], [e, top], [e, y0 + 0.05]], s);
      if (R() < 0.3) f.line((px + e) / 2, top, (px + e) / 2, top + 0.5, s);
      if (layer) {
        for (let wy = y0 + 0.25; wy < top - 0.2; wy += 0.28) {
          for (let wx = px + 0.1; wx < e - 0.12; wx += 0.2) if (R() < 0.2) f.line(wx, wy, wx + 0.08, wy, R() < 0.7 ? S.gold : S.dim);
        }
      }
      px = e + 0.04;
    }
  }
  const moon = [x0 + w * 0.72, y0 + h * 0.82];
  f.circle(moon[0], moon[1], 0.42, S.gold).arc(moon[0] + 0.1, moon[1] + 0.06, 0.28, 110, 250, S.ext).circle(moon[0], moon[1], 0.8, st(S.ext, { dash: 1 }));
  f.leader(moon[0] - 0.42, moon[1], moon[0] - 1.3, moon[1] + 0.5, 'MOON ALT. 38°', 0.17, {});
  for (let i = 0; i < 90; i++) {
    const px = x0 + R() * w, py = y0 + R() * h;
    if (Math.abs(px - x) > 0.15) f.line(px, py, px - 0.03, py - 0.14 - R() * 0.2, S.faint);
  }
  // curtain, gathered to the right
  for (let i = 0; i <= 10; i++) {
    const u = x0 + w - 0.3 + i * 0.3;
    f.bez([u, y0 + h + 0.4], [u + 0.1, y + 2], [x0 + w + 0.9 + i * 0.12, y - 1], [x0 + w + 0.9 + i * 0.12, y - 2.4], i % 2 ? S.thin : S.med, 20);
    f.bez([x0 + w + 0.9 + i * 0.12, y - 2.4], [x0 + w + 0.9 + i * 0.12, y - 3.8], [u + 0.2, y - 5], [u + 0.1, y0 - 2.4], i % 2 ? S.thin : S.med, 20);
  }
  f.line(x0 - 0.8, y0 + h + 0.65, x0 + w + 3.4, y0 + h + 0.65, S.gold);
  f.dim(x0, y0, x0 + w, y0, -0.62, mm(w), 0.28);
  f.dim(x0, y0 + h, x0, y0, -0.75, mm(h), 0.28);
}

function floorLamps(ink) {
  for (const [x, z] of [[-24.5, -2.5], [24, -1.5]]) {
    const f = ink.on(V(x, 0, z));
    f.line(-0.11, DESK.floor, -0.11, 5.55, S.med).line(0.11, DESK.floor, 0.11, 5.55, S.med).line(0, DESK.floor - 0.4, 0, 8.4, S.centre);
    f.path([[-1.7, 5.55], [1.7, 5.55], [1, 7.65], [-1, 7.65]], S.gold, true).ellipse(0, DESK.floor + 0.05, 1.1, 0.14, S.med);
    for (let i = -3; i <= 3; i++) f.line(i * 0.5, 5.55, i * 0.29, 7.65, S.ext);
  }
}

// level markers up the left of the elevation, and the running widths along its foot
function datums(f) {
  const x = -10.95;
  f.line(x, -8, x, 12.4, S.ext);
  for (const [y, label] of [[-8, '−800  FLOOR'], [0, '±0  DESK'], [1.15, '+115'], [3.4, '+340  EYE'], [5.65, '+565'], [6.28, '+628  SHELF'], [7.15, '+715  LIGHTS'], [9.5, '+950'], [12.4, '+1240']]) {
    f.path([[x, y], [x - 0.13, y + 0.2], [x + 0.13, y + 0.2]], S.gold, true).line(x - 0.9, y, x + 0.4, y, S.ext);
    f.text(label, x - 0.22, y + 0.07, 0.17, { align: 'r', c: C.pale });
  }
  f.dim(-10.5, -1.55, 8.35, -1.55, -0.2, 'SLAT PANEL 1885', 0.22);
}

// the border of the sheet, zone letters and grid bubbles
function border(w) {
  const x0 = -22.4, x1 = 31.8, y0 = -7.85, y1 = 14.3;
  w.rect(x0, y0, x1 - x0, y1 - y0, st(S.heavy, { w: 0.07 }));
  w.rect(x0 + 0.55, y0 + 0.55, x1 - x0 - 1.1, y1 - y0 - 1.1, S.med);
  const cols = 12, rows = 5;
  for (let i = 0; i <= cols; i++) {
    const x = x0 + ((x1 - x0) * i) / cols;
    for (const [a, b] of [[y0, y0 + 0.55], [y1 - 0.55, y1]]) w.line(x, a, x, b, S.med);
    if (i < cols) for (const y of [y0 + 0.12, y1 - 0.43]) w.text(String(i + 1), x + (x1 - x0) / cols / 2, y, 0.3, { align: 'c', c: C.sky });
  }
  for (let i = 0; i <= rows; i++) {
    const y = y0 + ((y1 - y0) * i) / rows;
    for (const [a, b] of [[x0, x0 + 0.55], [x1 - 0.55, x1]]) w.line(a, y, b, y, S.med);
    if (i < rows) for (const x of [x0 + 0.27, x1 - 0.27]) w.text('ABCDE'[i], x, y + (y1 - y0) / rows / 2 - 0.15, 0.3, { align: 'c', c: C.sky });
  }
  w.text('THE WRITING DESK AT 02:14', -0.9, 12.55, 0.72, { align: 'c', c: C.white, track: 1.35 });
  w.text('GENERAL ARRANGEMENT  ·  ELEVATION A, NORTH WALL  ·  1:5', -0.9, 12.0, 0.27, { align: 'c', c: C.gold, track: 1.2 });
}

// below the desk: a joint and a drawer drawn in section
function underDesk(f, panel) {
  panel(-6.1, -4.55, 5.6, 4.9);
  f.rect(-8.9, -7.0, 5.6, 4.9, S.med).rect(-8.78, -6.88, 5.36, 4.66, S.hair);
  f.text('SECTION B–B  ·  LEG JOINT', -6.1, -2.6, 0.24, { align: 'c' }).text('SCALE 2:1', -6.1, -2.95, 0.15, { align: 'c', c: C.sky });
  const leg = [[-7.6, -6.6], [-6.4, -6.6], [-6.4, -3.3], [-7.6, -3.3]];
  const rail = [[-6.4, -4.9], [-3.9, -4.9], [-3.9, -3.7], [-6.4, -3.7]];
  const tenon = [[-7.15, -4.65], [-6.4, -4.65], [-6.4, -3.95], [-7.15, -3.95]];
  f.path(leg, S.heavy, true).path(rail, S.heavy, true).path(tenon, S.hidden, true);
  f.hatch([leg, tenon], 45, 0.13, S.hair);
  f.hatch(tenon, -45, 0.09, st(S.hair, { c: C.amber }));
  f.hatch(rail, -60, 0.16, S.hair);
  f.circle(-6.75, -4.3, 0.11, S.gold).cross(-6.75, -4.3, 0.2);
  f.line(-8.1, -4.3, -3.5, -4.3, S.centre);
  f.dim(-7.15, -4.65, -6.4, -4.65, -0.5, '38 TENON', 0.14);
  f.dim(-3.9, -4.9, -3.9, -3.7, -0.35, '60', 0.15);
  f.leader(-6.75, -4.19, -6.0, -3.15, 'OAK PEG Ø11', 0.15, { sub: 'DRAWBORED 1.5' });

  panel(4.1, -4.55, 7.6, 4.9);
  f.rect(0.3, -7.0, 7.6, 4.9, S.med).rect(0.42, -6.88, 7.36, 4.66, S.hair);
  f.text('ISOMETRIC  ·  THE DESK AS ASSEMBLED', 4.1, -2.6, 0.24, { align: 'c' });
  const iso = (x, y, z) => [4.1 + (x - z) * 0.866 * 0.3, -4.3 + (y + (x + z) * 0.5 * -1) * 0.3 * 0.9 + 0.55];
  const prism = (x0, x1, y0, y1, z0, z1, s) => {
    const P = (a, b, c) => iso(a ? x1 : x0, b ? y1 : y0, c ? z1 : z0);
    for (const [a, b] of [[[0, 1, 0], [1, 1, 0]], [[0, 1, 1], [1, 1, 1]], [[0, 1, 0], [0, 1, 1]], [[1, 1, 0], [1, 1, 1]], [[0, 0, 1], [1, 0, 1]], [[0, 0, 0], [0, 0, 1]], [[0, 0, 1], [0, 1, 1]], [[1, 0, 1], [1, 1, 1]], [[0, 0, 0], [0, 1, 0]]]) f.path([P(...a), P(...b)], s);
  };
  prism(-9, 9, -0.55, 0, -4, 4, S.med);
  for (const x of [-8.1, 7.8]) for (const z of [-3.2, 2.9]) prism(x, x + 0.3, -8, -0.55, z, z + 0.3, S.thin);
  prism(-3.5, 2.8, 0, 0.4, -0.5, 1.75, S.dim);
  prism(-4, 4, 1.15, 5.65, -3.4, -3.2, S.heavy);
  prism(4.1, 5.2, 0, 1.35, -0.6, 0.5, S.med);
  prism(-7, -5.6, 0, 0.2, -2.2, -0.8, S.thin);
  f.path([iso(-6.3, 0.2, -1.5), iso(-6.8, 3.5, -1.8), iso(-5.1, 5.35, -1)], S.gold).path([iso(-5.1, 5.35, -1), iso(-4.8, 4.2, -0.4), iso(-3.9, 4.8, -1.2)], S.gold, true);
}

// the plan of the whole room, enormous and faint, standing far behind everything
function farPlan(ink) {
  const f = ink.on(V(0, 0, -19));
  const line = st(S.phantom, { c: C.deep, dash: 0, w: 0.045, max: 1.8 });
  const thin = st(S.hair, { w: 0.025 });
  const X0 = -31, X1 = 38, Y0 = -3, Y1 = 27;
  for (const m of [0, 0.7]) f.rect(X0 - m, Y0 - m, X1 - X0 + 2 * m, Y1 - Y0 + 2 * m, line);
  f.hatch([[[X0 - 0.7, Y0 - 0.7], [X1 + 0.7, Y0 - 0.7], [X1 + 0.7, Y1 + 0.7], [X0 - 0.7, Y1 + 0.7]], [[X0, Y0], [X1, Y0], [X1, Y1], [X0, Y1]]], 45, 0.5, thin);
  // desk, chair, shelving and door in plan
  f.rect(-9, 8, 18, 8, line).rect(-4, 9, 8, 0.8, thin).rect(-3.5, 12.4, 6.25, 2.25, thin).circle(4.65, 13, 0.62, thin).circle(-6.3, 10.2, 0.98, thin);
  f.circle(0, 19.5, 2.6, line).circle(0, 19.5, 2.2, thin).arc(0, 19.9, 3.0, 20, 160, line);
  for (const x of [X0 + 0.3, X1 - 2.1]) for (let y = 2; y < 20; y += 2.4) f.rect(x, y, 1.8, 2.2, thin).line(x, y, x + 1.8, y + 2.2, thin);
  f.rect(20, Y1 - 0.4, 9, 0.8, line);
  f.line(-24, Y0, -24, Y0 + 6, line).arc(-30, Y0, 6, 0, 90, thin);
  for (let x = X0; x <= X1; x += 11.5) {
    f.line(x, Y0 - 3, x, Y1 + 3, st(S.centre, { c: C.deep, ds: 4, w: 0.02 }));
    f.circle(x, Y1 + 4, 1, line);
    f.text('ABCDEFG'[Math.round((x - X0) / 11.5)], x, Y1 + 3.5, 1, { align: 'c', c: C.cobalt });
  }
  f.dim(X0, Y1, X1, Y1, 2, '6900', 1.1, { c: C.cobalt, s: st(S.thin, { c: C.deep, w: 0.04 }) });
  f.text('STUDIO 2.14  —  FLOOR PLAN  —  1:50', 0, Y1 - 2.8, 1.35, { align: 'c', c: C.cobalt, track: 1.3 });
  // great setting-out circles about the screen, with their degree scale
  const g = ink.on(V(0, 3.4, -9));
  for (const r of [8.2, 12.8, 20.7]) g.circle(0, 0, r, st(S.hair, { w: 0.02 }), 160);
  for (let i = 0; i < 180; i++) {
    const a = (i / 180) * PI2, r1 = i % 5 ? 13.1 : 13.5;
    g.line(Math.cos(a) * 12.8, Math.sin(a) * 12.8, Math.cos(a) * r1, Math.sin(a) * r1, st(S.hair, { w: 0.02 }));
    if (i % 15 === 0) g.text(`${i * 2}°`, Math.cos(a) * 14.1, Math.sin(a) * 14.1 - 0.17, 0.36, { align: 'c', c: C.cobalt });
  }
}
