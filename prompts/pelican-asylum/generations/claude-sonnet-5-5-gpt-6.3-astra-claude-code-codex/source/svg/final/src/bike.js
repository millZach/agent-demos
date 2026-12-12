/* The machine: a lugged diamond-frame roadster, drive side facing us. */
const INK = '#1d2750';
/* outline weight, matched to the world's line */
const HEAVY = 1.65;
const G = (() => {
  const g = {
    R: 222, ground: 994,
    rear: [610, 772], front: [1338, 772], bb: [908, 818], crank: 92,
    seatTop: [806, 474], headTop: [1222, 438], headBot: [1252, 540],
    teethRing: 48, teethCog: 16, links: 88,
  };
  /* solve chain pitch so that a whole, even number of links closes the loop */
  const solve = (p) => {
    const r1 = (g.teethRing * p) / TAU, r2 = (g.teethCog * p) / TAU;
    const v = sub(g.bb, g.rear), D = len(v), phi = Math.atan2(v[1], v[0]);
    const beta = Math.acos((r2 - r1) / D);
    let nt = phi + beta, nb = phi - beta;
    if (Math.sin(nt) > Math.sin(nb)) [nt, nb] = [nb, nt];
    const t1 = polar(g.rear, r2, nt), t2 = polar(g.bb, r1, nt);
    const b1 = polar(g.bb, r1, nb), b2 = polar(g.rear, r2, nb);
    const sw1 = ((nb - nt) % TAU + TAU) % TAU, sw2 = ((nt - nb) % TAU + TAU) % TAU;
    const L1 = len(sub(t2, t1)), A1 = r1 * sw1, L2 = len(sub(b2, b1)), A2 = r2 * sw2;
    return { p, r1, r2, nt, nb, t1, t2, b1, b2, L1, A1, L2, A2, L: L1 + A1 + L2 + A2 };
  };
  let p = 10.8, c = solve(p);
  for (let i = 0; i < 30; i++) { p = c.L / g.links; c = solve(p); }
  g.chain = c;
  g.chainAt = (s) => {
    s = ((s % c.L) + c.L) % c.L;
    if (s < c.L1) return [lerp(c.t1[0], c.t2[0], s / c.L1), lerp(c.t1[1], c.t2[1], s / c.L1)];
    s -= c.L1;
    if (s < c.A1) return polar(g.bb, c.r1, c.nt + s / c.r1);
    s -= c.A1;
    if (s < c.L2) return [lerp(c.b1[0], c.b2[0], s / c.L2), lerp(c.b1[1], c.b2[1], s / c.L2)];
    s -= c.L2;
    return polar(g.rear, c.r2, c.nb + s / c.r2);
  };
  g.pedal = (th, near) => polar(g.bb, g.crank, th + (near ? 0 : Math.PI));
  /* ankling: toe drops a little on the way up */
  g.tilt = (th, near) => 0.13 * Math.sin(th + (near ? 0 : Math.PI) + 2.4) + 0.03;
  return g;
})();

function part(layer) {
  return { fill: el('g', { class: 'fill' }, layer), ink: el('g', { class: 'ink' }, layer) };
}
/* fill in one group, line in another: the line is drawn on first, colour blooms later */
function shape(P, d, fillAttrs, ink) {
  const f = fillAttrs === false ? null : el('path', Object.assign({ d }, fillAttrs), P.fill);
  const line = Object.assign({ 'stroke-width': 1.7 }, ink || {});
  line['stroke-width'] *= HEAVY;
  const s = ink === false ? null : el('path', Object.assign({
    d, fill: 'none', stroke: INK, pathLength: 1,
    'stroke-linejoin': 'round', 'stroke-linecap': 'round',
  }, line), P.ink);
  let last = d;
  return {
    f, s,
    set(nd) { if (nd === last) return; last = nd; if (f) f.setAttribute('d', nd); if (s) s.setAttribute('d', nd); },
  };
}
const barD = (pts, w, o) => taper(poly(pts, false), w, Object.assign({ s: 1, e: 1 }, o || {}));

let gradId = 0;
function lin(defs, p0, p1, stops, extra) {
  const id = 'g' + (++gradId);
  const g = el('linearGradient', Object.assign({
    id, gradientUnits: 'userSpaceOnUse', x1: R2(p0[0]), y1: R2(p0[1]), x2: R2(p1[0]), y2: R2(p1[1]),
  }, extra || {}), defs);
  for (const [o, c, a] of stops) el('stop', { offset: o, 'stop-color': c, 'stop-opacity': a === undefined ? 1 : a }, g);
  return `url(#${id})`;
}

const PAINT = [[0, '#0a5964'], [0.14, '#11808a'], [0.27, '#4fd0cb'], [0.34, '#dcfdf8'], [0.43, '#2cabad'],
  [0.66, '#0e7783'], [0.87, '#064752'], [1, '#12717b']];
const CHROME = [[0, '#8e99ae'], [0.18, '#ffffff'], [0.34, '#c6cedd'], [0.55, '#5d6780'], [0.72, '#aab4c6'], [0.86, '#f6f8fc'], [1, '#7c869c']];

/* stroke lettering on a 4 x 6 grid, so no font is needed */
const GLYPH = {
  P: 'M0 6V0H2.8L4 1.1V2L2.8 3.1H0', E: 'M4 0H0V6H4M0 3H3', L: 'M0 0V6H3.8', A: 'M0 6L2 0L4 6M.8 4H3.2',
  G: 'M3.8 1L2.8 0H1.2L0 1.2V4.8L1.2 6H2.8L4 4.8V3.2H2.2', I: 'M2 0V6M1 0H3M1 6H3', N: 'M0 6V0L4 6V0',
  U: 'M0 0V4.8L1.2 6H2.8L4 4.8V0', S: 'M3.8 .9L2.8 0H1.2L0 1V2L1.2 3H2.8L4 4V5L2.8 6H1.2L.2 5.1',
  D: 'M0 0V6H2.4L4 4.4V1.6L2.4 0Z', ' ': '', '.': 'M2 3V3.1', 'O': 'M1.2 0H2.8L4 1.2V4.8L2.8 6H1.2L0 4.8V1.2Z',
};
function straightWord(parent, text, c, h, angle, attrs) {
  const s = h / 6, adv = 5.6 * s, W = text.length * adv - 1.6 * s;
  const g = el('g', { transform: `translate(${R2(c[0])} ${R2(c[1])}) rotate(${R2(angle / D2R)})` }, parent);
  [...text].forEach((ch, i) => {
    if (!GLYPH[ch]) return;
    el('path', Object.assign({ d: GLYPH[ch], transform: `translate(${R2(-W / 2 + i * adv)} ${R2(-h / 2)}) scale(${R2(s)})` }, attrs), g);
  });
  return g;
}
function arcWord(parent, text, r, a0, h, attrs) {
  const s = h / 6, step = (5.8 * s) / r;
  [...text].forEach((ch, i) => {
    if (!GLYPH[ch]) return;
    const a = a0 + i * step;
    el('path', Object.assign({
      d: GLYPH[ch],
      transform: `translate(${R2(r * Math.cos(a))} ${R2(r * Math.sin(a))}) rotate(${R2(a / D2R + 90)}) scale(${R2(s)}) translate(-2 -3)`,
    }, attrs), parent);
  });
}

function buildWheel(layer, defs, c, id) {
  const R = G.R, [cx, cy] = c;
  const P = part(layer);
  const ring = (r1, r2) => circleD(c, r1) + circleD(c, r2);
  const diag = (r) => [[cx - r * 0.55, cy - r * 0.83], [cx + r * 0.55, cy + r * 0.83]];
  /* tyre and gum sidewall */
  shape(P, ring(R, R - 22), { fill: '#262833', 'fill-rule': 'evenodd' }, { 'stroke-width': 2.2 });
  shape(P, ring(R - 7.5, R - 21.5), {
    fill: lin(defs, ...diag(R), [[0, '#f6d4a0'], [0.4, '#dfae72'], [0.7, '#eec48c'], [1, '#c08d55']]), 'fill-rule': 'evenodd',
  }, false);
  el('circle', { cx, cy, r: R - 3.4, fill: 'none', stroke: lin(defs, ...diag(R), [[0, '#8a8fa6'], [0.35, '#3a3d4c'], [0.65, '#262833'], [1, '#5a5e72']]), 'stroke-width': 2.4 }, P.fill);
  el('circle', { cx, cy, r: R - 8.6, fill: 'none', stroke: '#fff0d2', 'stroke-width': 0.9, opacity: 0.8 }, P.fill);
  /* rim */
  shape(P, ring(R - 22, R - 36), { fill: lin(defs, ...diag(R - 28), CHROME), 'fill-rule': 'evenodd' }, { 'stroke-width': 1.4 });
  el('circle', { cx, cy, r: R - 25.5, fill: 'none', stroke: '#ffffff', 'stroke-width': 1.5, opacity: 0.9 }, P.fill);
  el('circle', { cx, cy, r: R - 29.5, fill: 'none', stroke: '#69738c', 'stroke-width': 0.9, opacity: 0.7 }, P.fill);
  el('circle', { cx, cy, r: R - 33, fill: 'none', stroke: '#e8b24c', 'stroke-width': 1.1 }, P.fill);

  /* everything that turns */
  const turn = el('g', {}, layer);
  const ghosts = el('g', {}, turn);
  const spokes = el('g', { id: 'spk-' + id }, turn);
  const lines = [];
  const rimR = R - 36;
  for (let side = 1; side >= 0; side--) {
    for (let i = side; i < 36; i += 2) {
      const a = (i / 36) * TAU, dir = i % 4 < 2 ? 1 : -1;
      const hubA = a + dir * 1.12;
      const h = [16 * Math.cos(hubA), 16 * Math.sin(hubA)], q = [rimR * Math.cos(a), rimR * Math.sin(a)];
      lines.push({
        i, e: el('path', {
          d: `M${pt(h)}L${pt(q)}`, fill: 'none', stroke: side ? '#c3cce4' : '#6a76a2',
          'stroke-width': side ? 1.35 : 1.8, pathLength: 1,
        }, spokes),
      });
    }
  }
  for (const [off, op] of [[-2.6, 0.3], [-5.4, 0.15]]) {
    el('use', { href: '#spk-' + id, transform: `rotate(${off})`, opacity: op }, ghosts);
  }
  const extras = el('g', {}, turn);
  for (let i = 0; i < 36; i++) {
    const a = (i / 36) * TAU;
    el('path', { d: `M${pt([(rimR - 9) * Math.cos(a), (rimR - 9) * Math.sin(a)])}L${pt([(rimR + 1) * Math.cos(a), (rimR + 1) * Math.sin(a)])}`, stroke: '#b98a3c', 'stroke-width': 3.4, 'stroke-linecap': 'round' }, extras);
  }
  let tread = '';
  for (let i = 0; i < 120; i++) {
    const a = (i / 120) * TAU;
    tread += `M${pt([(R - 5.6) * Math.cos(a), (R - 5.6) * Math.sin(a)])}L${pt([(R - 1) * Math.cos(a + 0.012), (R - 1) * Math.sin(a + 0.012)])}`;
  }
  el('path', { d: tread, stroke: '#676b80', 'stroke-width': 1.5, fill: 'none' }, extras);
  const lettering = { fill: 'none', stroke: '#6a3d18', 'stroke-width': 1.05, 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'vector-effect': 'non-scaling-stroke' };
  arcWord(extras, 'PELAGIA', R - 14.5, -2.1, 7.4, lettering);
  arcWord(extras, 'NULL ISLAND', R - 14.5, 0.85, 7.4, lettering);
  /* valve */
  el('path', { d: `M-4 ${rimR + 2}L-2.4 ${rimR - 15}H2.4L4 ${rimR + 2}Z`, fill: '#c9d1df', stroke: INK, 'stroke-width': 1.1 }, extras);
  el('rect', { x: -3.4, y: rimR - 24, width: 6.8, height: 10, rx: 2, fill: '#2a2d3a' }, extras);

  /* hub */
  const hub = part(layer);
  shape(hub, circleD(c, 22), { fill: lin(defs, [cx - 16, cy - 18], [cx + 16, cy + 18], CHROME) });
  el('circle', { cx, cy, r: 16, fill: 'none', stroke: '#7d879d', 'stroke-width': 1.2 }, hub.fill);
  const holes = el('g', {}, hub.fill);
  for (let i = 0; i < 9; i++) {
    const a = (i / 9) * TAU;
    el('circle', { cx: R2(16 * Math.cos(a)), cy: R2(16 * Math.sin(a)), r: 2, fill: '#46506a' }, holes);
  }
  shape(hub, circleD(c, 10), { fill: lin(defs, [cx - 8, cy - 9], [cx + 8, cy + 9], [[0, '#ffffff'], [0.5, '#b4bdce'], [1, '#59637a']]) }, { 'stroke-width': 1.2 });
  let hex = '';
  for (let i = 0; i < 6; i++) hex += (i ? 'L' : 'M') + pt(polar(c, 5.6, (i / 6) * TAU + 0.3));
  shape(hub, hex + 'Z', { fill: '#7b859c' }, { 'stroke-width': 1 });

  return {
    parts: [P, hub],
    update(angle, speed, spokeU) {
      const deg = angle / D2R;
      turn.setAttribute('transform', `translate(${cx} ${cy}) rotate(${R2(deg % 360)})`);
      holes.setAttribute('transform', `translate(${cx} ${cy}) rotate(${R2(deg % 360)})`);
      ghosts.style.display = speed > 0.02 ? '' : 'none';
      ghosts.setAttribute('opacity', R2(speed));
      spokes.setAttribute('opacity', R2(1 - 0.22 * speed));
      for (const l of lines) {
        const u = clamp(spokeU * 1.7 - (l.i / 36) * 0.7);
        l.e.style.display = u <= 0 ? 'none' : '';
        l.e.style.strokeDasharray = u >= 1 ? 'none' : '1 1';
        l.e.style.strokeDashoffset = u >= 1 ? 0 : R2(1 - u);
      }
      extras.style.display = spokeU >= 0.75 ? '' : 'none';
      extras.setAttribute('opacity', R2(clamp((spokeU - 0.75) * 4)));
    },
  };
}

function tube(P, defs, p0, p1, w0, w1, stops) {
  let nr = norm(perp(sub(p1, p0)));
  if (nr[1] > 0) nr = mul(nr, -1);
  const d = `M${pt(add(p0, mul(nr, w0 / 2)))}L${pt(add(p1, mul(nr, w1 / 2)))}L${pt(add(p1, mul(nr, -w1 / 2)))}L${pt(add(p0, mul(nr, -w0 / 2)))}Z`;
  const mid = mul(add(p0, p1), 0.5), w = Math.max(w0, w1);
  const fill = lin(defs, add(mid, mul(nr, w / 2)), add(mid, mul(nr, -w / 2)), stops || PAINT);
  shape(P, d, { fill });
  return { fill, nr };
}
/* pointed lug sleeve running from joint j toward q */
function lug(P, j, q, w, L, fill) {
  const u = norm(sub(q, j)), n = perp(u), h = w / 2 + 1.3;
  const at = (a, b) => pt(add(j, add(mul(u, a), mul(n, b))));
  const d = `M${at(-3, h)}L${at(L * 0.5, h)}C${at(L * 0.66, h)} ${at(L * 0.62, h * 0.2)} ${at(L, 0)}C${at(L * 0.62, -h * 0.2)} ${at(L * 0.66, -h)} ${at(L * 0.5, -h)}L${at(-3, -h)}Z`;
  shape(P, d, { fill, stroke: '#f0bd52', 'stroke-width': 1.6 }, { 'stroke-width': 0.8, opacity: 0.55 });
  el('circle', { cx: R2(add(j, mul(u, L * 0.52))[0]), cy: R2(add(j, mul(u, L * 0.52))[1]), r: 2, fill: '#073c45', stroke: '#f0bd52', 'stroke-width': 0.8 }, P.fill);
}

function buildBike(L, defs) {
  const out = {};
  out.wheelRear = buildWheel(L.wheels, defs, G.rear, 'r');
  out.wheelFront = buildWheel(L.wheels, defs, G.front, 'f');

  /* ---------- frame ---------- */
  const stays = (out.pStays = part(L.frame));
  const dropR = G.rear, bb = G.bb, st = G.seatTop, ht = G.headTop, hb = G.headBot;
  const seatStayTop = [809, 486];
  tube(stays, defs, bb, dropR, 17, 11);
  tube(stays, defs, seatStayTop, dropR, 13, 10);
  const frame = (out.pFrame = part(L.frame));
  const seatT = tube(frame, defs, bb, st, 24, 22);
  const down = tube(frame, defs, [1245, 524], bb, 25, 26);
  const top = tube(frame, defs, [808, 484], [1228, 453], 20, 20);
  /* head tube */
  const headDir = norm(sub(hb, ht));
  const head = tube(frame, defs, add(ht, mul(headDir, -4)), add(hb, mul(headDir, 4)), 31, 31);
  lug(frame, ht, hb, 31, 26, head.fill);
  lug(frame, hb, ht, 31, 26, head.fill);
  lug(frame, [1228, 453], [808, 484], 20, 36, top.fill);
  lug(frame, [808, 484], [1228, 453], 20, 34, top.fill);
  lug(frame, [808, 484], bb, 22, 30, seatT.fill);
  lug(frame, [1244, 525], bb, 25, 40, down.fill);
  lug(frame, bb, [1245, 524], 26, 42, down.fill);
  lug(frame, bb, st, 24, 40, seatT.fill);
  /* bottom bracket shell */
  shape(frame, circleD(bb, 27), { fill: lin(defs, [bb[0] - 14, bb[1] - 24], [bb[0] + 14, bb[1] + 24], PAINT) });
  el('circle', { cx: bb[0], cy: bb[1], r: 22, fill: 'none', stroke: '#f0bd52', 'stroke-width': 1.4 }, frame.fill);
  /* dropouts */
  shape(frame, hull(dropR, 15, add(dropR, [30, 4]), 5), { fill: lin(defs, [dropR[0], dropR[1] - 14], [dropR[0], dropR[1] + 14], CHROME) }, { 'stroke-width': 1.2 });
  /* pinstripes and the maker's name */
  const pin = { fill: 'none', stroke: '#f5c860', 'stroke-width': 1.2, 'stroke-linecap': 'round' };
  el('path', Object.assign({ d: 'M880 482.6L1170 461.2' }, pin), frame.fill);
  el('path', Object.assign({ d: 'M884 481.1L1166 460.3', opacity: 0 }, pin), frame.fill);
  const dv = sub([1245, 524], bb), da = Math.atan2(dv[1], dv[0]);
  const nameAt = add(bb, mul(dv, 0.54));
  straightWord(frame.fill, 'PELAGIA', nameAt, 12.5, da, { fill: 'none', stroke: '#06353d', 'stroke-width': 3.4, 'stroke-linejoin': 'round', 'stroke-linecap': 'round', 'vector-effect': 'non-scaling-stroke' });
  straightWord(frame.fill, 'PELAGIA', nameAt, 12.5, da, { fill: 'none', stroke: '#ffdf8a', 'stroke-width': 1.7, 'stroke-linejoin': 'round', 'stroke-linecap': 'round', 'vector-effect': 'non-scaling-stroke' });
  for (const k of [0.27, 0.31, 0.79, 0.83]) {
    const c = add(bb, mul(dv, k)), n = down.nr;
    el('path', { d: `M${pt(add(c, mul(n, 12)))}L${pt(add(c, mul(n, -12)))}`, stroke: k === 0.31 || k === 0.79 ? '#fff4d6' : '#f5c860', 'stroke-width': k === 0.31 || k === 0.79 ? 5 : 2 }, frame.fill);
  }
  /* head badge */
  const bc = add(ht, mul(sub(hb, ht), 0.5)), ba = Math.atan2(headDir[1], headDir[0]) / D2R - 90;
  const badge = el('g', { transform: `translate(${R2(bc[0])} ${R2(bc[1])}) rotate(${R2(ba)})` }, frame.fill);
  el('path', { d: 'M0 -21C8 -17 11 -12 10 0C9 12 5 18 0 22C-5 18 -9 12 -10 0C-11 -12 -8 -17 0 -21Z', fill: lin(defs, [-10, -20], [10, 20], [[0, '#fff1bd'], [0.45, '#e5b049'], [1, '#8d601c']]), stroke: INK, 'stroke-width': 1 }, badge);
  el('path', { d: 'M-5 9C-6 0 -1 -2 0 -6C0 -11 4 -12 5 -8L9 1C5 3 2 0 1 -4C1 1 -1 3 0 10C-1 12 -4 12 -5 9Z', fill: '#0b4c56' }, badge);
  el('circle', { cx: 2.4, cy: -8, r: 1, fill: '#ffe9a6' }, badge);

  /* ---------- fork ---------- */
  const fork = (out.pFork = part(L.frame));
  const blade = poly([[1255, 550], [1282, 632], [1308, 710], [1324, 749], [1340, 773]], false, 24);
  const forkFill = lin(defs, [1318, 656], [1294, 664], PAINT.map((s) => s));
  shape(fork, taper(blade, 19, { s: 1, e: 0.55, b: 0.8 }), { fill: forkFill });
  const sockN = Math.floor(blade.length * 0.62);
  const sock = blade.slice(sockN);
  shape(fork, taper(sock, 12.5, { s: 1, e: 0.75, b: 0.8 }), { fill: lin(defs, [1332, 733], [1318, 738], CHROME) }, { 'stroke-width': 1.1 });
  el('path', { d: `M${pt(add(blade[sockN], [7, -3]))}L${pt(add(blade[sockN], [-7, 3]))}`, stroke: '#f5c860', 'stroke-width': 2.4 }, fork.fill);
  shape(fork, hull([1251, 545], 17, [1261, 565], 12), { fill: lin(defs, [1240, 555], [1272, 545], CHROME) });
  shape(fork, circleD(G.front, 8.5), { fill: '#d5dbe7' }, { 'stroke-width': 1.1 });

  /* ---------- cockpit: post, saddle, stem, bars, brakes, cables ---------- */
  const post = (out.pPost = part(L.cockpit));
  tube(post, defs, [805, 472], [788, 416], 13, 13, CHROME);
  shape(post, hull([807, 478], 13, [803, 464], 11), { fill: lin(defs, [794, 468], [818, 474], PAINT) });
  const rails = (pts, w) => shape(post, barD(pts, w), { fill: '#b9c2d4' }, { 'stroke-width': 1.1 });
  rails([[866, 410], [836, 428], [790, 434], [752, 432], [732, 448]], 5);
  shape(post, hull([785, 429], 8, [799, 429], 8), { fill: lin(defs, [790, 421], [796, 438], CHROME) }, { 'stroke-width': 1.2 });
  /* coil spring under the tail of the saddle */
  let coil = 'M726 418';
  for (let i = 0; i < 5; i++) coil += `C${750} ${420 + i * 7} ${750} ${427 + i * 7} ${735} ${425 + i * 7}C${718} ${423 + i * 7} ${720} ${427 + i * 7} ${734} ${428.5 + i * 7}`;
  el('path', { d: coil, fill: 'none', stroke: INK, 'stroke-width': 5.4, pathLength: 1 }, post.ink);
  el('path', { d: coil, fill: 'none', stroke: '#d9dfea', 'stroke-width': 2.8, pathLength: 1 }, post.ink);
  const leather = lin(defs, [760, 396], [780, 434], [[0, '#c9783f'], [0.35, '#9c4f25'], [0.75, '#6b3014'], [1, '#47200d']]);
  const sad = (out.pSaddle = part(L.cockpit));
  shape(sad, spline([[884, 405, 1], [856, 399], [812, 404], [768, 398], [728, 396], [710, 408], [714, 424, 1], [734, 428], [766, 420], [806, 421], [842, 414], [878, 412]], true), { fill: leather }, { 'stroke-width': 2 });
  el('path', { d: 'M870 406C840 407 800 413 766 411C744 410 726 414 716 419', fill: 'none', stroke: '#f0c08a', 'stroke-width': 1.2, 'stroke-dasharray': '4 3.4' }, sad.fill);
  el('path', { d: 'M866 402C840 401 812 408 770 402C748 399 728 400 718 408', fill: 'none', stroke: '#f6c996', 'stroke-width': 2.4, opacity: 0.55, 'stroke-linecap': 'round' }, sad.fill);
  for (const [x, y] of [[717, 413], [725, 421], [737, 422], [868, 409]]) {
    el('circle', { cx: x, cy: y, r: 3, fill: '#e89a62', stroke: '#5a260d', 'stroke-width': 1 }, sad.fill);
    el('circle', { cx: x - 0.9, cy: y - 0.9, r: 1, fill: '#fff0dd' }, sad.fill);
  }

  const stem = (out.pStem = part(L.cockpit));
  const chromeBar = lin(defs, [1200, 372], [1216, 420], CHROME);
  tube(stem, defs, [1224, 442], [1212, 402], 15, 14, CHROME);
  shape(stem, hull([1222, 437], 12, [1219, 427], 11), { fill: lin(defs, [1208, 430], [1236, 436], CHROME) });
  shape(stem, hull([1213, 407], 9, [1250, 404], 11), { fill: lin(defs, [1230, 394], [1234, 418], CHROME) });

  /* far side of the bar and its grip, behind the stem */
  const farBar = (out.pFarBar = part(L.farBar));
  shape(farBar, barD([[1252, 402], [1274, 386], [1262, 370], [1224, 374], [1190, 386]], 9), { fill: '#8d97ad' }, { 'stroke-width': 1.3 });
  shape(farBar, barD([[1196, 384], [1166, 392], [1138, 401]], 17), { fill: '#5f2c12' }, { 'stroke-width': 1.6 });

  const bars = (out.pBars = part(L.cockpit));
  shape(bars, barD([[1252, 406], [1272, 392], [1262, 377], [1228, 383], [1196, 396], [1176, 401]], 10.5), { fill: chromeBar }, { 'stroke-width': 1.4 });
  el('path', { d: spline([[1254, 401], [1266, 391], [1258, 380], [1228, 386], [1198, 396]], false), fill: 'none', stroke: '#ffffff', 'stroke-width': 1.8, 'stroke-linecap': 'round', opacity: 0.85 }, bars.fill);

  /* side-pull calipers, seen side on: a bolt, two curved arms, a block on the rim */
  const brakes = (out.pBrakes = part(L.cockpit));
  const caliper = (piv, ang) => {
    const T = (p) => rot(add(piv, p), piv, ang);
    const steel = lin(defs, add(piv, [-6, -4]), add(piv, [18, 34]), CHROME);
    shape(brakes, limb([T([0, 0]), T([-7, -11])], [6, 4.5]), { fill: steel }, { 'stroke-width': 1.1 });
    shape(brakes, limb([T([-1, -3]), T([9, 6]), T([13, 20]), T([8, 33])], [11, 9.5, 7.5, 6]), { fill: steel }, { 'stroke-width': 1.3 });
    shape(brakes, limb([T([-6, 33]), T([5, 37]), T([17, 33])], [8, 9, 8]), { fill: '#3a2a22' }, { 'stroke-width': 1.2 });
    shape(brakes, circleD(piv, 6), { fill: steel }, { 'stroke-width': 1.2 });
    el('circle', { cx: R2(piv[0]), cy: R2(piv[1]), r: 2.4, fill: '#4d566e' }, brakes.fill);
  };
  caliper([1257, 556], -0.12);
  caliper([746, 570], -0.7);

  const cables = (out.pCables = part(L.cockpit));
  const cable = (pts) => {
    const P = poly(pts, false, 30);
    shape(cables, taper(P, 4.4, { s: 1, e: 1 }), { fill: '#39405a' }, { 'stroke-width': 0.7 });
    el('path', { d: spline(pts, false), fill: 'none', stroke: '#c3cce2', 'stroke-width': 0.9, opacity: 0.85 }, cables.fill);
    for (const u of [0.006, 0.994]) {
      const a = along(P, u);
      shape(cables, barD([add(a.p, mul(a.t, -6)), add(a.p, mul(a.t, 6))], 7), { fill: '#dde3ee' }, { 'stroke-width': 0.9 });
    }
  };
  cable([[1207, 400], [1240, 366], [1288, 372], [1308, 428], [1296, 500], [1251, 547]]);
  cable([[1201, 396], [1228, 370], [1262, 382], [1252, 428], [1204, 449], [1060, 459], [930, 468], [830, 474], [794, 504], [764, 538], [741, 561]]);
  for (const x of [900, 1060, 1170]) {
    const y = 484 - (x - 808) * 0.074 - 11;
    shape(cables, barD([[x - 3, y - 5], [x - 2, y + 7]], 5), { fill: '#d5dbe7' }, { 'stroke-width': 0.9 });
  }

  const bell = (out.pBell = part(L.cockpit));
  const brass = lin(defs, [1216, 355], [1250, 385], [[0, '#fff6c8'], [0.35, '#f3c65a'], [0.75, '#b97f26'], [1, '#e6b04a']]);
  shape(bell, 'M1215 386C1214 361 1244 356 1247 381C1240 386 1225 389 1215 386Z', { fill: brass });
  shape(bell, hull([1216, 386], 3.2, [1246, 382], 3.2), { fill: '#9a6a1e' }, { 'stroke-width': 1.1 });
  shape(bell, circleD([1230, 361], 3.6), { fill: brass }, { 'stroke-width': 1.1 });
  el('path', { d: 'M1221 378C1221 370 1227 366 1233 366', fill: 'none', stroke: '#fffdf0', 'stroke-width': 3, 'stroke-linecap': 'round' }, bell.fill);

  /* near grip and brake lever live between the pelican's fingers */
  const lever = (out.pLever = part(L.lever));
  shape(lever, barD([[1190, 399], [1205, 406], [1205, 424], [1190, 437], [1164, 441], [1147, 436]], 7.5, { e: 0.8 }), { fill: lin(defs, [1180, 398], [1200, 442], CHROME) }, { 'stroke-width': 1.3 });
  const grip = (out.pGrip = part(L.grip));
  const gripFill = lin(defs, [1150, 396], [1156, 418], [[0, '#d08a4e'], [0.4, '#9a4c22'], [1, '#4a200c']]);
  shape(grip, barD([[1183, 399], [1154, 406], [1124, 414]], 19), { fill: gripFill }, { 'stroke-width': 1.8 });
  el('path', { d: 'M1178 396.5L1128 409', fill: 'none', stroke: '#f3c896', 'stroke-width': 1.1, 'stroke-dasharray': '3.5 3' }, grip.fill);
  shape(grip, hull([1124, 414], 10.5, [1118, 415.5], 8), { fill: lin(defs, [1115, 405], [1128, 426], CHROME) }, { 'stroke-width': 1.4 });

  /* ---------- drive train ---------- */
  const ch = G.chain;
  const cog = (out.pCog = part(L.drive));
  const cogShape = shape(cog, '', { fill: lin(defs, [585, 745], [636, 800], [[0, '#e9edf6'], [0.45, '#9aa4ba'], [0.7, '#cdd4e2'], [1, '#6b748b']]), 'fill-rule': 'evenodd' }, { 'stroke-width': 1.1 });
  const ringP = (out.pRing = part(L.drive));
  const ringShape = shape(ringP, '', { fill: lin(defs, [830, 740], [990, 900], CHROME), 'fill-rule': 'evenodd' }, { 'stroke-width': 1.3 });
  const ringTrim = el('path', { d: '', fill: 'none', stroke: '#ffffff', 'stroke-width': 1.3, opacity: 0.8 }, ringP.fill);

  /* tooth gaps must sit exactly under the rollers */
  const first = Math.ceil(ch.L1 / ch.p) * ch.p;
  const ringPhase = ch.nt + (first - ch.L1) / ch.r1;
  const cogStart = ch.L1 + ch.A1 + ch.L2;
  const cogPhase = ch.nb + (Math.ceil(cogStart / ch.p) * ch.p - cogStart) / ch.r2;

  function toothed(c, r, teeth, phase) {
    const step = TAU / teeth;
    let d = '';
    for (let j = 0; j < teeth; j++) {
      const g = phase + j * step;
      const q = [polar(c, r - 3.4, g - step * 0.17), polar(c, r - 3.4, g + step * 0.17), polar(c, r + 4.4, g + step * 0.37), polar(c, r + 4.4, g + step * 0.63)];
      d += (j ? 'L' : 'M') + q.map(pt).join('L');
    }
    return d + 'Z';
  }
  function ringPath(th) {
    const bbx = G.bb;
    let d = toothed(bbx, ch.r1, 48, ringPhase + th);
    const outer = ch.r1 - 14;
    for (let k = 0; k < 5; k++) {
      const a = th + (k / 5) * TAU + 0.2, P = (r, da) => polar(bbx, r, a + da);
      d += spline([P(outer, 0.17), P(outer + 2, 0.54), P(outer, 0.91), P(outer - 14, 0.84), P(45, 0.66), P(33, 0.54, 0), P(45, 0.42), P(outer - 14, 0.24)], true);
      d += circleD(polar(bbx, outer - 6, a), 4.2);
    }
    return d;
  }
  /* chain */
  const chainP = (out.pChain = part(L.drive));
  const links = [];
  const p = ch.p;
  const plate = `M0 -4.7C2.8 -4.7 3.6 -2.9 ${R2(p / 2)} -2.9C${R2(p - 3.6)} -2.9 ${R2(p - 2.8)} -4.7 ${R2(p)} -4.7A4.7 4.7 0 0 1 ${R2(p)} 4.7C${R2(p - 2.8)} 4.7 ${R2(p - 3.6)} 2.9 ${R2(p / 2)} 2.9C3.6 2.9 2.8 4.7 0 4.7A4.7 4.7 0 0 1 0 -4.7Z`;
  const innerG = el('g', {}, chainP.fill), outerG = el('g', {}, chainP.fill);
  for (let i = 0; i < G.links; i++) {
    const g = el('g', {}, i % 2 ? outerG : innerG);
    el('path', { d: plate, fill: i % 2 ? '#dfe4ee' : '#7f889f', stroke: INK, 'stroke-width': 1 }, g);
    if (i % 2) el('path', { d: `M1 -2.6H${R2(p - 1)}`, stroke: '#ffffff', 'stroke-width': 1, fill: 'none' }, g);
    el('circle', { cx: 0, cy: 0, r: 1.9, fill: '#3f475c' }, g);
    el('circle', { cx: R2(p), cy: 0, r: 1.9, fill: '#3f475c' }, g);
    links.push(g);
  }

  /* ---------- cranks and pedals ---------- */
  function crankSet(layer, near) {
    const P = part(layer);
    const steel = near
      ? lin(defs, [0, 0], [0, 1], CHROME, { gradientUnits: 'objectBoundingBox' })
      : lin(defs, [0, 0], [0, 1], [[0, '#c3cadb'], [0.5, '#5d6680'], [1, '#8a93ab']], { gradientUnits: 'objectBoundingBox' });
    const arm = shape(P, '', { fill: steel }, { 'stroke-width': 1.5 });
    const rib = el('path', { d: '', stroke: '#ffffff', 'stroke-width': 2, 'stroke-linecap': 'round', fill: 'none', opacity: near ? 0.8 : 0.3 }, P.fill);
    const cap = shape(P, circleD(G.bb, near ? 15 : 12), { fill: near ? lin(defs, [896, 806], [920, 832], CHROME) : '#8c95ab' }, { 'stroke-width': 1.4 });
    if (near) {
      shape(P, circleD(G.bb, 7), { fill: '#69738c' }, { 'stroke-width': 1 });
      el('circle', { cx: G.bb[0] - 2, cy: G.bb[1] - 2, r: 2.2, fill: '#ffffff' }, P.fill);
    }
    const ped = el('g', {}, layer);
    const pp = part(ped);
    const metal = near ? lin(defs, [0, -8], [0, 9], CHROME) : '#767f97';
    shape(pp, 'M-41 -7L41 -7L45 -2L41 3L-41 3L-45 -2Z', { fill: metal }, { 'stroke-width': 1.5 });
    let teeth = 'M-39 -7';
    for (let i = 0; i < 13; i++) teeth += `l3 -3.6l3 3.6`;
    shape(pp, teeth + 'Z', { fill: metal }, { 'stroke-width': 1 });
    shape(pp, 'M-37 3H37L33 17H-33Z', { fill: '#2c3041' }, { 'stroke-width': 1.5 });
    el('rect', { x: -26, y: 7, width: 52, height: 6, rx: 3, fill: near ? '#ffb23c' : '#9a6a2a', stroke: '#7a4a08', 'stroke-width': 1 }, pp.fill);
    shape(pp, circleD([0, 3], 5.5), { fill: '#e4e9f2' }, { 'stroke-width': 1.2 });
    return {
      P, pp,
      update(th) {
        const q = G.pedal(th, near);
        arm.set(hull(G.bb, near ? 13 : 12, q, 8));
        rib.setAttribute('d', `M${pt([lerp(G.bb[0], q[0], 0.22), lerp(G.bb[1], q[1], 0.22)])}L${pt([lerp(G.bb[0], q[0], 0.85), lerp(G.bb[1], q[1], 0.85)])}`);
        ped.setAttribute('transform', `translate(${pt(q)}) rotate(${R2(G.tilt(th, near) / D2R)})`);
      },
    };
  }
  out.crankFar = crankSet(L.farCrank, false);
  out.crankNear = crankSet(L.crank, true);

  out.bloom = [];
  out.fade = [];
  for (const w of [out.wheelRear, out.wheelFront]) for (const P of w.parts) out.bloom.push(P.fill);
  for (const k of ['pStays', 'pFrame', 'pFork', 'pPost', 'pSaddle', 'pStem', 'pFarBar', 'pBars', 'pBrakes', 'pCables', 'pBell', 'pLever', 'pGrip', 'pCog', 'pRing', 'pChain']) out.bloom.push(out[k].fill);
  for (const c of [out.crankFar, out.crankNear]) {
    out.bloom.push(c.P.fill);
    out.fade.push({ g: c.pp.fill, pos: G.bb });
  }

  out.update = (s) => {
    const th = s.theta;
    out.wheelRear.update(3 * th, s.speed, s.spokes);
    out.wheelFront.update(3 * th, s.speed, s.spokes);
    cogShape.set(toothed(G.rear, ch.r2, 16, cogPhase + 3 * th) + circleD(G.rear, 14));
    ringShape.set(ringPath(th));
    ringTrim.setAttribute('d', circleD(G.bb, ch.r1 - 9));
    const off = ((th * ch.r1) % (2 * ch.p) + 2 * ch.p) % (2 * ch.p);
    for (let i = 0; i < G.links; i++) {
      const s0 = i * ch.p + off, a = G.chainAt(s0), b = G.chainAt(s0 + ch.p);
      const vis = s.chain >= (i + 0.5) / G.links;
      links[i].style.display = vis ? '' : 'none';
      if (vis) links[i].setAttribute('transform', `translate(${pt(a)}) rotate(${R2(Math.atan2(b[1] - a[1], b[0] - a[0]) / D2R)})`);
    }
    out.crankFar.update(th);
    out.crankNear.update(th);
  };
  return out;
}
