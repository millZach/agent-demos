// What everyone is doing. Each act poses the figure from the world clock alone and then places its props.
import { apply, applyDir, clamp, mix, smooth, ease, frac, pulse, noise1, normalize, TAU, hash } from './math.js';

const up = [0, 1, 0];
const V = () => [0, 0, 0];
const a = V(), b = V(), c = V(), d = V(), e = V(), f = V(), g = V(), h = V();
const set = (v, x, y, z) => { v[0] = x; v[1] = y; v[2] = z; return v; };
const add = (o, p, q, k = 1) => set(o, p[0] + q[0] * k, p[1] + q[1] * k, p[2] + q[2] * k);
const lerp3 = (o, p, q, k) => set(o, mix(p[0], q[0], k), mix(p[1], q[1], k), mix(p[2], q[2], k));
const sub = (o, p, q) => set(o, p[0] - q[0], p[1] - q[1], p[2] - q[2]);
/** Figure space to world. */
const world = (A, x, y, z, out) => apply(A.R, x, y, z, out);
const worldDir = (A, x, y, z, out) => normalize(applyDir(A.R, x, y, z, out));
/** Set a hand target in figure space. */
const handR = (p, x, y, z) => { p.hr[0] = x; p.hr[1] = y; p.hr[2] = z; p.hrc = false; };
const handL = (p, x, y, z) => { p.hl[0] = x; p.hl[1] = y; p.hl[2] = z; p.hlc = false; };
const chestR = (p, x, y, z) => { p.hr[0] = x; p.hr[1] = y; p.hr[2] = z; p.hrc = true; };
const chestL = (p, x, y, z) => { p.hl[0] = x; p.hl[1] = y; p.hl[2] = z; p.hlc = true; };
/** Piecewise smooth keys: [[u, value], ...] */
function keys(u, table) {
  for (let i = 1; i < table.length; i++) {
    if (u <= table[i][0]) {
      const p = table[i - 1], q = table[i];
      return mix(p[1], q[1], ease(clamp((u - p[0]) / (q[0] - p[0] || 1))));
    }
  }
  return table[table.length - 1][1];
}

/** Breathing, weight shifts and wandering attention: nobody is ever quite still. */
function idle(A, t, p, k = 1) {
  const s = A.phase * 37;
  p.hip[0] += 0.022 * Math.sin(t * 0.73 + s) * k;
  p.chestRoll += 0.022 * Math.sin(t * 0.73 + s + 0.6) * k;
  p.chestPitch += 0.016 * Math.sin(t * 1.9 + s * 2);
  p.chestYaw += 0.16 * noise1(t * 0.19 + s, 3) * k;
  p.headYaw += 0.52 * noise1(t * 0.27 + s, 5) * k;
  p.headPitch += 0.13 * noise1(t * 0.35 + s, 9) * k;
  p.headRoll += 0.08 * noise1(t * 0.3 + s, 13) * k;
}

/** The drum's beat in seconds (89.5 to the minute): the bon dancers and everyone clapping keep it. */
export const BEAT = 60 / 89.5;
// one eight-beat figure: beat, left hand, right hand (chest space; +X is the dancer's left)
const BON = [
  // each hand stays on its own side of the head, so that no dancer covers their face
  [0, 0.2, 0.52, 0.2, -0.45, 0.5, 0.1], [1, 0.23, 0.42, 0.28, -0.4, 0.4, 0.2],
  [2, 0.45, 0.5, 0.1, -0.2, 0.52, 0.2], [3, 0.4, 0.4, 0.2, -0.23, 0.42, 0.28],
  [4, 0.05, 0.1, 0.36, -0.05, 0.1, 0.36], [4.5, 0.22, 0.14, 0.34, -0.22, 0.14, 0.34], [5, 0.05, 0.1, 0.36, -0.05, 0.1, 0.36],
  [6, 0.36, -0.14, -0.14, -0.36, -0.14, -0.14], [7, 0.24, 0.3, 0.42, -0.24, 0.3, 0.42], [8, 0.2, 0.52, 0.2, -0.45, 0.5, 0.1],
];

/** Sitting on the ground: seiza (on the heels) or agura (cross-legged). */
function floorSit(A, p) {
  const seiza = A.seiza;
  if (seiza) {
    set(p.hip, 0, 0.215, -0.07);
    set(p.fl, 0.075, 0.07, -0.13); set(p.fr, -0.075, 0.07, -0.13);
    set(p.kpl, 0.12, -0.35, 1); set(p.kpr, -0.12, -0.35, 1);
    p.fpl = p.fpr = 1.35; p.fyl = 0.15; p.fyr = -0.15;
  } else {
    set(p.hip, 0, 0.15, -0.06);
    set(p.fl, -0.1, 0.07, 0.24); set(p.fr, 0.11, 0.055, 0.17);
    set(p.kpl, 1, 0.12, 0.55); set(p.kpr, -1, 0.12, 0.55);
    p.fyl = -1.3; p.fyr = 1.3;
  }
  p.chestPitch = 0.05;
}
/** Sitting on a seat: the figure's origin is the seat. */
function seatSit(A, p) {
  const drop = A.drop ?? 0.4;
  set(p.hip, 0, 0.115, -0.03);
  set(p.fl, 0.105, 0.08 - drop, 0.4); set(p.fr, -0.105, 0.08 - drop, 0.36);
  set(p.kpl, 0.1, 0.45, 1); set(p.kpr, -0.1, 0.45, 1);
  p.chestPitch = 0.04;
}

// ---------------------------------------------------------------- walking
/** Feet planted in step with the distance travelled. */
function gait(A, dist, p) {
  const S = A.stride, cycle = S / 0.6;
  const ph = frac(dist / cycle);
  for (let i = 0; i < 2; i++) {
    const q = frac(ph + i * 0.5), foot = i ? p.fr : p.fl;
    let z, y = 0.08, pitch = 0;
    if (q < 0.6) {
      z = S / 2 - S * (q / 0.6);
      const off = smooth(0.43, 0.6, q);
      pitch = off * 0.5; y += off * 0.045;
    } else {
      const u = (q - 0.6) / 0.4;
      z = -S / 2 + S * ease(u);
      y += 0.075 * Math.sin(Math.PI * u) * A.bounce + 0.045 * (1 - u);
      pitch = 0.5 * (1 - u) - 0.22 * Math.sin(Math.PI * u);
    }
    foot[0] = (i ? -1 : 1) * 0.07; foot[1] = y; foot[2] = z;
    if (i) p.fpr = pitch; else p.fpl = pitch;
  }
  const w = TAU * ph;
  set(p.hip, 0.018 * Math.sin(w), 0.892 - 0.017 * Math.cos(w * 2) * A.bounce, 0);
  p.hipYaw = -0.08 * Math.cos(w);
  p.chestYaw = 0.13 * Math.cos(w);
  p.headYaw = -0.05 * Math.cos(w);
  p.chestPitch = 0.035 + A.stoop;
  p.headPitch = -A.stoop * 0.6;
  const swing = A.stride * 0.3;
  chestL(p, 0.222, -0.265 + 0.02 * Math.abs(Math.cos(w)), 0.02 - swing * Math.cos(w));
  chestR(p, -0.222, -0.265 + 0.02 * Math.abs(Math.cos(w)), 0.02 + swing * Math.cos(w));
  return ph;
}

function yokeHands(p) {
  chestL(p, 0.4, 0.285, 0.07); chestR(p, -0.4, 0.285, 0.07);
  set(p.epl, 0.5, -1, 0.1); set(p.epr, -0.5, -1, 0.1);
}

/** Pole across the shoulders with a swinging pail at each end. */
function yokeProps(A, t, S, pr, bob) {
  apply(S.chest, 0.82, 0.315, -0.035, a); apply(S.chest, -0.82, 0.315, -0.035, b);
  pr.stick(a, b, 0.022 * A.scale, 0x9a7446);
  for (const [end, s] of [[a, 1], [b, -1]]) {
    set(c, end[0] + 0.03 * Math.sin(t * 2.7 + s + A.phase * 9), end[1] - (0.72 - bob * 0.04 * s) * A.scale, end[2] + 0.03 * Math.cos(t * 2.3 + s));
    pr.at('bucket', c[0], c[1], c[2], A.yaw, 0, 0, A.scale);
    for (const k of [-1, 1]) {
      worldDir(A, 1, 0, 0, d);
      set(e, c[0] + d[0] * 0.15 * k * A.scale, c[1] + 0.27 * A.scale, c[2] + d[2] * 0.15 * k * A.scale);
      pr.stick(end, e, 0.006, 0x8a7a5a);
    }
  }
}

function parasolProps(A, S, pr, t) {
  // the canopy sits above the head, the handle runs down to the fist
  const tilt = 0.14 * Math.sin(t * 0.6 + A.phase * 20);
  world(A, A.shade[0], 2.04 + 0.015 * Math.sin(t * 1.3 + A.phase * 7), A.shade[1], a);
  sub(b, a, S.gripR); normalize(b);
  // canopy axis: between the handle and vertical
  set(c, b[0] * 0.6, b[1] * 0.6 + 0.4, b[2] * 0.6); normalize(c);
  const pitchW = Math.atan2(Math.hypot(c[0], c[2]), c[1]);
  const yawW = Math.atan2(c[0], c[2]);
  add(d, a, c, 0.245 * A.scale);
  pr.at('parasol', d[0] - c[0] * 0.25, d[1] - c[1] * 0.25, d[2] - c[2] * 0.25, yawW, pitchW, tilt, 1, 1, 1, A.canopy);
  pr.at('parasolRing', d[0] - c[0] * 0.25, d[1] - c[1] * 0.25, d[2] - c[2] * 0.25, yawW, pitchW, tilt, 1, 1, 1, 0xf3ead6);
  pr.at('parasolFrame', d[0] - c[0] * 0.25, d[1] - c[1] * 0.25, d[2] - c[2] * 0.25, yawW, pitchW, tilt);
  add(e, S.gripR, b, -0.14);
  pr.stick(e, d, 0.013, 0x8a6438);
}

const FANS = [0xfaf2e0, 0xd8e8f6, 0xf8dce4, 0xf6e4b8];

export const ACTS = {
  walk: {
    pose(A, t, p) {
      gait(A, A.dist, p);
      const st = A.style;
      p.headYaw += 0.25 * noise1(t * 0.3 + A.phase * 50, 3);
      if (st === 'parasol') {
        handR(p, -0.1, 1.17, 0.24);
      } else if (st === 'basket') {
        chestL(p, 0.19, -0.11, 0.2); set(p.epl, 0.6, -0.5, -0.6);
      } else if (st === 'yoke') {
        yokeHands(p); p.chestPitch += 0.08;
      } else if (st === 'lantern') {
        handR(p, -0.19, 1.08, 0.3);
      } else if (st === 'fan') {
        handR(p, -0.1, 1.2 + 0.015 * Math.sin(t * 5 + A.phase * 9), 0.23);
        p.wr = -0.5;
      } else if (st === 'run') {
        chestL(p, 0.34, -0.08 + 0.07 * Math.sin(t * 7 + A.phase * 9), 0.1);
        chestR(p, -0.34, -0.08 - 0.07 * Math.sin(t * 7 + A.phase * 9), 0.1);
        p.chestPitch = 0.18; p.headPitch = -0.15; p.hip[1] += 0.02 * Math.abs(Math.sin(A.dist * 5));
      } else if (st === 'monk') {
        chestL(p, 0.03, 0.06, 0.25); chestR(p, -0.03, 0.06, 0.25);
        p.wl = p.wr = -0.9;
      }
    },
    props(A, t, S, pr) {
      const st = A.style;
      if (st === 'parasol') parasolProps(A, S, pr, t);
      else if (st === 'basket') {
        set(a, S.gripL[0], S.gripL[1] - 0.33 * A.scale, S.gripL[2]);
        pr.at('basket', a[0], a[1], a[2], A.yaw, 0, 0, 0.82 * A.scale);
        worldDir(A, 1, 0, 0, d);
        for (const k of [-1, 1]) {
          set(b, a[0] + d[0] * 0.155 * k, a[1] + 0.165 * A.scale, a[2] + d[2] * 0.155 * k);
          pr.stick(b, S.gripL, 0.008, 0x8a6a3a);
        }
      } else if (st === 'yoke') yokeProps(A, t, S, pr, Math.sin(A.dist * 7));
      else if (st === 'lantern') {
        worldDir(A, 0, 0.3, 1, d);
        add(a, S.gripR, d, 0.34);
        pr.stick(S.gripR, a, 0.009, 0x3a2a1c);
        const sw = 0.03 * Math.sin(A.dist * 4 + A.phase * 9);
        set(b, a[0] + sw, a[1] - 0.24, a[2] + sw * 0.6);
        pr.stick(a, b, 0.0035, 0x14100e);
        pr.at('lantern', b[0], b[1] - 0.1, b[2], A.yaw);
        pr.at('lanternCap', b[0], b[1] - 0.1, b[2], A.yaw);
      } else if (st === 'fan') {
        pr.at('fan', S.gripR[0], S.gripR[1], S.gripR[2], A.yaw + 0.9, -0.55, 0.35 + 0.3 * Math.sin(t * 5 + A.phase * 9), 0.95, 0.95, 0.95, FANS[(A.id | 0) % 4]);
      }
    },
  },

  // ------------------------------------------------------------ fishing
  fish: {
    pose(A, t, p) {
      const T = 17 + A.phase * 7, u = frac(t / T + A.phase * 3.7);
      A.cycle = u;
      const theta = keys(u, [[0, 36], [0.04, 128], [0.085, 20], [0.14, 33], [0.69, 34], [0.735, 27], [0.8, 86], [0.92, 79], [1, 36]]) * (Math.PI / 180);
      A.theta = theta;
      const back = pulse(u, 0.0, 0.035, 0.045, 0.085), fore = pulse(u, 0.055, 0.085, 0.1, 0.16), strike = pulse(u, 0.74, 0.8, 0.9, 0.99);
      const dy = Math.sin(theta), dz = Math.cos(theta);
      if (A.seated) seatSit(A, p);
      else {
        set(p.fl, 0.15, 0.08, 0.16); set(p.fr, -0.13, 0.08, -0.14);
        set(p.hip, 0, 0.89, -0.02);
        p.fyl = 0.25; p.fyr = -0.55;
      }
      const base = A.seated ? 0.36 : 1.0;
      const hx = -0.07 - back * 0.1;
      const hy = base + back * 0.38 + fore * 0.08 + strike * 0.16;
      const hz = (A.seated ? 0.3 : 0.22) - back * 0.24 + fore * 0.16 - strike * 0.08;
      handR(p, hx, hy, hz);
      handL(p, hx + 0.09, hy + dy * 0.19, hz + dz * 0.19 + 0.02);
      p.chestYaw += -0.22 * back + 0.1 * fore;
      p.chestPitch += -0.14 * back + 0.2 * fore - 0.22 * strike;
      idle(A, t, p, 0.5);
      const watch = smooth(0.1, 0.2, u) * (1 - smooth(0.76, 0.82, u));
      p.headPitch += 0.22 * watch - 0.3 * strike + 0.12 * pulse(u, 0.69, 0.71, 0.74, 0.76);
    },
    props(A, t, S, pr) {
      const u = A.cycle, th = A.theta;
      const twitch = pulse(u, 0.7, 0.715, 0.74, 0.76) * Math.sin(t * 31) * 0.09;
      const bend = 0.055 + 0.3 * pulse(u, 0.74, 0.77, 0.86, 0.97) + 0.12 * pulse(u, 0.04, 0.06, 0.08, 0.1);
      worldDir(A, 0, Math.sin(th), Math.cos(th), d);
      add(a, S.gripR, d, -0.22);
      // three tapering sections that bend under load
      set(b, a[0], a[1], a[2]);
      let ang = th + twitch;
      const lens = [0.95, 0.85, 0.75], radii = [0.016, 0.0105, 0.0065];
      for (let i = 0; i < 3; i++) {
        worldDir(A, 0, Math.sin(ang), Math.cos(ang), e);
        add(c, b, e, lens[i]);
        pr.stick(b, c, radii[i], i ? 0xa8844a : 0x5a3a22);
        set(b, c[0], c[1], c[2]);
        ang -= bend * (i + 1) * (Math.cos(ang) >= 0 ? 1 : -1);
      }
      // b is now the rod tip
      const Y = A.waterY;
      world(A, A.castSide, 0, A.cast, f);
      f[1] = Y;
      let fishOn = false, inWater = false;
      if (u < 0.04 || u >= 0.985) add(c, b, up, -0.9);
      else if (u < 0.085) { worldDir(A, 0, -0.35, -1, e); add(c, b, e, 0.95); }
      else if (u < 0.14) {
        const k = (u - 0.085) / 0.055;
        lerp3(c, b, f, ease(k)); c[1] += 1.3 * Math.sin(Math.PI * k);
      } else if (u < 0.74) {
        const bite = pulse(u, 0.695, 0.71, 0.73, 0.745);
        set(c, f[0], Y + 0.03 + 0.012 * Math.sin(t * 2.3 + A.phase * 9) - bite * 0.09 * Math.abs(Math.sin(t * 17)), f[2]);
        inWater = true;
      } else {
        fishOn = true;
        const lift = smooth(0.74, 0.815, u);
        set(g, b[0] + 0.16 * Math.sin(t * 3.1 + A.phase * 5), b[1] - 1.15, b[2] + 0.1 * Math.cos(t * 2.6));
        lerp3(c, f, g, lift); c[1] += 0.55 * Math.sin(Math.PI * lift);
        const drop = smooth(0.93, 0.985, u);
        if (drop > 0) { world(A, A.basketX, 0.2, 0.12, h); lerp3(c, c, h, drop); }
      }
      // line, with a little sag while it rests on the water
      const sag = inWater ? 0.45 : 0.03;
      set(e, b[0], b[1], b[2]);
      for (let i = 1; i <= 6; i++) {
        const k = i / 6;
        lerp3(g, b, c, k); g[1] -= sag * 4 * k * (1 - k);
        g[1] = Math.max(g[1], i < 6 ? Y + 0.01 : c[1]);
        pr.stick(e, g, 0.0042, 0xd8d0bc);
        set(e, g[0], g[1], g[2]);
      }
      if (fishOn) {
        // the catch thrashes, head up on the line
        const w = Math.sin(t * 17 + A.phase * 11) * (1 - smooth(0.82, 0.94, u)) * 0.5 + Math.sin(t * 6) * 0.1;
        pr.at('fish', c[0], c[1] - 0.17, c[2], A.yaw + Math.PI / 2 + w + 0.9 * Math.sin(t * 2.3 + A.phase * 5), 0, Math.PI / 2 + w * 0.7, 1.25, 1.25, 1.25, A.fishColor);
        for (let i = 0; i < 3; i++) {
          const k = frac(t * 2.2 + i / 3);
          if (u < 0.85) pr.at('ball', c[0] + Math.sin(i * 7) * 0.12 * k, c[1] - 0.25 - k * k * 0.9, c[2] + Math.cos(i * 5) * 0.12 * k, 0, 0, 0, 0.012 * (1 - k), 0.018 * (1 - k), 0.012 * (1 - k), 0xbfe0f4);
        }
      } else {
        pr.at('ball', c[0], c[1], c[2], 0, 0, 0, 0.038, 0.05, 0.038, 0xd8301c);
        pr.at('ball', c[0], c[1] + 0.045, c[2], 0, 0, 0, 0.022, 0.03, 0.022, 0xf2ead8);
      }
      // rings where the float sits, a splash when the fish breaks the surface
      if (inWater) for (let i = 0; i < 2; i++) {
        const k = frac(t / 2.6 + A.phase * 3 + i * 0.5);
        const s = 0.07 + k * 0.75, fade = (1 - k) * (1 - k) * 0.22;
        pr.at('ripple', f[0], Y + 0.012, f[2], 0, 0, 0, s, 1, s, [fade, fade * 0.85, fade * 0.7]);
      }
      const splash = pulse(u, 0.74, 0.748, 0.77, 0.83);
      if (splash > 0) {
        const k = (u - 0.74) / 0.09;
        for (let i = 0; i < 3; i++) {
          const s = 0.12 + k * (0.5 + i * 0.35), fade = splash * 0.4 / (i + 1);
          pr.at('ripple', f[0], Y + 0.014 + i * 0.002, f[2], 0, 0, 0, s, 1, s, [fade, fade * 0.9, fade * 0.8]);
        }
        for (let i = 0; i < 14; i++) {
          const an = (i / 14) * TAU, rr = k * (0.25 + 0.2 * hash(i));
          pr.at('ball', f[0] + Math.cos(an) * rr, Y + Math.sin(Math.PI * clamp(k)) * (0.25 + 0.3 * hash(i + 9)), f[2] + Math.sin(an) * rr, 0, 0, 0, 0.022 * splash, 0.03 * splash, 0.022 * splash, 0xd8eefa);
        }
      }
      if (A.basket) {
        world(A, A.basketX, 0, 0.12, h);
        pr.at('creel', h[0], h[1], h[2], A.yaw + A.phase * 6, 0, 0, 1.0);
        pr.at('fish', h[0], h[1] + 0.2, h[2], A.phase * 9, 0, 0.15, 0.8, 0.8, 0.8, 0xc8d4e0);
      }
    },
  },

  // ------------------------------------------------------------ rowing
  row: {
    pose(A, t, p) {
      const w = t * (1.9 + A.phase * 0.5) + A.phase * 20;
      A.stroke = w;
      const s = Math.sin(w), k = Math.cos(w);
      if (A.oarL) {
        // both fists on the handle of the boat's sculling oar; the body follows it across
        const mx = (A.oarL[0] + A.oarR[0]) / 2;
        set(p.fl, 0.17, 0.08, 0.02); set(p.fr, -0.17, 0.08, -0.06);
        set(p.hip, mx * 0.55, 0.87, -0.02);
        p.chestPitch = 0.2 + 0.08 * Math.abs(mx) * 4; p.chestYaw = mx * 0.9;
        handL(p, A.oarL[0], A.oarL[1], A.oarL[2]); handR(p, A.oarR[0], A.oarR[1], A.oarR[2]);
        p.headPitch = 0.06; p.headYaw = -mx * 0.8;
      } else if (A.seated) {
        seatSit(A, p);
        p.chestPitch = 0.14 - 0.3 * s;
        handL(p, 0.21, 0.4 + 0.05 * k, 0.3 + 0.17 * s); handR(p, -0.21, 0.4 + 0.05 * k, 0.3 + 0.17 * s);
        p.headPitch = 0.1 * s;
      } else {
        set(p.fl, 0.16, 0.08, 0.2); set(p.fr, -0.18, 0.08, -0.18);
        set(p.hip, -0.03, 0.86, 0.05 * s);
        p.fyl = 0.2; p.fyr = -0.6;
        p.chestPitch = 0.2 + 0.13 * s; p.chestYaw = -0.3 + 0.18 * s;
        const hx = -0.14 + 0.13 * s, hy = 1.02 - 0.04 * k, hz = 0.17 + 0.17 * s;
        handL(p, hx + 0.11, hy + 0.04, hz + 0.05); handR(p, hx - 0.07, hy - 0.03, hz - 0.07);
        p.headYaw = 0.25 - 0.18 * s;
      }
    },
    props(A, t, S, pr) {
      if (A.oarL) return;   // the boat brings its own oar
      const s = Math.sin(A.stroke), k = Math.cos(A.stroke);
      if (A.seated) {
        for (const side of [1, -1]) {
          const grip = side > 0 ? S.gripL : S.gripR;
          world(A, side * 0.66, 0.2, 0.16, a);
          sub(b, a, grip); normalize(b);
          add(c, a, b, 1.35);
          c[1] = A.waterY + (k > 0 ? -0.08 * smooth(0, 0.3, k) : 0.2 * smooth(0, 0.3, -k));
          sub(b, c, a); normalize(b);
          add(c, a, b, 1.35);
          add(d, grip, b, -0.14);
          pr.stick(d, c, 0.024, 0x8a6238);
          add(e, c, b, -0.42);
          pr.stick(e, c, 0.055, 0x7a5230);
          if (k > 0.3) pr.at('ripple', c[0], A.waterY + 0.012, c[2], 0, 0, 0, 0.2 + 0.2 * (1 - k), 1, 0.2 + 0.2 * (1 - k), [0.16 * k, 0.14 * k, 0.12 * k]);
        }
      } else {
        world(A, -1.25 - 0.45 * s, 0, -1.75 + 0.12 * k, c);
        c[1] = A.waterY - 0.14;
        lerp3(a, S.gripL, S.gripR, 0.5);
        sub(b, c, a); normalize(b);
        add(d, a, b, -0.34);
        add(c, a, b, Math.min(2.9, Math.hypot(c[0] - a[0], c[1] - a[1], c[2] - a[2]) + 0.15));
        pr.stick(d, c, 0.028, 0x8a6238);
        add(e, c, b, -0.75);
        pr.stick(e, c, 0.052, 0x6e4a2c);
        for (let i = 0; i < 2; i++) {
          const q = frac(t * 0.8 + i * 0.5);
          pr.at('ripple', c[0], A.waterY + 0.012, c[2], 0, 0, 0, 0.14 + q * 0.6, 1, 0.14 + q * 0.6, [0.18 * (1 - q), 0.15 * (1 - q), 0.13 * (1 - q)]);
        }
      }
    },
  },

  // ------------------------------------------------------------ market
  vendor: {
    pose(A, t, p) {
      const T = 10 + A.phase * 5, u = frac(t / T + A.phase * 2.3);
      A.cycle = u;
      chestL(p, 0.05, -0.19, 0.2); chestR(p, -0.05, -0.19, 0.2);
      const bow = pulse(u, 0.03, 0.09, 0.12, 0.2), offer = pulse(u, 0.3, 0.38, 0.58, 0.66), call = pulse(u, 0.66, 0.71, 0.8, 0.85), tidy = pulse(u, 0.84, 0.88, 0.96, 1.0);
      A.offer = offer;
      p.chestPitch += bow * 0.42 + offer * 0.16 + tidy * 0.36;
      p.headPitch += bow * 0.15 - offer * 0.08 + tidy * 0.2;
      if (offer > 0) {
        lerp3(a, p.hl, set(b, 0.085, -0.02, 0.4), offer); chestL(p, a[0], a[1], a[2]);
        lerp3(a, p.hr, set(b, -0.085, -0.02, 0.4), offer); chestR(p, a[0], a[1], a[2]);
      }
      if (call > 0) {
        lerp3(a, p.hr, set(b, -0.08, 0.3 + 0.015 * Math.sin(t * 9), 0.2), call); chestR(p, a[0], a[1], a[2]);
        p.headYaw += call * 0.6 * Math.sin(t * 1.7 + A.phase * 9); p.chestPitch -= call * 0.04;
      }
      if (tidy > 0) {
        lerp3(a, p.hr, set(b, -0.2 + 0.1 * Math.sin(t * 3.3), -0.14, 0.42), tidy); chestR(p, a[0], a[1], a[2]);
        lerp3(a, p.hl, set(b, 0.18 + 0.09 * Math.cos(t * 2.9), -0.16, 0.4), tidy); chestL(p, a[0], a[1], a[2]);
      }
      set(p.hip, 0, 0.9, 0);
      idle(A, t, p, 0.8);
    },
    props(A, t, S, pr) {
      if (A.offer > 0.12) {
        lerp3(a, S.gripL, S.gripR, 0.5);
        pr.at('slab', a[0], a[1] + 0.02, a[2], A.yaw, 0, 0, 0.22 * A.offer, 0.03, 0.16 * A.offer, 0x6a4428);
        for (let i = 0; i < 3; i++) {
          worldDir(A, 1, 0, 0, b);
          pr.at('ball', a[0] + b[0] * (i - 1) * 0.062, a[1] + 0.065, a[2] + b[2] * (i - 1) * 0.062, 0, 0, 0, 0.035 * A.offer, 0.035 * A.offer, 0.035 * A.offer, A.goods);
        }
      }
    },
  },

  shop: {
    pose(A, t, p) {
      const T = 11 + A.phase * 6, u = frac(t / T + A.phase * 4.1);
      chestL(p, 0.17, -0.12, 0.18); set(p.epl, 0.6, -0.5, -0.6);
      const look = pulse(u, 0.02, 0.1, 0.28, 0.36), hold = pulse(u, 0.34, 0.4, 0.52, 0.6), chin = pulse(u, 0.58, 0.64, 0.74, 0.8), turn = pulse(u, 0.78, 0.84, 0.95, 1.0);
      A.hold = hold;
      p.chestPitch += look * 0.34 + hold * 0.06;
      p.headPitch += look * 0.26 + hold * 0.3 - turn * 0.05;
      if (look > 0) { lerp3(a, p.hr, set(b, -0.1 + 0.08 * Math.sin(t * 2.1), -0.12, 0.44), look); chestR(p, a[0], a[1], a[2]); }
      if (hold > 0) { lerp3(a, p.hr, set(b, -0.04, 0.02, 0.34), hold); chestR(p, a[0], a[1], a[2]); }
      if (chin > 0) { lerp3(a, p.hr, set(b, -0.035, 0.22, 0.17), chin); chestR(p, a[0], a[1], a[2]); p.headRoll += 0.16 * chin; p.wr = -0.6 * chin; }
      p.headYaw += turn * 0.75 * (A.phase > 0.5 ? 1 : -1);
      p.headPitch += turn * 0.14 * Math.max(0, Math.sin(t * 7));
      idle(A, t, p, 0.7);
    },
    props(A, t, S, pr) {
      set(a, S.gripL[0], S.gripL[1] - 0.27 * A.scale, S.gripL[2]);
      pr.at('basket', a[0], a[1], a[2], A.yaw, 0, 0, 0.62 * A.scale);
      worldDir(A, 1, 0, 0, d);
      for (const k of [-1, 1]) pr.stick(set(b, a[0] + d[0] * 0.12 * k, a[1] + 0.125, a[2] + d[2] * 0.12 * k), S.gripL, 0.007, 0x8a6a3a);
      if (A.hold > 0.3) pr.at('ball', S.gripR[0], S.gripR[1] + 0.04, S.gripR[2], 0, 0, 0, 0.045, 0.045, 0.045, A.goods);
    },
  },

  // ------------------------------------------------------------ hanami
  picnic: {
    pose(A, t, p) {
      floorSit(A, p);
      const T = 6.5 + A.phase * 4, u = frac(t / T + A.phase * 5.3);
      A.cycle = u;
      const lap = (side) => [side * 0.085, A.seiza ? 0.33 : 0.27, 0.2];
      handL(p, ...lap(1)); handR(p, ...lap(-1));
      const mouthY = p.hip[1] + 0.67;
      const act = A.sub;
      let lift = 0;
      if (act === 'drink') {
        lift = pulse(u, 0.22, 0.42, 0.62, 0.8);
        lerp3(a, set(b, -0.16, p.hip[1] + 0.22, 0.31), set(c, -0.035, mouthY - 0.02, 0.19), lift); handR(p, a[0], a[1], a[2]);
        if (lift > 0.8) { lerp3(a, p.hl, set(b, 0.04, mouthY - 0.1, 0.2), (lift - 0.8) * 5); handL(p, a[0], a[1], a[2]); }
        p.headPitch -= 0.22 * smooth(0.82, 1, lift);
      } else if (act === 'eat') {
        lift = pulse(u, 0.25, 0.45, 0.55, 0.75);
        lerp3(a, set(b, -0.14 + 0.04 * Math.sin(t * 2), 0.24, 0.45), set(c, -0.03, mouthY - 0.03, 0.18), lift); handR(p, a[0], a[1], a[2]);
        lerp3(a, p.hl, set(b, 0.05, p.hip[1] + 0.34, 0.26), 0.8); handL(p, a[0], a[1], a[2]);
        p.chestPitch += 0.14 * (1 - lift); p.headPitch += 0.2 * (1 - lift) + 0.03 * Math.sin(t * 11) * smooth(0.55, 0.7, u) * (1 - smooth(0.85, 0.95, u));
      } else if (act === 'laugh') {
        lift = pulse(u, 0.3, 0.38, 0.62, 0.72);
        lerp3(a, p.hr, set(b, -0.02, mouthY - 0.03, 0.2), lift); handR(p, a[0], a[1], a[2]);
        p.chestPitch += -0.1 * lift + 0.035 * lift * Math.sin(t * 17 + A.phase * 9);
        p.headPitch -= 0.16 * lift; p.headRoll += 0.14 * lift * (A.phase > 0.5 ? 1 : -1);
      } else if (act === 'point') {
        lift = pulse(u, 0.15, 0.3, 0.65, 0.8);
        lerp3(a, p.hr, set(b, -0.3 - 0.06 * Math.sin(t), p.hip[1] + 0.72, 0.4), lift); handR(p, a[0], a[1], a[2]);
        p.headPitch -= 0.5 * pulse(u, 0.1, 0.3, 0.75, 0.9); p.chestPitch -= 0.08 * lift;
      } else { // fan
        handR(p, -0.1, p.hip[1] + 0.48 + 0.02 * Math.sin(t * 4.6 + A.phase * 9), 0.22);
        p.headPitch -= 0.25 * pulse(u, 0.3, 0.45, 0.7, 0.85);
      }
      A.lift = lift;
      idle(A, t, p, 1.2);
    },
    props(A, t, S, pr) {
      if (A.sub === 'drink') {
        const tip = smooth(0.85, 1, A.lift) * -0.5;
        pr.at('cup', S.gripR[0], S.gripR[1] - 0.02, S.gripR[2], A.yaw, tip, 0, A.scale, A.scale, A.scale, 0xd8342a);
      } else if (A.sub === 'eat') {
        world(A, 0, A.seiza ? 0.82 : 0.76, 0.3, a);
        worldDir(A, 0.2, -0.1, 1, d);
        add(b, S.gripR, d, 0.15);
        pr.stick(S.gripR, b, 0.0036, 0x4a2616);
        set(c, S.gripR[0], S.gripR[1] + 0.012, S.gripR[2]);
        pr.stick(c, b, 0.0036, 0x4a2616);
        if (A.cycle > 0.3 && A.cycle < 0.55) pr.at('ball', b[0], b[1], b[2], 0, 0, 0, 0.02, 0.018, 0.02, A.goods);
        pr.at('cup', S.gripL[0], S.gripL[1] - 0.015, S.gripL[2], A.yaw, 0, 0, 1.2 * A.scale, 0.7 * A.scale, 1.2 * A.scale, 0x2a1612);
      } else if (A.sub === 'fan') {
        pr.at('fan', S.gripR[0], S.gripR[1], S.gripR[2], A.yaw + 0.8, -0.5, 0.3 + 0.35 * Math.sin(t * 4.6 + A.phase * 9), 1, 1, 1, FANS[(A.id | 0) % 4]);
      }
    },
  },

  sit: {
    pose(A, t, p) {
      if (A.chair) seatSit(A, p); else floorSit(A, p);
      const y = A.chair ? 0.27 : p.hip[1] + 0.13;
      handL(p, 0.07, y, A.chair ? 0.2 : 0.2); handR(p, -0.07, y, A.chair ? 0.2 : 0.2);
      if (A.fanning) {
        handR(p, -0.11, p.hip[1] + 0.48 + 0.018 * Math.sin(t * 4.4 + A.phase * 9), 0.2);
      }
      const talk = pulse(frac(t / (9 + A.phase * 5) + A.phase * 2), 0.2, 0.3, 0.6, 0.72);
      p.headYaw += talk * 0.65 * (A.phase > 0.5 ? 1 : -1);
      p.headPitch += talk * 0.07 * Math.sin(t * 6.3);
      if (talk > 0 && !A.fanning) { lerp3(a, p.hr, set(b, -0.15 + 0.05 * Math.sin(t * 3.1), p.hip[1] + 0.34 + 0.05 * Math.sin(t * 4.3), 0.3), talk); handR(p, a[0], a[1], a[2]); }
      if (A.chair) p.fpl = 0.12 * Math.max(0, Math.sin(t * 1.3 + A.phase * 9));
      idle(A, t, p);
    },
    props(A, t, S, pr) {
      if (A.fanning) pr.at('fan', S.gripR[0], S.gripR[1], S.gripR[2], A.yaw + 0.8, -0.5, 0.3 + 0.35 * Math.sin(t * 4.4 + A.phase * 9), 1, 1, 1, FANS[(A.id | 0) % 4]);
    },
  },

  // ------------------------------------------------------------ work
  sweep: {
    pose(A, t, p) {
      const w = t * (2.3 + A.phase * 0.5) + A.phase * 30;
      const rest = pulse(frac(t / (13 + A.phase * 6) + A.phase * 7), 0.74, 0.8, 0.92, 0.98);
      const s = Math.sin(w) * (1 - rest);
      A.rest = rest; A.swing = s;
      set(p.fl, 0.17, 0.08, 0.1); set(p.fr, -0.15, 0.08, -0.1);
      set(p.hip, 0.04 * s, 0.875 + 0.02 * rest, -0.03);
      p.chestPitch = 0.34 * (1 - rest) + 0.02;
      p.chestYaw = 0.32 * s; p.hipYaw = 0.1 * s;
      p.headPitch = -0.08; p.headYaw = -0.15 * s;
      handR(p, -0.1 + 0.2 * s, 1.08 + 0.02 * rest, 0.24 - 0.05 * rest);
      handL(p, -0.03 + 0.27 * s, 0.86 + 0.02 * Math.cos(w), 0.36 - 0.12 * rest);
      if (rest > 0) {
        lerp3(a, p.hl, set(b, 0.05, 1.56, 0.2 + 0.02 * Math.sin(t * 5)), rest); handL(p, a[0], a[1], a[2]);
        p.headPitch = -0.3 * rest;
      }
      idle(A, t, p, 0.4);
    },
    props(A, t, S, pr) {
      // the handle runs from the upper fist through the lower one to the bristles
      world(A, 0.5 * A.swing - 0.05, 0.33, 0.74, c);
      lerp3(a, S.gripL, S.gripR, A.rest);
      if (A.rest > 0.5) { a[0] = S.gripR[0]; a[1] = S.gripR[1]; a[2] = S.gripR[2]; }
      sub(b, c, S.gripR); normalize(b);
      add(d, S.gripR, b, -0.2);
      pr.stick(d, c, 0.015, 0xa88a54);
      const yaw = A.yaw + 0.4 * A.swing;
      pr.at('broom', c[0], c[1], c[2], yaw, -0.42 - 0.1 * Math.abs(A.swing), -0.2 * A.swing, A.scale);
    },
  },

  carry: {
    pose(A, t, p) {
      set(p.hip, 0, 0.895, 0);
      yokeHands(p);
      p.chestPitch = 0.07;
      idle(A, t, p, 1.3);
    },
    props(A, t, S, pr) { yokeProps(A, t, S, pr, Math.sin(t * 1.1)); },
  },

  plant: {
    pose(A, t, p) {
      const T = 3.1 + A.phase, q = t / T + A.phase * 9, u = frac(q);
      A.cycle = u;
      const slot = ((Math.floor(q) % 3) + 3) % 3 - 1;
      set(p.hip, 0.04 * Math.sin(q * 2.1), 0.75, -0.2);
      set(p.fl, 0.22, 0.08, 0.0); set(p.fr, -0.22, 0.08, -0.06);
      set(p.kpl, 0.4, 0, 1); set(p.kpr, -0.4, 0, 1);
      const stretch = pulse(frac(t / 19 + A.phase * 3), 0.84, 0.88, 0.95, 0.99);
      p.chestPitch = mix(1.2, 0.05, stretch);
      p.headPitch = mix(-0.6, -0.2, stretch);
      p.chestYaw = slot * 0.14;
      p.hip[1] += stretch * 0.12; p.hip[2] += stretch * 0.14;
      handL(p, 0.16, 0.56, 0.3);
      const down = pulse(u, 0.25, 0.5, 0.56, 0.8);
      lerp3(a, set(b, 0.07, 0.56, 0.34), set(c, -0.1 + slot * 0.2, 0.2, 0.52), down);
      handR(p, a[0], a[1], a[2]);
      A.down = down;
      if (stretch > 0) { lerp3(a, p.hr, set(b, -0.14, 1.0, -0.13), stretch); handR(p, a[0], a[1], a[2]); }
    },
    props(A, t, S, pr) {
      pr.at('tuft', S.gripL[0], S.gripL[1] - 0.09, S.gripL[2], A.yaw, 0.2, 0, 1.25);
      if (A.down < 0.9) pr.at('tuft', S.gripR[0], S.gripR[1] - 0.08, S.gripR[2], A.yaw + 1, 0.3, 0, 0.75);
      const k = pulse(A.cycle, 0.48, 0.52, 0.6, 0.72);
      if (k > 0) {
        const s = 0.08 + (A.cycle - 0.48) * 1.6;
        pr.at('ripple', S.gripR[0], A.waterY + 0.012, S.gripR[2], 0, 0, 0, s, 1, s, [0.25 * k, 0.22 * k, 0.18 * k]);
      }
    },
  },

  hoe: {
    pose(A, t, p) {
      const T = 2.7 + A.phase, u = frac(t / T + A.phase * 11);
      const lift = smooth(0.08, 0.46, u) - smooth(0.52, 0.63, u);
      A.lift = lift;
      set(p.fl, 0.14, 0.08, 0.24); set(p.fr, -0.16, 0.08, -0.14);
      set(p.hip, 0, mix(0.8, 0.9, lift), mix(-0.08, 0.0, lift));
      p.chestPitch = mix(0.68, -0.1, lift);
      p.headPitch = mix(-0.18, -0.05, lift);
      lerp3(a, set(b, 0.06, 0.86, 0.28), set(c, 0.07, 1.46, 0.2), lift); handL(p, a[0], a[1], a[2]);
      lerp3(a, set(b, -0.04, 0.66, 0.46), set(c, -0.05, 1.68, 0.09), lift); handR(p, a[0], a[1], a[2]);
      set(p.epl, 0.8, -0.3, -0.3); set(p.epr, -0.8, -0.3, -0.3);
    },
    props(A, t, S, pr) {
      sub(a, S.gripR, S.gripL); normalize(a);
      add(b, S.gripL, a, -0.1);
      add(c, S.gripL, a, 1.12);
      c[1] = Math.max(c[1], A.y + 0.04);
      pr.stick(b, c, 0.019, 0x9a7446);
      worldDir(A, 0, -1, -0.35 + A.lift, d);
      add(e, c, d, 0.09);
      const yaw = A.yaw, pitch = Math.atan2(Math.hypot(d[0], d[2]), -d[1]) * (A.lift > 0.5 ? -1 : 1);
      pr.at('slab', e[0], e[1], e[2], yaw, pitch * 0.6, 0, 0.19, 0.2, 0.024, 0x4a4a52);
    },
  },

  woodwork: {
    pose(A, t, p) {
      const w = t * (A.hammer ? 4.2 : 5.6) + A.phase * 40;
      const rest = pulse(frac(t / (15 + A.phase * 5) + A.phase * 3), 0.78, 0.83, 0.93, 0.98);
      A.rest = rest;
      const s = Math.sin(w) * (1 - rest);
      A.saw = s;
      const lift = A.lift || 0;   // height of the district's work surface against our own bench
      set(p.fl, 0.2, 0.08, 0.17); set(p.fr, -0.18, 0.08, -0.14);
      set(p.hip, 0, 0.83 + Math.min(0, lift) * 0.35, -0.03 + 0.03 * s);
      p.chestPitch = 0.52 - rest * 0.45 - lift * 0.9;
      p.chestYaw = A.hammer ? 0 : -0.1 + 0.1 * s;
      p.headPitch = 0.1;
      handL(p, 0.22, 0.67 + lift, 0.44);
      if (A.hammer) {
        const up2 = Math.pow(Math.max(0, Math.sin(w * 0.5)), 0.5) * (1 - rest);
        A.up = up2;
        handR(p, -0.17, 0.72 + lift + up2 * 0.45, 0.42 - up2 * 0.14);
      } else handR(p, -0.13, 0.73 + lift, 0.33 + 0.16 * s);
      // the free hand comes up to wipe the brow, elbow low
      if (rest > 0) { lerp3(a, p.hl, set(b, 0.07, 1.42, 0.24), rest); handL(p, a[0], a[1], a[2]); set(p.epl, 0.6, -0.8, 0.1); }
      idle(A, t, p, 0.3);
    },
    props(A, t, S, pr) {
      if (!A.hasBench) { world(A, 0, 0, 0.6, a); pr.at('bench', a[0], a[1], a[2], A.yaw, 0, 0, 1); }
      if (A.hammer) {
        worldDir(A, 0.15, mix(-0.1, 0.9, A.up), mix(1, 0.2, A.up), d);
        add(b, S.gripR, d, 0.24);
        pr.stick(S.gripR, b, 0.016, 0x8a6238);
        pr.at('slab', b[0], b[1], b[2], A.yaw, Math.atan2(d[1], Math.hypot(d[0], d[2])) * -1, 0, 0.08, 0.14, 0.09, 0x6a4a30);
      } else {
        pr.at('saw', S.gripR[0], S.gripR[1], S.gripR[2], A.yaw - Math.PI / 2, 0, -0.26, 1);
        // sawdust falling from the cut
        for (let i = 0; i < 5; i++) {
          const q = frac(t * 1.7 + i * 0.2);
          world(A, -0.13 + Math.sin(i * 3) * 0.05 * q, 0.58 + (A.lift || 0) - q * q * (0.55 + (A.lift || 0)), 0.6 + Math.cos(i * 5) * 0.08 * q, b);
          if (A.rest < 0.2) pr.at('ball', b[0], b[1], b[2], 0, 0, 0, 0.008, 0.008, 0.008, 0xf4d8a4);
        }
      }
    },
  },

  // ------------------------------------------------------------ faith and music
  pray: {
    pose(A, t, p) {
      const T = 12 + A.phase * 4, u = frac(t / T + A.phase * 6.1);
      set(p.hip, 0, 0.9, 0);
      const bow = pulse(u, 0.1, 0.16, 0.19, 0.25) + pulse(u, 0.27, 0.33, 0.36, 0.42) + pulse(u, 0.84, 0.89, 0.93, 0.98);
      const clap = pulse(u, 0.44, 0.465, 0.475, 0.5) + pulse(u, 0.5, 0.525, 0.535, 0.56);
      const gassho = pulse(u, 0.42, 0.45, 0.8, 0.85);
      p.chestPitch = bow * 0.86 + gassho * 0.06;
      p.hip[2] -= bow * 0.1;
      p.headPitch = bow * 0.18 + gassho * 0.3 * smooth(0.56, 0.62, u);
      if (gassho > 0) {
        lerp3(a, p.hl, set(b, 0.022 + clap * 0.15, 0.06, 0.26), gassho); chestL(p, a[0], a[1], a[2]);
        lerp3(a, p.hr, set(b, -0.022 - clap * 0.15, 0.06, 0.26), gassho); chestR(p, a[0], a[1], a[2]);
        p.wl = p.wr = -0.95 * gassho;
        set(p.epl, 0.9, -0.6, -0.2); set(p.epr, -0.9, -0.6, -0.2);
      }
      idle(A, t, p, 0.35);
    },
  },

  chant: {
    pose(A, t, p) {
      set(p.hip, 0, 0.9, 0);
      const s = Math.sin(t * 1.25 + A.phase * 12);
      p.chestPitch = 0.12 + 0.09 * s; p.headPitch = 0.22 + 0.05 * s;
      chestL(p, 0.025, 0.06, 0.26); chestR(p, -0.025, 0.06, 0.26);
      p.wl = p.wr = -0.95;
      set(p.epl, 0.9, -0.6, -0.2); set(p.epr, -0.9, -0.6, -0.2);
    },
    props(A, t, S, pr) {
      lerp3(a, S.gripL, S.gripR, 0.5);
      for (let i = 0; i < 18; i++) {
        const an = (i / 18) * TAU + t * 0.25;
        worldDir(A, 1, 0, 0, b);
        const r = 0.085, x = Math.cos(an) * r * 0.55, y = Math.sin(an) * r;
        pr.at('ball', a[0] + b[0] * x, a[1] + y - 0.075, a[2] + b[2] * x, 0, 0, 0, 0.0095, 0.0095, 0.0095, 0x3a1c10);
      }
    },
  },

  drum: {
    pose(A, t, p) {
      const step = 60 / 89.5 / 2;
      const q = (t - 0.07) / step + A.drumShift;
      const P = A.phase > 0.66 ? [[0, 3, 4, 8, 11, 12], [2, 6, 10, 14, 15]] : [[0, 4, 6, 8, 12, 13, 14], [2, 7, 10, 15]];
      for (let i = 0; i < 2; i++) {
        let since = 99, until = 99, nextStep = 0;
        for (const n of P[i]) {
          const ds = ((q - n) % 16 + 16) % 16, du = ((n - q) % 16 + 16) % 16;
          if (ds < since) since = ds;
          if (du < until) { until = du; nextStep = n; }
        }
        const lift = Math.min(smooth(0, 0.75, since), smooth(0, 0.42, until));
        const high = lift * (nextStep === 0 || nextStep === 8 ? 1 : 0.68);
        const side = i ? 1 : -1;
        A.lifts[i] = high;
        lerp3(a, set(b, side * 0.17, 1.22, 0.24), set(c, side * 0.34, 1.68, 0.04), high);
        if (i) handL(p, a[0], a[1], a[2]); else handR(p, a[0], a[1], a[2]);
      }
      set(p.fl, 0.29, 0.08, 0.16); set(p.fr, -0.29, 0.08, -0.1);
      set(p.kpl, 0.6, 0, 1); set(p.kpr, -0.6, 0, 1);
      p.fyl = 0.45; p.fyr = -0.45;
      const hi = Math.max(A.lifts[0], A.lifts[1]);
      set(p.hip, 0.05 * (A.lifts[1] - A.lifts[0]), 0.8 + 0.035 * hi, -0.03);
      p.chestPitch = 0.14 - 0.14 * hi; p.chestYaw = 0.22 * (A.lifts[1] - A.lifts[0]);
      p.headPitch = 0.14 - 0.14 * hi; p.headYaw = -0.1 * (A.lifts[1] - A.lifts[0]);
      set(p.epl, 1, -0.2, -0.3); set(p.epr, -1, -0.2, -0.3);
    },
    props(A, t, S, pr) {
      const tilt = -0.52;
      if (A.hasDrum) world(A, 0, 1.15, 0.6, b);
      else {
        world(A, 0, 0.88, 0.66, a);
        pr.at('drumBody', a[0], a[1], a[2], A.yaw, tilt, 0, A.scale);
        pr.at('drumSkin', a[0], a[1], a[2], A.yaw, tilt, 0, A.scale);
        pr.at('drumStand', a[0], a[1], a[2], A.yaw, 0, 0, A.scale);
        world(A, 0, 0.88 + 0.306 * Math.cos(tilt), 0.66 + 0.306 * Math.sin(tilt), b);
      }
      for (let i = 0; i < 2; i++) {
        const grip = i ? S.gripL : S.gripR, side = i ? 1 : -1;
        worldDir(A, 1, 0, 0, d);
        add(c, b, d, side * 0.09);
        sub(e, c, grip); normalize(e);
        worldDir(A, side * 0.2, 0.9, -0.25, f);
        lerp3(e, e, f, A.lifts[i]); normalize(e);
        add(g, grip, e, 0.36);
        add(h, grip, e, -0.06);
        pr.stick(h, g, 0.018, 0xf0d8a8);
      }
      // the head of the drum shivers with each stroke
      const hit = 1 - Math.min(A.lifts[0], A.lifts[1]) * 4;
      if (hit > 0.2 && !A.hasDrum) pr.at('ripple', b[0], b[1] + 0.03, b[2], A.yaw, tilt, 0, 0.2 + (1 - hit) * 0.3, 1, 0.2 + (1 - hit) * 0.3, [0.16 * hit, 0.12 * hit, 0.08 * hit]);
    },
  },

  tea: {
    pose(A, t, p) {
      // elbows stay down when a bowl comes up to the mouth
      set(p.epl, 0.45, -0.9, -0.15); set(p.epr, -0.45, -0.9, -0.15);
      if (A.chair) {
        // on a bench or porch: the cup rests in the lap and comes up now and then
        seatSit(A, p);
        const u = frac(t / (9 + A.phase * 4) + A.teaPhase);
        const drink = pulse(u, 0.34, 0.45, 0.58, 0.69);
        lerp3(a, set(b, 0.045, 0.24, 0.24), set(c, 0.045, p.hip[1] + 0.63, 0.2), drink); handL(p, a[0], a[1], a[2]); handR(p, -a[0], a[1], a[2]);
        p.headPitch -= 0.14 * drink;
        p.headYaw += 0.55 * pulse(u, 0.72, 0.78, 0.9, 0.96) * (A.phase > 0.5 ? 1 : -1);
        p.fpl = 0.12 * Math.max(0, Math.sin(t * 1.3 + A.phase * 9));
        A.cycle = u; A.drink = drink; A.take = 1;
        idle(A, t, p, 0.6);
        return;
      }
      floorSit(A, p);
      const T = 15, u = frac(t / T + A.teaPhase);
      A.cycle = u;
      handL(p, 0.08, 0.33, 0.2); handR(p, -0.08, 0.33, 0.2);
      if (A.host) {
        const whisk = pulse(u, 0.02, 0.07, 0.3, 0.36), lift = pulse(u, 0.34, 0.42, 0.5, 0.56), give = pulse(u, 0.5, 0.57, 0.64, 0.7), bow = pulse(u, 0.68, 0.74, 0.8, 0.86);
        if (whisk > 0) {
          lerp3(a, p.hl, set(b, 0.1, 0.27, 0.4), whisk); handL(p, a[0], a[1], a[2]);
          lerp3(a, p.hr, set(b, -0.01 + 0.028 * Math.cos(t * 23), 0.38, 0.4 + 0.028 * Math.sin(t * 23)), whisk); handR(p, a[0], a[1], a[2]);
          p.chestPitch += 0.12 * whisk; p.headPitch += 0.3 * whisk;
        }
        if (lift > 0) { lerp3(a, p.hl, set(b, 0.06, 0.55, 0.32), lift); handL(p, a[0], a[1], a[2]); lerp3(a, p.hr, set(b, -0.06, 0.55, 0.32), lift); handR(p, a[0], a[1], a[2]); p.headPitch += 0.18 * lift; }
        if (give > 0) { lerp3(a, p.hl, set(b, 0.06, 0.38, 0.56), give); handL(p, a[0], a[1], a[2]); lerp3(a, p.hr, set(b, -0.06, 0.38, 0.56), give); handR(p, a[0], a[1], a[2]); p.chestPitch += 0.28 * give; }
        p.chestPitch += 0.5 * bow;
      } else {
        const bow = pulse(u, 0.55, 0.61, 0.66, 0.71), take = pulse(u, 0.66, 0.72, 0.74, 0.8), drink = pulse(u, 0.73, 0.81, 0.89, 0.96);
        p.chestPitch += 0.45 * bow + 0.3 * take;
        if (take > 0) { lerp3(a, p.hl, set(b, 0.055, 0.3, 0.46), take); handL(p, a[0], a[1], a[2]); lerp3(a, p.hr, set(b, -0.055, 0.3, 0.46), take); handR(p, a[0], a[1], a[2]); }
        if (drink > 0) { lerp3(a, p.hl, set(b, 0.045, 0.84, 0.2), drink); handL(p, a[0], a[1], a[2]); lerp3(a, p.hr, set(b, -0.045, 0.85, 0.2), drink); handR(p, a[0], a[1], a[2]); p.headPitch -= 0.14 * drink; }
        A.drink = drink; A.take = take;
      }
      idle(A, t, p, 0.4);
    },
    props(A, t, S, pr) {
      const u = A.cycle;
      if (A.host) {
        const holding = u > 0.34 && u < 0.66;
        if (holding) { lerp3(a, S.gripL, S.gripR, 0.5); pr.at('cup', a[0], a[1] - 0.02, a[2], u * 8, 0, 0, 1.7, 1.3, 1.7, 0x33211a); }
        else { world(A, 0.02, 0.05, 0.42, a); pr.at('cup', a[0], a[1], a[2], 0, 0, 0, 1.7, 1.3, 1.7, 0x33211a); }
        // bamboo whisk in the hand
        if (u < 0.34) { set(b, S.gripR[0], S.gripR[1] - 0.09, S.gripR[2]); pr.stick(b, S.gripR, 0.012, 0xc8a864); }
        world(A, 0.46, 0.07, 0.22, a);
        pr.at('kettle', a[0], a[1], a[2], A.yaw - 0.6);
        for (let i = 0; i < 4; i++) {
          const q = frac(t * 0.33 + i * 0.25);
          pr.at('ball', a[0] + 0.02 * Math.sin(t + i * 2), a[1] + 0.22 + q * 0.4, a[2], 0, 0, 0, 0.012 * (1 - q), 0.03 * (1 - q), 0.012 * (1 - q), 0xf4f0ea);
        }
        world(A, -0.42, 0.012, 0.2, a);
        pr.at('slab', a[0], a[1], a[2], A.yaw, 0, 0, 0.4, 0.02, 0.3, 0x2a1410);
        for (const x of [-0.1, 0.08]) { world(A, -0.42 + x, 0.025, 0.2, b); pr.at('cup', b[0], b[1], b[2], 0, 0, 0, 1.2, 1, 1.2, 0xe8e0d0); }
      } else if (A.drink > 0.05 || A.take > 0.5) {
        lerp3(a, S.gripL, S.gripR, 0.5);
        // pale porcelain sitting on top of the fingers, clear of the hands
        worldDir(A, 0, 0, 1, d);
        pr.at('cup', a[0] + d[0] * 0.03, a[1] + 0.012, a[2] + d[2] * 0.03, A.yaw, -0.5 * smooth(0.8, 1, A.drink), 0, 1.6, 1.4, 1.6, A.chair ? 0xece6d8 : 0x33211a);
      }
    },
  },

  kite: {
    pose(A, t, p) {
      set(p.fl, 0.15, 0.08, 0.14); set(p.fr, -0.14, 0.08, -0.12);
      const tug = Math.max(0, Math.sin(t * 1.7 + A.phase * 20)) ** 3;
      set(p.hip, 0.04 * Math.sin(t * 0.6 + A.phase * 9), 0.88, -0.05 - 0.05 * tug);
      p.chestPitch = -0.1 - 0.07 * tug;
      p.headPitch = -0.5 - 0.05 * Math.sin(t * 0.9); p.headYaw = 0.14 * Math.sin(t * 0.6 + A.phase * 7);
      handR(p, -0.08, 1.3 - 0.08 * tug, 0.27 - 0.1 * tug);
      handL(p, 0.07, 1.08, 0.24);
    },
    props(A, t, S, pr) {
      const k = A.kite;
      const sx = Math.sin(t * 0.55 + k.phase) * 2.2 + Math.sin(t * 1.4 + k.phase) * 0.45;
      const sy = Math.sin(t * 0.83 + k.phase * 2) * 1.0 + Math.sin(t * 2.1) * 0.2;
      set(a, A.x + k.wx * k.dist - k.wz * sx, A.y + k.h + sy, A.z + k.wz * k.dist + k.wx * sx);
      const yaw = Math.atan2(A.x - a[0], A.z - a[2]);
      pr.at('kite', a[0], a[1], a[2], yaw, -0.32, 0.18 * Math.sin(t * 1.4 + k.phase), k.size, k.size, k.size, k.color);
      // string: two sagging runs through the fists
      set(b, a[0], a[1] - 0.1 * k.size, a[2]);
      set(d, S.gripR[0], S.gripR[1], S.gripR[2]);
      for (let i = 1; i <= 10; i++) {
        const q = i / 10;
        lerp3(c, S.gripR, b, q); c[1] -= 1.3 * 4 * q * (1 - q);
        pr.stick(d, c, 0.0032, 0xcfc4b0);
        set(d, c[0], c[1], c[2]);
      }
      pr.stick(S.gripL, S.gripR, 0.02, 0x8a3018);
      // two paper tails from the bottom point: one long wave each, fanning apart down the wind
      for (const side of [-1, 1]) {
        set(d, a[0], a[1] - 0.52 * k.size, a[2]);
        for (let i = 1; i <= 16; i++) {
          const q = i / 16;
          const wave = Math.sin(t * 4.2 - i * 0.42 + side * 0.6 + k.phase) * 0.2 * q;
          const out = side * 0.42 * q * k.size + wave * 0.45, along = 2.7 * q, drop = 1.5 * q * (0.6 + 0.4 * q);
          set(c, a[0] + k.wx * along - k.wz * out, a[1] - 0.52 * k.size - drop + wave, a[2] + k.wz * along + k.wx * out);
          sub(e, c, d);
          const l = Math.hypot(e[0], e[1], e[2]);
          pr.at('tail', (c[0] + d[0]) / 2, (c[1] + d[1]) / 2, (c[2] + d[2]) / 2, Math.atan2(e[0], e[2]), -Math.asin(e[1] / l), side * 0.5 + Math.sin(t * 2.3 - i * 0.3) * 0.25, 0.085 * (1 - 0.45 * q), 1, l * 1.04, side < 0 ? 0xe8503c : 0xf3ead6);
          set(d, c[0], c[1], c[2]);
        }
      }
    },
  },

  // ------------------------------------------------------------ the festival
  bon: {
    pose(A, t, p) {
      const beat = (t + A.lag) / BEAT, u = ((beat % 8) + 8) % 8;
      let i = 1;
      while (i < BON.length - 1 && u > BON[i][0]) i++;
      const q = BON[i - 1], n = BON[i], k = ease(clamp((u - q[0]) / (n[0] - q[0])));
      chestL(p, mix(q[1], n[1], k), mix(q[2], n[2], k), mix(q[3], n[3], k));
      chestR(p, mix(q[4], n[4], k), mix(q[5], n[5], k), mix(q[6], n[6], k));
      set(p.epl, 0.9, -0.55, -0.15); set(p.epr, -0.9, -0.55, -0.15);
      const w = Math.PI * beat, b = frac(beat);
      set(p.hip, 0.035 * Math.sin(w / 2), 0.905 - 0.045 * Math.sin(Math.PI * b), 0);
      set(p.fl, 0.095, 0.08 + 0.085 * Math.max(0, Math.sin(w)), 0.15 * Math.cos(w));
      set(p.fr, -0.095, 0.08 + 0.085 * Math.max(0, -Math.sin(w)), -0.15 * Math.cos(w));
      p.fpl = 0.35 * Math.max(0, Math.sin(w)); p.fpr = 0.35 * Math.max(0, -Math.sin(w));
      p.chestRoll = 0.13 * Math.sin(w / 2);
      p.chestYaw = 0.24 * Math.sin(w / 4);
      p.chestPitch = 0.05 + A.stoop * 0.6;
      p.headRoll = 0.14 * Math.sin(w / 2 - 0.5);
      p.headYaw = 0.2 * Math.sin(w / 4 + 0.7);
      p.headPitch = -0.1 - A.stoop * 0.3;
      p.wl = p.wr = -0.45 * Math.sin(w);
    },
    props(A, t, S, pr) {
      if (A.fan) pr.at('fan', S.gripR[0], S.gripR[1], S.gripR[2], A.yaw + 0.4, -0.3, 0.5 * Math.sin((Math.PI * (t + A.lag)) / BEAT), 0.95, 0.95, 0.95, FANS[(A.id | 0) % 4]);
    },
  },

  cheer: {
    pose(A, t, p) {
      set(p.hip, 0, 0.9, 0);
      const beat = (t + A.lag) / BEAT;
      const u = frac(t / (7 + A.phase * 6) + A.phase * 9);
      const clap = A.clapper ? 1 - pulse(u, 0.62, 0.68, 0.9, 0.96) : pulse(u, 0.05, 0.1, 0.36, 0.42);
      const point = A.clapper ? 0 : pulse(u, 0.5, 0.57, 0.72, 0.8);
      const cheer = pulse(u, 0.82, 0.88, 0.93, 0.99) * (A.phase > 0.6 ? 1 : 0);
      chestL(p, 0.2, -0.24, 0.05); chestR(p, -0.2, -0.24, 0.05);
      if (A.fan) chestR(p, -0.14, 0.14 + 0.025 * Math.sin(t * 5 + A.phase * 9), 0.3);
      else if (clap > 0) {
        const gap = 0.015 + 0.11 * Math.abs(Math.sin(Math.PI * beat));
        lerp3(a, p.hl, set(b, gap, 0.17, 0.33), clap); chestL(p, a[0], a[1], a[2]);
        lerp3(a, p.hr, set(b, -gap, 0.17, 0.33), clap); chestR(p, a[0], a[1], a[2]);
      }
      if (point > 0) { lerp3(a, p.hr, set(b, -0.24, 0.46, 0.4), point); chestR(p, a[0], a[1], a[2]); }
      if (cheer > 0) {
        lerp3(a, p.hl, set(b, 0.34, 0.66, 0.14), cheer); chestL(p, a[0], a[1], a[2]);
        lerp3(a, p.hr, set(b, -0.34, 0.66, 0.14), cheer); chestR(p, a[0], a[1], a[2]);
      }
      p.hip[1] -= 0.018 * Math.abs(Math.sin(Math.PI * beat)) * (0.4 + clap);
      p.chestRoll += 0.05 * Math.sin((Math.PI * beat) / 2 + A.phase * 6);
      p.headPitch = -0.14;
      idle(A, t, p, 1.2);
    },
    props(A, t, S, pr) {
      if (A.fan) pr.at('fan', S.gripR[0], S.gripR[1], S.gripR[2], A.yaw + 0.9, -0.55, 0.35 + 0.3 * Math.sin(t * 5 + A.phase * 9), 0.95, 0.95, 0.95, FANS[(A.id | 0) % 4]);
    },
  },

  gaze: {
    pose(A, t, p) {
      set(p.hip, 0, 0.9, 0);
      const u = frac(t / (11 + A.phase * 7) + A.phase * 8);
      const look = pulse(u, 0.1, 0.2, 0.65, 0.78), point = A.pointer ? pulse(u, 0.25, 0.33, 0.5, 0.6) : 0;
      chestL(p, 0.04, -0.17, 0.19); chestR(p, -0.04, -0.17, 0.19);
      p.headPitch = -0.38 * look; p.chestPitch = -0.05 * look;
      if (point > 0) { lerp3(a, p.hr, set(b, -0.32, 0.45, 0.38), point); chestR(p, a[0], a[1], a[2]); }
      if (A.shade) handR(p, -0.1, 1.17, 0.24);
      idle(A, t, p, 1.2);
    },
    props(A, t, S, pr) { if (A.shade) parasolProps(A, S, pr, t); },
  },

  chat: {
    pose(A, t, p) {
      set(p.hip, 0, 0.9, 0);
      const u = frac(t / 7.5 + A.turn);
      const talk = pulse(u, 0.02, 0.1, 0.42, 0.52);
      chestL(p, 0.05, -0.19, 0.19); chestR(p, -0.05, -0.19, 0.19);
      if (talk > 0) {
        lerp3(a, p.hr, set(b, -0.2 + 0.07 * Math.sin(t * 3.3 + A.phase * 9), -0.02 + 0.07 * Math.sin(t * 4.6), 0.32), talk); chestR(p, a[0], a[1], a[2]);
        if (A.phase > 0.5) { lerp3(a, p.hl, set(b, 0.2 + 0.05 * Math.sin(t * 2.7), -0.08 + 0.05 * Math.sin(t * 3.9), 0.3), talk); chestL(p, a[0], a[1], a[2]); }
      }
      p.headPitch += 0.09 * Math.max(0, Math.sin(t * 5.2)) * (1 - talk) - 0.04 * talk;
      p.chestPitch += 0.12 * pulse(u, 0.62, 0.68, 0.74, 0.82);
      idle(A, t, p, 0.9);
      p.headYaw *= 0.4;
    },
  },
};
