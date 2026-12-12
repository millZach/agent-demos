/* stage, timeline and clock */
const svg = document.documentElement;
const defs = el('defs', {}, svg);
/* while a line is being drawn, round caps would leave stray dots at its start */
el('style', {}, svg).textContent = '.drawing path, .drawing circle { stroke-linecap: butt; }';
/* ?world=0 draws the bird and bike alone; ?page=0 also drops the white page, for compositing */
const query = String(window.location.search);
const page = el('rect', { x: -200, y: -200, width: 2320, height: 1480, fill: '#ffffff' }, svg);
if (/[?&]page=0/.test(query)) page.setAttribute('display', 'none');
let worldOn = !/[?&]world=0/.test(query);
/* ?fear=0..1: how frightened her face is */
let fear = clamp(Number((/[?&]fear=([0-9.]+)/.exec(query) || [0, 0])[1]) || 0);
World.buildBack(svg);

/* the rider stands on the world's road: scaled about the point between the wheels, on the ground */
const RIG = 0.9, AT = [970, 956], FROM = [1008, 994];
const stage = el('g', { transform: `translate(${R2(AT[0] - FROM[0] * RIG)} ${R2(AT[1] - FROM[1] * RIG)}) scale(${RIG})` }, svg);
const L = {};
for (const k of ['key', 'trail', 'farCrank', 'farLeg', 'farBar', 'farHand', 'wheels', 'frame', 'cockpit', 'drive', 'crank',
  'tail', 'body', 'neck', 'head', 'nearLeg', 'wing', 'fingersLow', 'lever', 'grip', 'fingersHigh', 'fx']) L[k] = el('g', { id: k }, stage);
World.buildFront(svg);

/* ---------- the two characters ---------- */
const bike = buildBike(L, defs);
const bird = buildBird(L, defs);

/* ---------- moulted feathers ---------- */
/* two of her own, lifting away behind the tail */
const loose = [[590, 318, 1.25], [566, 458, 1.05]].map(([x, y, s], i) => {
  const g = el('g', {}, L.trail);
  const d = 'M-28 1C-20 -9 -4 -14 14 -12L10 -7C22 -10 34 -8 42 -2C36 5 24 7 12 5L17 9C2 12 -18 10 -28 1Z';
  el('path', { d, fill: i % 2 ? '#e4eafb' : '#fbfcff', stroke: '#1d2750', 'stroke-width': 2.4, 'stroke-linejoin': 'round' }, g);
  el('path', { d: 'M-28 1C-6 7 18 5 40 -1C26 6 12 5 12 5L17 9C2 12 -18 10 -28 1Z', fill: '#c3cce9' }, g);
  el('path', { d: 'M-35 3Q-8 -3 36 -3', fill: 'none', stroke: '#6677ac', 'stroke-width': 1.4, 'stroke-linecap': 'round' }, g);
  let barbs = '';
  for (let k = -20; k < 24; k += 5) barbs += `M${k} ${R2(-1.4 - 0.03 * k)}q5 -2 9 -8M${k} ${R2(-0.2 - 0.03 * k)}q5 2 9 6`;
  el('path', { d: barbs, fill: 'none', stroke: '#a5b2da', 'stroke-width': 0.7, 'stroke-linecap': 'round' }, g);
  el('path', { d: 'M-28 1q-6 -6 -12 -5M-27 2q-5 5 -12 6M-24 1q-8 -9 -11 -9', fill: 'none', stroke: '#9aa8d4', 'stroke-width': 0.9, 'stroke-linecap': 'round' }, g);
  return { g, x, y, s, i };
});

/* ---------- a cream keyline round the machine, so the teal reads against the sea ---------- */
const keyG = el('g', {}, L.key);
{
  const cream = '#fff7e4';
  for (const k of ['pStays', 'pFrame', 'pFork', 'pPost', 'pSaddle', 'pStem', 'pFarBar', 'pBars', 'pBrakes', 'pBell', 'pLever', 'pGrip']) {
    for (const p of bike[k].fill.querySelectorAll('path')) {
      const d = p.getAttribute('d');
      /* only shapes drawn in the part's own space: a badge in a moved group would land at the corner */
      if (d && p.getAttribute('fill') !== 'none' && p.parentNode === bike[k].fill && !p.getAttribute('transform')) el('path', { d, fill: cream, stroke: cream, 'stroke-width': 13, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }, keyG);
    }
  }
  for (const c of [G.rear, G.front]) el('circle', { cx: c[0], cy: c[1], r: G.R + 3, fill: 'none', stroke: cream, 'stroke-width': 8 }, keyG);
}

/* ---------- sparks of joy ---------- */
const ringG = el('g', {}, L.fx);
el('path', { d: 'M1262 352q9 6 9 18M1269 340q18 12 17 36M1214 346q-9 4 -11 14', fill: 'none', stroke: '#e5a62c', 'stroke-width': 3.2, 'stroke-linecap': 'round' }, ringG);
const joyG = el('g', {}, L.fx);
for (const [x, y, a, l] of [[1046, 70, -128, 24], [1094, 54, -100, 28], [1146, 52, -74, 24], [1186, 70, -48, 20]]) {
  const r = a * D2R;
  el('path', { d: taper(poly([[x, y], [x + Math.cos(r) * l * 0.5, y + Math.sin(r) * l * 0.5], [x + Math.cos(r) * l, y + Math.sin(r) * l]], false), 5.4, { s: 0.2, e: 0.7, a: 0.7, b: 0.1 }), fill: '#ffab26' }, joyG);
}

/* ---------- the pen ---------- */
const pens = [0, 1, 2, 3, 4, 5, 6].map(() => {
  const g = el('g', {}, L.fx);
  el('circle', { r: 13, fill: '#ff9a1f', opacity: 0.22 }, g);
  el('circle', { r: 5.4, fill: INK }, g);
  el('circle', { r: 1.8, cx: -1.4, cy: -1.4, fill: '#ffffff' }, g);
  return g;
});

/* ---------- colour bloom ---------- */
const soft = el('radialGradient', { id: 'bloomSoft' }, defs);
for (const [o, a] of [[0, 1], [0.8, 1], [1, 0]]) el('stop', { offset: o, 'stop-color': '#ffffff', 'stop-opacity': a }, soft);
function bloomer(id, c, R, a, b, groups, fades) {
  const m = el('mask', { id, maskUnits: 'userSpaceOnUse', x: -100, y: -100, width: 2120, height: 1280 }, defs);
  const blobs = [[0, 0, 1], [0.34, -0.5, 0.74], [-0.5, -0.12, 0.7], [-0.16, 0.5, 0.66], [0.5, 0.26, 0.68], [-0.38, -0.46, 0.55]].map(([dx, dy, k], i) => ({
    dx, dy, k, lag: i * 0.045, e: el('circle', { r: 0, fill: 'url(#bloomSoft)' }, m),
  }));
  return (t) => {
    const u = ramp(t, a, b);
    for (const o of blobs) {
      const v = ease((u - o.lag) / (1 - o.lag));
      /* a young blot is faint, so the colour wells up instead of starting as a hard dot */
      att(o.e, { cx: R2(c[0] + o.dx * R * v * 0.85), cy: R2(c[1] + o.dy * R * v * 0.6), r: R2(R * o.k * v * 1.25), opacity: R2(clamp((R * o.k * v) / 150)) });
    }
    for (const g of groups) {
      g.style.display = u <= 0 ? 'none' : '';
      if (u >= 1) g.removeAttribute('mask'); else g.setAttribute('mask', `url(#${id})`);
    }
    const r = ease(u) * R * 1.1;
    for (const f of fades) {
      const k = u >= 1 ? 1 : clamp((r - Math.hypot(f.pos[0] - c[0], f.pos[1] - c[1])) / 160);
      f.g.setAttribute('opacity', R2(k));
    }
  };
}
const bikeBloom = bloomer('bloomBike', [908, 800], 800, 1.2, 2.05, bike.bloom, bike.fade);
const birdBloom = bloomer('bloomBird', [1290, 262], 840, 2.0, 2.85, bird.bloom, bird.fade);
/* the bird runs a little ahead of the clock while it appears, so it is whole before the world floods in */
const birdTime = (t) => t + 0.3 * (ramp(t, 0.9, 1.3) - ramp(t, 2.7, 3.2));

/* ---------- when each line is drawn ---------- */
const drawList = [];
/* strokes inside one part follow each other, so the eye can read the order they were put down */
const when = (inks, a, b, nib, bird) => {
  for (const g of inks) drawList.push({ g, a, b, nib, bird, lines: [...g.querySelectorAll('[pathLength]')], done: null });
};
const [wr, wf] = [bike.wheelRear.parts, bike.wheelFront.parts];
when([wr[0].ink], 0.08, 0.62); when([wf[0].ink], 0.22, 0.78);
when([wr[1].ink], 0.45, 0.72); when([wf[1].ink], 0.58, 0.86);
const bikeTimes = {
  pStays: [0.62, 0.94], pFrame: [0.7, 1.2], pFork: [0.9, 1.18], pPost: [1.0, 1.28], pSaddle: [1.1, 1.4], pStem: [1.06, 1.28], pFarBar: [1.18, 1.4],
  pBars: [1.14, 1.44], pBrakes: [1.26, 1.54], pCables: [1.32, 1.84], pBell: [1.52, 1.74], pLever: [1.38, 1.6], pGrip: [1.28, 1.5], pCog: [0.84, 1.12], pRing: [0.88, 1.24], pChain: [1.06, 1.32],
};
for (const k in bikeTimes) when([bike[k].ink], ...bikeTimes[k], k === 'pStays' || k === 'pFrame' || k === 'pFork' || k === 'pStem' || k === 'pCables');
when([bike.crankFar.P.ink, bike.crankFar.pp.ink], 1.16, 1.42);
when([bike.crankNear.P.ink, bike.crankNear.pp.ink], 1.24, 1.52);
/* these run on the bird's clock */
const birdTimes = { body: [1.5, 2.3], farHand: [2.14, 2.54], head: [1.82, 2.2], bill: [1.94, 2.36], pouch: [2.08, 2.46], wing: [1.96, 2.56], hand: [2.42, 2.86], legNear: [2.24, 2.74], legFar: [2.36, 2.86] };
for (const k in birdTimes) when(bird.draw[k] || [], ...birdTimes[k], false, true);

/* ---------- motion ---------- */
/* two crank turns to each three-second loop; the gear turns the wheels three times for each */
const TH0 = 35 * D2R, CADENCE = 2 / 3, GEARING = G.teethRing / G.teethCog;
const bump = (x, c, w) => { const d = frac(x - c + 0.5) - 0.5; return Math.abs(d) < w ? 0.5 + 0.5 * Math.cos((Math.PI * d) / w) : 0; };
const hit = (t, c, w) => (Math.abs(t - c) < w ? 0.5 + 0.5 * Math.cos((Math.PI * (t - c)) / w) : 0);

function stateAt(t) {
  let T = 0, sp = 0;
  if (t >= 4) { T = CADENCE * (0.5 + (t - 4)); sp = 1; } else if (t > 3) { const u = t - 3; T = CADENCE * (u * u * u - (u * u * u * u) / 2); sp = smooth(u); }
  const theta = TH0 + TAU * T;
  /* how far the road has rolled: exactly what the wheels have, counted from t = 4 */
  const travel = GEARING * TAU * (T - CADENCE * 0.5) * G.R * RIG;
  const phi = (((t - 4) / 3) % 1 + 1) % 1;
  const loop = t >= 4 ? 1 : 0;
  const call = Math.max(loop * bump(phi, 0.66, 0.13), hit(t, 3.52, 0.34));
  const blink = Math.max(loop * bump(phi, 0.2, 0.036), loop * bump(phi, 0.915, 0.032), hit(t, 3.2, 0.1));
  const two = 2 * theta;
  return {
    t, theta, phi, T, travel, speed: sp, amp: sp, trail: sp,
    spokes: ramp(t, 0.42, 1.14), chain: ramp(t, 1.18, 1.76),
    bob: sp * 3.2 * Math.sin(two + 0.5), hx: sp * 3.6 * Math.sin(two - 0.8), hy: sp * 3 * Math.sin(two - 0.2),
    wing: sp * 0.55 * Math.sin(two + 1),
    sx: sp * (8 * Math.sin(two - 1.9) + 3 * Math.sin(TAU * 3 * phi)), sy: sp * 5.5 * Math.sin(two - 2.7),
    fish: sp * Math.sin(TAU * 6 * phi),
    open: 5.5 * call, squint: 0.8 * call,
    wake: smooth(ramp(birdTime(t), 2.84, 3.04)),
    eye: smooth(ramp(birdTime(t), 2.84, 3.04)) * (1 - blink),
    look: -2.2 * loop * bump(phi, 0.42, 0.1),
    ring: loop * bump(phi, 0.66, 0.11),
    joy: Math.max(loop * bump(phi, 0.66, 0.13), hit(t, 3.5, 0.36)),
  };
}

/* fright drives out the delight first: no call, squint, blink or sparks */
const afraid = (s) => {
  if (fear <= 0) return s;
  const calm = 1 - smooth(fear / 0.4);
  return Object.assign({}, s, {
    fear, open: s.open * calm, squint: s.squint * calm, ring: s.ring * calm, joy: s.joy * calm, look: s.look * calm,
    eye: s.wake + (s.eye - s.wake) * calm,
  });
};

function paint(state) {
  const s = afraid(state), t = s.t, tb = birdTime(t);
  bike.update(s);
  bird.update(Object.assign({}, s, { t: tb }));
  const nibs = [];
  for (const d of drawList) {
    const u = ramp(d.bird ? tb : t, d.a, d.b);
    const st = d.g.style;
    st.display = u <= 0 ? 'none' : '';
    const key = u <= 0 ? 0 : u >= 1 ? 1 : u;
    if (key === d.done) continue;
    d.done = key;
    d.g.setAttribute('class', u < 1 ? 'ink drawing' : 'ink');
    const n = d.lines.length, S = 1.3;
    d.at = null;
    d.lines.forEach((e, i) => {
      const v = smooth(u * (1 + S) - (n > 1 ? i / (n - 1) : 0) * S);
      e.style.visibility = v <= 0.012 ? 'hidden' : '';
      if (v >= 1) { e.style.strokeDasharray = ''; e.style.strokeDashoffset = ''; return; }
      e.style.strokeDasharray = '1 1';
      e.style.strokeDashoffset = R2(1 - v);
      if (d.nib && v > 0.012) { const q = e.getPointAtLength(v * e.getTotalLength()); d.at = [q.x, q.y]; }
    });
  }
  for (const d of drawList) if (d.at && d.done !== 1) nibs.push(d.at);
  bikeBloom(t);
  birdBloom(tb);

  World.render(s.worldT === undefined ? t : s.worldT, s.travel);
  World.show(worldOn);
  keyG.setAttribute('opacity', R2(worldOn ? 0.92 * ramp(t, 2.6, 3.2) : 0));
  keyG.style.display = worldOn && t > 2.6 ? '' : 'none';

  for (const f of loose) {
    const p = frac(s.phi + f.i / 2 + 0.12);
    const o = worldOn ? s.trail * Math.pow(Math.sin(Math.PI * p), 0.35) : 0;
    f.g.style.display = o <= 0.01 ? 'none' : '';
    const x = f.x - p * 190, y = f.y + 22 * Math.sin(TAU * (p + f.i * 0.5)) + p * 40;
    const a = -12 + 46 * Math.sin(TAU * (p * 2 + f.i * 0.21));
    f.g.setAttribute('transform', `translate(${R2(x)} ${R2(y)}) rotate(${R2(a)}) scale(${f.s} ${R2(f.s * (0.84 + 0.16 * Math.cos(TAU * (p * 2 + f.i * 0.4))))})`);
    f.g.setAttribute('opacity', R2(o));
  }
  ringG.style.display = s.ring > 0.02 ? '' : 'none';
  ringG.setAttribute('transform', 'translate(-6 8)');
  ringG.setAttribute('opacity', R2(clamp(s.ring * 1.6)));
  joyG.style.display = s.joy > 0.05 ? '' : 'none';
  joyG.setAttribute('opacity', R2(clamp(s.joy * 1.5)));
  joyG.setAttribute('transform', `translate(0 ${R2(10 - 10 * s.joy + s.bob)})`);

  const heads = nibs.slice(0, 2);
  for (const [c, a, b] of [[G.rear, 0.08, 0.62], [G.front, 0.22, 0.78]]) {
    const u = smooth(ramp(t, a, b)) / 0.52;
    if (u > 0 && u < 1) heads.push(polar(c, G.R, Math.PI - TAU * u));
  }
  for (const q of bird.pens) if (q) heads.push(q);
  pens.forEach((g, i) => {
    g.style.display = heads[i] ? '' : 'none';
    if (heads[i]) g.setAttribute('transform', `translate(${pt(heads[i])})`);
  });
}

/* ---------- public clock ---------- */
let auto = !navigator.webdriver && !/[?&]manual/.test(query), began = null, now_ = () => paint(stateAt(0));
window.setTime = (t) => { auto = false; const v = Math.max(0, +t || 0); now_ = () => paint(stateAt(v)); now_(); };
/* the finished still: crisp wheels, mid-stride, wind in the feathers, the whole world arrived */
const HERO = () => {
  const s = stateAt(7.6);
  Object.assign(s, {
    theta: 38 * D2R, phi: 0.005, speed: 0, amp: 0.7, trail: 1, bob: 0, hx: 0, hy: 0, wing: 0,
    sx: 3, sy: 1, fish: 0.3, open: 1.8, squint: 0, eye: 1, look: 0, ring: 0, joy: 0, worldT: 7.6,
  });
  paint(s);
};
window.hero = () => { auto = false; now_ = HERO; now_(); };
/* the switch for the film: false leaves the bird and bike alone */
window.setWorld = (on) => { worldOn = !!on; drawList.forEach((d) => { d.done = null; }); now_(); };
/* the film turns her face: 0 delighted, 1 terrified, anything between is a smooth step on the way */
window.setFear = (x, seconds = 0) => {
  const to = clamp(+x || 0), from = fear, over = Math.max(0, +seconds || 0);
  const set = (v) => { fear = v; drawList.forEach((d) => { d.done = null; }); now_(); };
  /* with a duration she turns in real time, for the self-playing page; a film steps frames and calls it with none */
  if (!over || from === to) return set(to);
  const t0 = performance.now(), id = (window.setFear.run = (window.setFear.run || 0) + 1);
  const step = (now) => {
    if (window.setFear.run !== id) return;
    const u = clamp((now - t0) / (over * 1000));
    set(lerp(from, to, smooth(u)));
    if (u < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
};
now_();
function tick(now) {
  if (!auto) return;
  if (began === null) began = now;
  const v = (now - began) / 1000;
  now_ = () => paint(stateAt(v));
  now_();
  requestAnimationFrame(tick);
}
if (auto) requestAnimationFrame(tick);
svg.addEventListener('click', () => { began = null; if (!auto) { auto = true; requestAnimationFrame(tick); } });
