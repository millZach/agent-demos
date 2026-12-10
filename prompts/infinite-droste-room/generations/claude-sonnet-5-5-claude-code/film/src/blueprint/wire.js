// Wire forms for turned, bent and coiled parts.
import * as THREE from 'three';
import { S, st } from './ink.js';

const V3 = THREE.Vector3;
const UP = new V3(0, 1, 0);

export const poseQuat = (dir) => new THREE.Quaternion().setFromUnitVectors(UP, dir.clone().normalize());

/** Rings and generatrices of a solid of revolution given as [radius, height] pairs. */
export function lathed(ink, profile, { p = new V3(), q = new THREE.Quaternion(), s = 1 } = {}, { rings = [], meridians = 8, ring = S.med, gen = S.thin, phase = 0, from = 0, to = 360 } = {}) {
  const at = (r, y, a) => new V3(Math.cos(a) * r, y, Math.sin(a) * r).multiplyScalar(s).applyQuaternion(q).add(p);
  const a0 = (from * Math.PI) / 180, a1 = (to * Math.PI) / 180;
  for (const i of rings) {
    const [r, y] = profile[i];
    const n = Math.max(20, Math.round(30 + r * s * 44));
    ink.poly(Array.from({ length: n + 1 }, (_, k) => at(r + 0.003, y, a0 + ((a1 - a0) * k) / n)), ring);
  }
  for (let m = 0; m < meridians; m++) {
    const a = a0 + ((a1 - a0) * m) / meridians + phase;
    ink.poly(profile.filter(([r]) => r > 0.001).map(([r, y]) => at(r + 0.003, y, a)), gen);
  }
}

/** A tube drawn as its two profile lines plus section rings. */
export function piped(ink, points, radius, { rings = 8, sides = 4, s = S.med, ring = S.hair, segs = 40, centre = false } = {}) {
  const curve = new THREE.CatmullRomCurve3(points);
  const frames = curve.computeFrenetFrames(segs, false);
  const rad = typeof radius === 'function' ? radius : () => radius;
  const at = (i, a) => curve.getPointAt(i / segs).addScaledVector(frames.normals[i], Math.cos(a) * rad(i / segs)).addScaledVector(frames.binormals[i], Math.sin(a) * rad(i / segs));
  for (let k = 0; k < sides; k++) {
    const a = (k / sides) * Math.PI * 2 + 0.4;
    ink.poly(Array.from({ length: segs + 1 }, (_, i) => at(i, a)), s);
  }
  for (let j = 0; rings > 0 && j <= rings; j++) {
    const i = Math.round((j / rings) * segs);
    ink.poly(Array.from({ length: 13 }, (_, k) => at(i, (k / 12) * Math.PI * 2)), ring);
  }
  if (centre) ink.poly(Array.from({ length: segs + 1 }, (_, i) => curve.getPointAt(i / segs)), st(S.centre));
}

/** A helix about the curve through `points`: springs and curly leads. */
export function spring(ink, points, radius, turns, s = S.thin, per = 12) {
  const curve = new THREE.CatmullRomCurve3(points);
  const n = Math.round(turns * per);
  const frames = curve.computeFrenetFrames(n, false);
  ink.poly(Array.from({ length: n + 1 }, (_, i) => {
    const a = (i / n) * turns * Math.PI * 2;
    return curve.getPointAt(i / n).addScaledVector(frames.normals[i], Math.cos(a) * radius).addScaledVector(frames.binormals[i], Math.sin(a) * radius);
  }), s);
}

/** A hexagonal screw head or a slotted one, lying across `axis`. */
export function screw(ink, p, axis, r, s = S.thin) {
  ink.ring(p, axis, r, s, 0, 360, 20);
  ink.ring(p, axis, r * 0.55, s, 0, 360, 6);
  const q = poseQuat(axis);
  const a = new V3(r * 0.8, 0, 0).applyQuaternion(q), b = new V3(0, 0, r * 0.18).applyQuaternion(q);
  for (const k of [-1, 1]) ink.seg(p.clone().addScaledVector(b, k).sub(a), p.clone().addScaledVector(b, k).add(a), s);
}

/** Outline of a spur gear (module m, pitch radius r) as [x, y] points. */
export function gearPts(cx, cy, r, teeth, phase = 0) {
  const m = (2 * r) / teeth, ra = r + m * 0.9, rf = r - m * 1.15;
  const out = [];
  for (let i = 0; i < teeth; i++) {
    const a = phase + (i / teeth) * Math.PI * 2, p = (Math.PI * 2) / teeth;
    for (const [k, rr] of [[-0.36, rf], [-0.27, r - m * 0.15], [-0.17, ra], [0.17, ra], [0.27, r - m * 0.15], [0.36, rf]]) {
      out.push([cx + Math.cos(a + k * p) * rr, cy + Math.sin(a + k * p) * rr]);
    }
  }
  return out;
}

/** A helical spring seen from the side, between heights y0 and y1, as [x, y] points. */
export function coilPts(cx, y0, y1, r, turns) {
  const n = turns * 24;
  return Array.from({ length: n + 1 }, (_, i) => {
    const a = (i / 24) * Math.PI * 2;
    return [cx + Math.cos(a) * r, y0 + ((y1 - y0) * i) / n + Math.sin(a) * r * 0.22];
  });
}
