// what the world borrows from take b's bicycle file, plus where this rig stands in it
const INKC = '#1d2750';
const REAR = [611.8, 756], FRONT = [1267, 756], GROUND = 956;
const circleD = (c, r) => 'M' + pt([c[0], c[1] - r]) + 'A' + r + ' ' + r + ' 0 1 1 ' + pt([c[0], c[1] + r]) + 'A' + r + ' ' + r + ' 0 1 1 ' + pt([c[0], c[1] - r]);
const arcD = (c, r, a0, a1) => 'M' + pt(polar(c, r, a0 * DEG)) + 'A' + r + ' ' + r + ' 0 ' + (a1 - a0 > 180 ? 1 : 0) + ' 1 ' + pt(polar(c, r, a1 * DEG));

function flower(parent, x, y, r, petal, core, petals = 7, rot = 0) {
  for (let i = 0; i < petals; i++) {
    const a = rot + i / petals * TAU, c = polar([x, y], r * .62, a);
    E(parent, c[0], c[1], r * .55, r * .34, { fill: petal, stroke: INKC, 'stroke-width': Math.max(1, r * .08), transform: 'rotate(' + n(a / DEG) + ' ' + pt(c) + ')' });
  }
  C(parent, x, y, r * .36, { fill: core, stroke: INKC, 'stroke-width': Math.max(1, r * .08) });
}
