// A hand for water to fill, measured in its own length: wrist at the origin, first axis along the fingers, second towards
// the thumb, third out of the palm. Bone lengths, joint places and breadths are those of a real adult hand.
import { Vector3 as V3, Quaternion as Q, Matrix4 } from 'three/webgpu';
const lerp = (a, b, t) => a + (b - a) * t, ease = (x, a = 0, b = 1) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
// knuckle, the three bones, radius at each joint and at the tip, how far the finger fans out, how willingly it curls
const FINGERS = [
  { at: [.515, .142, .000], bone: [.217, .122, .106], r: [.0520, .0475, .0410, .0345], fan: .15, curl: .80 },
  { at: [.503, .040, -.012], bone: [.244, .144, .116], r: [.0530, .0485, .0420, .0350], fan: .02, curl: .98 },
  { at: [.468, -.060, -.008], bone: [.226, .140, .115], r: [.0500, .0460, .0400, .0335], fan: -.11, curl: 1.10 },
  { at: [.428, -.150, .008], bone: [.179, .099, .106], r: [.0440, .0395, .0345, .0290], fan: -.29, curl: 1.04 },
];
const OPEN = [[.76, .58, .28], [.84, .46, .28], [.92, .30, .24]], SHUT = [[.60, .30, .74], [.80, -.36, .48], [.56, -.82, .06]], THUMB = [.252, .173, .134];

/** Sculpt a hand into L. w: wrist, el: elbow, f: along the fingers, n: out of the palm, thumb: towards the thumb (all unit length),
 *  H: length of the hand, curl 0 (open) .. 1.25 (fist), spread 0..1.2. Returns places other things hold on to. */
export function hand(L, { w, el, f, n, thumb, H, curl, spread, t = 0, phase = 0, A = 1, elbow, arm }) {
  const P = (x, y, z) => w.clone().addScaledVector(f, x * H).addScaledVector(thumb, y * H).addScaledVector(n, z * H), D = (a) => new V3().addScaledVector(f, a[0]).addScaledVector(thumb, a[1]).addScaledVector(n, a[2]).normalize(), R = r => r * H * A;
  const c = Math.max(0, curl), fist = ease(c, .55, 1.2), way = w.clone().sub(el), up = s => el.clone().addScaledVector(way, s);
  // forearm: full below the elbow, then two bones side by side into a wrist that is wider than it is thick
  L.cone(el, elbow * .97, up(.27), arm * .97, elbow * .30); L.cone(up(.27), arm * .97, up(.64).addScaledVector(thumb, .016 * H), R(.120), -arm * .5);
  for (const s of [1, -1]) L.cone(up(.50).addScaledVector(thumb, s * .030 * H), R(.106), P(.10, s * .050, .002), R(.080), R(.09));
  // the palm: four long bones that fan out from the wrist, the ball of the thumb, the heel, the pads under the fingers, the webs
  FINGERS.forEach(({ at: [x, y, z], r }, i) => L.cone(P(.035, [.058, .022, -.020, -.054][i], .002), R(.054), P(x - .012, y, z + .004), R(r[0] * 1.10), R(.062)));
  const m = OPEN.map((o, i) => D(o.map((v, k) => lerp(v, SHUT[i][k], ease(c, .15, 1.2)) + (k === 1 ? (i === 0 ? .10 : .05) * (spread - .5) : 0)))), j0 = P(.095, .105, .040), j1 = j0.clone().addScaledVector(m[0], THUMB[0] * H), j2 = j1.clone().addScaledVector(m[1], THUMB[1] * H), j3 = j2.clone().addScaledVector(m[2], THUMB[2] * H), on = s => j0.clone().lerp(j1, s);
  L.cone(P(.085, .070, .038), R(.086), on(.62).addScaledVector(n, .006 * H).addScaledVector(thumb, -.016 * H), R(.078), R(.06)); L.cone(on(.45), R(.074), j1, R(.0585), R(.05));
  L.cone(on(.78).addScaledVector(thumb, -.030 * H), R(.044), P(.40, .118, .018), R(.044), R(.075)); L.cone(P(.085, -.074, .030), R(.066), P(.330, -.122, .022), R(.052), R(.085)); L.cone(P(.470, .108, .020), R(.040), P(.395, -.108, .026), R(.040), R(.070));
  // fingers: each joint bends towards the palm, the outer ones a little more, as they do at rest
  const tips = [], fat = 1 + .10 * fist; if (fist > .05) L.cone(P(.462, .118, .140), R(.076 * fist), P(.400, -.126, .130), R(.064 * fist), R(.04));
  FINGERS.forEach(({ at, bone, r, fan, curl: k }, i) => { const own = c * lerp(k, 1, fist), a = fan * (.40 + .85 * spread) * (1 - .8 * fist), d0 = f.clone().multiplyScalar(Math.cos(a)).addScaledVector(thumb, Math.sin(a)), live = .035 * Math.sin(t * .8 + i * .7 + phase) * (1 - fist); let p = P(...at), b = 1.24 * own - .04 + live;
    for (let q = 0; q < 3; q++) { const e = p.clone().addScaledVector(d0, Math.cos(b) * bone[q] * H).addScaledVector(n, Math.sin(b) * bone[q] * H); L.cone(p, R(r[q] * fat), e, R(r[q + 1] * fat), R(q === 0 ? .034 : -.045)); p = e; b += q === 0 ? own * (1.05 + .42 * fist) + .09 + live : own * (.46 + .44 * fist) + .04; } tips.push(p); });
  L.cone(j1, R(.0570), j2, R(.0510), R(-.045)); L.cone(j2, R(.0510), j3, R(.0415), R(-.045)); tips.push(j3);
  return { palm: P(.40, 0, .10), tips, mid: P(.46, .06, .05), P };
}

/** WGSL: a tear, from its bead to the end of its trail: the way its skin faces, and the distance to it. */
export const TEAR = /* wgsl */`
fn tearAt(x: vec3f) -> vec4f { let e = U.tail.xyz - U.tear.xyz; let p = x - U.tear.xyz; let h = sat(dot(p, e) / max(dot(e, e), 1e-4)); let c = p - e * h; let l = length(c); let u = 1. - h; return vec4f(c / max(l, 1e-4), l - mix(U.tail.w, U.tear.w, u * u)); }
`;
/** WGSL: distance to the skin of a hand and the way that skin faces. h: first shape, end, padding of the shapes, weight. Needs `prims`. */
export const HAND = /* wgsl */`
fn handAt(h: vec4f, x: vec3f) -> vec4f { var r = vec4f(0., 1., 0., 1e3);
  for (var i = u32(h.x); i < u32(h.y); i++) { let P = prims[i]; let ba = P.b.xyz - P.a.xyz; let p = x - P.a.xyz; let c = p - ba * sat(dot(p, ba) / max(dot(ba, ba), 1e-4)); let l = length(c); let s = vec4f(c / max(l, 1e-4), l - mix(P.a.w, P.b.w, sat(dot(p, ba) / max(dot(ba, ba), 1e-4)))); let k = max(abs(P.va.w), 1e-3); let m = clamp(.5 + .5 * (r.w - s.w) / k, 0., 1.); r = vec4f(mix(r.xyz, s.xyz, m), select(mix(r.w, s.w, m) - k * m * (1. - m), min(r.w, s.w), P.va.w < 0.)); }
  return vec4f(r.xyz, r.w + h.z); }
`;
