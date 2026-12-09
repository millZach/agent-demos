// The dual-state chrono-pulse. The same closed-form math exists here (for CPU
// driven objects) and in glsl.js (for everything else), so any frame is a pure
// function of film time: nothing is integrated frame to frame.
import * as THREE from 'three';
import { FILM_PULSES } from './timeline.js';

export const MAXP = 10;
const RAMP = 0.25;

// How "alive" a point is, `age` seconds after the pulse front passed it.
export function pulseWeight(age, full, dec) {
  if (age <= 0) return 0;
  const a = Math.min(age / RAMP, 1);
  const b = Math.min(Math.max((age - full) / dec, 0), 1);
  return a * a * (3 - 2 * a) * (1 - b * b * (3 - 2 * b));
}

// Integral of pulseWeight: seconds of motion that point has experienced. It
// accelerates from rest, runs at 1x, eases to a stop and then holds forever.
export function pulseLambda(age, full, dec) {
  if (age <= 0) return 0;
  if (age < RAMP) {
    const x = age / RAMP;
    return RAMP * (x * x * x - 0.5 * x * x * x * x);
  }
  let l = 0.5 * RAMP + Math.min(age, full) - RAMP;
  if (age > full) {
    const u = Math.min((age - full) / dec, 1);
    l += dec * (u - u * u * u + 0.5 * u * u * u * u);
  }
  return l;
}

export const chronoUniforms = {
  uTime: { value: 0 },
  uPulseO: { value: Array.from({ length: MAXP }, () => new THREE.Vector4()) },
  uPulseS: { value: Array.from({ length: MAXP }, () => new THREE.Vector4(1, 1, 1, 0)) },
  uPulseRadius: { value: new Float32Array(MAXP) },
  uPulseThickness: { value: new Float32Array(MAXP) },
  uPulseCount: { value: 0 },
};

// Pulses that are currently in force: the scripted ones plus the viewer's.
let active = [];

export function setPulses(t, userPulses) {
  active = FILM_PULSES.concat(
    userPulses.map((p) => ({ ...p, t0: t - p.age })),
  ).slice(0, MAXP);
  chronoUniforms.uTime.value = t;
  chronoUniforms.uPulseCount.value = active.length;
  active.forEach((p, i) => {
    chronoUniforms.uPulseO.value[i].set(p.origin[0], p.origin[1], p.origin[2], p.t0);
    chronoUniforms.uPulseS.value[i].set(p.speed, p.full, p.dec, p.str);
    chronoUniforms.uPulseRadius.value[i] = Math.max(0, (t - p.t0) * p.speed);
    chronoUniforms.uPulseThickness.value[i] = p.speed * p.full;
  });
  return active;
}

export function chronoAt(x, y, z, t = chronoUniforms.uTime.value) {
  let live = 0;
  let lam = 0;
  for (const p of active) {
    const d = Math.hypot(x - p.origin[0], y - p.origin[1], z - p.origin[2]);
    const age = t - p.t0 - d / p.speed;
    if (age <= 0) continue;
    live = Math.max(live, pulseWeight(age, p.full, p.dec) * p.str);
    lam += pulseLambda(age, p.full, p.dec) * p.str;
  }
  return { live, lam };
}
