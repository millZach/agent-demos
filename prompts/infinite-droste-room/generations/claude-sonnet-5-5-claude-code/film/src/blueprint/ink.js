// The pen: anti-aliased lines with a draughtsman's weights and dash patterns, and a 2-D
// drafting vocabulary (dimensions, hatching, lettering, balloons) laid on any plane in space.
import * as THREE from 'three';
import { clock, resolution, additive, DUR } from '../common.js';
import { strokeText, textWidth } from './font.js';
import { C } from './palette.js';

// w: width in world units; min/max: width in pixels at 1080p
export const S = {
  heavy: { c: C.sky, w: 0.024, min: 1.55, max: 3.8 },
  med: { c: C.cobalt, w: 0.015, min: 1.2, max: 2.7 },
  thin: { c: C.cobalt, w: 0.0085, min: 0.95, max: 1.9 },
  hair: { c: C.deep, w: 0.006, min: 0.8, max: 1.4 },
  faint: { c: C.faint, w: 0.006, min: 0.75, max: 1.2 },
  hidden: { c: C.cobalt, w: 0.0075, min: 0.9, max: 1.7, dash: 1 },
  centre: { c: C.amber, w: 0.007, min: 0.85, max: 1.5, dash: 2 },
  phantom: { c: C.deep, w: 0.007, min: 0.85, max: 1.5, dash: 3 },
  dim: { c: C.gold, w: 0.0085, min: 1.0, max: 2.1 },
  ext: { c: C.amber, w: 0.006, min: 0.8, max: 1.4 },
  gold: { c: C.gold, w: 0.015, min: 1.2, max: 2.7 },
  text: { c: C.white, w: 0, min: 0.9, max: 3.4 },
  // cut into the real brass and steel: drawn only by the knock-out pass, as a dark stroke
  engrave: { c: new THREE.Color(0, 0, 0), w: 0.006, min: 0.9, max: 2.2, halo: 1 },
};
export const st = (base, over) => ({ ...base, ...over });
const tint = (s, c) => ({ ...s, c });

const V3 = THREE.Vector3;

export class Ink {
  constructor() {
    this.a = []; this.b = []; this.c = []; this.w = []; this.d = []; this.f = [];
  }

  seg(p, q, s = S.med, s0 = 0) {
    this.a.push(p.x, p.y, p.z);
    this.b.push(q.x, q.y, q.z);
    this.c.push(s.c.r, s.c.g, s.c.b);
    this.w.push(s.w, s.min, s.max);
    this.d.push(s0, s.dash || 0, s.ds || 1);
    this.f.push(s.fade || 0, s.wave ?? 0.55, s.halo ? 1 : 0);
  }

  poly(pts, s = S.med, closed = false) {
    let run = 0;
    const n = closed ? pts.length : pts.length - 1;
    for (let i = 0; i < n; i++) {
      const p = pts[i], q = pts[(i + 1) % pts.length];
      this.seg(p, q, s, run);
      run += p.distanceTo(q);
    }
  }

  /** A circle or arc about `axis` (degrees). */
  ring(centre, axis, r, s = S.med, a0 = 0, a1 = 360, n) {
    const z = axis.clone().normalize();
    const x = Math.abs(z.y) > 0.99 ? new V3(1, 0, 0) : new V3(0, 1, 0).cross(z).normalize();
    const y = z.clone().cross(x);
    const steps = n || Math.max(10, Math.min(96, Math.ceil((Math.abs(a1 - a0) / 360) * (24 + r * 36))));
    const pts = [];
    for (let i = 0; i <= steps; i++) {
      const a = ((a0 + ((a1 - a0) * i) / steps) * Math.PI) / 180;
      pts.push(centre.clone().addScaledVector(x, Math.cos(a) * r).addScaledVector(y, Math.sin(a) * r));
    }
    this.poly(pts, s);
  }

  /** The twelve edges of a box. */
  box(c, size, s = S.med, quat) {
    const P = [];
    for (let i = 0; i < 8; i++) {
      const v = new V3((i & 1 ? 0.5 : -0.5) * size[0], (i & 2 ? 0.5 : -0.5) * size[1], (i & 4 ? 0.5 : -0.5) * size[2]);
      if (quat) v.applyQuaternion(quat);
      P.push(v.add(c));
    }
    for (const [i, j] of [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]]) this.seg(P[i], P[j], s);
  }

  /** A drafting surface: origin plus the directions that mean "right" and "up" on it. */
  on(origin, u = new V3(1, 0, 0), v = new V3(0, 1, 0)) {
    return new Draft(this, origin, u, v);
  }

  /** Dimension between two points in space, pushed out by `off`; reads toward `eye`. */
  dim(a, b, off, label, h = 0.16, eye = EYE, opts = {}) {
    const u = b.clone().sub(a);
    const len = u.length();
    u.divideScalar(len);
    const v = off.clone().addScaledVector(u, -off.dot(u));
    const dist = v.length();
    v.divideScalar(dist);
    // read left to right, bottom to top, or away from the viewer, whichever suits the run
    const ax = Math.abs(u.x), ay = Math.abs(u.y), az = Math.abs(u.z);
    const flip = ax >= ay && ax >= az ? u.x < 0 : ay >= az ? u.y < 0 : u.z > 0;
    const start = a.clone();
    if (flip) { u.negate(); start.copy(b); }
    const toEye = eye.clone().sub(a);
    const up = v.clone();
    if (u.clone().cross(up).dot(toEye) < 0) up.negate();
    const plane = this.on(start, u, up);
    plane.dim(0, 0, len, 0, dist * (up.dot(v) > 0 ? 1 : -1), label, h, opts);
  }

  build(parent, { cycles = 30, glow = 1 } = {}) {
    if (!this.a.length) return null;
    // linework and lettering go into separate batches, so a knock-out can be laid between them
    const batch = (lettering) => {
      const pick = [];
      for (let i = 0; i < this.a.length / 3; i++) if (this.f[i * 3 + 2] === lettering) pick.push(i);
      if (!pick.length) return null;
      const g = new THREE.InstancedBufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0], 3));
      g.setIndex([0, 1, 2, 0, 2, 3]);
      for (const [name, data] of [['iA', this.a], ['iB', this.b], ['iC', this.c], ['iW', this.w], ['iD', this.d], ['iF', this.f]]) {
        const out = new Float32Array(pick.length * 3);
        pick.forEach((i, k) => { out[k * 3] = data[i * 3]; out[k * 3 + 1] = data[i * 3 + 1]; out[k * 3 + 2] = data[i * 3 + 2]; });
        g.setAttribute(name, new THREE.InstancedBufferAttribute(out, 3));
      }
      g.instanceCount = pick.length;
      return g;
    };
    const make = (g, order, mode) => {
      const mat = new THREE.ShaderMaterial({
        side: THREE.DoubleSide,
        uniforms: { uTime: clock, uRes: resolution, uCycles: { value: cycles }, uGlow: { value: glow } },
        defines: mode ? { [mode]: 1 } : {},
        vertexShader: VERT,
        fragmentShader: FRAG,
      });
      if (mode === 'DEPTH_ONLY') {
        mat.transparent = true; // drawn after the colour passes, so lines never hide one another
        mat.colorWrite = false;
      } else {
        additive(mat);
        if (mode === 'HALO') mat.blendDst = THREE.OneMinusSrcAlphaFactor;
      }
      const m = new THREE.Mesh(g, mat);
      m.frustumCulled = false;
      m.renderOrder = order;
      parent.add(m);
      return m;
    };
    // Linework first, then a soft knock-out behind the lettering, then the lettering itself:
    // a draughtsman breaks his lines where the figures go, so every label stays readable.
    // The depth passes record each line's own depth, so depth of field treats it where it is.
    const lines = batch(0), words = batch(1);
    if (lines) {
      make(lines, 3, '');
      make(lines, 3.05, 'DEPTH_ONLY');
    }
    if (words) {
      make(words, 3.1, 'HALO');
      make(words, 3.2, '');
      make(words, 3.5, 'DEPTH_ONLY');
    }
  }
}

/** Where the camera mostly stands while this room is on screen. */
export const EYE = new V3(-3, 7, 15);

const VERT = /* glsl */ `
  attribute vec3 iA, iB, iC, iW, iD, iF;
  uniform vec2 uRes; uniform float uTime, uCycles;
  varying vec3 vC; varying float vD, vHalf, vS, vKind, vA, vCut;
  void main(){
    vec4 a = modelViewMatrix * vec4(iA,1.0), b = modelViewMatrix * vec4(iB,1.0);
    float nz = -projectionMatrix[3][2] / (projectionMatrix[2][2] - 1.0);
    if (a.z > -nz && b.z > -nz) { gl_Position = vec4(2.0,2.0,2.0,1.0); return; }
    if (a.z > -nz) a.xyz = mix(a.xyz, b.xyz, (-nz - a.z) / (b.z - a.z));
    if (b.z > -nz) b.xyz = mix(b.xyz, a.xyz, (-nz - b.z) / (a.z - b.z));
    vec4 ca = projectionMatrix * a, cb = projectionMatrix * b;
    vec2 sa = ca.xy / ca.w * uRes * 0.5, sb = cb.xy / cb.w * uRes * 0.5;
    vec2 dir = sb - sa; float run = length(dir); dir = run > 1e-4 ? dir / run : vec2(1.0, 0.0);
    vec2 n = vec2(-dir.y, dir.x);
    float depth = -mix(a.z, b.z, position.x);
    float k = uRes.y / 1080.0;
    float want = iW.x * uRes.y * 0.5 * projectionMatrix[1][1] / depth;
    // lettering carries no world width: it takes its minimum unless it is given one
    float px = clamp(want, iW.y * k, iW.z * k);
    vCut = max(iC.r, max(iC.g, iC.b)) < 0.002 ? 1.0 : 0.0;
  #ifdef HALO
    px = mix(px*1.7 + 3.2*k, px, vCut);
  #endif
    float ext = px*0.5 + 1.0;
    float cap = px*0.42, end = position.x*2.0 - 1.0;
    vec4 c = mix(ca, cb, position.x);
    c.xy += (n * position.y * ext + dir * end * cap) / (uRes*0.5) * c.w;
    vD = position.y * ext; vHalf = px*0.5 + 0.05*max(k - 1.0, 0.0);
    float len = distance(iA, iB);
    vS = (iD.x + len * position.x + end * cap * len / max(run, 1.0)) / iD.z;
    vKind = iD.y;
    // very thin lines dim instead of breaking up
    vA = clamp(want / (iW.y*k), 0.5, 1.0);
    // anything that would hang in front of the glass is gone before the camera passes through
    vA *= mix(1.0, smoothstep(6.5, 8.8, distance(cameraPosition, vec3(0.0, 3.4, 0.0))), iF.x);
    vec3 w = (modelMatrix * vec4(mix(iA, iB, position.x), 1.0)).xyz;
    float ph = fract(length(w - vec3(0.0,3.4,0.0))*0.075 - uTime*uCycles/${DUR.toFixed(1)});
    vC = iC * (1.0 + iF.y * pow(max(0.0, 1.0 - abs(ph - 0.5)*6.0), 2.0));
    gl_Position = vA > 0.0 ? c : vec4(2.0,2.0,2.0,1.0);
  }`;

const FRAG = /* glsl */ `
  uniform float uGlow;
  varying vec3 vC; varying float vD, vHalf, vS, vKind, vA, vCut;
  float dashOn(float s, float period, float from, float to, float fw){
    float d = abs(mod(s - 0.5*(from + to) + 0.5*period, period) - 0.5*period);
    return 1.0 - smoothstep(0.5*(to - from) - fw, 0.5*(to - from) + fw, d);
  }
  float pattern(float s){
    if (vKind < 0.5) return 1.0;
    float fw = max(fwidth(s)*0.75, 1e-5);
    float on, duty, period;
    if (vKind < 1.5) { period = 0.17; duty = 0.65; on = dashOn(s, period, 0.0, 0.11, fw); }
    else if (vKind < 2.5) { period = 0.52; duty = 0.74; on = max(dashOn(s, period, 0.0, 0.34, fw), dashOn(s, period, 0.40, 0.45, fw)); }
    else { period = 0.62; duty = 0.68; on = max(max(dashOn(s, period, 0.0, 0.34, fw), dashOn(s, period, 0.39, 0.43, fw)), dashOn(s, period, 0.49, 0.53, fw)); }
    return mix(on, duty, smoothstep(0.12, 0.32, fw/period));
  }
  void main(){
  #ifdef HALO
    float h = (1.0 - smoothstep(mix(vHalf*0.3, vHalf - 0.55, vCut), vHalf + 0.65, abs(vD))) * vA;
    gl_FragColor = vec4(mix(vec3(0.0006, 0.0018, 0.008), vec3(0.012, 0.006, 0.001), vCut), h*mix(0.7, 0.92, vCut));
    return;
  #endif
    float a = (1.0 - smoothstep(vHalf - 0.55, vHalf + 0.65, abs(vD))) * vA * pattern(vS);
  #ifdef DEPTH_ONLY
    if (abs(vD) > vHalf + 0.9 || vA < 0.3 || pattern(vS) < 0.3) discard;
    gl_FragColor = vec4(0.0);
  #else
    if (a < 0.004) discard;
    gl_FragColor = vec4(vC * uGlow, a);
  #endif
  }`;

// ---- drafting on a plane ------------------------------------------------------------------
const D2R = Math.PI / 180;

export class Draft {
  constructor(ink, origin, u, v) {
    this.ink = ink;
    this.o = origin.clone();
    this.u = u.clone().normalize();
    this.v = v.clone().normalize();
    this.n = this.u.clone().cross(this.v).normalize();
  }

  P(x, y, lift = 0) {
    return this.o.clone().addScaledVector(this.u, x).addScaledVector(this.v, y).addScaledVector(this.n, lift);
  }

  /** The same plane with its origin moved. */
  at(x, y, lift = 0) {
    return new Draft(this.ink, this.P(x, y, lift), this.u, this.v);
  }

  line(x0, y0, x1, y1, s = S.med) { this.ink.seg(this.P(x0, y0), this.P(x1, y1), s); return this; }
  path(pts, s = S.med, closed = false) { this.ink.poly(pts.map(([x, y]) => this.P(x, y)), s, closed); return this; }
  rect(x, y, w, h, s = S.med) { return this.path([[x, y], [x + w, y], [x + w, y + h], [x, y + h]], s, true); }
  /** Rectangle by its centre. */
  box(cx, cy, w, h, s = S.med) { return this.rect(cx - w / 2, cy - h / 2, w, h, s); }

  rrect(cx, cy, w, h, r, s = S.med, n = 5) {
    return this.path(Draft.rrectPts(cx, cy, w, h, r, n), s, true);
  }

  static rrectPts(cx, cy, w, h, r, n = 5) {
    const out = [];
    r = Math.min(r, w / 2, h / 2);
    for (const [x, y, a0] of [[w / 2 - r, h / 2 - r, 0], [-w / 2 + r, h / 2 - r, 90], [-w / 2 + r, -h / 2 + r, 180], [w / 2 - r, -h / 2 + r, 270]]) {
      for (let i = 0; i <= n; i++) {
        const a = (a0 + (i * 90) / n) * D2R;
        out.push([cx + x + Math.cos(a) * r, cy + y + Math.sin(a) * r]);
      }
    }
    return out;
  }

  static arcPts(cx, cy, rx, ry, a0, a1, n) {
    const steps = n || Math.max(8, Math.min(120, Math.ceil((Math.abs(a1 - a0) / 360) * (22 + Math.max(rx, ry) * 34))));
    const out = [];
    for (let i = 0; i <= steps; i++) {
      const a = (a0 + ((a1 - a0) * i) / steps) * D2R;
      out.push([cx + Math.cos(a) * rx, cy + Math.sin(a) * ry]);
    }
    return out;
  }

  circle(x, y, r, s = S.med, n) { return this.path(Draft.arcPts(x, y, r, r, 0, 360, n), s); }
  arc(x, y, r, a0, a1, s = S.med, n) { return this.path(Draft.arcPts(x, y, r, r, a0, a1, n), s); }
  ellipse(x, y, rx, ry, s = S.med, a0 = 0, a1 = 360) { return this.path(Draft.arcPts(x, y, rx, ry, a0, a1), s); }

  static bezPts(p0, p1, p2, p3, n = 24) {
    const out = [];
    for (let i = 0; i <= n; i++) {
      const t = i / n, k = 1 - t;
      out.push([0, 1].map((j) => k * k * k * p0[j] + 3 * k * k * t * p1[j] + 3 * k * t * t * p2[j] + t * t * t * p3[j]));
    }
    return out;
  }

  bez(p0, p1, p2, p3, s = S.med, n = 24) { return this.path(Draft.bezPts(p0, p1, p2, p3, n), s); }

  /** A Bezier curve with its control handles shown, as in a drawing program. */
  handles(p0, p1, p2, p3, size = 0.05, s = S.thin) {
    const k = tint(S.dim, C.gold);
    this.bez(p0, p1, p2, p3, s);
    for (const [a, b] of [[p0, p1], [p3, p2]]) {
      this.line(a[0], a[1], b[0], b[1], st(S.ext, { c: C.gold }));
      this.box(a[0], a[1], size, size, k);
      this.circle(b[0], b[1], size * 0.55, k, 12);
    }
    return this;
  }

  cross(x, y, r, s = S.centre) { this.line(x - r, y, x + r, y, s); return this.line(x, y - r, x, y + r, s); }

  /** Lettering; (x, y) is the left, centre or right end of the baseline. */
  text(str, x, y, h, { align = 'l', c = C.white, rot = 0, s, track = 1, weight = 1 } = {}) {
    const w = textWidth(str, h, track);
    const ox = align === 'c' ? -w / 2 : align === 'r' ? -w : 0;
    const style = st(s || S.text, { c, w: h * 0.095 * weight, min: Math.min(1.15, 0.85 * weight), max: 3.2 * weight, wave: 0.3, halo: 1 });
    const cr = Math.cos(rot * D2R), sr = Math.sin(rot * D2R);
    strokeText(str, h, ox, 0, (pts) => this.path(pts.map(([px, py]) => [x + px * cr - py * sr, y + px * sr + py * cr]), style), track);
    return this;
  }

  head(x, y, deg, size = 0.14, s = S.dim) {
    const a = deg * D2R, bx = x - Math.cos(a) * size, by = y - Math.sin(a) * size;
    const px = -Math.sin(a) * size * 0.2, py = Math.cos(a) * size * 0.2;
    const thin = st(s, { min: s.min * 0.85 });
    this.path([[bx + px, by + py], [x, y], [bx - px, by - py]], thin, true);
    this.line(x, y, bx + px * 0.34, by + py * 0.34, thin);
    return this.line(x, y, bx - px * 0.34, by - py * 0.34, thin);
  }

  /** Dimension from (x0,y0) to (x1,y1), offset to the left of that run by `off`. */
  dim(x0, y0, x1, y1, off, label, h = 0.16, { c = C.pale, gap = 0.04, text = true, s = S.dim } = {}) {
    const dx = x1 - x0, dy = y1 - y0, len = Math.hypot(dx, dy);
    const ux = dx / len, uy = dy / len, nx = -uy, ny = ux, sg = Math.sign(off) || 1;
    const A = [x0 + nx * off, y0 + ny * off], B = [x1 + nx * off, y1 + ny * off];
    const e = st(S.ext, { c: C.amber, fade: s.fade });
    for (const [p, q] of [[[x0, y0], A], [[x1, y1], B]]) {
      if (Math.abs(off) > gap) this.line(p[0] + nx * sg * gap, p[1] + ny * sg * gap, q[0] + nx * sg * h * 0.6, q[1] + ny * sg * h * 0.6, e);
    }
    const size = Math.min(h * 0.95, len * 0.35);
    this.line(A[0], A[1], B[0], B[1], s);
    const deg = Math.atan2(uy, ux) / D2R;
    this.head(A[0], A[1], deg + 180, size, s);
    this.head(B[0], B[1], deg, size, s);
    if (text && label) {
      let rot = deg;
      if (rot > 90.5) rot -= 180;
      if (rot < -89.5) rot += 180;
      const up = [-Math.sin(rot * D2R), Math.cos(rot * D2R)];
      const mx = (A[0] + B[0]) / 2 + up[0] * h * 0.38, my = (A[1] + B[1]) / 2 + up[1] * h * 0.38;
      this.text(label, mx, my, h, { align: 'c', c, rot, s: st(S.text, { fade: s.fade }) });
    }
    return this;
  }

  /** Leader from a feature to a note on a short horizontal shelf. */
  leader(x, y, tx, ty, label, h = 0.14, { c = C.white, sub, dot = true, fade = 0 } = {}) {
    const dir = tx >= x ? 1 : -1;
    const w = Math.max(textWidth(label, h), sub ? textWidth(sub, h * 0.72) : 0) + h * 0.5;
    const s = st(S.ext, { c: C.pale, fade });
    this.line(x, y, tx, ty, s);
    this.line(tx, ty, tx + dir * w, ty, s);
    if (dot) { this.circle(x, y, h * 0.2, st(S.gold, { fade }), 10); this.circle(x, y, h * 0.07, st(S.gold, { fade }), 8); }
    const ts = st(S.text, { fade });
    this.text(label, tx + dir * h * 0.25, ty + h * 0.3, h, { align: dir > 0 ? 'l' : 'r', c, s: ts });
    if (sub) this.text(sub, tx + dir * h * 0.25, ty - h * 1.05, h * 0.72, { align: dir > 0 ? 'l' : 'r', c: C.sky, s: ts });
    return this;
  }

  /** Part-number balloon at (x,y) pointing at (tx,ty). */
  balloon(x, y, label, tx, ty, r = 0.17, { fade = 0 } = {}) {
    const a = Math.atan2(ty - y, tx - x);
    const gold = st(S.gold, { fade });
    this.line(x + Math.cos(a) * r, y + Math.sin(a) * r, tx, ty, st(S.dim, { fade }));
    this.circle(x, y, r, gold, 32);
    this.circle(tx, ty, r * 0.13, gold, 8);
    this.text(label, x, y - r * 0.46, r * 0.92, { align: 'c', c: C.pale, s: st(S.text, { fade }) });
    return this;
  }

  /** Section hatching: parallel lines clipped to one or more closed loops (even-odd). */
  hatch(loops, angle = 45, spacing = 0.07, s = S.hair) {
    if (typeof loops[0][0] === 'number') loops = [loops];
    const c = Math.cos(angle * D2R), sn = Math.sin(angle * D2R);
    const rl = loops.map((l) => l.map(([x, y]) => [x * c + y * sn, -x * sn + y * c]));
    let lo = Infinity, hi = -Infinity;
    for (const l of rl) for (const [, y] of l) { lo = Math.min(lo, y); hi = Math.max(hi, y); }
    for (let y = Math.ceil(lo / spacing) * spacing + 1e-4; y < hi; y += spacing) {
      const xs = [];
      for (const l of rl) {
        for (let i = 0; i < l.length; i++) {
          const [x0, y0] = l[i], [x1, y1] = l[(i + 1) % l.length];
          if ((y0 <= y && y1 > y) || (y1 <= y && y0 > y)) xs.push(x0 + ((y - y0) / (y1 - y0)) * (x1 - x0));
        }
      }
      xs.sort((a, b) => a - b);
      for (let i = 0; i + 1 < xs.length; i += 2) this.line(xs[i] * c - y * sn, xs[i] * sn + y * c, xs[i + 1] * c - y * sn, xs[i + 1] * sn + y * c, s);
    }
    return this;
  }
}

export { textWidth, C, tint };
