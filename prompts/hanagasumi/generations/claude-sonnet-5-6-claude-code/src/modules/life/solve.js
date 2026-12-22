// Turns a pose (hip, spine, head angles and hand/foot targets) into bone matrices. Two-bone IK for limbs.
import { J, P, C, H, UL, FL, HL, UR, FR, HR, TL, SL, FtL, TR, SR, FtR, SvL, SvR, BONES, UPPER_ARM, FORE_ARM, THIGH, SHIN } from './human.js';
import { mat, mul, trs, basis, apply, applyDir, normalize, cross, set3, smooth } from './math.js';

/** A pose in figure space (origin on the ground between the feet, +Z forward, +X the figure's left). */
export function makePose() {
  const v = () => [0, 0, 0];
  return { hip: v(), hipYaw: 0, hipPitch: 0, hipRoll: 0, chestYaw: 0, chestPitch: 0, chestRoll: 0, headYaw: 0, headPitch: 0, headRoll: 0,
    hl: v(), hr: v(), hlc: true, hrc: true, wl: 0, wr: 0, fl: v(), fr: v(), fpl: 0, fpr: 0, fyl: 0, fyr: 0, kpl: v(), kpr: v(), epl: v(), epr: v() };
}

export function resetPose(p) {
  set3(p.hip, 0, 0.92, 0);
  p.hipYaw = p.hipPitch = p.hipRoll = p.chestYaw = p.chestPitch = p.chestRoll = p.headYaw = p.headPitch = p.headRoll = 0;
  set3(p.hl, 0.218, -0.27, 0.035); set3(p.hr, -0.218, -0.27, 0.035); p.hlc = p.hrc = true;
  p.wl = p.wr = 0;
  set3(p.fl, 0.098, 0.08, 0.02); set3(p.fr, -0.098, 0.08, -0.01);
  p.fpl = p.fpr = 0; p.fyl = 0.09; p.fyr = -0.09;
  set3(p.kpl, 0.08, 0, 1); set3(p.kpr, -0.08, 0, 1);
  set3(p.epl, 0.55, -0.25, -0.8); set3(p.epr, -0.55, -0.25, -0.8);
  return p;
}

const PEL = mat(), CHEST = mat(), HEAD = mat(), T = mat(), L = mat(), W = mat();
const BONE_M = Array.from({ length: BONES }, mat);
/** The last solve's bone matrices in figure space (the close-up hero dresses herself on these). */
export const bones = BONE_M;
const s = [0, 0, 0], t = [0, 0, 0], pole = [0, 0, 0], dir = [0, 0, 0], perp = [0, 0, 0], N = [0, 0, 0];
const X = [0, 0, 0], Y = [0, 0, 0], Z = [0, 0, 0], K = [0, 0, 0], END = [0, 0, 0], tmp = [0, 0, 0];

/** Analytic two-bone IK from S to target T0; writes the two bone matrices and returns the clamped end in END. */
function limb(S, T0, l1, l2, P0, leg, m1, m2) {
  dir[0] = T0[0] - S[0]; dir[1] = T0[1] - S[1]; dir[2] = T0[2] - S[2];
  let d = Math.hypot(dir[0], dir[1], dir[2]) || 1e-6;
  dir[0] /= d; dir[1] /= d; dir[2] /= d;
  d = Math.min(Math.max(d, Math.abs(l1 - l2) + 0.03), (l1 + l2) * 0.9995);
  END[0] = S[0] + dir[0] * d; END[1] = S[1] + dir[1] * d; END[2] = S[2] + dir[2] * d;
  const a = (l1 * l1 - l2 * l2 + d * d) / (2 * d);
  let h = Math.sqrt(Math.max(0, l1 * l1 - a * a));
  // a nearly straight leg would still show a half squat through a long kimono
  if (leg) h *= 1 - 0.6 * smooth(0.7, 0.79, d);
  const k = P0[0] * dir[0] + P0[1] * dir[1] + P0[2] * dir[2];
  set3(perp, P0[0] - dir[0] * k, P0[1] - dir[1] * k, P0[2] - dir[2] * k);
  if (Math.hypot(perp[0], perp[1], perp[2]) < 1e-5) set3(perp, -dir[1], dir[0], 0.001);
  normalize(perp);
  set3(K, S[0] + dir[0] * a + perp[0] * h, S[1] + dir[1] * a + perp[1] * h, S[2] + dir[2] * a + perp[2] * h);
  if (leg) cross(perp, dir, N); else cross(dir, perp, N);
  normalize(N);
  set3(Y, (S[0] - K[0]) / l1, (S[1] - K[1]) / l1, (S[2] - K[2]) / l1);
  normalize(Y);
  cross(N, Y, Z);
  basis(m1, N, Y, Z, S);
  set3(Y, (K[0] - END[0]) / l2, (K[1] - END[1]) / l2, (K[2] - END[2]) / l2);
  normalize(Y);
  cross(N, Y, Z);
  basis(m2, N, Y, Z, K);
}

/** Results of the last solve, in world space: wrists, grips (just inside the fist), head, and the matrices. */
export const solved = {
  wristL: [0, 0, 0], wristR: [0, 0, 0], gripL: [0, 0, 0], gripR: [0, 0, 0], head: [0, 0, 0], chest: mat(), headM: mat(), handL: mat(), handR: mat(),
};

const SH = [[0, 0, 0], [0, 0, 0]], HIP = [[0, 0, 0], [0, 0, 0]];
const HANG = [[0, 0, 0], [0, 0, 0]], SWAY = mat(), ZERO = [0, 0, 0];

export function solveHuman(A, p, rig) {
  trs(PEL, p.hip[0], p.hip[1], p.hip[2], p.hipYaw, p.hipPitch, p.hipRoll);
  trs(T, 0, 0.2, 0, p.chestYaw, p.chestPitch, p.chestRoll);
  mul(PEL, T, CHEST);
  const hs = A.headScale;
  trs(T, 0, 0.31, 0, p.headYaw, p.headPitch, p.headRoll, hs);
  mul(CHEST, T, HEAD);
  BONE_M[P].set(PEL); BONE_M[C].set(CHEST); BONE_M[H].set(HEAD);

  // arms
  for (let i = 0; i < 2; i++) {
    const side = i ? -1 : 1;
    apply(CHEST, side * 0.19, 0.245, 0, SH[i]);
    const target = i ? p.hr : p.hl;
    if (i ? p.hrc : p.hlc) apply(CHEST, target[0], target[1], target[2], t); else set3(t, target[0], target[1], target[2]);
    const ep = i ? p.epr : p.epl;
    applyDir(CHEST, ep[0], ep[1], ep[2], pole);
    const up = BONE_M[i ? UR : UL], fore = BONE_M[i ? FR : FL], hand = BONE_M[i ? HR : HL];
    limb(SH[i], t, UPPER_ARM, FORE_ARM, pole, false, up, fore);
    // hand: the forearm frame, bent at the wrist, at the wrist position
    trs(T, 0, -FORE_ARM, 0, 0, i ? p.wr : p.wl, 0);
    mul(fore, T, hand);
    // sleeve pouch: falls with gravity, square to the forearm; trails behind when the arm is upright
    const ax = -fore[1], ay = -fore[5], az = -fore[9];
    const al = Math.hypot(ax, ay, az) || 1;
    const g = -ay / al;                       // gravity . arm direction
    const up2 = g * g, back = 0.8 * up2;
    set3(Z, -g * ax / al - CHEST[2] * back, -1 - g * ay / al - 0.25 * up2, -g * az / al - CHEST[10] * back);
    normalize(Z);
    const len = 1 - 0.3 * up2;
    set3(HANG[i], Z[0] * len, Z[1] * len, Z[2] * len);
  }

  // legs
  for (let i = 0; i < 2; i++) {
    const side = i ? -1 : 1;
    apply(PEL, side * 0.09, -0.02, 0, HIP[i]);
    const target = i ? p.fr : p.fl;
    set3(t, target[0], target[1], target[2]);
    const kp = i ? p.kpr : p.kpl;
    const cy = Math.cos(p.hipYaw), sy = Math.sin(p.hipYaw);
    set3(pole, kp[0] * cy + kp[2] * sy, kp[1], -kp[0] * sy + kp[2] * cy);
    limb(HIP[i], t, THIGH, SHIN, pole, true, BONE_M[i ? TR : TL], BONE_M[i ? SR : SL]);
    trs(BONE_M[i ? FtR : FtL], END[0], END[1], END[2], i ? p.fyr : p.fyl, i ? p.fpr : p.fpl, 0);
  }

  const R = A.R;
  // hems and sleeve pouches drape on whatever the figure stands or sits on
  rig.floor(A.id, R[7] - (A.seated || A.chair ? A.drop * A.scale + 0.02 : A.mover ? 0.06 : -0.006));
  for (let i = 0; i < 2; i++) {
    applyDir(R, HANG[i][0], HANG[i][1], HANG[i][2], tmp);
    SWAY[3] = tmp[0]; SWAY[7] = tmp[1]; SWAY[11] = tmp[2];
    rig.writeBone(A.id, i ? SvR : SvL, SWAY, ZERO);
  }
  for (let b = 0; b < SvL; b++) {
    mul(R, BONE_M[b], W);
    rig.writeBone(A.id, b, W, J[b]);
    if (b === HL) { solved.handL.set(W); apply(W, 0, 0, 0, solved.wristL); apply(W, 0, -0.045, 0.012, solved.gripL); }
    else if (b === HR) { solved.handR.set(W); apply(W, 0, 0, 0, solved.wristR); apply(W, 0, -0.045, 0.012, solved.gripR); }
    else if (b === H) { solved.headM.set(W); apply(W, 0, 0.15, 0, solved.head); }
    else if (b === C) solved.chest.set(W);
  }
  return solved;
}
