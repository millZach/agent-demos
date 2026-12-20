// The hand lettering painted on the ramps, as SVG. The strokes are copied from GLYPHS in blender/stickers.py.
// S: a smooth stroke through the points, L: straight strokes, O: a round (centre, then radii). Box 0..1 across, 0..1 down.
const GLYPHS = {
  A: ["L 0,1 .5,0 1,1", "L .2,.66 .8,.66"], B: ["L 0,0 0,1", "S 0,0 .72,.04 .74,.44 0,.48", "S 0,.48 .9,.52 .9,.96 0,1"], C: ["S .95,.22 .5,0 .04,.5 .5,1 .95,.78"], D: ["L 0,0 0,1", "S 0,0 .75,.08 .95,.5 .75,.92 0,1"],
  E: ["L .88,0 0,0 0,1 .9,1", "L 0,.5 .7,.5"], F: ["L .88,0 0,0 0,1", "L 0,.5 .68,.5"], G: ["S .93,.2 .5,0 .04,.5 .5,1 .95,.85", "L .95,.85 .95,.55 .58,.55"], H: ["L 0,0 0,1", "L .95,0 .95,1", "L 0,.5 .95,.5"],
  I: ["L .5,0 .5,1"], J: ["S .75,0 .75,.7 .4,1 .04,.74"], K: ["L 0,0 0,1", "L .9,0 0,.58", "L .32,.4 .95,1"], L: ["L 0,0 0,1 .85,1"],
  M: ["L 0,1 .06,0 .5,.62 .94,0 1,1"], N: ["L 0,1 0,0 .92,1 .92,0"], O: ["O .5,.5 .48,.5"], P: ["L 0,1 0,0", "S 0,0 .85,.02 .85,.54 0,.56"],
  Q: ["O .5,.5 .48,.5", "L .6,.7 1,1.06"], R: ["L 0,1 0,0", "S 0,0 .85,.02 .85,.5 0,.52", "L .4,.54 .92,1"], S: ["S .9,.16 .5,-.02 .08,.24 .5,.5 .92,.76 .5,1.02 .05,.84"], T: ["L 0,0 1,0", "L .5,0 .5,1"],
  U: ["S 0,0 .02,.7 .48,1.02 .94,.7 .96,0"], V: ["L 0,0 .5,1 1,0"], W: ["L 0,0 .24,1 .5,.35 .76,1 1,0"], X: ["L 0,0 .95,1", "L .95,0 0,1"],
  Y: ["L 0,0 .5,.5 1,0", "L .5,.5 .5,1"], Z: ["L 0,0 .92,0 0,1 .95,1"], '0': ["O .5,.5 .42,.5"], '1': ["L .2,.2 .55,0 .55,1"],
  '2': ["S .06,.24 .45,0 .88,.26 .5,.64 .02,1", "L .02,1 .92,1"], '3': ["S .06,.12 .6,-.02 .84,.26 .4,.48", "S .4,.48 .95,.54 .84,.94 .4,1.02 .04,.86"], '4': ["L .7,1 .7,0 0,.68 .95,.68"], '5': ["L .85,0 .14,0 .08,.44", "S .08,.44 .6,.34 .92,.68 .5,1.02 .03,.86"],
  '6': ["S .8,.02 .2,.3 .05,.7", "O .48,.7 .42,.3"], '7': ["L .02,0 .92,0 .34,1"], '8': ["O .5,.25 .36,.25", "O .5,.74 .44,.27"], '9': ["O .5,.3 .42,.3", "S .92,.3 .86,.7 .3,1"],
  '-': ["L .1,.54 .9,.54"],
};
const NARROW = {"-": 0.5, "I": 0.36, "1": 0.7, "J": 0.8, "L": 0.85, " ": 0.5, "M": 1.15, "W": 1.25};

const OPEN = { F: -15, L: -10, T: -8, Y: -6 }; // letters that leave a hole at their right

const r = (v) => Math.round(v * 10) / 10;

/** One stroke as path data. at: turns a point of the box into the picture. */
function path(stroke, at) {
  const [kind, ...rest] = stroke.split(' '), q = rest.map((s) => s.split(',').map(Number));
  const xy = (p) => at(p[0], p[1]).map(r).join(' ');
  if (kind === 'L') return 'M' + q.map(xy).join('L');
  if (kind === 'O') {
    const [[ox, oy], [rx, ry]] = q, round = Array.from({ length: 25 }, (_, i) => [ox + rx * Math.cos(i * Math.PI / 12), oy + ry * Math.sin(i * Math.PI / 12)]);
    return 'M' + round.map(xy).join('L') + 'Z';
  }
  let d = 'M' + xy(q[0]);
  for (let i = 0; i < q.length - 1; i++) {
    const a = q[i - 1] ?? q[i], b = q[i], c = q[i + 1], e = q[i + 2] ?? c;
    d += 'C' + xy([b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6]) + ' ' + xy([c[0] - (e[0] - b[0]) / 6, c[1] - (e[1] - b[1]) / 6]) + ' ' + xy(c);
  }
  return d;
}

/** text in the park's lettering as one path: { d, width, pen }, letters 100 high in a line 120 high. pen: thickness of the line. */
export function outline(text, { pen = 17, wob = 1, gap = 30, seed = 7 } = {}) {
  let x = pen / 2, d = '';
  const chance = () => { seed = (seed * 16807) % 2147483647; return (seed / 2147483647 - 0.5) * 2; };
  for (const ch of text.toUpperCase()) {
    const w = 72 * (NARROW[ch] ?? 1), up = chance() * 5 * wob, turn = chance() * 0.06 * wob, s = Math.sin(turn), c = Math.cos(turn), left = x;
    for (const stroke of GLYPHS[ch] ?? []) d += path(stroke, (gx, gy) => {
      const px = (gx - 0.5) * w, py = (gy - 0.5) * 100;
      return [left + w / 2 + px * c - py * s, 60 + up + px * s + py * c];
    });
    x += w + gap + (OPEN[ch] ?? 0);
  }
  return { d, width: r(x - gap + pen / 2), pen };
}

/** The same as an <svg> that takes the colour and height it is given, with a dark edge round it. */
export function lettering(text, how) {
  const { d, width, pen } = outline(text, how);
  return `<svg class="lettering" viewBox="0 0 ${width} 120" preserveAspectRatio="xMinYMid meet" role="img" aria-label="${text}"><g fill="none" stroke-linecap="round" stroke-linejoin="round"><path class="edge" d="${d}" stroke-width="${pen + 13}"/><path d="${d}" stroke="currentColor" stroke-width="${pen}"/></g></svg>`;
}
