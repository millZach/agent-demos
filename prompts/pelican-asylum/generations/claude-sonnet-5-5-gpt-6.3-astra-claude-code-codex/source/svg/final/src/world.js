// the world that blooms around them
const SOFT = '#24508a';
const HOR = 640;
const LOOPD = 6 * TAU * 199.8; // road travelled in one loop: six turns of the rider's wheels

function worldDefs() {
  lin('skyG', [[0, '#2063cf'], [.28, '#2f86e4'], [.55, '#52b1f0'], [.76, '#9fdcf6'], [.9, '#e6f4ea'], [1, '#ffdcae']], 0, 0, 0, HOR + 8, true);
  rad('sunGlow', [[0, '#ffffff', .95], [.28, '#fff8cf', .7], [.52, '#d6f2ff', .42], [1, '#bfe8ff', 0]]);
  rad('sunG', [[0, '#fffef0'], [.5, '#ffe66b'], [.85, '#ffc232'], [1, '#ff9f2e']], .6, .38, .65);
  lin('seaG', [[0, '#c4e6ff'], [.13, '#6fb6f2'], [.46, '#3079d8'], [1, '#1b3c92']], 0, HOR, 0, 880, true);
  lin('sandG', [[0, '#fff0c4'], [1, '#f6cf8a']], 0, 0, 0, 1);
  lin('roadG', [[0, '#ffd9a0'], [.5, '#f0b878'], [1, '#d8935c']], 0, 902, 0, 992, true);
  lin('grassG', [[0, '#8ee060'], [.4, '#48b855'], [1, '#1f7a52']], 0, 975, 0, 1080, true);
  lin('rockG', [[0, '#e8a86e'], [.55, '#b8705c'], [1, '#6f4a68']], 0, 0, 0, 1);
  rad('halo', [[0, '#ffffff', .72], [.45, '#fffbe8', .4], [1, '#ffffff', 0]]);
  rad('shadowG', [[0, '#3b1f3f', .55], [1, '#3b1f3f', 0]]);
  rad('washG', [[0, '#f4fffb', .6], [.55, '#eafcf8', .38], [1, '#eafcf8', 0]]);
  lin('beamG', [[0, '#fffbd0', .85], [1, '#fffbd0', 0]], 0, 0, 1, 0);
}

// spring-in helper for scenery
const spring = (p, x, y, t0, rise) => pop(p, x, y, t0, .6, rise);

function cloudD(x, y, w, h, seed) {
  const r = rng(seed), count = 5, pts = [[x - w / 2, y]];
  for (let i = 1; i < count; i++) {
    const u = i / count;
    pts.push([x - w / 2 + w * u + (r() - .5) * w * .06, y - h * Math.pow(Math.sin(Math.PI * u), .75) * (.72 + r() * .4)]);
  }
  pts.push([x + w / 2, y]);
  let d = 'M' + pt(pts[0]);
  for (let i = 1; i < pts.length; i++) {
    const rr = n(len(sub(pts[i], pts[i - 1])) * (.55 + r() * .08));
    d += 'A' + rr + ' ' + rr + ' 0 0 1 ' + pt(pts[i]);
  }
  return d + 'Q' + pt([x, y + h * .16]) + ' ' + pt(pts[0]) + 'Z';
}
function cloud(parent, x, y, w, h, seed, t0, drift, ph, cols = ['#c4e2fb', '#ffffff', '#eef8ff']) {
  const g = spring(parent, x, y, t0), m = G(g);
  const d = cloudD(x, y, w, h, seed);
  P(m, d, { fill: cols[0] });
  P(m, d, { fill: cols[1], transform: 'translate(' + n(x) + ' ' + n(y - 8) + ') scale(.93 .88) translate(' + n(-x) + ' ' + n(-y) + ')' });
  P(m, cloudD(x - w * .1, y - h * .12, w * .46, h * .42, seed + 5), { fill: cols[2] });
  anim((t, S) => set(m, 'transform', 'translate(' + n(drift * Math.sin(TAU * S.u + ph)) + ' 0)'));
  return m;
}

function sky(parent) {
  const g = G(parent);
  R(g, -20, -20, W + 40, HOR + 40, { fill: 'url(#skyG)' });
  // twinkles
  const r = rng(101);
  for (let i = 0; i < 46; i++) {
    const x = r() * 1920, y = 20 + r() * 420, s = 3 + r() * 7, ph = r() * TAU, k = 1 + Math.floor(r() * 3);
    if (x > 940 && x < 1520 && y > 90 && y < 360) continue;
    const w = G(g), e = P(w, 'M0 ' + n(-s) + 'Q0 0 ' + n(s) + ' 0Q0 0 0 ' + n(s) + 'Q0 0 ' + n(-s) + ' 0Q0 0 0 ' + n(-s) + 'Z', { fill: '#fff', opacity: .9 });
    anim((t, S) => set(e, 'transform', 'translate(' + n(x) + ' ' + n(y) + ') scale(' + n(.55 + .45 * Math.sin(TAU * S.u * k + ph)) + ')'));
  }
}

function sun(parent) {
  const c = [1668, 158];
  const g = spring(parent, c[0], c[1], 2.45);
  C(g, c[0], c[1], 330, { fill: 'url(#sunGlow)' });
  const rays = G(g);
  const wedge = (a, r0, r1, hw) => 'M' + pt(polar(c, r0, a - hw)) + 'Q' + pt(polar(c, (r0 + r1) / 2, a - hw * .35)) + ' ' + pt(polar(c, r1, a)) + 'Q' + pt(polar(c, (r0 + r1) / 2, a + hw * .35)) + ' ' + pt(polar(c, r0, a + hw)) + 'Z';
  let long = '', short = '';
  for (let i = 0; i < 12; i++) { long += wedge(i / 12 * TAU, 88, 188, .13); short += wedge((i + .5) / 12 * TAU, 88, 138, .1); }
  P(rays, long, { fill: '#ffe45c' }); P(rays, short, { fill: '#fff3a6' });
  C(g, c[0], c[1], 84, { fill: '#fff6b8', opacity: .75 });
  C(g, c[0], c[1], 70, { fill: 'url(#sunG)', stroke: '#f08a1c', 'stroke-width': 3 });
  P(g, arcD(c, 56, -75, -15), { fill: 'none', stroke: '#fff', 'stroke-width': 7, 'stroke-linecap': 'round', opacity: .9 });
  // a contented face
  for (const s of [-1, 1]) {
    P(g, 'M' + (c[0] + s * 25 - 11) + ' ' + (c[1] - 4) + 'q11 -12 22 0', { fill: 'none', stroke: '#a4521a', 'stroke-width': 4.5, 'stroke-linecap': 'round' });
    E(g, c[0] + s * 40, c[1] + 14, 11, 7, { fill: '#ff8a5c', opacity: .7 });
  }
  P(g, 'M' + (c[0] - 17) + ' ' + (c[1] + 17) + 'q17 17 34 0', { fill: 'none', stroke: '#a4521a', 'stroke-width': 4.5, 'stroke-linecap': 'round' });
  anim((t, S) => set(rays, 'transform', 'rotate(' + n(S.u * 30) + ' ' + pt(c) + ')'));
}

function rainbow(parent) {
  const c = [352, 690], g = G(parent, { opacity: .82 });
  const cols = ['#ff5f6d', '#ff9f45', '#ffe14d', '#5fd97a', '#3fa9f5', '#8b6cf0'];
  cols.forEach((col, i) => {
    const r = 452 - i * 13;
    const e = P(g, arcD(c, r, 180, 360), { fill: 'none', stroke: col, 'stroke-width': 13.6 });
    drawn(e, 2.55 + i * .04, .6);
  });
}

function weather(parent) {
  const g = G(parent);
  // a little squall away to the left
  const rain = G(spring(g, 112, 300, 2.7));
  const r = rng(113), drops = [];
  for (let i = 0; i < 30; i++) {
    const x = 22 + r() * 205, y = 296 + r() * 40, l = 130 + r() * 90;
    const e = P(rain, 'M' + n(x) + ' ' + n(y) + 'l' + n(-l * .22) + ' ' + n(l), { stroke: i % 3 ? '#cfe8ff' : '#ffffff', 'stroke-width': 2.4, 'stroke-linecap': 'round', 'stroke-dasharray': '13 31', opacity: .75, fill: 'none' });
    drops.push([e, r() * 44]);
  }
  anim((t, S) => drops.forEach(([e, o]) => set(e, 'stroke-dashoffset', n(o - S.u * 44 * 9))));
  cloud(g, 118, 312, 245, 98, 127, 2.5, 9, 1, ['#7f93c8', '#a9bbe4', '#c3d0f0']);
  // other weather
  cloud(g, 205, 118, 300, 92, 131, 2.45, 12, 0);
  cloud(g, 622, 252, 200, 66, 137, 2.62, 16, 2);
  cloud(g, 790, 88, 160, 52, 139, 2.75, 10, 4);
  cloud(g, 1330, 96, 188, 62, 149, 2.68, 14, 3);
  cloud(g, 1512, 478, 250, 78, 151, 2.8, 12, 5);
  cloud(g, 1862, 342, 220, 76, 157, 2.9, 9, 2.5);
  cloud(g, 470, 575, 190, 46, 163, 2.85, 11, 1.5);
  cloud(g, 1380, 590, 230, 50, 167, 2.95, 10, 3.6);
  // the wind, made visible
  const winds = [
    ['M300 440C420 410 520 470 610 430C660 408 650 365 615 372C590 378 592 410 622 408', 0],
    ['M1290 462C1390 440 1470 490 1560 452C1610 430 1602 396 1572 400C1550 404 1552 432 1578 430', .4],
    ['M560 70C660 40 730 100 840 66C900 48 902 16 872 18C850 20 848 46 872 46', .7],
    ['M1190 90C1260 62 1330 96 1430 56', .2]];
  for (const [d, o] of winds) {
    const e = P(g, d, { fill: 'none', stroke: '#fff', 'stroke-width': 4.5, 'stroke-linecap': 'round', opacity: .85 });
    P(g, d, { fill: 'none', stroke: '#fff', 'stroke-width': 1.5, 'stroke-linecap': 'round', opacity: .3 });
    set(e, 'pathLength', '100');
    anim((t, S) => { set(e, 'stroke-dasharray', '46 74'); set(e, 'stroke-dashoffset', n(-((S.u + o + .12) % 1) * 120)); });
  }
}

function balloon(parent, x, y, r, c1, c2, c3, t0, ph) {
  const g = spring(parent, x, y + r * 1.8, t0, 160), m = G(g);
  const env = k => 'M' + pt([x, y - r]) + 'C' + pt([x + r * 1.34 * k, y - r]) + ' ' + pt([x + r * 1.16 * k, y + r * .5]) + ' ' + pt([x + r * .22 * k, y + r * 1.22]) + 'L' + pt([x - r * .22 * k, y + r * 1.22]) + 'C' + pt([x - r * 1.16 * k, y + r * .5]) + ' ' + pt([x - r * 1.34 * k, y - r]) + ' ' + pt([x, y - r]) + 'Z';
  for (const [k, col] of [[1, c1], [.74, c2], [.46, c1], [.2, c3]]) P(m, env(k), { fill: col, stroke: SOFT, 'stroke-width': Math.max(1.2, r * .022) });
  P(m, 'M' + pt([x - r * .74, y - r * .28]) + 'Q' + pt([x - r * .68, y - r * .8]) + ' ' + pt([x - r * .2, y - r * .88]), { fill: 'none', stroke: '#fff', 'stroke-width': r * .09, 'stroke-linecap': 'round', opacity: .75 });
  let band = '';
  for (let i = -3; i < 4; i++) band += 'M' + pt([x + i * r * .27, y + r * .2]) + 'l' + n(r * .13) + ' ' + n(r * .15) + 'l' + n(r * .13) + ' ' + n(-r * .15);
  P(m, band, { fill: 'none', stroke: c3, 'stroke-width': r * .06, 'stroke-linejoin': 'round' });
  for (const s of [-1, 0, 1]) L(m, [x + s * r * .2, y + r * 1.22], [x + s * r * .16, y + r * 1.55], { stroke: SOFT, 'stroke-width': 1.4 });
  // passengers
  C(m, x - r * .07, y + r * 1.5, r * .1, { fill: '#fff', stroke: SOFT, 'stroke-width': 1.2 });
  P(m, 'M' + pt([x - r * .02, y + r * 1.48]) + 'l' + n(r * .2) + ' ' + n(r * .04) + 'l' + n(-r * .18) + ' ' + n(r * .06) + 'z', { fill: '#ff9a2e', stroke: SOFT, 'stroke-width': 1 });
  R(m, x - r * .2, y + r * 1.54, r * .4, r * .26, { rx: r * .05, fill: '#c4803f', stroke: SOFT, 'stroke-width': 1.4 });
  anim((t, S) => set(m, 'transform', 'translate(' + n(7 * Math.sin(TAU * S.u + ph)) + ' ' + n(11 * Math.sin(TAU * S.u + ph + 1.6)) + ')'));
}

// a friend on the wing
function flyer(parent, x, y, s, t0, ph) {
  const g = spring(parent, x, y, t0), m = G(g);
  const body = G(m, { transform: 'translate(' + x + ' ' + y + ') scale(' + s + ')' });
  const farW = P(body, '', { fill: '#cdd8f4', stroke: SOFT, 'stroke-width': 1.8, 'stroke-linejoin': 'round' });
  P(body, 'M-34 4L-52 -2L-44 8L-52 14L-30 12C-18 20 12 20 24 10C34 2 30 -6 38 -12C44 -18 52 -16 54 -10L96 4Q99 9 93 8C84 16 66 14 54 0C48 -4 46 0 44 6C38 22 4 28 -20 18Z', { fill: '#fff', stroke: SOFT, 'stroke-width': 2, 'stroke-linejoin': 'round' });
  P(body, 'M54 -9L96 5Q86 8 56 -1Z', { fill: '#ffb52e', stroke: SOFT, 'stroke-width': 1.4 });
  C(body, 46, -10, 2.2, { fill: INKC });
  const nearW = P(body, '', { fill: '#fff', stroke: SOFT, 'stroke-width': 2, 'stroke-linejoin': 'round' });
  const tips = P(body, '', { fill: '#2b356e', stroke: SOFT, 'stroke-width': 1.4, 'stroke-linejoin': 'round' });
  anim((t, S) => {
    const f = Math.sin(TAU * S.u * 6 + ph), ty = -52 * f;
    set(nearW, 'd', 'M-8 4C-12 ' + n(ty * .5) + ' -24 ' + n(ty * .85) + ' -44 ' + n(ty) + 'C-16 ' + n(ty * .85) + ' 10 ' + n(ty * .4) + ' 18 6Z');
    set(tips, 'd', 'M-20 ' + n(ty * .68) + 'C-30 ' + n(ty * .86) + ' -36 ' + n(ty * .96) + ' -44 ' + n(ty) + 'C-30 ' + n(ty * .94) + ' -16 ' + n(ty * .82) + ' -6 ' + n(ty * .62) + 'Z');
    set(farW, 'd', 'M4 4C4 ' + n(ty * .4) + ' -4 ' + n(ty * .75) + ' -14 ' + n(ty * .88) + 'C8 ' + n(ty * .72) + ' 24 ' + n(ty * .32) + ' 26 8Z');
    set(m, 'transform', 'translate(' + n(10 * Math.sin(TAU * S.u + ph)) + ' ' + n(6 * f + 6 * Math.sin(TAU * S.u + ph * 2)) + ')');
  });
}

function gull(parent, x, y, s, t0, ph) {
  const g = spring(parent, x, y, t0), e = P(g, '', { fill: 'none', stroke: '#fff', 'stroke-width': 3.4 * s + 1.4, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' });
  anim((t, S) => {
    const f = Math.sin(TAU * S.u * 5 + ph), dx = 9 * Math.sin(TAU * S.u + ph), cx = x + dx, cy = y + 5 * Math.sin(TAU * S.u * 2 + ph);
    set(e, 'd', 'M' + pt([cx - 24 * s, cy - 3 * s - f * 9 * s]) + 'Q' + pt([cx - 11 * s, cy - 13 * s + f * 2 * s]) + ' ' + pt([cx, cy]) + 'Q' + pt([cx + 11 * s, cy - 13 * s + f * 2 * s]) + ' ' + pt([cx + 24 * s, cy - 3 * s - f * 9 * s]));
  });
}

function airborne(parent) {
  const g = G(parent);
  balloon(g, 318, 168, 68, '#ff5d73', '#ffd23f', '#2ec4b6', 2.75, 0);
  balloon(g, 494, 92, 30, '#8b6cf0', '#ffffff', '#ff9f45', 2.95, 2);
  balloon(g, 1475, 118, 40, '#2ec4b6', '#fff3b0', '#ff5d73', 3.05, 4);
  flyer(g, 700, 128, .82, 2.9, 1.15);
  flyer(g, 596, 168, .62, 3.0, 1.9);
  flyer(g, 836, 176, .55, 3.08, -1.2);
  flyer(g, 566, 82, .44, 3.14, 1.45);
  [[415, 252, .9], [455, 232, .6], [902, 62, .7], [868, 98, .5], [1345, 400, .8], [1410, 424, .55], [1535, 262, .7], [262, 420, .6], [1260, 40, .6]].forEach(([x, y, s], i) => gull(g, x, y, s, 2.8 + i * .06, i * 1.4));
}

function kite(parent) {
  const g = spring(parent, 1730, 560, 3.05), m = G(g);
  const str = P(m, '', { fill: 'none', stroke: '#fff', 'stroke-width': 2 });
  const tailP = P(m, '', { fill: 'none', stroke: '#ff5d73', 'stroke-width': 3.5, 'stroke-linecap': 'round' });
  const bows = [0, 1, 2, 3].map(i => P(m, 'M0 0L-12 -8L-10 8L0 0L12 -8L10 8Z', { fill: ['#ffd23f', '#2ec4b6', '#8b6cf0', '#ff9f45'][i], stroke: SOFT, 'stroke-width': 1.3, 'stroke-linejoin': 'round' }));
  const body = G(m);
  for (const [d, col] of [['M0 -60L42 -10L0 -10Z', '#ff5d73'], ['M42 -10L0 52L0 -10Z', '#ffd23f'], ['M0 52L-42 -10L0 -10Z', '#2ec4b6'], ['M-42 -10L0 -60L0 -10Z', '#8b6cf0']]) P(body, d, { fill: col, stroke: SOFT, 'stroke-width': 2.4, 'stroke-linejoin': 'round' });
  C(body, -13, -18, 4.5, { fill: INKC }); C(body, 13, -18, 4.5, { fill: INKC });
  P(body, 'M-13 -1q13 14 26 0', { fill: 'none', stroke: INKC, 'stroke-width': 3, 'stroke-linecap': 'round' });
  anim((t, S) => {
    const x = 1622 + 16 * Math.sin(TAU * S.u), y = 352 + 12 * Math.sin(TAU * S.u * 2), a = 17 + 6 * Math.sin(TAU * S.u * 2 + 1);
    set(body, 'transform', 'translate(' + n(x) + ' ' + n(y) + ') rotate(' + n(a) + ')');
    const end = [x - Math.sin(a * DEG) * 52, y + Math.cos(a * DEG) * 52];
    const p1 = [end[0] - 28, end[1] + 40 + 10 * Math.sin(TAU * S.u * 3)], p2 = [end[0] + 20, end[1] + 80], p3 = [end[0] - 24, end[1] + 126 + 12 * Math.sin(TAU * S.u * 3 + 2)];
    set(tailP, 'd', cub(end, p1, p2, p3));
    bows.forEach((b, i) => { const q = bez(end, p1, p2, p3, (i + 1) / 4.2); set(b, 'transform', 'translate(' + pt(q) + ') rotate(' + n(20 * Math.sin(TAU * S.u * 3 + i * 1.6)) + ')'); });
    set(str, 'd', 'M' + pt([x, y]) + 'Q' + pt([1716, 440]) + ' 1738 552');
  });
}

function horizonLands(parent) {
  const g = G(parent);
  const a = spring(g, 480, HOR, 2.5);
  P(a, 'M360 642C400 618 428 626 452 612C480 596 512 622 540 626C580 622 610 612 640 628C672 634 690 638 706 642Z', { fill: '#7fb9d4' });
  // a far rock with a tall house on it and a lamp
  P(a, 'M744 642C756 632 766 630 772 626L776 612L782 612L784 604L789 612L798 612L798 602L801 595L804 602L804 618L810 618L813 626C822 630 830 636 838 642Z', { fill: '#5b86b4' });
  R(a, 818, 612, 4, 22, { fill: '#5b86b4' }); C(a, 820, 610, 3.4, { fill: '#fff3a6' });
  const b = spring(g, 1450, HOR, 2.62);
  P(b, 'M1240 642C1290 620 1330 628 1372 606C1420 586 1460 620 1500 622C1540 600 1580 616 1620 642Z', { fill: '#86c4d2' });
  P(b, 'M1300 642C1340 630 1380 636 1410 624C1440 616 1470 636 1520 642Z', { fill: '#69aebf' });
  const c = spring(g, 150, HOR, 2.55);
  P(c, 'M-20 642L-20 596C30 586 60 610 100 606C150 590 200 628 268 642Z', { fill: '#6fb0c4' });
}

// one row of waves, drifting k whole wavelengths a loop
function waveRow(parent, y, lam, amp, k, fill, foam, seed) {
  const g = G(parent), r = rng(seed);
  let d = 'M' + (-2 * lam) + ' ' + y;
  const count = Math.ceil((W + lam * 4) / lam);
  for (let i = 0; i < count; i++) d += 'q' + n(lam / 2) + ' ' + n(-amp * 2) + ' ' + n(lam) + ' 0';
  P(g, d + 'v' + n(amp * 2 + 12) + 'H' + (-2 * lam) + 'Z', { fill, opacity: .5 });
  P(g, d, { fill: 'none', stroke: '#cfe9ff', 'stroke-width': Math.max(1.2, amp * .22), opacity: .8 });
  // foam curls repeat every four waves so the row can slide for ever
  const picks = [r() < .6, true, r() < .5, r() < .3];
  let fm = '';
  for (let i = 0; i < count; i++) {
    if (!picks[i % 4]) continue;
    const x = -2 * lam + i * lam;
    fm += 'M' + pt([x + lam * .24, y - amp * .74]) + 'Q' + pt([x + lam * .5, y - amp * 1.3]) + ' ' + pt([x + lam * .72, y - amp * .8]) + 'q' + n(-lam * .04) + ' ' + n(amp * .5) + ' ' + n(-lam * .11) + ' ' + n(amp * .25);
  }
  if (foam) P(g, fm, { fill: 'none', stroke: '#fff', 'stroke-width': Math.max(1.6, amp * .38), 'stroke-linecap': 'round', 'stroke-linejoin': 'round' });
  anim((t, S) => set(g, 'transform', 'translate(' + n(-((S.u * k) % 1) * lam) + ' 0)'));
}

function sea(parent) {
  const g = G(parent);
  R(g, -20, HOR, W + 40, 270, { fill: 'url(#seaG)' });
  L(g, [-20, HOR + 1], [W + 20, HOR + 1], { stroke: '#e8fbf4', 'stroke-width': 2.5 });
  const glit = G(g), r = rng(173);
  for (let i = 0; i < 90; i++) {
    const y = HOR + 6 + Math.pow(r(), 1.3) * 190, x = 1668 + (r() - .5) * (70 + (y - HOR) * 1.7), l = 5 + r() * 20, ph = r() * TAU, k = 2 + Math.floor(r() * 4);
    const e = L(glit, [x - l / 2, y], [x + l / 2, y], { stroke: i % 4 ? '#fffbe0' : '#ffe27a', 'stroke-width': 2.6, 'stroke-linecap': 'round' });
    anim((t, S) => set(e, 'opacity', n(clamp(.35 + .75 * Math.sin(TAU * S.u * k + ph)))));
  }
  waveRow(g, 660, 46, 4, 2, '#5aa6ea', false, 179);
  waveRow(g, 686, 66, 6, 2, '#3f8fe0', true, 181);
}
function seaNear(parent) {
  const g = G(parent);
  waveRow(g, 726, 96, 8, 3, '#347fd4', true, 191);
  waveRow(g, 772, 140, 10, 3, '#2b6cc2', true, 193);
  waveRow(g, 822, 200, 13, 4, '#2359ae', true, 197);
}

function pier(parent) {
  const g = spring(parent, 210, 700, 2.7, 120);
  const deck = 664;
  for (let x = 14; x < 440; x += 52) { L(g, [x, deck], [x, 722], { stroke: '#7a4a5c', 'stroke-width': 9 }); L(g, [x - 2, deck], [x - 2, 718], { stroke: '#b97a66', 'stroke-width': 3 }); }
  for (let x = 14; x < 388; x += 52) P(g, 'M' + x + ' 678L' + (x + 52) + ' 708M' + (x + 52) + ' 678L' + x + ' 708', { stroke: '#7a4a5c', 'stroke-width': 3, fill: 'none' });
  for (let x = 14; x < 440; x += 52) E(g, x, 720, 16, 4, { fill: 'none', stroke: '#dffaf4', 'stroke-width': 2 });
  // the big wheel
  const c = [168, 534], rad_ = 112;
  for (const s of [-1, 1]) { L(g, c, [c[0] + s * 56, deck], { stroke: SOFT, 'stroke-width': 11, 'stroke-linecap': 'round' }); L(g, c, [c[0] + s * 56, deck], { stroke: '#fff', 'stroke-width': 6, 'stroke-linecap': 'round' }); }
  const wheelG = G(g);
  for (let i = 0; i < 16; i++) L(wheelG, c, polar(c, rad_, i / 16 * TAU), { stroke: '#fff', 'stroke-width': 2.6 });
  for (const [rr, col, w] of [[rad_, SOFT, 9], [rad_, '#ff7a8a', 5], [rad_ - 22, SOFT, 5], [rad_ - 22, '#fff', 2.4]]) C(wheelG, c[0], c[1], rr, { fill: 'none', stroke: col, 'stroke-width': w });
  for (let i = 0; i < 32; i++) C(wheelG, ...polar(c, rad_, i / 32 * TAU), 3, { fill: i % 2 ? '#fff6a8' : '#fff' });
  const cars = [];
  const cols = ['#ff5d73', '#ffd23f', '#2ec4b6', '#8b6cf0', '#ff9f45', '#4dabf7', '#69db7c', '#ff7ac6'];
  for (let i = 0; i < 8; i++) {
    const car = G(g);
    L(car, [0, 0], [0, 12], { stroke: SOFT, 'stroke-width': 2.4 });
    P(car, 'M-17 18Q0 2 17 18Z', { fill: cols[i], stroke: SOFT, 'stroke-width': 2, 'stroke-linejoin': 'round' });
    C(car, -4, 23, 5, { fill: '#fff', stroke: SOFT, 'stroke-width': 1.2 });
    P(car, 'M-1 22l9 3l-8 2z', { fill: '#ff9a2e' });
    R(car, -15, 26, 30, 14, { rx: 5, fill: cols[i], stroke: SOFT, 'stroke-width': 2 });
    cars.push(car);
  }
  C(g, c[0], c[1], 14, { fill: '#ffd23f', stroke: SOFT, 'stroke-width': 3 });
  C(g, c[0], c[1], 5, { fill: '#fff' });
  anim((t, S) => {
    const a = S.u * TAU / 8;
    set(wheelG, 'transform', 'rotate(' + n(a / DEG) + ' ' + pt(c) + ')');
    cars.forEach((car, i) => set(car, 'transform', 'translate(' + pt(polar(c, rad_, i / 8 * TAU + a)) + ')'));
  });
  // striped tent
  const tx = 355;
  R(g, tx - 52, 612, 104, 52, { fill: '#fff4d8', stroke: SOFT, 'stroke-width': 2.4 });
  for (let i = -2; i < 3; i++) R(g, tx + i * 20 - 5, 614, 10, 50, { fill: '#ff8fa3' });
  P(g, 'M' + (tx - 12) + ' 664v-22q12 -16 24 0v22z', { fill: '#5a3a78' });
  P(g, 'M' + (tx - 66) + ' 614Q' + (tx - 22) + ' 596 ' + tx + ' 556Q' + (tx + 22) + ' 596 ' + (tx + 66) + ' 614Z', { fill: '#ff5d73', stroke: SOFT, 'stroke-width': 2.6, 'stroke-linejoin': 'round' });
  for (const s of [-.5, .06]) P(g, 'M' + tx + ' 556Q' + (tx + 22 * s) + ' 596 ' + (tx + 66 * s) + ' 614L' + (tx + 66 * (s + .34)) + ' 614Q' + (tx + 22 * (s + .34)) + ' 596 ' + tx + ' 556Z', { fill: '#fff4d8' });
  let scal = '';
  for (let x = tx - 66; x < tx + 66; x += 16.5) scal += 'M' + x + ' 613q8.25 14 16.5 0';
  P(g, scal, { fill: '#ffd23f', stroke: SOFT, 'stroke-width': 1.6 });
  L(g, [tx, 556], [tx, 530], { stroke: SOFT, 'stroke-width': 3 });
  const fl = P(g, '', { fill: '#2ec4b6', stroke: SOFT, 'stroke-width': 1.6 });
  anim((t, S) => set(fl, 'd', 'M' + tx + ' 530q14 ' + n(-6 + 5 * Math.sin(TAU * S.u * 6)) + ' 32 6q-18 2 -32 10z'));
  // deck and bunting
  R(g, -20, deck - 4, 466, 14, { rx: 4, fill: '#e39a63', stroke: SOFT, 'stroke-width': 2.6 });
  for (let x = 0; x < 440; x += 24) L(g, [x, deck - 3], [x, deck + 9], { stroke: '#a8633f', 'stroke-width': 1.6 });
  const flags = [];
  [[6, 590, 168, 534], [168, 534, 355, 530], [355, 530, 438, 612]].forEach(([x0, y0, x1, y1], s) => {
    const m = [(x0 + x1) / 2, Math.max(y0, y1) + 34];
    P(g, 'M' + x0 + ' ' + y0 + 'Q' + pt(m) + ' ' + x1 + ' ' + y1, { fill: 'none', stroke: '#fff', 'stroke-width': 1.8 });
    for (let i = 1; i < 10; i++) {
      const u = i / 10, q = [(1 - u) * (1 - u) * x0 + 2 * u * (1 - u) * m[0] + u * u * x1, (1 - u) * (1 - u) * y0 + 2 * u * (1 - u) * m[1] + u * u * y1];
      const f = P(g, 'M-7 0H7L0 17Z', { fill: cols[(i + s * 3) % 8], stroke: SOFT, 'stroke-width': 1 });
      flags.push([f, q, i + s * 10]);
    }
  });
  L(g, [6, 664], [6, 590], { stroke: SOFT, 'stroke-width': 4 }); L(g, [438, 664], [438, 612], { stroke: SOFT, 'stroke-width': 4 });
  anim((t, S) => flags.forEach(([f, q, i]) => set(f, 'transform', 'translate(' + pt(q) + ') rotate(' + n(13 * Math.sin(TAU * S.u * 4 + i * .8)) + ')')));
}

function house(parent, x, y, w, h, wall, roof, t0) {
  const g = spring(parent, x, y, t0);
  R(g, x - w / 2, y - h, w, h, { fill: wall, stroke: SOFT, 'stroke-width': 2.2 });
  R(g, x - w / 2, y - h, w * .22, h, { fill: '#000', opacity: .1 });
  R(g, x + w * .18, y - h - w * .46, w * .16, w * .32, { fill: '#c86a5a', stroke: SOFT, 'stroke-width': 1.6 });
  P(g, 'M' + (x - w * .64) + ' ' + (y - h) + 'L' + x + ' ' + (y - h - w * .48) + 'L' + (x + w * .64) + ' ' + (y - h) + 'Z', { fill: roof, stroke: SOFT, 'stroke-width': 2.4, 'stroke-linejoin': 'round' });
  for (const s of [-.28, .16]) {
    R(g, x + w * s, y - h * .74, w * .17, h * .27, { rx: 2, fill: '#fff6b0', stroke: SOFT, 'stroke-width': 1.5 });
    L(g, [x + w * (s + .085), y - h * .74], [x + w * (s + .085), y - h * .47], { stroke: SOFT, 'stroke-width': 1 });
  }
  R(g, x - w * .08, y - h * .38, w * .19, h * .38, { rx: w * .08, fill: '#5a4a9a', stroke: SOFT, 'stroke-width': 1.5 });
  const puffs = [0, 1, 2].map(() => C(g, 0, 0, 6, { fill: '#fff' }));
  anim((t, S) => puffs.forEach((p, i) => {
    const q = (S.u * 2 + i / 3 + x * .01) % 1;
    set(p, 'cx', n(x + w * .26 - q * 22)); set(p, 'cy', n(y - h - w * .5 - q * 34)); set(p, 'r', n(3 + q * 7)); set(p, 'opacity', n(.9 * (1 - q)));
  }));
}

function tree(parent, x, y, r, col, t0) {
  const g = spring(parent, x, y, t0);
  L(g, [x, y], [x, y - r * 1.2], { stroke: '#7a4a48', 'stroke-width': r * .28, 'stroke-linecap': 'round' });
  C(g, x, y - r * 1.7, r, { fill: col, stroke: SOFT, 'stroke-width': 2 });
  C(g, x + r * .22, y - r * 1.92, r * .58, { fill: '#fff', opacity: .22 });
  for (const [a, b] of [[-.4, -.1], [.3, .35], [.45, -.3]]) C(g, x + a * r, y - r * 1.7 + b * r, r * .11, { fill: '#ff5d73' });
}
function pine(parent, x, y, s, t0) {
  const g = spring(parent, x, y, t0);
  L(g, [x, y], [x, y - s * .4], { stroke: '#7a4a48', 'stroke-width': s * .12 });
  for (const [dy, w] of [[.2, .5], [.52, .4], [.82, .3]]) P(g, 'M' + (x - s * w) + ' ' + (y - s * dy) + 'L' + x + ' ' + (y - s * (dy + .56)) + 'L' + (x + s * w) + ' ' + (y - s * dy) + 'Z', { fill: '#2f9a6a', stroke: SOFT, 'stroke-width': 2, 'stroke-linejoin': 'round' });
}

function headland(parent) {
  const rockD = 'M1496 726C1530 700 1532 668 1566 652C1584 618 1616 628 1642 604C1672 574 1700 566 1730 548C1752 520 1774 506 1806 502C1846 496 1872 470 1940 462V772C1850 758 1790 774 1700 756C1630 762 1556 748 1496 726Z';
  const g = spring(parent, 1760, 760, 2.55, 150);
  P(g, rockD, { fill: 'url(#rockG)', stroke: SOFT, 'stroke-width': 3, 'stroke-linejoin': 'round' });
  // faceted cliff: lit planes face the sun, clefts fall into shade
  for (const d of ['M1530 700L1570 662L1592 668L1578 712L1548 722Z', 'M1600 660L1646 628L1672 640L1650 700L1612 716L1624 676Z', 'M1690 634L1734 604L1756 622L1728 668L1742 702L1696 722L1708 668Z', 'M1780 590L1830 562L1844 600L1810 640L1822 692L1784 724L1790 650Z', 'M1866 560L1910 528L1934 548L1904 600L1920 660L1878 712L1888 620Z'])
    P(g, d, { fill: '#f6c08a', opacity: .75 });
  for (const d of ['M1592 668L1600 660L1624 676L1612 716L1590 734L1578 712Z', 'M1672 640L1690 634L1708 668L1696 722L1668 742L1650 700Z', 'M1756 622L1780 590L1790 650L1784 724L1752 748L1742 702L1728 668Z', 'M1844 600L1866 560L1888 620L1878 712L1848 746L1822 692L1810 640Z'])
    P(g, d, { fill: '#7a4466', opacity: .55 });
  P(g, 'M1612 716l22 6M1696 722l26 8M1784 724l30 2M1650 700l-14 4M1728 668l-12 14M1810 640l-14 10M1904 600l22 10', { fill: 'none', stroke: '#5e3558', 'stroke-width': 2.6, 'stroke-linecap': 'round' });
  P(g, 'M1492 730q10 -9 24 -2q6 5 18 2m10 6q16 -11 34 -1t30 3m16 6q9 -10 22 -4q14 8 30 1m12 6q20 -9 36 0m18 -4q8 -8 20 -3q16 9 34 2m14 2q18 -12 40 -2t38 1m12 -6q14 -8 34 0', { fill: 'none', stroke: '#fff', 'stroke-width': 7, 'stroke-linecap': 'round' });
  // turf
  P(g, 'M1566 652C1584 618 1616 628 1642 604C1672 574 1700 566 1730 548C1752 520 1774 506 1806 502C1846 496 1872 470 1940 462V540C1900 548 1880 532 1856 556C1830 548 1818 584 1788 576C1760 590 1742 610 1722 604C1700 640 1670 622 1652 650C1630 652 1614 678 1600 660C1588 668 1576 656 1566 652Z', { fill: '#6fd065', stroke: SOFT, 'stroke-width': 2.4, 'stroke-linejoin': 'round' });
  P(g, 'M1596 640C1640 622 1660 590 1730 560C1752 534 1790 512 1826 514C1860 508 1884 488 1940 480', { fill: 'none', stroke: '#b9f07c', 'stroke-width': 9, 'stroke-linecap': 'round', opacity: .8 });
  const path_ = 'M1640 622C1668 616 1668 598 1694 594C1716 590 1712 572 1738 566C1766 560 1762 534 1790 524';
  P(g, path_, { fill: 'none', stroke: '#c98d5a', 'stroke-width': 11, 'stroke-linecap': 'round' });
  P(g, path_, { fill: 'none', stroke: '#ffe9bd', 'stroke-width': 7, 'stroke-linecap': 'round' });
  // windmill
  const wm = spring(parent, 1888, 486, 3.0);
  P(wm, 'M1868 488L1876 404H1902L1912 488Z', { fill: '#fff4dc', stroke: SOFT, 'stroke-width': 2.4, 'stroke-linejoin': 'round' });
  P(wm, 'M1872 406q17 -30 34 0z', { fill: '#ff5d73', stroke: SOFT, 'stroke-width': 2.4 });
  R(wm, 1882, 452, 14, 18, { rx: 7, fill: '#5a4a9a' });
  const sails = G(wm);
  for (let i = 0; i < 4; i++) {
    const s = G(sails, { transform: 'rotate(' + (i * 90 + 22) + ' 1889 412)' });
    L(s, [1889, 412], [1889, 352], { stroke: SOFT, 'stroke-width': 3.4 });
    R(s, 1891, 354, 17, 44, { fill: '#fff', stroke: SOFT, 'stroke-width': 1.8 });
    for (let k = 1; k < 4; k++) L(s, [1891, 354 + k * 11], [1908, 354 + k * 11], { stroke: SOFT, 'stroke-width': 1 });
  }
  C(wm, 1889, 412, 6, { fill: '#ffd23f', stroke: SOFT, 'stroke-width': 2 });
  anim((t, S) => set(sails, 'transform', 'rotate(' + n(S.u * 180) + ' 1889 412)'));
  // the lighthouse
  const lh = spring(parent, 1790, 506, 2.85);
  const beam = G(lh);
  const b1 = P(beam, 'M0 0L-330 -46V46Z', { fill: 'url(#beamG)', transform: 'rotate(180)' });
  const b2 = P(beam, 'M0 0L330 -46V46Z', { fill: 'url(#beamG)' });
  P(lh, 'M1762 508L1772 352H1808L1820 508Z', { fill: '#ffffff', stroke: SOFT, 'stroke-width': 2.8, 'stroke-linejoin': 'round' });
  for (const [y0, y1] of [[372, 398], [428, 456], [484, 506]]) {
    const xl = y => 1772 - (y - 352) / 156 * 10, xr = y => 1808 + (y - 352) / 156 * 12;
    P(lh, 'M' + n(xl(y0)) + ' ' + y0 + 'H' + n(xr(y0)) + 'L' + n(xr(y1)) + ' ' + y1 + 'H' + n(xl(y1)) + 'Z', { fill: '#ff4f62' });
  }
  P(lh, 'M1796 354L1806 506H1819L1808 354Z', { fill: '#3a4a8a', opacity: .18 });
  for (const y of [410, 468]) R(lh, 1784, y - 8, 10, 15, { rx: 5, fill: '#2b356e' });
  R(lh, 1763, 344, 54, 9, { rx: 3, fill: '#2b356e' });
  R(lh, 1774, 316, 32, 28, { fill: '#fff6a0', stroke: SOFT, 'stroke-width': 2.4 });
  for (const x of [1784, 1796]) L(lh, [x, 316], [x, 344], { stroke: SOFT, 'stroke-width': 1.6 });
  for (let x = 1766; x <= 1816; x += 10) L(lh, [x, 332], [x, 344], { stroke: SOFT, 'stroke-width': 1.6 });
  L(lh, [1765, 332], [1815, 332], { stroke: SOFT, 'stroke-width': 2 });
  P(lh, 'M1768 318q22 -38 44 0z', { fill: '#ff4f62', stroke: SOFT, 'stroke-width': 2.6, 'stroke-linejoin': 'round' });
  C(lh, 1790, 294, 4.5, { fill: '#ffd23f', stroke: SOFT, 'stroke-width': 1.6 });
  const lamp_ = C(lh, 1790, 330, 22, { fill: 'url(#sunGlow)' });
  anim((t, S) => {
    const a = TAU * S.u + .5, sx = Math.cos(a);
    set(beam, 'transform', 'translate(1790 330) rotate(' + n(6 * Math.sin(a)) + ') scale(' + n(Math.abs(sx) < .02 ? .02 : sx) + ' 1)');
    set(beam, 'opacity', n(.55 + .35 * Math.sin(a)));
    set(lamp_, 'r', n(20 + 26 * Math.max(0, Math.sin(a))));
  });
  // village
  const v = G(parent);
  house(v, 1597, 646, 38, 32, '#ffd9a8', '#e8505b', 3.02);
  house(v, 1641, 624, 34, 30, '#bdeee4', '#3f6fd0', 3.1);
  house(v, 1684, 598, 42, 36, '#ffb6c6', '#7a4fa8', 3.18);
  house(v, 1730, 570, 32, 28, '#fff0a8', '#e8505b', 3.26);
  house(v, 1842, 512, 36, 30, '#c9d8ff', '#e87a35', 3.2);
  pine(v, 1856, 486, 50, 3.28); pine(v, 1664, 598, 36, 3.3);
  tree(v, 1622, 652, 17, '#58c46c', 3.22); tree(v, 1790, 566, 19, '#7fd35f', 3.3); tree(v, 1868, 548, 24, '#45b574', 3.36); tree(v, 1918, 520, 18, '#7fd35f', 3.4);
  // the cat who holds the kite
  const catAt = spring(parent, 1744, 574, 3.2), cat = G(catAt, { transform: 'translate(1744 574) scale(1.45) translate(-1710 -580)' });
  P(cat, 'M1696 580c-4 -16 2 -28 12 -28s14 12 10 28z', { fill: '#ffa24a', stroke: SOFT, 'stroke-width': 2.2 });
  const tl = P(cat, '', { fill: 'none', stroke: '#ffa24a', 'stroke-width': 5, 'stroke-linecap': 'round' });
  C(cat, 1708, 548, 11, { fill: '#ffa24a', stroke: SOFT, 'stroke-width': 2.2 });
  P(cat, 'M1698 543l-1 -13l10 7zM1712 537l9 -7l0 13z', { fill: '#ffa24a', stroke: SOFT, 'stroke-width': 2, 'stroke-linejoin': 'round' });
  P(cat, 'M1701 548q3 -4 6 0M1710 548q3 -4 6 0M1705 553q3 3 7 0', { fill: 'none', stroke: INKC, 'stroke-width': 1.6, 'stroke-linecap': 'round' });
  anim((t, S) => set(tl, 'd', 'M1698 578q-18 2 -17 ' + n(-14 + 7 * Math.sin(TAU * S.u * 3))));
}

function boat(parent, x, y, s, c1, c2, t0, ph) {
  const g = spring(parent, x, y, t0), m = G(g), b = G(m, { transform: 'translate(' + x + ' ' + y + ') scale(' + s + ')' });
  L(b, [0, 0], [0, -118], { stroke: SOFT, 'stroke-width': 4.5 });
  P(b, 'M4 -114C44 -86 58 -46 62 -16C40 -22 20 -20 4 -14Z', { fill: c1, stroke: SOFT, 'stroke-width': 3, 'stroke-linejoin': 'round' });
  P(b, 'M5 -80C28 -66 40 -50 46 -34L5 -34ZM5 -112C14 -105 22 -98 28 -90L5 -90Z', { fill: '#fff', opacity: .55 });
  P(b, 'M-5 -106C-30 -80 -44 -46 -48 -16C-34 -22 -18 -20 -5 -16Z', { fill: c2, stroke: SOFT, 'stroke-width': 3, 'stroke-linejoin': 'round' });
  P(b, 'M0 -118q16 -4 28 2q-14 3 -28 10z', { fill: '#ff5d73', stroke: SOFT, 'stroke-width': 1.8 });
  P(b, 'M-62 -4H70C62 14 48 20 32 20H-34C-48 18 -58 10 -62 -4Z', { fill: '#e8505b', stroke: SOFT, 'stroke-width': 3, 'stroke-linejoin': 'round' });
  L(b, [-52, 6], [60, 6], { stroke: '#fff', 'stroke-width': 3.5 });
  for (const px of [-22, 4, 30]) C(b, px, -1, 3.2, { fill: '#fff6a8', stroke: SOFT, 'stroke-width': 1.2 });
  P(g, 'M' + (x - 84 * s) + ' ' + (y + 20 * s) + 'q' + 22 * s + ' ' + -10 * s + ' ' + 44 * s + ' 0t' + 44 * s + ' 0t' + 44 * s + ' 0t' + 44 * s + ' 0', { fill: 'none', stroke: '#fff', 'stroke-width': 3 * s + 1, 'stroke-linecap': 'round' });
  anim((t, S) => set(m, 'transform', 'translate(0 ' + n(4 * s * Math.sin(TAU * S.u * 2 + ph)) + ') rotate(' + n(3.5 * Math.sin(TAU * S.u * 2 + ph + 1)) + ' ' + x + ' ' + y + ')'));
}

function splash(parent, x, y, s) {
  const g = G(parent);
  const drops = [0, 1, 2, 3, 4, 5, 6].map(() => C(g, 0, 0, 3, { fill: '#fff' }));
  const ring = E(g, x, y, 10, 3, { fill: 'none', stroke: '#fff', 'stroke-width': 2.6 });
  return q => {
    const on = q > 0 && q < 1;
    set(g, 'display', on ? null : 'none');
    q = on ? q : 0;
    set(g, 'opacity', n(1 - q * q));
    drops.forEach((d, i) => {
      const a = (i - 3) / 3;
      set(d, 'cx', n(x + a * 34 * s * q)); set(d, 'cy', n(y - (4 * q * (1 - q * .9)) * (38 - Math.abs(a) * 14) * s)); set(d, 'r', n((4.4 - Math.abs(a) * 1.8) * s * (1 - q * .5)));
    });
    set(ring, 'rx', n(8 + 40 * q * s)); set(ring, 'ry', n(3 + 8 * q * s));
  };
}

function dolphin(parent, x0, y0, span, high, s, ph) {
  const g = spring(parent, x0 + span / 2, y0, 2.9);
  const inS = splash(g, x0, y0, s), outS = splash(g, x0 + span, y0, s);
  const d = G(g), b = G(d);
  P(b, 'M-52 4C-40 -20 -6 -30 20 -20C34 -15 38 -10 46 -8L64 -4Q66 2 58 3L42 4C30 14 6 18 -18 12C-30 10 -40 8 -46 10L-62 20Q-60 8 -54 6L-66 -8Q-56 -6 -52 4Z', { fill: '#6c8fe0', stroke: SOFT, 'stroke-width': 3, 'stroke-linejoin': 'round' });
  P(b, 'M-40 6C-12 14 22 12 42 2L58 2L42 5C28 16 0 19 -18 12Z', { fill: '#e8f0ff' });
  P(b, 'M-10 -23C-8 -40 2 -46 10 -46C6 -38 10 -28 14 -22Z', { fill: '#5a7cd0', stroke: SOFT, 'stroke-width': 2.6, 'stroke-linejoin': 'round' });
  P(b, 'M4 6C2 20 -6 26 -14 28C-10 20 -12 14 -8 8Z', { fill: '#5a7cd0', stroke: SOFT, 'stroke-width': 2.4, 'stroke-linejoin': 'round' });
  P(b, 'M-34 -12C-14 -24 8 -25 24 -17', { fill: 'none', stroke: '#b5ccff', 'stroke-width': 3, 'stroke-linecap': 'round' });
  P(b, 'M30 -10q5 -5 10 0', { fill: 'none', stroke: INKC, 'stroke-width': 2.6, 'stroke-linecap': 'round' });
  P(b, 'M46 1q8 1 14 -1', { fill: 'none', stroke: INKC, 'stroke-width': 1.6 });
  anim((t, S) => {
    const q = (S.u + ph) % 1, air = q / .62;
    const up = air < 1, k = up ? air : 0;
    const x = x0 + span * k, y = y0 - 4 * high * k * (1 - k);
    const a = Math.atan2(-4 * high * (1 - 2 * k), span);
    set(d, 'transform', 'translate(' + n(x) + ' ' + n(y) + ') rotate(' + n(a / DEG) + ') scale(' + s + ')');
    set(d, 'opacity', n(clamp(Math.min(k, 1 - k) * 14)));
    set(d, 'display', up ? null : 'none');
    inS(((q + 1) % 1) / .22);
    outS((q - .6) / .22);
  });
}

function whale(parent) {
  const g = spring(parent, 112, 742, 3.0);
  const spoutG = G(g);
  const jet = P(spoutG, '', { fill: 'none', stroke: '#f2fcff', 'stroke-width': 5, 'stroke-linecap': 'round' });
  const drops = [];
  for (let i = 0; i < 12; i++) drops.push(C(spoutG, 0, 0, 3, { fill: i % 3 ? '#fff' : '#cfefff', stroke: SOFT, 'stroke-width': 1.2 }));
  const m = G(g);
  P(m, 'M34 744C44 700 96 686 142 700C166 708 178 726 196 744Z', { fill: '#4a63b8', stroke: SOFT, 'stroke-width': 3, 'stroke-linejoin': 'round' });
  P(m, 'M52 724C72 702 110 698 138 706', { fill: 'none', stroke: '#8fb0f5', 'stroke-width': 5, 'stroke-linecap': 'round' });
  P(m, 'M62 722q8 -9 16 0', { fill: 'none', stroke: '#fff', 'stroke-width': 3.2, 'stroke-linecap': 'round' });
  P(m, 'M52 736q20 8 40 1', { fill: 'none', stroke: INKC, 'stroke-width': 2.4, 'stroke-linecap': 'round' });
  E(m, 86, 730, 7, 4, { fill: '#ff8aa0', opacity: .7 });
  P(m, 'M214 744C216 728 212 716 206 710C190 712 180 704 178 692C192 698 204 694 214 704C222 692 236 696 250 686C250 702 238 710 224 710C222 718 224 730 228 744Z', { fill: '#4a63b8', stroke: SOFT, 'stroke-width': 3, 'stroke-linejoin': 'round' });
  P(g, 'M18 746q20 -9 40 0t40 0t40 0t40 0t40 0t40 0', { fill: 'none', stroke: '#fff', 'stroke-width': 3.4, 'stroke-linecap': 'round' });
  anim((t, S) => {
    set(m, 'transform', 'translate(0 ' + n(3 * Math.sin(TAU * S.u * 2)) + ')');
    const h = 62 + 14 * Math.sin(TAU * S.u * 4), top = 698 - h;
    let sp = '';
    for (const [dx, dy, drop] of [[-40, 16, 34], [-22, -2, 20], [0, -12, 4], [22, -2, 20], [40, 16, 34]])
      sp += 'M112 698C112 ' + n(top + 22) + ' ' + n(112 + dx * .4) + ' ' + n(top + dy - 8) + ' ' + n(112 + dx) + ' ' + n(top + dy + drop * .5);
    set(jet, 'd', sp);
    drops.forEach((d, i) => {
      const q = (S.u * 2 + (i % 3) / 14 + .35) % 1, a = (i / 11 - .5) * 2;
      set(d, 'cx', n(112 + a * 52 * q)); set(d, 'cy', n(694 - (150 - Math.abs(a) * 40) * q * (1 - q * .72))); set(d, 'r', n(2 + 4 * (1 - Math.abs(a)) * (1 - q * .4)));
      set(d, 'opacity', n(clamp(2.2 * (1 - q))));
    });
  });
}

function seal(parent) {
  const g = spring(parent, 1520, 806, 3.15), m = G(g);
  P(m, 'M1496 806C1494 774 1506 756 1522 756S1550 774 1548 806Z', { fill: '#9a86b8', stroke: SOFT, 'stroke-width': 3, 'stroke-linejoin': 'round' });
  E(m, 1523, 788, 15, 10, { fill: '#cdbfe0' });
  for (const s of [-1, 1]) { C(m, 1522 + s * 9, 773, 3.4, { fill: INKC }); C(m, 1523 + s * 9, 771.8, 1.1, { fill: '#fff' }); for (const k of [-3, 2, 7]) L(m, [1522 + s * 8, 788 + k * .5], [1522 + s * 28, 784 + k], { stroke: '#fff', 'stroke-width': 1.3 }); }
  E(m, 1522, 783, 4.6, 3.2, { fill: INKC });
  P(m, 'M1516 791q6 6 12 0', { fill: 'none', stroke: INKC, 'stroke-width': 1.8, 'stroke-linecap': 'round' });
  P(g, 'M1476 806q15 -8 30 0t30 0t30 0', { fill: 'none', stroke: '#fff', 'stroke-width': 3.4, 'stroke-linecap': 'round' });
  anim((t, S) => set(m, 'transform', 'translate(0 ' + n(5 * Math.sin(TAU * S.u * 2 + 2)) + ')'));
}

function seaLife(parent) {
  const g = G(parent);
  boat(g, 556, 668, .5, '#ffd23f', '#ff7a8a', 2.85, 0);
  boat(g, 1432, 700, .84, '#ff7a8a', '#fff4d8', 2.98, 2);
  boat(g, 1325, 658, .28, '#fff', '#2ec4b6', 3.1, 4);
}
function seaLifeNear(parent) {
  const g = G(parent);
  whale(g);
  dolphin(g, 258, 790, 176, 104, .95, .31);
  dolphin(g, 354, 826, 150, 66, .68, .2);
  seal(g);
  dolphin(g, 1590, 826, 112, 62, .52, .76);
}

// a strip that scrolls past: content in [0, tile) drawn once and reused
function scroller(parent, id, tile, speed, build) {
  const g = G(parent);
  const src = G(g, { id });
  build(src);
  // painted left to right, so the overlap at each join looks the same after the strip rolls a whole tile
  for (const k of [-1, 1, 2]) {
    const u = el('use', { href: '#' + id, x: n(k * tile) }, g);
    if (k < 0) g.insertBefore(u, src);
  }
  anim((t, S) => set(g, 'transform', 'translate(' + n(-((((S.travel * speed) % tile) + tile) % tile)) + ' 0)'));
  return g;
}

function umbrella(p, x, y, s, c1, c2) {
  const g = G(p, { transform: 'translate(' + x + ' ' + y + ') scale(' + s + ') rotate(-9)' });
  L(g, [0, 0], [0, -92], { stroke: SOFT, 'stroke-width': 5 }); L(g, [0, 0], [0, -92], { stroke: '#fff', 'stroke-width': 2.4 });
  P(g, 'M-62 -76C-52 -120 52 -120 62 -76Q47 -86 31 -76Q16 -86 0 -76Q-16 -86 -31 -76Q-47 -86 -62 -76Z', { fill: c1, stroke: SOFT, 'stroke-width': 2.8, 'stroke-linejoin': 'round' });
  P(g, 'M0 -109C-18 -104 -28 -92 -31 -76Q-16 -86 0 -76ZM0 -109C26 -104 28 -92 31 -76Q47 -86 62 -76C58 -98 30 -110 0 -109Z', { fill: c2 });
  C(g, 0, -110, 4.5, { fill: '#ffd23f', stroke: SOFT, 'stroke-width': 1.8 });
}
function starfish(p, x, y, r, col, rot) {
  let d = '';
  for (let i = 0; i < 10; i++) { const a = rot + i / 10 * TAU, q = polar([x, y], i % 2 ? r * .46 : r, a); d += (i ? 'L' : 'M') + pt(q); }
  P(p, d + 'Z', { fill: col, stroke: SOFT, 'stroke-width': 2.2, 'stroke-linejoin': 'round' });
  C(p, x - r * .18, y - r * .08, r * .09, { fill: INKC }); C(p, x + r * .18, y - r * .08, r * .09, { fill: INKC });
  P(p, 'M' + (x - r * .14) + ' ' + (y + r * .1) + 'q' + r * .14 + ' ' + r * .14 + ' ' + r * .28 + ' 0', { fill: 'none', stroke: INKC, 'stroke-width': 1.5, 'stroke-linecap': 'round' });
}

function beach(parent) {
  const rise = spring(parent, 960, 910, 2.35, 90);
  scroller(rise, 'beachTile', LOOPD * .3, .3, s => {
    const T = LOOPD * .3, k = T / 14;
    let d = 'M0 856';
    for (let i = 0; i < 14; i++) d += 'q' + n(k / 2) + ' ' + (i % 2 ? 13 : -13) + ' ' + n(k) + ' 0';
    P(s, d + 'h2V912H-2V856Z', { fill: 'url(#sandG)' });
    P(s, d, { fill: 'none', stroke: '#fff', 'stroke-width': 9, 'stroke-linecap': 'round' });
    let d2 = 'M0 842';
    for (let i = 0; i < 14; i++) d2 += 'q' + n(k / 2) + ' ' + (i % 2 ? -9 : 9) + ' ' + n(k) + ' 0';
    P(s, d2, { fill: 'none', stroke: '#e6fffa', 'stroke-width': 3, opacity: .75, 'stroke-linecap': 'round' });
    const r = rng(223);
    for (let i = 0; i < 260; i++) C(s, r() * T, 874 + r() * 28, .9 + r() * 1.5, { fill: r() > .5 ? '#d9a05c' : '#fff8e0' });
    umbrella(s, 116, 896, .88, '#ff5d73', '#fff4d8');
    starfish(s, 205, 888, 15, '#ff8a4a', -1.4);
    // sandcastle
    const sc = G(s, { transform: 'translate(1245 0)' });
    P(sc, 'M330 898V872h12v-8h9v8h8v-26h10v8h9v-8h10v8h9v-8h10v26h8v-8h9v8h12v26z', { fill: '#f0bd6e', stroke: SOFT, 'stroke-width': 2.4, 'stroke-linejoin': 'round' });
    R(sc, 372, 878, 22, 20, { rx: 10, fill: '#8a5a3c' });
    L(sc, [383, 846], [383, 818], { stroke: SOFT, 'stroke-width': 2.6 });
    P(sc, 'M383 818l26 7l-26 9z', { fill: '#2ec4b6', stroke: SOFT, 'stroke-width': 1.8, 'stroke-linejoin': 'round' });
    for (const [x, y, rr, c] of [[1478, 884, 20, '#fff']]) {
      C(s, x, y, rr, { fill: c, stroke: SOFT, 'stroke-width': 2.4 });
      P(s, 'M' + x + ' ' + (y - rr) + 'Q' + (x - rr) + ' ' + y + ' ' + x + ' ' + (y + rr) + 'Q' + (x - rr * 2) + ' ' + y + ' ' + x + ' ' + (y - rr) + 'Z', { fill: '#ff5d73' });
      P(s, 'M' + x + ' ' + (y - rr) + 'Q' + (x + rr) + ' ' + y + ' ' + x + ' ' + (y + rr) + 'Q' + (x + rr * 2) + ' ' + y + ' ' + x + ' ' + (y - rr) + 'Z', { fill: '#4dabf7' });
      C(s, x, y - rr * .72, 4, { fill: '#ffd23f' });
    }
    umbrella(s, 1788, 898, .92, '#8b6cf0', '#ffd23f');
    // surfboard stood in the sand
    P(s, 'M1880 898C1862 860 1864 820 1884 796C1904 820 1904 862 1886 898Z', { fill: '#2ec4b6', stroke: SOFT, 'stroke-width': 3 });
    P(s, 'M1884 800L1884 896', { stroke: '#fff', 'stroke-width': 4 });
    starfish(s, 1986, 884, 13, '#ff6f91', .2);
    umbrella(s, 2146, 894, .7, '#2ec4b6', '#fff4d8');
    for (const [x, y] of [[560, 884], [905, 880], [1260, 888], [1640, 880]]) {
      P(s, 'M' + x + ' ' + y + 'c-14 -2 -14 -18 0 -18s14 16 0 18z', { fill: '#ffc6d9', stroke: SOFT, 'stroke-width': 1.6 });
      P(s, 'M' + x + ' ' + (y - 18) + 'v17M' + x + ' ' + (y - 17) + 'l-7 13M' + x + ' ' + (y - 17) + 'l7 13', { stroke: '#d9708f', 'stroke-width': 1.2, fill: 'none' });
    }
  });
}

function road(parent) {
  const rise = spring(parent, 960, 996, 2.2, 90);
  R(rise, -20, 903, W + 40, 100, { fill: 'url(#roadG)' });
  L(rise, [-20, 903], [W + 20, 903], { stroke: INKC, 'stroke-width': 3 });
  L(rise, [-20, 908], [W + 20, 908], { stroke: '#fff0cc', 'stroke-width': 6 });
  scroller(rise, 'roadTile', LOOPD / 6, 1, s => {
    const T = LOOPD / 6, r = rng(229);
    for (let i = 0; i < 9; i++) {
      const x = (i + r() * .5) * T / 9, y = 918 + r() * 10 + (i % 2) * 38, w = 40 + r() * 60;
      R(s, x, y, Math.min(w, T - x), 9 + r() * 5, { rx: 6, fill: r() > .5 ? '#ffd7a0' : '#dd9e66', opacity: .85 });
    }
    for (let i = 0; i < 46; i++) E(s, r() * (T - 10) + 5, 917 + r() * 68, 2 + r() * 4.5, 1.4 + r() * 2.6, { fill: r() > .6 ? '#fff0cc' : '#b97848' });
    for (const x of [140, 700]) P(s, 'M' + x + ' 920l18 14l-7 12l13 15', { fill: 'none', stroke: '#b97848', 'stroke-width': 2, 'stroke-linecap': 'round' });
  });
  R(rise, -20, 986, W + 40, 100, { fill: '#c98552' });
  L(rise, [-20, 986], [W + 20, 986], { stroke: INKC, 'stroke-width': 2.5 });
}

function corgi(parent) {
  const g = spring(parent, 300, 944, 3.25), m = G(g);
  const sh = E(g, 305, 946, 78, 8, { fill: 'url(#shadowG)' });
  g.insertBefore(sh, m);
  const leg_ = (fill) => { const e = P(m, '', { fill: 'none', stroke: INKC, 'stroke-width': 20, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }); const i = P(m, '', { fill: 'none', stroke: fill, 'stroke-width': 14, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }); return [e, i]; };
  const legs = [[268, 912, .0, leg_('#d9822f')], [348, 912, .5, leg_('#d9d3e8')]];
  const tailE = P(m, '', { fill: '#fff', stroke: INKC, 'stroke-width': 3 });
  const bodyG = G(m);
  P(bodyG, 'M246 892C250 866 288 862 322 866C344 862 362 856 372 868C384 886 372 912 348 916C318 924 276 922 258 914C246 910 244 902 246 892Z', { fill: '#f6a23c', stroke: INKC, 'stroke-width': 3.4, 'stroke-linejoin': 'round' });
  P(bodyG, 'M262 912C286 898 330 902 358 880C376 884 372 912 346 916C316 924 282 920 262 912Z', { fill: '#fff' });
  const head = G(bodyG);
  P(head, 'M352 836L346 800L374 824Z', { fill: '#f6a23c', stroke: INKC, 'stroke-width': 3.2, 'stroke-linejoin': 'round' });
  P(head, 'M346 842C348 820 372 814 390 826C398 832 400 840 414 846C420 856 408 866 394 866C384 880 356 878 348 862Z', { fill: '#f6a23c', stroke: INKC, 'stroke-width': 3.4, 'stroke-linejoin': 'round' });
  P(head, 'M376 826C374 844 366 852 352 866C366 878 386 874 394 866C406 866 418 858 414 847C398 842 386 836 376 826Z', { fill: '#fff' });
  P(head, 'M386 818L402 788L406 828Z', { fill: '#f6a23c', stroke: INKC, 'stroke-width': 3.2, 'stroke-linejoin': 'round' });
  P(head, 'M391 817L400 800L401 821Z', { fill: '#ff9aa8' });
  C(head, 385, 842, 4.4, { fill: INKC }); C(head, 386.5, 840.4, 1.5, { fill: '#fff' });
  E(head, 413, 849, 5.4, 4.4, { fill: INKC });
  P(head, 'M396 862q8 4 14 -3', { fill: 'none', stroke: INKC, 'stroke-width': 2.4, 'stroke-linecap': 'round' });
  const tongue = P(head, '', { fill: '#ff6f8a', stroke: INKC, 'stroke-width': 2.2, 'stroke-linejoin': 'round' });
  P(head, 'M340 868C356 882 376 882 388 870L384 884C370 892 352 888 340 868Z', { fill: '#2ec4b6', stroke: INKC, 'stroke-width': 2.4, 'stroke-linejoin': 'round' });
  const near = [[282, 910, .12, leg_('#f6a23c')], [358, 908, .62, leg_('#fff')]];
  const all = legs.concat(near);
  anim((t, S) => {
    const q = S.u * 7, hop = -9 * Math.abs(Math.sin(Math.PI * q * 1));
    for (const [x, y, o, [e, i]] of all) {
      const a = TAU * (q + o * .5 + (x > 320 ? .25 : 0)), fx = x + 24 * Math.sin(a), fy = 940 - Math.max(0, Math.cos(a)) * 15 + hop * .25;
      const d = 'M' + n(x) + ' ' + n(y + hop) + 'L' + n((x + fx) / 2 + (x > 320 ? 5 : -5)) + ' ' + n((y + hop + fy) / 2 + 2) + 'L' + n(fx) + ' ' + n(fy);
      set(e, 'd', d); set(i, 'd', d);
    }
    set(bodyG, 'transform', 'translate(0 ' + n(hop) + ') rotate(' + n(3.5 * Math.sin(TAU * q + 1)) + ' 310 895)');
    set(head, 'transform', 'rotate(' + n(5 * Math.sin(TAU * q + 2.4)) + ' 362 866)');
    const tw = Math.sin(TAU * q * 2) * 8;
    set(tailE, 'd', 'M250 ' + n(882 + hop) + 'q-26 ' + n(-6 + tw) + ' -20 ' + n(-24 + tw) + 'q18 0 28 16z');
    const tl = 18 + 6 * Math.sin(TAU * q + 1);
    set(tongue, 'd', 'M398 863q-2 ' + n(tl) + ' 8 ' + n(tl) + 'q10 -2 4 -' + n(tl + 3) + 'z');
  });
}

function halo(parent) {
  const g = G(parent);
  E(g, 1000, 360, 560, 410, { fill: 'url(#halo)' });
  fade(g, 2.3, .7);
}

// a pool of pale light so the machine reads against the sea
function wash(parent) {
  const g = G(parent);
  E(g, 940, 742, 540, 250, { fill: 'url(#washG)' });
  fade(g, 2.6, .7);
}

function contact(parent) {
  const g = G(parent);
  for (const x of [REAR[0], FRONT[0]]) E(g, x - 8, GROUND + 3, 150, 15, { fill: 'url(#shadowG)' });
  E(g, 944, GROUND + 5, 380, 16, { fill: 'url(#shadowG)', opacity: .5 });
  fade(g, 2.4, .5);
}

// the wet edge of the world as it spreads
function bloomRim(parent, d) {
  const g = G(parent, { display: 'none' });
  const rim = G(g);
  for (const [k, col, wd] of [[1.035, '#ff7ac6', 7], [1.018, '#ffd23f', 11], [1, '#ffffff', 16]])
    P(rim, d, { fill: 'none', stroke: col, 'stroke-width': wd, 'vector-effect': 'non-scaling-stroke', 'stroke-linejoin': 'round', transform: 'scale(' + k + ')' });
  const r = rng(263), cols = ['#2f86e4', '#52b1f0', '#ffd23f', '#ff7ac6', '#2ec4b6', '#8ee060'];
  const dots = [];
  for (let i = 0; i < 90; i++) dots.push({ e: C(g, 0, 0, 5, { fill: cols[i % cols.length] }), a: i / 90 * TAU + r() * .08, k: 1.05 + Math.pow(r(), 2) * .22, s: 3 + r() * r() * 17 });
  anim(t => {
    const q = prog(t, WB0, WB1), on = q > 0 && q < 1, s = on ? eio(q) * 15 : 0;
    set(g, 'display', on ? null : 'none');
    // the wet edge shows only once it has spread past the rider
    set(g, 'opacity', n(clamp((q - .22) * 6) * clamp((1 - q) * 3)));
    set(rim, 'transform', 'translate(990 380) scale(' + n(s) + ')');
    for (const o of dots) {
      set(o.e, 'cx', n(990 + Math.cos(o.a) * s * 100 * o.k)); set(o.e, 'cy', n(380 + Math.sin(o.a) * s * 100 * o.k));
      set(o.e, 'r', n(o.s * clamp(q * 5)));
    }
  });
}

// ---------- foreground ----------
function tuft(p, x, y, h, col) {
  let d = '';
  for (const [dx, k] of [[-14, .6], [-7, .9], [0, 1], [7, .8], [14, .55]]) d += 'M' + n(x + dx * .4) + ' ' + y + 'Q' + n(x + dx * .7) + ' ' + n(y - h * k * .7) + ' ' + n(x + dx * 1.5) + ' ' + n(y - h * k);
  P(p, d, { fill: 'none', stroke: col, 'stroke-width': 5, 'stroke-linecap': 'round' });
}
function tulip(p, x, y, h, col) {
  P(p, 'M' + x + ' ' + (y + h) + 'q-8 ' + -h * .5 + ' 0 ' + -h, { fill: 'none', stroke: '#2f9a52', 'stroke-width': 6, 'stroke-linecap': 'round' });
  P(p, 'M' + (x - 3) + ' ' + (y + h * .7) + 'q-30 -6 -26 -34q22 6 27 28z', { fill: '#48b855', stroke: INKC, 'stroke-width': 2 });
  P(p, 'M' + (x - 16) + ' ' + (y - 4) + 'c-4 -18 2 -30 4 -32l8 12l4 -16l5 16l8 -12c4 6 8 18 3 32c-6 14 -26 14 -32 0z', { fill: col, stroke: INKC, 'stroke-width': 2.6, 'stroke-linejoin': 'round' });
  P(p, 'M' + (x - 9) + ' ' + (y - 18) + 'q-2 10 3 18', { fill: 'none', stroke: '#fff', 'stroke-width': 2.6, 'stroke-linecap': 'round', opacity: .7 });
}
function daisy(p, x, y, h, r, col, core, rot) {
  P(p, 'M' + x + ' ' + (y + h) + 'q10 ' + -h * .5 + ' 0 ' + -h, { fill: 'none', stroke: '#2f9a52', 'stroke-width': 4.5, 'stroke-linecap': 'round' });
  flower(p, x, y, r, col, core, 9, rot);
  C(p, x - r * .08, y - r * .1, r * .1, { fill: '#fff', opacity: .8 });
}
function snail(p, x, y) {
  const g = G(p);
  P(g, 'M' + (x - 34) + ' ' + y + 'C' + (x - 10) + ' ' + (y - 8) + ' ' + (x + 16) + ' ' + (y + 2) + ' ' + (x + 24) + ' ' + (y - 22) + 'C' + (x + 28) + ' ' + (y - 34) + ' ' + (x + 42) + ' ' + (y - 30) + ' ' + (x + 40) + ' ' + (y - 18) + 'C' + (x + 40) + ' ' + y + ' ' + (x + 22) + ' ' + (y + 8) + ' ' + (x - 34) + ' ' + y + 'Z', { fill: '#ffd9a0', stroke: INKC, 'stroke-width': 2.6, 'stroke-linejoin': 'round' });
  for (const [dx, dy] of [[28, -46], [44, -42]]) { L(g, [x + 32, y - 26], [x + dx, y + dy], { stroke: INKC, 'stroke-width': 4 }); C(g, x + dx, y + dy, 5, { fill: '#fff', stroke: INKC, 'stroke-width': 1.8 }); C(g, x + dx + 1, y + dy, 2.2, { fill: INKC }); }
  C(g, x - 3, y - 24, 25, { fill: '#c77dff', stroke: INKC, 'stroke-width': 2.8 });
  P(g, 'M' + (x - 3) + ' ' + (y - 24) + 'c8 -2 9 10 -1 11c-13 1 -17 -17 -3 -22c18 -6 29 18 13 30', { fill: 'none', stroke: '#6a2fb0', 'stroke-width': 3.4, 'stroke-linecap': 'round' });
}
function toadstool(p, x, y, s) {
  R(p, x - 7 * s, y - 22 * s, 14 * s, 24 * s, { rx: 6 * s, fill: '#fff4dc', stroke: INKC, 'stroke-width': 2.4 });
  P(p, 'M' + (x - 25 * s) + ' ' + (y - 18 * s) + 'C' + (x - 22 * s) + ' ' + (y - 52 * s) + ' ' + (x + 22 * s) + ' ' + (y - 52 * s) + ' ' + (x + 25 * s) + ' ' + (y - 18 * s) + 'Z', { fill: '#ff4f62', stroke: INKC, 'stroke-width': 2.6, 'stroke-linejoin': 'round' });
  for (const [a, b, r] of [[-11, -28, 4.5], [5, -37, 5], [14, -25, 3.5]]) C(p, x + a * s, y + b * s, r * s, { fill: '#fff' });
}
function ladybird(p, x, y, a) {
  const g = G(p, { transform: 'translate(' + x + ' ' + y + ') rotate(' + a + ')' });
  C(g, 11, 0, 6.5, { fill: INKC });
  C(g, 0, 0, 12, { fill: '#ff3f4f', stroke: INKC, 'stroke-width': 2.2 });
  L(g, [-12, 0], [10, 0], { stroke: INKC, 'stroke-width': 1.8 });
  for (const [dx, dy] of [[-5, -5], [4, -6], [-5, 5], [4, 6]]) C(g, dx, dy, 2.4, { fill: INKC });
}

function meadow(parent) {
  const rise = spring(parent, 960, 1090, 2.4, 140);
  scroller(rise, 'meadowTile', LOOPD / 3, 1, s => {
    const T = LOOPD / 3, k = T / 24, r = rng(233);
    let d = 'M0 1000';
    for (let i = 0; i < 24; i++) d += 'q' + n(k / 2) + ' ' + (-14 - (i % 3) * 6) + ' ' + n(k) + ' 0';
    P(s, d + 'h2V1090H-2V1000Z', { fill: 'url(#grassG)' });
    P(s, d, { fill: 'none', stroke: INKC, 'stroke-width': 3, 'stroke-linecap': 'round' });
    for (let i = 0; i < 112; i++) tuft(s, 24 + r() * (T - 48), n(1012 + r() * 68), n(14 + r() * 22), ['#8ee060', '#2f9a52', '#b9f07c', '#3fae58'][i % 4]);
    const cols = ['#ff5d73', '#ffd23f', '#ffffff', '#b78cff', '#ff8a3d', '#ff7ac6', '#6ecbff'];
    for (let i = 0; i < 108; i++) {
      const x = 20 + r() * (T - 40), y = 1006 + r() * 66, c = cols[Math.floor(r() * cols.length)], q = 8 + r() * 11;
      daisy(s, n(x), n(y), 30, n(q), c, c === '#ffd23f' ? '#e8662a' : '#ffd23f', r() * 6);
    }
    // the tall ones frame the corners
    [[52, 952, '#ff5d73'], [112, 1002, '#ffd23f'], [1760, 976, '#b78cff'], [1868, 944, '#ff7ac6'], [2200, 972, '#ff8a3d'], [996, 1030, '#ff5d73'], [452, 1018, '#ffd23f'], [1420, 1026, '#ff7ac6']].forEach(([x, y, c]) => tulip(s, x, y, 120, c));
    daisy(s, 188, 972, 110, 27, '#fff', '#ffc531', .3); daisy(s, 18, 1006, 90, 22, '#6ecbff', '#fff3a8', 1);
    daisy(s, 1830, 1010, 80, 30, '#fff', '#ffc531', .9); daisy(s, 1696, 1024, 60, 21, '#ff8a3d', '#fff3a8', .2);
    toadstool(s, 300, 1046, 1.15); toadstool(s, 338, 1056, .75); toadstool(s, 1590, 1052, 1);
    snail(s, 566, 1042);
    ladybird(s, 214, 1034, -20); ladybird(s, 1282, 1040, 160);
    starfish(s, 1170, 1048, 17, '#ffb02e', .5);
  });
}

function butterfly(parent, x, y, s, c1, c2, ph, t0) {
  const g = spring(parent, x, y, t0), m = G(g);
  const wings = G(m);
  for (const side of [-1, 1]) {
    const w = G(wings);
    P(w, 'M0 -2C' + side * 8 + ' -34 ' + side * 40 + ' -36 ' + side * 34 + ' -12C' + side * 32 + ' 0 ' + side * 14 + ' 2 0 2Z', { fill: c1, stroke: INKC, 'stroke-width': 2.4, 'stroke-linejoin': 'round' });
    P(w, 'M0 2C' + side * 30 + ' 0 ' + side * 32 + ' 28 ' + side * 14 + ' 26C' + side * 4 + ' 24 ' + side * 2 + ' 12 0 4Z', { fill: c2, stroke: INKC, 'stroke-width': 2.4, 'stroke-linejoin': 'round' });
    C(w, side * 23, -17, 5, { fill: '#fff' }); C(w, side * 14, 15, 3.5, { fill: '#fff' });
  }
  E(m, 0, 0, 4, 15, { fill: INKC });
  P(m, 'M0 -13q-4 -12 -12 -14M0 -13q4 -12 12 -14', { fill: 'none', stroke: INKC, 'stroke-width': 1.8, 'stroke-linecap': 'round' });
  anim((t, S) => {
    const a = TAU * S.u + ph;
    set(m, 'transform', 'translate(' + n(x + 26 * Math.sin(a)) + ' ' + n(y + 16 * Math.sin(a * 2)) + ') rotate(' + n(14 * Math.cos(a)) + ') scale(' + s + ')');
    set(wings, 'transform', 'scale(' + n(.35 + .65 * Math.abs(Math.cos(TAU * S.u * 9 + ph))) + ' 1)');
  });
}
function bee(parent, x, y, s, ph, t0) {
  const g = spring(parent, x, y, t0);
  const trail = P(g, '', { fill: 'none', stroke: '#fff', 'stroke-width': 2.4, 'stroke-dasharray': '4 7', 'stroke-linecap': 'round' });
  const m = G(g), wing = G(m);
  for (const a of [-30, 12]) E(wing, -2, -14, 7, 12, { fill: '#eaf8ff', stroke: INKC, 'stroke-width': 1.6, transform: 'rotate(' + a + ' -2 -4)' });
  E(m, 0, 0, 17, 12, { fill: '#ffd23f', stroke: INKC, 'stroke-width': 2.4 });
  P(m, 'M-6 -11q-5 11 0 22M3 -12q-5 12 0 24', { fill: 'none', stroke: INKC, 'stroke-width': 4.4 });
  C(m, 11, -3, 2.4, { fill: INKC });
  P(m, 'M-17 0l-7 2l7 3', { fill: INKC });
  const at = a => [x + 34 * Math.sin(a), y + 15 * Math.sin(a * 2)];
  anim((t, S) => {
    const a = TAU * S.u * 2 + ph, p = at(a);
    set(m, 'transform', 'translate(' + pt(p) + ') scale(' + n(Math.cos(a) >= 0 ? s : -s) + ' ' + s + ')');
    set(wing, 'transform', 'scale(1 ' + n(.5 + .5 * Math.abs(Math.sin(TAU * S.u * 22))) + ')');
    let d = 'M' + pt(at(a - .35));
    for (let i = 2; i < 8; i++) d += 'L' + pt(at(a - .35 * i));
    set(trail, 'd', d);
  });
}

function noteShape(p, kind, col) {
  const g = G(p);
  const draw = (c, w) => {
    if (kind === 2) { P(g, 'M0 10C-16 -2 -14 -16 -6 -15C-2 -15 0 -11 0 -9C0 -11 2 -15 6 -15C14 -16 16 -2 0 10Z', { fill: c, stroke: w ? INKC : null, 'stroke-width': w }); return; }
    P(g, 'M6 8V-22' + (kind ? 'L26 -28V2' : 'q12 4 12 18'), { fill: 'none', stroke: c, 'stroke-width': 4.5, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' });
    E(g, 0, 8, 7.5, 5.6, { fill: c, transform: 'rotate(-20 0 8)' });
    if (kind) E(g, 20, 2, 7.5, 5.6, { fill: c, transform: 'rotate(-20 20 2)' });
  };
  draw(col, kind === 2 ? 2.4 : 0);
  return g;
}

function joy(parent) {
  const g = G(parent);
  // speed: tapered streaks peeling off the back
  const lines = [[404, 612, 104, 5], [392, 702, 80, 4], [398, 764, 112, 5], [420, 858, 76, 3.4], [520, 352, 120, 4], [492, 436, 80, 3]];
  lines.forEach(([x, y, l, h], i) => {
    const e = P(g, 'M0 0Q' + n(-l * .2) + ' ' + (-h) + ' ' + (-l) + ' 0Q' + n(-l * .2) + ' ' + h + ' 0 0Z', { fill: '#fff' });
    anim((t, S) => {
      const q = (S.u * 4 + i * .37) % 1;
      set(e, 'transform', 'translate(' + n(x + l * .5 - q * 120) + ' ' + y + ') scale(' + n(.35 + .65 * Math.sin(Math.PI * q)) + ' 1)');
      set(e, 'opacity', n(S.live * clamp(Math.sin(Math.PI * q) * 1.4)));
    });
  });
  // singing
  [[1508, 262, 1, '#ff5d73'], [1500, 236, 2, '#ff7ac6'], [1486, 290, 0, '#7b52e8']].forEach(([x, y, k, c], i) => {
    const w = G(g), nt = noteShape(w, k, c);
    anim((t, S) => {
      const q = (S.u + i / 3 + .45) % 1;
      set(nt, 'transform', 'translate(' + n(x + 62 * q + 12 * Math.sin(TAU * q * 2 + i)) + ' ' + n(y - 118 * q) + ') rotate(' + n(14 * Math.sin(TAU * q + i)) + ') scale(' + n(.7 + .6 * Math.sin(Math.PI * q)) + ')');
      set(nt, 'opacity', n(S.live * clamp(Math.min(q, 1 - q) * 5)));
    });
  });
  // petals on the breeze
  const r = rng(241), cols = ['#ff9ac2', '#ffd23f', '#ffffff', '#ff7a8a', '#9fe07a'];
  for (let i = 0; i < 34; i++) {
    const x = r() * 2200, y = 60 + r() * 840, s = 6 + r() * 8, k = r() * TAU, c = cols[i % 5];
    const e = P(g, 'M' + n(-s) + ' 0Q0 ' + n(-s * .8) + ' ' + n(s) + ' 0Q0 ' + n(s * .8) + ' ' + n(-s) + ' 0Z', { fill: c, stroke: SOFT, 'stroke-width': 1 });
    anim((t, S) => {
      const px = ((x - S.u * 2200) % 2200 + 2200) % 2200 - 140, py = y + 26 * Math.sin(TAU * S.u * 2 + k);
      const hide = px > 860 && px < 1580 && py > 80 && py < 480;
      set(e, 'transform', 'translate(' + n(px) + ' ' + n(py) + ') rotate(' + n(S.u * 720 + k / DEG) + ')');
      set(e, 'opacity', hide ? 0 : n(clamp((t - 3.3) * 3)));
    });
  }
  butterfly(g, 372, 470, .9, '#ff9f45', '#ffd23f', 0, 3.2);
  butterfly(g, 1668, 706, .82, '#8b6cf0', '#ff7ac6', 2.1, 3.3);
  butterfly(g, 1552, 540, .56, '#4dabf7', '#9fe0ff', 4.2, 3.4);
  bee(g, 1592, 452, .9, 1, 3.35);
  bee(g, 1712, 790, .8, 3.5, 3.45);
}

// one burst as everything arrives
function confetti(parent) {
  const g = G(parent), r = rng(251), cols = ['#ff5d73', '#ffd23f', '#2ec4b6', '#8b6cf0', '#ff9f45', '#ffffff', '#4dabf7'];
  const bits = [];
  for (let i = 0; i < 130; i++) {
    const a = r() * TAU, v = 380 + r() * 760, w = 7 + r() * 9;
    const e = R(g, -w / 2, -w * .3, w, w * .6, { rx: 2, fill: cols[i % cols.length], stroke: INKC, 'stroke-width': .8 });
    bits.push([e, a, v, r() * 900, r() * .14]);
  }
  anim((t, S) => {
    bits.forEach(([e, a, v, spin, lag]) => {
      const raw = (t - 2.92 - lag) / .9, on = raw > 0 && raw < 1, q = on ? raw : 0;
      set(e, 'display', on ? null : 'none');
      const k = eoc(q);
      set(e, 'transform', 'translate(' + n(985 + Math.cos(a) * v * k) + ' ' + n(380 + Math.sin(a) * v * k * .8 + 150 * q * q) + ') rotate(' + n(spin * q) + ') scale(1 ' + n(Math.cos(spin * q * .05)) + ')');
      set(e, 'opacity', n(clamp((1 - q) * 2.4)));
    });
  });
}
