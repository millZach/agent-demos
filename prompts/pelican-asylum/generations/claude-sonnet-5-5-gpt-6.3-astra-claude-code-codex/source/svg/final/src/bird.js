/* The pelican: an American white pelican, facing right, delighted. */
function buildBird(L, defs) {
  const rand = rng(20260);
  const out = { feathers: [], bloom: [], fade: [], draw: {} };
  const register = (P, name) => { out.bloom.push(P.fill); (out.draw[name] || (out.draw[name] = [])).push(P.ink); return P; };

  /* ---------- paint ---------- */
  const obb = (stops, x2, y2) => lin(defs, [0, 0], [x2 === undefined ? 1 : x2, y2 || 0], stops, { gradientUnits: 'objectBoundingBox' });
  const fBody = obb([[0, '#c8d3ec'], [0.5, '#f0f4fd'], [1, '#ffffff']]);
  const fBelly = obb([[0, '#b4c0de'], [0.55, '#dde3f3'], [1, '#f7f8fd']]);
  const fWarm = obb([[0, '#e9dcc0'], [0.55, '#fcf3da'], [1, '#fffdf4']]);
  const fLong = obb([[0, '#dbe3f5'], [0.45, '#ffffff'], [0.85, '#eef2fc'], [1, '#d7def2']]);
  const fCov = obb([[0, '#c3cde8'], [0.5, '#f6f8fe'], [1, '#ffffff']]);
  const fBlack = obb([[0, '#454f78'], [0.3, '#2b314d'], [0.75, '#171a2c'], [1, '#0f1120']]);
  /* feathers without a root line also fade out toward the root, so no cut end ever shows */
  const fOpen = obb([[0, '#d5ddf1', 0], [0.12, '#d9e0f3', 0], [0.55, '#f8f9fe', 1], [1, '#ffffff', 1]]);
  const lOpen = obb([[0, '#8797c2', 0], [0.2, '#8797c2', 0], [0.58, '#8797c2', 1], [1, '#8797c2', 1]]);
  const plumage = lin(defs, [852, 190], [905, 455], [[0, '#ffffff'], [0.42, '#fdfdff'], [0.7, '#e6ebf8'], [1, '#c3cde8']]);
  const SH = '#6e83bb';

  const blur = (n) => {
    const id = 'blur' + String(n).replace('.', '_');
    if (!defs.querySelector('#' + id)) {
      const f = el('filter', { id, x: '-50%', y: '-50%', width: '200%', height: '200%' }, defs);
      el('feGaussianBlur', { stdDeviation: n }, f);
    }
    return `url(#${id})`;
  };

  /* ---------- one feather ---------- */
  const longD = (l, w, tip) => tip === 'point'
    ? `M0 ${R2(-w * 0.3)}C${R2(l * 0.3)} ${R2(-w * 0.6)} ${R2(l * 0.74)} ${R2(-w * 0.46)} ${R2(l)} 0C${R2(l * 0.8)} ${R2(w * 0.42)} ${R2(l * 0.35)} ${R2(w * 0.58)} 0 ${R2(w * 0.3)}Z`
    : `M0 ${R2(-w * 0.3)}C${R2(l * 0.32)} ${R2(-w * 0.58)} ${R2(l * 0.86)} ${R2(-w * 0.56)} ${R2(l * 0.98)} ${R2(-w * 0.12)}C${R2(l * 1.02)} ${R2(w * 0.26)} ${R2(l * 0.88)} ${R2(w * 0.5)} ${R2(l * 0.62)} ${R2(w * 0.5)}C${R2(l * 0.35)} ${R2(w * 0.52)} ${R2(l * 0.12)} ${R2(w * 0.4)} 0 ${R2(w * 0.3)}Z`;
  const shortD = (l, w) => `M0 ${R2(-w / 2)}C${R2(l * 0.58)} ${R2(-w * 0.62)} ${R2(l)} ${R2(-w * 0.3)} ${R2(l)} 0C${R2(l)} ${R2(w * 0.3)} ${R2(l * 0.58)} ${R2(w * 0.62)} 0 ${R2(w / 2)}Z`;

  function feather(parent, o) {
    const g = el('g', {}, parent);
    const l = o.l, w = o.w;
    if (o.kind === 'short') {
      /* cap: a rounded root, for a feather that lies over dark quills and cannot fade into them */
      const d = o.cap ? shortD(l, w).slice(0, -1) + `Q${R2(-w * 0.75)} 0 0 ${R2(-w / 2)}Z` : o.open ? shortD(l, w).slice(0, -1) : shortD(l, w);
      if (o.shadow !== false && !o.open) el('path', { d, fill: '#7d8fc0', opacity: 0.2, transform: 'translate(1.6 2.2)' }, g);
      el('path', { d, fill: o.open ? fOpen : o.fill, stroke: o.open ? lOpen : o.line || '#96a5cc', 'stroke-width': o.lw || 0.85, 'stroke-opacity': o.lo === undefined ? 0.75 : o.lo }, g);
      if (o.shaft) el('path', { d: `M${R2(l * (o.open ? 0.45 : 0.15))} 0Q${R2(l * (o.open ? 0.66 : 0.5))} ${R2(-w * 0.07)} ${R2(l * 0.86)} 0`, fill: 'none', stroke: o.shaft, 'stroke-width': 0.7, opacity: 0.8 }, g);
    } else {
      const d = longD(l, w, o.tip);
      el('path', { d, fill: o.black ? '#0b0d18' : '#6c7fb4', opacity: o.black ? 0.28 : 0.3, transform: 'translate(1 3.6)' }, g);
      el('path', { d, fill: o.fill, stroke: o.black ? '#0c0e1b' : '#8b9ac4', 'stroke-width': o.black ? 1.3 : 1.05 }, g);
      el('path', { d: `M${R2(l * 0.04)} 0Q${R2(l * 0.5)} ${R2(-w * 0.12)} ${R2(l * 0.93)} ${R2(-w * 0.02)}`, fill: 'none', stroke: o.black ? '#8792c4' : '#aab8da', 'stroke-width': o.black ? 1.1 : 1.15, 'stroke-linecap': 'round' }, g);
      let barbs = '';
      for (let k = 0.16; k < 0.86; k += 0.09) {
        const x = l * k, y = -w * 0.12 * 4 * k * (1 - k) * 0.5;
        barbs += `M${R2(x)} ${R2(y)}q${R2(l * 0.06)} ${R2(-w * 0.12)} ${R2(l * 0.11)} ${R2(-w * 0.3)}M${R2(x)} ${R2(y)}q${R2(l * 0.06)} ${R2(w * 0.12)} ${R2(l * 0.11)} ${R2(w * 0.32)}`;
      }
      el('path', { d: barbs, fill: 'none', stroke: o.black ? '#59649a' : '#c3cde8', 'stroke-width': 0.75, opacity: o.black ? 0.6 : 0.8 }, g);
      if (o.black) el('path', { d: `M${R2(l * 0.24)} ${R2(w * 0.42)}C${R2(l * 0.5)} ${R2(w * 0.46)} ${R2(l * 0.82)} ${R2(w * 0.46)} ${R2(l * 0.95)} ${R2(w * 0.12)}`, fill: 'none', stroke: '#aab6e6', 'stroke-width': 1.1, opacity: 0.8, 'stroke-linecap': 'round' }, g);
      el('path', { d: `M${R2(l * 0.3)} ${R2(-w * 0.43)}C${R2(l * 0.55)} ${R2(-w * 0.5)} ${R2(l * 0.8)} ${R2(-w * 0.4)} ${R2(l * 0.93)} ${R2(-w * 0.14)}`, fill: 'none', stroke: o.black ? '#7584c4' : '#ffffff', 'stroke-width': 1.5, opacity: o.black ? 0.75 : 1, 'stroke-linecap': 'round' }, g);
    }
    const F = { g, x: o.x, y: o.y, a: o.a, birth: o.birth, lift: o.lift || 0, k: o.k || 3, ph: o.ph || 0, hw: o.hw || 0, key: null };
    out.feathers.push(F);
    return F;
  }

  /* ---------- outlines ---------- */
  const BODY = [[618, 374], [638, 340], [682, 303], [748, 262], [838, 226], [918, 213], [990, 234], [1058, 298], [1084, 350], [1058, 396], [992, 423], [920, 425], [870, 409], [810, 397], [730, 404], [672, 409], [634, 397]];
  const NECK = [[880, 232], [962, 226], [1023, 207], [1030, 171], [1040, 134], [1064, 99], [1104, 79], [1146, 75], [1186, 89], [1207, 116], [1207, 172, 1], [1174, 190], [1134, 196], [1117, 215], [1119, 244], [1136, 278], [1134, 318], [1106, 358], [1056, 392], [960, 370], [900, 310]];
  const BACKLINE = [[618, 374], [638, 340], [682, 303], [748, 262], [838, 226], [908, 214], [964, 225], [1023, 207], [1030, 171], [1040, 134], [1064, 99], [1104, 79], [1146, 75], [1184, 88], [1204, 111]];
  const FRONTLINE = [[1202, 175], [1174, 190], [1134, 196], [1117, 215], [1119, 244], [1136, 278], [1134, 318], [1106, 358], [1062, 396], [1000, 423], [920, 425], [870, 409], [810, 397], [730, 404], [672, 409], [634, 397], [618, 374]];
  /* how much a point follows the head */
  const hwOf = (x, y) => (x > 955 ? smooth((305 - y) / 185) : 0);
  const warp = (pts, hx, hy) => pts.map((p) => { const w = hwOf(p[0], p[1]); return [p[0] + hx * w, p[1] + hy * w, p[2]]; });
  const bodyPoly = poly(BODY, true), neckPoly = poly(NECK, true);

  /* ---------- tail ---------- */
  const tailG = el('g', {}, L.tail);
  for (let i = 0; i < 10; i++) {
    const u = i / 9;
    feather(tailG, {
      x: 668 + 8 * u, y: 346 + u * 30, a: 207 - u * 36, l: 82 + 24 * Math.sin(u * 3), w: 27,
      fill: i % 2 ? fLong : fCov, tip: 'round', birth: 2.32 + (1 - u) * 0.24, lift: 2.6, k: 3, ph: u * 2.1,
    });
  }

  /* ---------- body and neck: base colour ---------- */
  const base = register(part(L.body), 'body');
  const bodyS = shape(base, spline(BODY, true), { fill: plumage }, false);
  const neckS = shape(base, spline(NECK, true), { fill: plumage }, false);

  const clip = el('clipPath', { id: 'birdClip' }, defs);
  const clipBody = el('path', { d: spline(BODY, true) }, clip);
  const clipNeck = el('path', { d: spline(NECK, true) }, clip);

  /* ---------- body contour feathers ---------- */
  const contourG = el('g', {}, L.body);
  const WINGCORE = poly([[870, 290], [946, 282], [1040, 350], [1090, 390], [940, 392], [870, 372]], true);
  const spots = [];
  for (let row = 0, y = 222; y < 436; row++, y += 11.5) {
    for (let x = 580 + (row % 2) * 8; x < 1050; x += 15.5) {
      const px = x + (rand() - 0.5) * 5, py = y + (rand() - 0.5) * 4;
      if (!inside(bodyPoly, px, py) || !inside(bodyPoly, px - 11, py)) continue;
      if (!inside(bodyPoly, px, py - 5) || !inside(bodyPoly, px - 12, py + 5)) continue;
      if (inside(WINGCORE, px, py)) continue;
      spots.push([px, py]);
    }
  }
  spots.sort((a, b) => a[0] - b[0]);
  for (const [x, y] of spots) {
    let a = lerp(157, 188, clamp((y - 250) / 160));
    a = lerp(a, 122, clamp((x - 962) / 70));
    const size = lerp(29, 15, clamp((x - 690) / 300)) * (0.88 + rand() * 0.26);
    const warm = x > 975 && y > 318 && rand() < 0.9;
    feather(contourG, {
      kind: 'short', x, y, a: a + (rand() - 0.5) * 9, l: size, w: size * 0.66,
      fill: warm ? fWarm : y > 372 ? fBelly : fBody, line: warm ? '#d9bd7a' : '#9aaad0',
      birth: 2.0 + 0.55 * clamp((1045 - x) / 480) + rand() * 0.05,
      shaft: size > 22 && rand() < 0.45 ? '#bcc8e6' : null,
    });
  }

  /* ---------- volume: light and shade over the feathers ---------- */
  const shade = register(part(L.body), 'body');
  const sg = el('g', { 'clip-path': 'url(#birdClip)' }, shade.fill);
  const soft = (d, fill, opacity, b) => el('path', { d, fill, opacity, filter: blur(b) }, sg);
  const softLine = (pts, w, color, opacity, b) => el('path', { d: spline(pts, false), fill: 'none', stroke: color, 'stroke-width': w, opacity, filter: blur(b), 'stroke-linecap': 'round' }, sg);
  softLine([[600, 416], [680, 418], [760, 408], [880, 430], [1000, 436], [1080, 366]], 46, SH, 0.38, 13);
  softLine([[664, 405], [740, 402], [812, 394], [868, 408]], 6, '#fff0d8', 0.85, 3);
  softLine([[920, 421], [996, 416], [1050, 390], [1078, 356]], 7, '#fff4e0', 0.95, 4);
  softLine([[1136, 200], [1108, 244], [1130, 304], [1096, 366], [1046, 398]], 34, SH, 0.42, 10);
  softLine([[690, 392], [780, 396], [890, 404], [990, 420], [1086, 404]], 40, SH, 0.66, 10);
  softLine([[690, 322], [770, 258], [870, 222], [970, 252]], 30, '#ffffff', 0.7, 10);
  softLine([[1052, 196], [1030, 232], [964, 246], [890, 248]], 24, SH, 0.3, 9);
  soft(circleD([1076, 344], 40), '#ffd977', 0.4, 15);

  /* ---------- neck down ---------- */
  const neckG = el('g', {}, L.neck);
  const bins = [];
  for (let i = 0; i <= 8; i++) bins.push({ w: i / 8, d: '', d2: '' });
  const spine = poly([[1164, 104], [1096, 126], [1070, 186], [1080, 256], [1046, 312], [970, 350]], false, 24);
  for (let y = 84, row = 0; y < 384; y += 9.6, row++) {
    for (let x = 975 + (row % 2) * 6.5; x < 1204; x += 13) {
      const px = x + (rand() - 0.5) * 4, py = y + (rand() - 0.5) * 3;
      if (!inside(neckPoly, px, py) || !inside(neckPoly, px - 5, py) || !inside(neckPoly, px + 5, py + 3)) continue;
      if (Math.hypot(px - 1148, py - 128) < 30 || (px > 1124 && py > 100 && py < 172)) continue;
      let best = 1e9, bi = 1;
      for (let i = 1; i < spine.length; i++) { const dd = Math.hypot(spine[i][0] - px, spine[i][1] - py); if (dd < best) { best = dd; bi = i; } }
      const t = norm(sub(spine[Math.min(bi + 2, spine.length - 1)], spine[Math.max(bi - 2, 0)]));
      const l = 7 + rand() * 4, side = (rand() - 0.5) * 2;
      const q = [px + t[0] * l, py + t[1] * l], m = [px + t[0] * l / 2 - t[1] * side, py + t[1] * l / 2 + t[0] * side];
      const bin = bins[Math.round(hwOf(px, py) * 8)];
      const seg = `M${pt([px, py])}Q${pt(m)} ${pt(q)}`;
      if (rand() < 0.5) bin.d += seg; else bin.d2 += seg;
    }
  }
  const neckBins = bins.map((b) => {
    const g = el('g', {}, neckG);
    el('path', { d: b.d, fill: 'none', stroke: '#bac5e2', 'stroke-width': 0.9, 'stroke-linecap': 'round', opacity: 0.65 }, g);
    el('path', { d: b.d2, fill: 'none', stroke: '#d3dbf0', 'stroke-width': 1.3, 'stroke-linecap': 'round', opacity: 0.85 }, g);
    return { g, w: b.w };
  });
  /* loose down along the nape */
  const nape = poly([[912, 222], [964, 232], [1022, 212], [1029, 172], [1039, 136]], false, 20);
  for (let i = 0; i < 17; i++) {
    const a = along(nape, i / 16);
    const dir = Math.atan2(a.t[1], a.t[0]) / D2R + 180 + 12 + rand() * 10;
    const size = 17 + rand() * 12;
    const p = [a.p[0] + 4, a.p[1] + 3];
    const g = el('g', {}, neckG);
    el('path', { d: `M0 -3C${R2(size * 0.4)} -3.6 ${R2(size * 0.7)} -2 ${R2(size)} 0.6C${R2(size * 0.6)} 1.4 ${R2(size * 0.3)} 2.8 0 3Z`, fill: '#ffffff', stroke: '#8c9cc6', 'stroke-width': 0.8 }, g);
    out.feathers.push({ g, x: p[0], y: p[1], a: dir, birth: 2.0 + (i / 16) * 0.3, lift: 5, k: 6, ph: i * 0.9, hw: hwOf(p[0], p[1]), key: null });
  }

  /* ---------- crest ---------- */
  const crestG = el('g', {}, L.tail);
  const crestFill = lin(defs, [0, 0], [100, 0], [[0, '#ffffff'], [0.35, '#fff6d2'], [0.75, '#ffe08e'], [1, '#f3bd4c']]);
  [[1094, 98, 204, 84, 20], [1088, 105, 193, 108, 26], [1082, 113, 182, 102, 24], [1079, 121, 170, 80, 18], [1100, 93, 217, 56, 12]].forEach(([x, y, ang, l, curl], i) => {
    /* turned this far over, local +y points up: the tip flicks upward */
    const pts = [[0, 0], [l * 0.34, curl * 0.12], [l * 0.7, curl * 0.1], [l, curl * 0.55]];
    const g = el('g', {}, crestG);
    el('path', { d: limb(pts, [11, 12.5, 7, 0.6]), fill: crestFill, stroke: '#a98c4c', 'stroke-width': 0.9, 'stroke-linejoin': 'round' }, g);
    el('path', { d: spline(pts.map((p) => [p[0], p[1] - 0.5]), false), fill: 'none', stroke: '#d6b768', 'stroke-width': 0.8, opacity: 0.8 }, g);
    /* fa: how far this plume swings up when she is frightened */
    out.feathers.push({ g, x, y, a: ang, birth: 2.62 + i * 0.045, lift: 5, k: 5 + (i % 3), ph: i * 1.7, hw: 1, key: null, fa: [46, 43, 40, 36, 51][i], fs: 0.12 });
  });

  /* ---------- contour lines ---------- */
  const lines = el('g', {}, L.neck);
  const mkLine = (w, fill) => el('path', { d: '', fill: fill || '#1d2750' }, lines);
  /* warm light from the sun, upper right, just inside the lit edges */
  const rimBack = mkLine(0, '#ffecae'), rimFront = mkLine(0, '#ffecae');
  const backL = mkLine(), frontL = mkLine();
  out.penPaths = [];

  /* ---------- scapulars: long plumes over the shoulder ---------- */
  const scapG = el('g', {});

  /* ---------- far wing: only its hand shows, round the far grip ---------- */
  const farHand = register(part(L.farHand), 'farHand');
  const farFill = lin(defs, [1080, 320], [1100, 400], [[0, '#e3e9f8'], [1, '#aab6d8']]);
  shape(farHand, spline([[1040, 300], [1094, 326], [1128, 352], [1146, 370, 1], [1112, 392], [1060, 378], [1020, 344]], true), { fill: farFill });
  const finger = (P, pts, w, fill, edge) => {
    const ws = pts.map((_, i) => { const u = i / (pts.length - 1); return u < 0.5 ? lerp(w * 0.9, w, u * 2) : lerp(w, w * 0.86, (u - 0.5) / 0.5); });
    const paint = fill || lin(defs, pts[0], pts[pts.length - 1], [[0, '#ffffff'], [0.55, '#fbfcff'], [0.82, '#dde5f7'], [1, '#b3c1e6']]);
    /* no Z: the root of the finger stays unlined and melts into the wrist */
    shape(P, limb(pts, ws, 0, 1, true).slice(0, -1), { fill: paint }, { 'stroke-width': 1.25 });
    const q = poly(pts, false, 14);
    el('path', { d: taper(q, 1.7, { s: 0.3, e: 0.2, a: 0.3, b: 0.5 }, 0.84), fill: edge || '#97a4d4' }, P.fill);
    let barbs = '';
    for (let u = 0.2; u < 0.86; u += 0.1) {
      const a = along(q, u), n = perp(a.t), h = w * 0.34;
      for (const sd of [1, -1]) barbs += `M${pt(a.p)}Q${pt(add(a.p, add(mul(a.t, 3), mul(n, sd * h * 0.6))))} ${pt(add(a.p, add(mul(a.t, 10), mul(n, sd * h))))}`;
    }
    el('path', { d: barbs, fill: 'none', stroke: '#8793c2', 'stroke-width': 0.75, opacity: 0.7 }, P.fill);
  };
  finger(farHand, [[1100, 364], [1140, 360], [1174, 370], [1190, 390], [1182, 408]], 18, lin(defs, [1100, 364], [1182, 408], [[0, '#e9eefb'], [1, '#9eaedb']]));
  finger(farHand, [[1092, 376], [1128, 372], [1152, 384], [1166, 404], [1156, 422]], 18, lin(defs, [1092, 376], [1156, 422], [[0, '#e9eefb'], [1, '#9eaedb']]));

  /* ---------- near wing ---------- */
  const wingTurn = el('g', {}, L.wing);
  const WING = [[898, 246], [962, 255], [1018, 296], [1066, 344], [1108, 376], [1134, 392, 1], [1106, 412], [1040, 416], [960, 410], [884, 398], [800, 392], [736, 386], [690, 374, 1], [742, 348], [806, 300], [854, 264]];
  const wingCast = el('path', { d: spline(WING, true), fill: '#5d71ab', opacity: 0.4, filter: blur(7), transform: 'translate(-3 11)' }, wingTurn);
  const wingBase = register(part(wingTurn), 'wing');
  const wingFill = lin(defs, [910, 256], [944, 420], [[0, '#ffffff'], [0.5, '#f1f4fd'], [1, '#c2cbe8']]);
  shape(wingBase, spline(WING, true), { fill: wingFill }, false);
  const curved = (parent, o) => {
    const g = el('g', {}, parent);
    const pts = [[0, 0], [o.l * 0.34, o.bend * 0.1], [o.l * 0.68, o.bend * 0.55], [o.l, o.bend * 1.35]];
    const d = limb(pts, [o.black ? 3 : 0.6, o.w, o.w * 0.74, o.black ? 3 : 1]);
    el('path', { d, fill: o.black ? '#0b0d18' : '#5a6da6', opacity: o.black ? 0.22 : 0.24, transform: 'translate(0 4.6)' }, g);
    el('path', { d, fill: o.fill || fLong, stroke: o.black ? '#0c0e1b' : '#8b9ac6', 'stroke-width': o.black ? 1.2 : 1, 'stroke-linejoin': 'round' }, g);
    el('path', { d: spline(pts, false), fill: 'none', stroke: o.black ? '#7f8bc0' : '#b3c0e0', 'stroke-width': 1, 'stroke-linecap': 'round' }, g);
    el('path', { d: limb(pts.map((q) => [q[0], q[1] + o.w * 0.2]), [0.6, 2.6, 2, 0.4]), fill: o.black ? '#8f9ad2' : '#ffffff', opacity: o.black ? 0.75 : 1 }, g);
    out.feathers.push({ g, x: o.x, y: o.y, a: o.a, birth: o.birth, lift: o.lift, k: o.k, ph: o.ph, hw: 0, key: null });
  };
  /* black flight feathers: primaries swept to a point at the rear, secondaries fringing the lower edge */
  const secG = el('g', {}, wingTurn);
  const flight = (x, y, a, l, w, birth, lift, ph) => feather(secG, { x, y, a, l, w, fill: fBlack, black: true, tip: 'round', birth, lift, k: 6, ph });
  [[904, 318, 164, 142, 27, 12], [912, 334, 169, 176, 29, 14], [916, 350, 173, 200, 30, 16], [918, 368, 179, 170, 29, 12]].forEach(([x, y, a, l, w, bend], i) => {
    curved(secG, { x, y, a, l, w, bend, fill: fBlack, black: true, birth: 2.3 + i * 0.05, lift: 1.3, k: 6, ph: i * 0.9 });
  });
  const secLine = poly([[1084, 392], [1030, 394], [966, 390], [906, 382], [860, 368]], false);
  for (let i = 0; i < 8; i++) {
    const u = i / 7, a = along(secLine, u);
    flight(a.p[0], a.p[1], lerp(141, 171, u), lerp(66, 118, smooth(u * 1.3)), 27, 2.34 + (1 - u) * 0.26, 1.2, i * 0.8);
  }
  const covG = el('g', {}, wingTurn);
  const lead = poly([[884, 252], [958, 258], [1013, 298], [1060, 342], [1104, 374], [1130, 391]], false);
  const total = cumulative(lead).pop();
  /* greater coverts: they lie over the base of every black quill, as on the real bird */
  for (let i = 9; i >= 0; i--) {
    const u = i / 9, q = along(secLine, u), a = lerp(143, 173, u);
    const l = lerp(34, 50, smooth(u * 1.3));
    feather(covG, { kind: 'short', cap: true, shadow: false, fill: fCov, line: '#8797c2', x: q.p[0] - Math.cos(a * D2R) * l * 0.56, y: q.p[1] - Math.sin(a * D2R) * l * 0.56, a, l, w: 25, birth: 2.3 + (1 - u) * 0.26, shaft: '#aebbdd' });
  }
  const rows = [
    { off: 62, gap: 17, l: 68, w: 22, a: 166, from: 0.0, to: 0.86, long: true, b: 2.28 },
    { off: 45, gap: 14, l: 48, w: 21, a: 160, from: 0.0, to: 0.9, b: 2.2 },
    { off: 25, gap: 12, l: 34, w: 18, a: 153, from: 0.0, to: 0.96, b: 2.14 },
    { off: 8, gap: 10, l: 23, w: 14, a: 146, from: 0.0, to: 1.0, b: 2.08 },
  ];
  rows.forEach((r) => {
    const n = Math.floor((total * (r.to - r.from)) / r.gap);
    for (let i = 0; i <= n; i++) {
      const u = r.from + (i / n) * (r.to - r.from), q = along(lead, u), nr = perp(q.t);
      const narrow = 1 - 0.46 * smooth((u - 0.5) / 0.5);
      const off = r.off * narrow + (rand() - 0.5) * 3;
      const x = q.p[0] + nr[0] * off, y = q.p[1] + nr[1] * off;
      const l = r.l * narrow * (0.9 + rand() * 0.2), a = r.a + 8 * u + (rand() - 0.5) * 6;
      if (r.long) feather(covG, { x, y, a, l, w: r.w, fill: fCov, tip: 'round', birth: r.b + (i / n) * 0.3, lift: 0.8, k: 6, ph: i });
      else feather(covG, { kind: 'short', open: r.off > 20, x: x - 3, y, a, l, w: r.w, fill: fCov, line: '#8797c2', birth: r.b + (i / n) * 0.3, shaft: '#aebbdd' });
    }
  });
  /* flank coverts: close the bare ground between the shoulder plumes and the black quills */
  const flankG = el('g', {}, wingTurn);
  const upper = poly([[960, 262], [884, 266], [820, 302], [762, 346]], false);
  const lower = poly([[1000, 318], [930, 320], [860, 336], [786, 358]], false);
  const middle = poly([[984, 290], [908, 292], [838, 318], [776, 351]], false);
  [[upper, 11, 40, 17], [middle, 10, 44, 18], [lower, 9, 48, 19]].forEach(([P, n, l, w], r) => {
    for (let i = n - 1; i >= 0; i--) {
      const u = (i + (r % 2) * 0.4) / n, q = along(P, u);
      feather(flankG, { kind: 'short', cap: true, shadow: false, x: q.p[0] + 18,y: q.p[1] + (rand() - 0.5) * 3, a: 168 - 16 * u + (rand() - 0.5) * 6, l: l * (1 - 0.35 * u), w: w * (1 - 0.3 * u), fill: fCov, line: '#93a3cc', birth: 2.3 + u * 0.25 + r * 0.04, shaft: '#b9c5e4' });
    }
  });

  /* the bend of the wing, inked like the back */
  const wingLine = el('path', { d: '', fill: '#1d2750' }, wingTurn);
  const wingEdge = poly([[848, 270], [892, 247], [962, 254], [1019, 295], [1067, 343], [1109, 375], [1136, 393]], false, 16);

  /* scapulars drape from the shoulder over the folded wing */
  L.wing.appendChild(scapG);
  [[962, 238, 161, 80], [934, 233, 164, 98], [904, 236, 168, 110], [874, 248, 173, 112],
    [958, 262, 164, 68], [928, 260, 168, 88], [896, 264, 172, 100], [864, 276, 175, 90]].forEach(([x, y, a, l], i) => {
    curved(scapG, { x, y, a, l, w: 23, bend: -10, birth: 2.42 + i * 0.05, lift: 3.4, k: 3, ph: i * 0.5 });
  });

  /* hands: three feather fingers fold over the grip and tuck under it, the thumb lies along the top */
  const highG = el('g', {}, L.fingersHigh), lowG = el('g', {}, L.fingersLow);
  const high = register(part(highG), 'hand');
  finger(high, [[1116, 378], [1152, 376], [1172, 394], [1171, 416], [1160, 431]], 18);
  finger(high, [[1094, 384], [1128, 383], [1149, 400], [1148, 424], [1136, 439]], 19);
  finger(high, [[1068, 391], [1104, 391], [1125, 408], [1124, 431], [1111, 445]], 20);
  const thumb = register(part(highG), 'hand');
  finger(thumb, [[1058, 372], [1092, 366], [1122, 370], [1143, 380]], 13);
  const cuff = el('g', {}, highG);
  [[1086, 394], [1082, 378], [1066, 404], [1070, 386], [1060, 366], [1046, 394], [1050, 376], [1036, 358], [1026, 376]].forEach(([x, y], i) => {
    feather(cuff, { kind: 'short', open: true, x, y, a: 18 + (i % 3) * 5, l: i < 2 ? 30 : 42, w: 16, fill: fCov, line: '#8797c2', birth: 2.55 + i * 0.02, shaft: '#aebbdd' });
  });

  /* ---------- legs and feet ---------- */
  const THIGH = 238, SHANK = 268;
  function leg(layer, near) {
    const root = el('g', {}, layer);
    const P = register(part(root), near ? 'legNear' : 'legFar');
    const orange = near
      ? obb([[0, '#ffc24c'], [0.5, '#fb8f20'], [1, '#e26a0e']], 1, 0.35)
      : obb([[0, '#e8963c'], [0.5, '#d0741f'], [1, '#aa5613']], 1, 0.35);
    const line = { 'stroke-width': 1.7, stroke: near ? '#6a2c04' : '#3a1c08' };
    /* the line is laid under the paint, so overlapping parts read as one limb */
    const under = el('path', { d: '', fill: 'none', stroke: line.stroke, 'stroke-width': 3.8, 'stroke-linejoin': 'round' }, P.fill);
    const skin = shape(P, '', { fill: orange }, false);
    const sketch = el('path', { d: '', fill: 'none', stroke: line.stroke, 'stroke-width': 2.6, pathLength: 1 }, P.ink);
    const dark = el('path', { d: '', fill: near ? '#b94e05' : '#6a300b', opacity: 0.55 }, P.fill);
    const lite = el('path', { d: '', fill: near ? '#ffe2a2' : '#e2aa68', opacity: 0.85 }, P.fill);
    const scutes = el('path', { d: '', fill: 'none', stroke: near ? '#a84304' : '#5f2b09', 'stroke-width': 1.25, 'stroke-linecap': 'round' }, P.fill);

    const foot = el('g', {}, root);
    const FP = part(foot);
    out.fade.push({ g: FP.fill, pos: [900, 850] });
    out.draw[near ? 'legNear' : 'legFar'].push(FP.ink);
    const webFill = near ? obb([[0, '#ff9420'], [0.55, '#ffae3c'], [1, '#ffd377']]) : obb([[0, '#c06c1f'], [1, '#e09c46']]);
    shape(FP, 'M-6 -9C18 -20 46 -23 77 -19C61 -9 66 -2 98 9C73 12 66 23 77 39C52 29 28 22 -2 14C-14 9 -14 -4 -6 -9Z', { fill: webFill }, line);
    el('path', { d: 'M20 -11Q42 -13 62 -14M30 -9Q44 -8 58 -8M24 4Q46 3 70 7M34 9Q48 10 62 12M16 12Q36 18 58 27M12 6Q30 9 46 13', fill: 'none', stroke: near ? '#e8780f' : '#8d4613', 'stroke-width': 1, 'stroke-linecap': 'round' }, FP.fill);
    const toe = (pts, w) => {
      const q = poly(pts, false, 16);
      shape(FP, taper(q, w, { s: 1, e: 0.55, a: 0.1, b: 0.5 }), { fill: orange }, line);
      const tip = pts[pts.length - 1], t = along(q, 1).t, ang = Math.atan2(t[1], t[0]);
      const T = (x, y) => pt(rot([tip[0] + x, tip[1] + y], tip, ang));
      shape(FP, `M${T(-2, -3)}C${T(5, -3.6)} ${T(10, 0)} ${T(11, 6)}C${T(7, 2.4)} ${T(3, 2.6)} ${T(-2, 3)}Z`, { fill: '#46200c' }, { 'stroke-width': 0.9 });
      el('path', { d: spline(pts.slice(0, -1).map((p) => [p[0], p[1] - w * 0.2]), false), fill: 'none', stroke: near ? '#ffdc8f' : '#d9984e', 'stroke-width': 2, 'stroke-linecap': 'round' }, FP.fill);
    };
    toe([[-4, 4], [-15, 11], [-27, 14]], 10);
    toe([[2, -6], [28, -17], [54, -20], [77, -18]], 8.5);
    toe([[4, 1], [34, -3], [66, 0], [96, 9]], 9.5);
    toe([[0, 8], [26, 13], [50, 18], [67, 26], [76, 38]], 10.5);
    shape(FP, 'M-9 -7C4 -11 14 -6 17 1C14 9 4 13 -7 10C-13 6 -13 -3 -9 -7Z', { fill: orange }, false);

    /* feathered thigh: the body's own feathers carried on down over the leg, swung from the hip */
    const Q = register(part(root), near ? 'legNear' : 'legFar');
    const drumF = el('g', {}, Q.fill), drumI = el('g', {}, Q.ink);
    const HALF = [[8, 40], [44, 42], [76, 35], [108, 25], [136, 18], [152, 15]];
    const halfAt = (x) => { let i = 0; while (i < HALF.length - 2 && x > HALF[i + 1][0]) i++; const [x0, w0] = HALF[i], [x1, w1] = HALF[i + 1]; return lerp(w0, w1, clamp((x - x0) / (x1 - x0))); };
    const upper = HALF.map(([x, w]) => [x, w]), lower = HALF.map(([x, w]) => [x, -w]);
    el('path', { d: spline(upper, false) + 'L' + lower.slice().reverse().map(pt).join('L') + 'Q-26 0 8 40Z', fill: near ? '#e6ebf9' : '#b3bddf' }, drumF);
    /* the feathers stay inside the sides of the thigh and only their tips run past its end */
    const cid = 'thigh' + (near ? 'N' : 'F'), cp = el('clipPath', { id: cid }, defs);
    el('path', { d: spline(upper, false) + 'L196 16L196 -16L' + lower.slice().reverse().map(pt).join('L') + 'Q-26 0 8 40Z' }, cp);
    const quills = el('g', { 'clip-path': `url(#${cid})` }, drumF);
    const rr = rng(near ? 5 : 9);
    /* rows from the knee up, so each row lies over the roots of the one below */
    [[134, 2], [112, 3], [90, 4], [68, 4], [46, 5], [24, 5]].forEach(([x, n], row) => {
      const half = halfAt(x + 14);
      for (let i = 0; i < n; i++) {
        const y = n === 1 ? 0 : lerp(-half + 7, half - 7, i / (n - 1)) + (rr() - 0.5) * 4;
        const l = row === 0 ? 40 : 34 + rr() * 6, w = row === 0 ? 17 : 19;
        const g = el('g', { transform: `translate(${R2(x + (rr() - 0.5) * 6)} ${R2(y)}) rotate(${R2(y * 0.12 + (rr() - 0.5) * 7)})` }, quills);
        el('path', { d: shortD(l, w), fill: near ? (Math.abs(y) > half * 0.55 && y > 0 ? fBelly : fBody) : '#bcc6e6', stroke: near ? '#8797c2' : '#6f7dab', 'stroke-width': 1.1 }, g);
        el('path', { d: `M${R2(l * 0.3)} 0Q${R2(l * 0.55)} -1.4 ${R2(l * 0.84)} 0`, fill: 'none', stroke: near ? '#b3c0e3' : '#8e9bc8', 'stroke-width': 0.8 }, g);
      }
    });
    for (const side of [upper, lower]) el('path', { d: spline(side.slice(1), false), fill: 'none', stroke: '#1d2750', 'stroke-width': near ? 3.6 : 3.2, 'stroke-linecap': 'round', pathLength: 1 }, drumI);

    return {
      update(s) {
        const q = G.pedal(s.theta, near), tilt = G.tilt(s.theta, near);
        const A = add(q, rot([-34, -21], [0, 0], tilt));
        const K = near ? [886, 392 + s.bob] : [866, 386 + s.bob];
        const v = sub(A, K), d = Math.min(len(v), THIGH + SHANK - 0.5);
        const base = Math.atan2(v[1], v[0]);
        const al = Math.acos(clamp((THIGH * THIGH + d * d - SHANK * SHANK) / (2 * THIGH * d), -1, 1));
        const j1 = polar(K, THIGH, base + al), j2 = polar(K, THIGH, base - al);
        const J = j1[0] < j2[0] ? j1 : j2;
        const u1 = norm(sub(J, K)), u2 = norm(sub(A, J));
        const tibia = [add(K, mul(u1, 50)), add(J, mul(u1, -46)), J];
        const pts = [J, add(J, mul(u2, 44)), add(A, mul(u2, 3))];
        const ws = [25, 20.5, 24];
        const whole = limb(tibia, [44, 27, 25]) + circleD(J.map(R2), 13.4) + limb(pts, ws);
        skin.set(whole); under.setAttribute('d', whole);
        sketch.setAttribute('d', limb([tibia[0], tibia[1], add(J, mul(u1, -12))], [44, 27, 25]) + limb([add(J, mul(u2, 12)), pts[1], pts[2]], ws));
        sketch.style.display = s.t < 3.1 ? '' : 'none';
        /* which side of the leg faces the light (up and to the right) */
        const n2 = perp(u2), sd = n2[0] - n2[1] > 0 ? 1 : -1;
        dark.setAttribute('d', limb([add(J, mul(u2, 2)), pts[1], pts[2]], ws, -0.26 * sd, 0.4));
        lite.setAttribute('d', limb([add(J, mul(u2, 12)), pts[1], pts[2]], ws, 0.2 * sd, 0.17) + limb([tibia[0], tibia[1], add(J, mul(u1, -9))], [30, 27, 25], 0.2 * sd, 0.15));
        let sc = '';
        const L2 = len(sub(A, J));
        for (let x = 20; x < L2 - 10; x += 10) {
          const w = lerp(10, 9, x / L2), c = add(J, mul(u2, x));
          sc += `M${pt(add(c, mul(n2, w * 0.92 * sd)))}Q${pt(add(c, add(mul(u2, 5), mul(n2, w * 0.25 * sd))))} ${pt(add(c, mul(n2, -w * 0.2 * sd)))}`;
        }
        scutes.setAttribute('d', sc);
        foot.setAttribute('transform', `translate(${pt(A)}) rotate(${R2(tilt / D2R)}) scale(1.14)`);
        const swing = `translate(${pt(K)}) rotate(${R2(Math.atan2(u1[1], u1[0]) / D2R)})`;
        drumF.setAttribute('transform', swing); drumI.setAttribute('transform', swing);
      },
    };
  }
  out.legFar = leg(L.farLeg, false);
  out.legNear = leg(L.nearLeg, true);

  /* ---------- head ---------- */
  const headG = el('g', {}, L.head);
  const billG = el('g', { transform: 'translate(38 6)' }, headG);
  const jaw = el('g', {}, billG);

  /* inside of the mouth, seen when she calls */
  const mouth = el('path', { d: '', fill: lin(defs, [1164, 160], [1370, 215], [[0, '#5c121d'], [0.7, '#b93b2c'], [1, '#e8693a']]) }, billG);
  billG.insertBefore(mouth, jaw);

  const pouchP = register(part(jaw), 'pouch');
  const pouchFill = el('radialGradient', { id: 'pouchG', gradientUnits: 'userSpaceOnUse', cx: 1322, cy: 264, r: 222 }, defs);
  for (const [o, c, a] of [[0, '#fff6bd', 0.8], [0.3, '#ffd966', 0.84], [0.6, '#ffae3a', 0.88], [0.85, '#fb8a2a', 0.92], [1, '#e8661c', 0.96]]) el('stop', { offset: o, 'stop-color': c, 'stop-opacity': a }, pouchFill);
  const POUCH = [[1164, 174, 1], [1250, 188], [1360, 218], [1470, 251], [1549, 269, 1], [1503, 288], [1430, 319], [1340, 351], [1256, 357], [1192, 338], [1144, 298], [1108, 254], [1096, 220], [1106, 194], [1132, 180]];
  const swayed = (pts, sx, sy) => pts.map((p) => {
    const w = clamp((p[1] - 178) / 165) * clamp((p[0] - 1075) / 90) * clamp((1560 - p[0]) / 150);
    return [p[0] + sx * w, p[1] + sy * w, p[2]];
  });
  const pouchBase = el('path', { d: spline(POUCH, true), fill: '#ffbc48' }, pouchP.fill);
  const pouchS = shape(pouchP, spline(POUCH, true), { fill: 'url(#pouchG)' }, { 'stroke-width': 2.1, stroke: '#7a2c06' });
  const pclip = el('clipPath', { id: 'pouchClip' }, defs);
  const pclipPath = el('path', { d: spline(POUCH, true) }, pclip);
  const inPouch = el('g', { 'clip-path': 'url(#pouchClip)' }, pouchP.fill);
  /* the neck seen through the skin */
  el('path', { d: spline([[1166, 172], [1114, 188], [1094, 214], [1098, 246]], false), fill: 'none', stroke: '#b8461a', 'stroke-width': 17, opacity: 0.3, filter: blur(5) }, inPouch);
  el('path', { d: spline([[1166, 176], [1124, 196], [1108, 222], [1112, 256]], false), fill: 'none', stroke: '#fff2c4', 'stroke-width': 7, opacity: 0.55, filter: blur(3) }, inPouch);
  /* his lunch */
  const fish = el('g', {}, inPouch);
  const fishIn = el('g', { opacity: 0.56, filter: blur(1.1) }, fish);
  const fc = '#9c3a10';
  const fishTail = el('path', { d: 'M-34 0C-48 -9 -60 -22 -74 -24C-66 -8 -66 8 -74 24C-60 22 -48 9 -34 0Z', fill: fc }, fishIn);
  el('path', { d: 'M62 3C50 -17 18 -25 -8 -19C-22 -15 -34 -7 -42 -2V4C-34 9 -22 17 -8 21C18 27 50 21 62 3Z', fill: fc }, fishIn);
  el('path', { d: 'M18 -21C10 -36 -6 -34 -20 -28C-10 -26 -8 -22 -8 -17ZM8 22C4 34 -6 36 -14 34C-8 30 -8 24 -6 20Z', fill: fc }, fishIn);
  el('path', { d: 'M32 -16C24 -6 24 10 32 19M16 -8q-6 7 0 14M2 -9q-6 8 0 17M-12 -8q-6 7 0 15', fill: 'none', stroke: '#ffc55a', 'stroke-width': 1.8 }, fishIn);
  el('circle', { cx: 45, cy: -3, r: 5.4, fill: '#ffe9a8' }, fishIn);
  el('circle', { cx: 46, cy: -3, r: 2.6, fill: '#5a1a04' }, fishIn);
  el('path', { d: 'M62 3L50 6', stroke: '#ffc55a', 'stroke-width': 1.6 }, fishIn);

  /* veins and folds */
  const veins = el('g', {}, inPouch);
  const rv = rng(88);
  let vd = '', vd2 = '';
  for (let i = 0; i < 11; i++) {
    const x = 1190 + i * 31;
    const y = 180 + (x - 1190) * 0.26;
    const l = 88 * Math.sin(Math.PI * clamp((x - 1130) / 440)) + 14;
    const a = [x, y], m = [x - 10 - rv() * 16, y + l * 0.45], e = [x - 22 - rv() * 22, y + l * (0.8 + rv() * 0.3)];
    vd += `M${pt(a)}Q${pt([m[0] + 12, m[1] - 10])} ${pt(m)}T${pt(e)}`;
    vd2 += `M${pt(m)}q${R2(8 + rv() * 8)} ${R2(8 + rv() * 8)} ${R2(8 + rv() * 10)} ${R2(22 + rv() * 14)}M${pt([lerp(a[0], m[0], 0.6), lerp(a[1], m[1], 0.6)])}q-9 6 -17 ${R2(18 + rv() * 8)}`;
  }
  el('path', { d: vd, fill: 'none', stroke: '#d4511a', 'stroke-width': 1.5, opacity: 0.45, 'stroke-linecap': 'round' }, veins);
  el('path', { d: vd2, fill: 'none', stroke: '#d4511a', 'stroke-width': 0.85, opacity: 0.4, 'stroke-linecap': 'round' }, veins);
  const folds = [[[1118, 200], [1112, 226], [1126, 256], [1156, 290]], [[1132, 192], [1130, 230], [1148, 266], [1188, 306], [1226, 336]], [[1148, 186], [1152, 222], [1174, 260], [1212, 300], [1256, 326]], [[1170, 186], [1182, 214], [1206, 240], [1242, 262]]];
  folds.forEach((f, i) => {
    el('path', { d: taper(poly(f, false), 3.4 - i * 0.4, { a: 0.35, b: 0.45 }), fill: '#c9560f', opacity: 0.55 }, inPouch);
    el('path', { d: taper(poly(f.map((p) => [p[0] + 5, p[1] - 2]), false), 3, { a: 0.35, b: 0.45 }), fill: '#ffeaa6', opacity: 0.75 }, inPouch);
  });
  el('path', { d: spline([[1176, 190], [1300, 224], [1424, 264], [1524, 274]], false), fill: 'none', stroke: '#c0501a', 'stroke-width': 4, opacity: 0.3, filter: blur(1.4) }, inPouch);
  el('path', { d: taper(poly([[1128, 256], [1178, 318], [1250, 345], [1340, 339], [1422, 308], [1500, 280]], false), 9, { a: 0.4, b: 0.4 }), fill: '#fff6cf', opacity: 0.8, filter: blur(1.6) }, inPouch);
  el('path', { d: taper(poly([[1228, 322], [1290, 330], [1356, 318], [1420, 292]], false), 5, { a: 0.45, b: 0.45 }), fill: '#ffffff', opacity: 0.72 }, inPouch);

  /* lower mandible */
  const lowerP = register(part(jaw), 'bill');
  const LOWER = [[1160, 159, 1], [1250, 175], [1360, 205], [1470, 238], [1552, 259, 1], [1567, 265], [1551, 274, 1], [1470, 254], [1360, 222], [1250, 191], [1163, 179, 1]];
  shape(lowerP, spline(LOWER, true), { fill: lin(defs, [1320, 188], [1308, 216], [[0, '#ffd45c'], [0.5, '#ff9f24'], [1, '#e2650f']]) }, { stroke: '#7a2c06' });
  shape(lowerP, spline([[1520, 250], [1553, 259, 1], [1567, 265], [1551, 274, 1], [1522, 268]], true), { fill: '#d63d1e' }, { 'stroke-width': 1.1, stroke: '#6a1d06' });
  el('path', { d: taper(poly([[1172, 170], [1260, 186], [1370, 217], [1490, 255]], false), 2.6, {}), fill: '#fff0b0', opacity: 0.9 }, lowerP.fill);

  /* lores and cheek */
  const skinP = register(part(headG), 'head');
  shape(skinP, spline([[1129, 129], [1136, 113], [1156, 107], [1192, 112, 1], [1205, 168, 1], [1186, 160], [1166, 148], [1144, 148], [1133, 141]], true), { fill: lin(defs, [1142, 108], [1176, 164], [[0, '#ffe58a'], [0.55, '#ffbd3c'], [1, '#fa9426']]) }, { 'stroke-width': 1.3, stroke: '#a95a10' });
  const blush = el('path', { d: circleD([1160, 162], 13), fill: '#ff6f61', opacity: 0.27, filter: blur(5) }, skinP.fill);

  /* upper mandible */
  const upperG = el('g', { transform: 'translate(38 6)' }, headG);
  const upperP = register(part(upperG), 'bill');
  const UPPER = [[1149, 106, 1], [1212, 108], [1300, 130], [1420, 172], [1520, 208], [1559, 224], [1582, 240], [1591, 259], [1580, 281, 1], [1572, 264], [1555, 252, 1], [1478, 233], [1358, 199], [1248, 172], [1165, 159, 1], [1156, 134]];
  shape(upperP, spline(UPPER, true), { fill: lin(defs, [1360, 128], [1326, 214], [[0, '#ffe985'], [0.3, '#ffc233'], [0.62, '#ff931c'], [1, '#e05a0c']]) }, { stroke: '#7a2c06', 'stroke-width': 2.2 });
  shape(upperP, spline(UPPER, true), { fill: lin(defs, [1150, 0], [1590, 0], [[0, '#ff6a2a', 0], [0.55, '#ff5a20', 0.05], [1, '#e0321a', 0.7]]) }, false);
  const bt = (pts, w, fill, opacity, o) => el('path', { d: taper(poly(pts, false), w, o || { a: 0.25, b: 0.3 }), fill, opacity }, upperP.fill);
  bt([[1158, 121], [1216, 123], [1300, 144], [1420, 186], [1522, 222], [1562, 240]], 4, '#bd500a', 0.7);
  bt([[1168, 113], [1214, 115], [1300, 137], [1420, 179], [1514, 214]], 5.4, '#fffbe0', 0.95, { a: 0.18, b: 0.55 });
  bt([[1178, 150], [1260, 162], [1360, 190], [1470, 222], [1548, 246]], 6, '#d4530c', 0.5);
  bt([[1170, 156], [1250, 169], [1358, 196], [1478, 230], [1554, 250]], 2.4, '#ffd878', 0.9);
  /* bill pores along the ridge */
  const rp = rng(3);
  let pores = '';
  for (let i = 0; i < 46; i++) {
    const u = rp(), x = 1220 + u * 300, y = 134 + u * 102 + rp() * 22 - 4;
    pores += `M${R2(x)} ${R2(y)}l${R2(2 + rp() * 5)} ${R2(0.8 + rp() * 1.8)}`;
  }
  el('path', { d: pores, stroke: '#e07210', 'stroke-width': 1, 'stroke-linecap': 'round', opacity: 0.6, fill: 'none' }, upperP.fill);
  shape(upperP, spline([[1528, 212], [1559, 224], [1582, 240], [1591, 259], [1580, 281, 1], [1572, 264], [1555, 252, 1], [1537, 241], [1541, 228]], true), { fill: lin(defs, [1550, 218], [1580, 278], [[0, '#ff8a4c'], [0.45, '#e8431f'], [1, '#9c1f0e']]) }, { stroke: '#6a1d06', 'stroke-width': 1.3 });
  el('path', { d: 'M1545 224C1562 231 1576 241 1582 255', fill: 'none', stroke: '#ffd0b0', 'stroke-width': 2.6, 'stroke-linecap': 'round' }, upperP.fill);
  el('path', { d: 'M1186 124C1196 123 1208 127 1214 132C1204 131 1194 129 1186 124Z', fill: '#6a2404' }, upperP.fill);
  /* smile at the corner of the gape */
  const SMILE = [[1139, 147], [1149, 156], [1162, 161], [1180, 164]];
  const mouthLine = (pts) => taper(poly(pts, false), 3.8, { a: 0.4, b: 0.3 });
  const smile = el('path', { d: mouthLine(SMILE), fill: '#8a3305' }, upperP.fill);

  /* ---------- the eye ---------- */
  const E = [1147, 127];
  const eye = el('g', {}, headG);
  const eclip = el('clipPath', { id: 'eyeClip' }, defs);
  el('circle', { cx: E[0], cy: E[1], r: 14.6 }, eclip);
  el('circle', { cx: E[0], cy: E[1], r: 18.4, fill: lin(defs, [E[0] - 12, E[1] - 14], [E[0] + 12, E[1] + 14], [[0, '#ffd45a'], [1, '#f07c14']]), stroke: '#a44c0a', 'stroke-width': 1.4 }, eye);
  const iris = el('radialGradient', { id: 'irisG', cx: 0.5, cy: 0.62, r: 0.58 }, defs);
  for (const [o, c] of [[0, '#ffe7a0'], [0.55, '#e59a2c'], [0.86, '#99470f'], [1, '#4a1c07']]) el('stop', { offset: o, 'stop-color': c }, iris);
  const ball = el('g', { 'clip-path': 'url(#eyeClip)' }, eye);
  const irisC = el('circle', { cx: E[0], cy: E[1], r: 14.6, fill: 'url(#irisG)' }, ball);
  const pupil = el('g', {}, ball);
  const dot = el('circle', { cx: E[0] + 1.6, cy: E[1] - 0.4, r: 9, fill: '#150b0a' }, pupil);
  const glint = el('circle', { cx: E[0] + 5.4, cy: E[1] - 5.2, r: 4.6, fill: '#ffffff' }, pupil);
  const glint2 = el('circle', { cx: E[0] - 2.6, cy: E[1] + 4, r: 1.8, fill: '#ffffff' }, pupil);
  const gleam = el('path', { d: `M${E[0] - 7} ${E[1] + 6.5}Q${E[0] + 2} ${E[1] + 12} ${E[0] + 10} ${E[1] + 4}`, fill: 'none', stroke: '#ffd98a', 'stroke-width': 1.6, 'stroke-linecap': 'round', opacity: 0.9 }, ball);
  const lidFill = lin(defs, [E[0], E[1] - 14], [E[0], E[1] + 14], [[0, '#ffcf55'], [1, '#f79a22']]);
  const lidTop = el('path', { d: '', fill: lidFill, stroke: '#8a3c06', 'stroke-width': 1.8 }, ball);
  const lidLow = el('path', { d: '', fill: lidFill, stroke: '#8a3c06', 'stroke-width': 1.8 }, ball);
  const rim = el('circle', { cx: E[0], cy: E[1], r: 14.6, fill: 'none', stroke: '#2a1208', 'stroke-width': 2.2 }, eye);
  const upperLid = el('path', { d: taper(poly([[E[0] - 17, E[1] - 2], [E[0] - 8, E[1] - 13], [E[0] + 6, E[1] - 15], [E[0] + 16, E[1] - 5]], false), 4.6, { a: 0.35, b: 0.4 }), fill: '#3a1806' }, eye);
  const shut = el('path', { d: taper(poly([[E[0] - 15, E[1] + 5], [E[0] - 6, E[1] - 4], [E[0] + 6, E[1] - 5], [E[0] + 15, E[1] + 3]], false), 5, { a: 0.3, b: 0.3 }), fill: '#3a1806' }, eye);
  const BROW = [[1126, 108], [1140, 100], [1157, 99], [1170, 105]];
  const browLine = (pts, w) => taper(poly(pts, false), w, { a: 0.35, b: 0.45 });
  const brow = el('path', { d: browLine(BROW, 3.6), fill: '#2b3157' }, headG);
  /* feathering of the face */
  let face = '';
  const rf = rng(44);
  for (let i = 0; i < 28; i++) {
    const a = 2.4 + rf() * 2.6, r = 24 + rf() * 22;
    const p = [E[0] + r * Math.cos(a), E[1] + r * Math.sin(a) * 0.82];
    if (p[1] < 86 && p[0] > 1136) continue;
    face += `M${pt(p)}q-5 ${R2(1 + rf() * 2)} ${R2(-9 - rf() * 5)} ${R2(2 + rf() * 5)}`;
  }
  el('path', { d: face, fill: 'none', stroke: '#c4cde8', 'stroke-width': 0.95, 'stroke-linecap': 'round' }, skinP.fill);

  /* ---------- fear ---------- */
  /* the white of the eye, only seen when she is frightened */
  const white = el('circle', { cx: E[0], cy: E[1], r: 14.6, fill: lin(defs, [E[0], E[1] - 14], [E[0], E[1] + 14], [[0, '#d9e0f4'], [0.45, '#ffffff'], [1, '#ffffff']]), display: 'none' });
  ball.insertBefore(white, irisC);
  const JAW_DROP = 19, HINGE = [1164, 160];
  /* the eye goes first, then the brow, the bill, the pouch after it and the crest */
  const fearAt = (F) => ({
    eye: smooth(F / 0.8), brow: smooth(F / 0.7), jaw: smooth((F - 0.04) / 0.82),
    pouch: smooth((F - 0.16) / 0.84), crest: smooth((F - 0.08) / 0.84),
  });
  const mix = (A, B, u) => A.map((p, i) => [lerp(p[0], B[i][0], u), lerp(p[1], B[i][1], u)]);
  const put = (e, cx, cy, r) => att(e, { cx: R2(cx), cy: R2(cy), r: R2(r) });
  /* the parts of the face that depend on fear alone; at 0 they are put back exactly as drawn */
  let lastFear = 0;
  function frighten(F) {
    if (F === lastFear) return;
    lastFear = F;
    const k = fearAt(F), e = k.eye;
    if (F > 0) {
      eye.setAttribute('transform', `translate(${pt(E)}) scale(${R2(1 + 0.4 * e)}) translate(${R2(-E[0])} ${R2(-E[1])})`);
      white.removeAttribute('display'); white.setAttribute('opacity', R2(clamp(e * 1.4)));
      irisC.setAttribute('stroke', '#3a1806'); irisC.setAttribute('stroke-width', R2(1.5 * e));
    } else {
      eye.removeAttribute('transform');
      white.setAttribute('display', 'none'); white.removeAttribute('opacity');
      irisC.removeAttribute('stroke'); irisC.removeAttribute('stroke-width');
    }
    irisC.setAttribute('r', R2(lerp(14.6, 8.2, e)));
    put(dot, E[0] + lerp(1.6, 0.8, e), E[1] + lerp(-0.4, 0.4, e), lerp(9, 3.8, e));
    put(glint, E[0] + lerp(5.4, 3.4, e), E[1] + lerp(-5.2, -2.8, e), lerp(4.6, 2, e));
    put(glint2, E[0] + lerp(-2.6, -1.6, e), E[1] + lerp(4, 3.2, e), lerp(1.8, 1, e));
    gleam.setAttribute('opacity', R2(0.9 * (1 - e)));
    blush.setAttribute('opacity', R2(0.27 * (1 - e)));
    brow.setAttribute('d', browLine(mix(BROW, [[1127, 106], [1138, 95], [1153, 87], [1170, 84]], k.brow), lerp(3.6, 4.6, k.brow)));
    smile.setAttribute('d', mouthLine(mix(SMILE, [[1141, 175], [1148, 164], [1162, 159], [1181, 163]], k.jaw)));
    /* what is drawn on the pouch moves less than the mandible; the throat behind it stays put */
    const lag = JAW_DROP * k.jaw;
    [...inPouch.children].forEach((c, i) => {
      if (c === fish) return;
      if (F > 0) c.setAttribute('transform', `rotate(${R2(-lag * (i < 2 ? 1 : 0.35))} ${pt(HINGE)})`);
      else c.removeAttribute('transform');
    });
  }
  /* where a point of the pouch sits, in the jaw's own space: the top edge rides with the mandible,
     the rest follows a beat later, sags, and is held by the throat at the back */
  const slack = (p, i, F, open) => {
    const k = fearAt(F), jaw = JAW_DROP * k.jaw;
    const held = i < 5 ? 1 : clamp((p[0] - 1110) / 250);
    const mine = i < 5 ? jaw : JAW_DROP * k.pouch * held;
    const low = i < 5 ? 0 : clamp((p[1] - 190) / 160) * k.pouch;
    const a = rot(p, HINGE, (mine - jaw) * D2R), s = rot([-4 * low, 17 * low], [0, 0], -(jaw + open) * D2R);
    return [a[0] + s[0], a[1] + s[1], p[2]];
  };

  /* ---------- per-frame ---------- */
  const birdGroups = [tailG, L.body, L.neck, headG, crestG, scapG];
  let lastHead = '';
  out.update = (s) => {
    const { t, bob, hx, hy } = s;
    for (const g of [tailG, L.body, L.neck, scapG]) g.setAttribute('transform', `translate(0 ${R2(bob)})`);
    headG.setAttribute('transform', `translate(${R2(hx)} ${R2(bob + hy)})`);
    crestG.setAttribute('transform', `translate(0 ${R2(bob)})`);
    const key = R2(hx) + ',' + R2(hy);
    if (key !== lastHead) {
      lastHead = key;
      const nd = spline(warp(NECK, hx, hy), true);
      neckS.set(nd); clipNeck.setAttribute('d', nd);
    }
    neckG.setAttribute('opacity', R2(ramp(t, 2.0, 2.45)));
    for (const b of neckBins) b.g.setAttribute('transform', `translate(${R2(hx * b.w)} ${R2(hy * b.w)})`);
    const bu = ramp(t, 1.46, 2.3), fu = ramp(t, 1.62, 2.38);
    const bl = poly(warp(BACKLINE, hx, hy), false, 14), fl = poly(warp(FRONTLINE, hx, hy), false, 14);
    const inset = (pts, k) => pts.map((q, i) => add(q, mul(norm(perp(sub(pts[Math.min(i + 1, pts.length - 1)], pts[Math.max(i - 1, 0)]))), k)));
    const lit = ramp(t, 2.35, 2.9);
    rimBack.setAttribute('d', taper(poly(inset(warp(BACKLINE, hx, hy).slice(2), 6), false, 12), 6, { s: 0.1, e: 0.2, a: 0.3, b: 0.2 }));
    rimFront.setAttribute('d', taper(poly(inset(warp(FRONTLINE, hx, hy).slice(1, 9), 6.5), false, 12), 7, { s: 0.1, e: 0.1, a: 0.3, b: 0.4 }));
    rimBack.setAttribute('opacity', R2(0.75 * lit)); rimFront.setAttribute('opacity', R2(0.7 * lit));
    backL.setAttribute('d', taper(bl, 4.8, { s: 0.25, e: 0.4, a: 0.12, b: 0.1 }, ease(bu)));
    frontL.setAttribute('d', taper(fl, 4.3, { s: 0.3, e: 0.25, a: 0.12, b: 0.2 }, ease(fu)));
    out.pens = [bu > 0 && bu < 1 ? add(along(bl, ease(bu)).p, [0, bob]) : null, fu > 0 && fu < 1 ? add(along(fl, ease(fu)).p, [0, bob]) : null];

    const wingA = `rotate(${R2(s.wing)} 1150 408)`;
    wingTurn.setAttribute('transform', wingA);
    wingCast.setAttribute('opacity', R2(0.4 * ramp(t, 2.4, 2.95)));
    wingCast.style.display = t > 2.4 ? '' : 'none';
    wingLine.setAttribute('d', taper(wingEdge, 4.6, { s: 0.15, e: 0.45, a: 0.25, b: 0.15 }, ease(ramp(t, 1.9, 2.46))));
    lowG.setAttribute('transform', wingA);
    highG.setAttribute('transform', wingA);

    const F = s.fear || 0;
    const up = F > 0 ? fearAt(F).crest : 0;
    frighten(F);
    for (const f of out.feathers) {
      const k = clamp((t - f.birth) / 0.2);
      if (k <= 0) { if (f.key !== 'off') { f.g.style.display = 'none'; f.key = 'off'; } continue; }
      const sway = f.lift ? s.amp * f.lift * (Math.sin(TAU * f.k * s.phi + f.ph) + 0.4 * Math.sin(TAU * f.k * 2 * s.phi + f.ph * 1.7)) : 0;
      const sc = k >= 1 ? 1 : 0.3 + 0.7 * smooth(k) + 0.16 * Math.sin(Math.PI * k);
      const tr = `translate(${R2(f.x + hx * f.hw)} ${R2(f.y + hy * f.hw)}) rotate(${R2(f.a + sway + (f.fa || 0) * up)}) scale(${R2(sc * (1 + (f.fs || 0) * up))})`;
      const op = k >= 1 ? '1' : String(R2(smooth(k)));
      if (f.key !== tr + op) { f.g.style.display = ''; f.g.setAttribute('transform', tr); f.g.setAttribute('opacity', op); f.key = tr + op; }
    }

    /* pouch swings behind the beat */
    const jawOpen = s.open + (F > 0 ? JAW_DROP * fearAt(F).jaw : 0);
    let sp = swayed(POUCH, s.sx, s.sy);
    if (F > 0) sp = sp.map((p, i) => slack(p, i, F, s.open));
    const pd = spline(sp, true);
    pouchS.set(pd); pclipPath.setAttribute('d', pd); pouchBase.setAttribute('d', pd);
    /* his lunch hangs with the sack */
    const lunch = F > 0 ? slack([1334, 276], 9, F, s.open) : [1334, 276];
    fish.setAttribute('transform', `translate(${R2(lunch[0] + s.sx * 0.7)} ${R2(lunch[1] + s.sy * 0.6)}) rotate(${R2(15 + s.fish * 3)}) scale(1.02)`);
    fishTail.setAttribute('transform', `rotate(${R2(s.fish * 14)} -34 0)`);

    jaw.setAttribute('transform', `rotate(${R2(jawOpen)} 1164 160)`);
    const o = jawOpen * D2R;
    const low = [[1168, 166], [1250, 180], [1322, 197]].map((p) => rot(p, [1164, 160], o));
    if (F > 0) {
      /* a wide gape: the skin of the mouth stretches in a curve from one mandible to the other */
      const j = smooth(F / 0.5), P4 = [lerp(1452, 1370, j), lerp(226, 201, j)];
      const c = [lerp((P4[0] + low[2][0]) / 2, 1272, j), lerp((P4[1] + low[2][1]) / 2, 200, j)];
      mouth.setAttribute('d', 'M1164 158L1250 170L1360 198L' + pt(P4) + 'Q' + pt(c) + ' ' + pt(low[2]) + 'L' + pt(low[1]) + 'L' + pt(low[0]) + 'Z');
    } else mouth.setAttribute('d', 'M1164 158L1250 170L1360 198L1452 226L' + low.reverse().map(pt).join('L') + 'Z');
    mouth.style.display = jawOpen > 0.2 && (t > 2.9 || (F > 0 && t >= 2.5)) ? '' : 'none';

    /* eye: lids, squint, the first opening */
    const open = s.eye, sq = s.squint;
    eye.style.display = t >= 2.5 ? '' : 'none';
    eye.setAttribute('opacity', R2(ramp(t, 2.5, 2.75)));
    brow.style.display = t >= 2.5 ? '' : 'none';
    brow.setAttribute('transform', `translate(0 ${R2(-3.5 * sq)})`);
    const c = 1 - open;
    const yt = E[1] - 17 + 34 * c;
    lidTop.setAttribute('d', c < 0.02 ? '' : `M${E[0] - 18} ${E[1] - 18}H${E[0] + 18}V${R2(yt - 4)}Q${E[0]} ${R2(yt + 6)} ${E[0] - 18} ${R2(yt - 4)}Z`);
    const yl = E[1] + 15 - 12 * sq;
    lidLow.setAttribute('d', sq < 0.02 ? '' : `M${E[0] - 18} ${E[1] + 20}H${E[0] + 18}V${R2(yl + 3)}Q${E[0]} ${R2(yl - 7)} ${E[0] - 18} ${R2(yl + 3)}Z`);
    shut.style.display = open < 0.12 ? '' : 'none';
    upperLid.style.display = open < 0.12 ? 'none' : '';
    upperLid.setAttribute('transform', `translate(0 ${R2(c * 8 - (F > 0 ? 2 * fearAt(F).eye : 0))})`);
    rim.style.display = open < 0.12 ? 'none' : '';
    pupil.setAttribute('transform', `translate(${R2(s.look)} 0)`);

    out.legNear.update(s);
    out.legFar.update(s);
  };
  return out;
}
