// The four stunts that throw you off the track: robot vacuum, wrecking ball, bucket of marbles, falling books.
// What they do is decided in sim.js (vac, ball, pail, books); this only draws it. Models: tools/stunts.py.
import * as THREE from 'three';
import { toy, sticker, glowAt } from './toys.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z), smooth = (x) => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); }, mix = (a, b, k) => a + (b - a) * k;
const picture = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };

// the soft dark patch under something standing in the room's light
let patch;
function shade(w, d, dark = 0.75) {
  patch ||= picture(128, 128, (x) => { const g = x.createRadialGradient(64, 64, 18, 64, 64, 64); g.addColorStop(0, 'rgba(0,0,0,1)'); g.addColorStop(0.45, 'rgba(0,0,0,.62)'); g.addColorStop(0.75, 'rgba(0,0,0,.2)'); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128); });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: patch, color: '#0a0502', transparent: true, opacity: dark, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 })); m.renderOrder = 1; return m;
}

// a picture book cover: a toy car over a canyon at sunset
const cover = () => picture(512, 768, (x, w, h) => {
  const sky = x.createLinearGradient(0, 0, 0, h * 0.72); sky.addColorStop(0, '#12527a'); sky.addColorStop(0.45, '#e8884a'); sky.addColorStop(1, '#ffd58a'); x.fillStyle = sky; x.fillRect(0, 0, w, h);
  x.fillStyle = '#fff0c2'; x.beginPath(); x.arc(w * 0.66, h * 0.47, 74, 0, 7); x.fill(); x.fillStyle = '#c4603a'; x.beginPath(); x.moveTo(0, h * 0.60); for (const [a, b] of [[0.1, 0.52], [0.22, 0.52], [0.27, 0.6], [0.42, 0.61], [0.5, 0.55], [0.62, 0.55], [0.68, 0.62], [0.84, 0.6], [0.9, 0.5], [1, 0.5]]) x.lineTo(w * a, h * b); x.lineTo(w, h); x.lineTo(0, h); x.fill();
  x.fillStyle = '#7c2f2a'; x.beginPath(); x.moveTo(0, h * 0.70); x.lineTo(w * 0.30, h * 0.66); x.lineTo(w * 0.34, h); x.lineTo(0, h); x.fill(); x.beginPath(); x.moveTo(w, h * 0.76); x.lineTo(w * 0.72, h * 0.78); x.lineTo(w * 0.67, h); x.lineTo(w, h); x.fill();
  x.save(); x.translate(w * 0.47, h * 0.555); x.rotate(-0.17); x.fillStyle = '#d8261c'; x.beginPath(); x.moveTo(-92, 14); x.lineTo(-88, -12); x.quadraticCurveTo(-40, -20, -28, -42); x.quadraticCurveTo(8, -56, 36, -38); x.lineTo(54, -16); x.quadraticCurveTo(96, -10, 98, 14); x.closePath(); x.fill(); x.fillStyle = '#bfe4ee'; x.beginPath(); x.moveTo(-16, -18); x.quadraticCurveTo(-10, -40, 10, -40); x.lineTo(10, -18); x.fill(); x.beginPath(); x.moveTo(18, -18); x.lineTo(18, -40); x.quadraticCurveTo(32, -36, 42, -18); x.fill(); for (const a of [-54, 58]) { x.fillStyle = '#17181c'; x.beginPath(); x.arc(a, 15, 21, 0, 7); x.fill(); x.fillStyle = '#e6e2d6'; x.beginPath(); x.arc(a, 15, 9, 0, 7); x.fill(); } x.strokeStyle = 'rgba(255,255,255,.75)'; x.lineWidth = 5; for (const [a, b, c] of [[-120, -20, 46], [-132, 2, 60], [-118, 22, 40]]) { x.beginPath(); x.moveTo(a, b); x.lineTo(a - c, b); x.stroke(); } x.restore();
  x.textAlign = 'center'; x.lineJoin = 'round'; for (const [t, y, px] of [['THE', 92, 54], ['BIG JUMP', 190, 98]]) { x.font = `900 ${px}px 'Segoe UI Black', 'Arial Black', Impact, sans-serif`; x.strokeStyle = '#0e2c45'; x.lineWidth = 16; x.strokeText(t, w / 2, y); x.fillStyle = '#fff3d0'; x.fillText(t, w / 2, y); }
  x.fillStyle = '#fff3d0'; x.font = "700 30px Georgia, serif"; x.fillText('a story for small drivers', w / 2, h - 40); x.strokeStyle = 'rgba(255,243,208,.9)'; x.lineWidth = 5; x.strokeRect(18, 18, w - 36, h - 36);
  x.globalAlpha = 0.16; x.strokeStyle = '#fff'; for (let k = 0; k < 46; k++) { const a = Math.random() * w, b = Math.random() * h; x.lineWidth = Math.random() * 1.8; x.beginPath(); x.moveTo(a, b); x.lineTo(a + (Math.random() - 0.5) * 60, b + (Math.random() - 0.5) * 24); x.stroke(); } x.globalAlpha = 1;
});

export function stunts(tr, race) {
  const g = new THREE.Group(), T = race.T, lit = (s) => glowAt(s, new THREE.Color()), u = (g.userData = { tr });

  // ---- the vacuum. It drives on the floor (and the rug) and climbs over the track
  { const c = lit(T.vac.at), f = tr.frame(T.vac.at), body = new THREE.Group(), m = toy('vac', c), brush = toy('vac_brush', c), name = new THREE.Mesh(new THREE.PlaneGeometry(2.5, 0.62).rotateX(-Math.PI / 2).translate(0, 2.535, -1.15), sticker(picture(512, 128, (x, w, h) => { x.fillStyle = '#eceae4'; x.fillRect(0, 0, w, h); x.fillStyle = '#3a3f47'; x.font = "800 92px 'Segoe UI', system-ui, sans-serif"; x.textAlign = 'center'; x.textBaseline = 'middle'; x.letterSpacing = '10px'; x.fillText('crumbo', w / 2, h / 2 + 2); }), c, { roughness: 0.3 }));
    const lamp = new THREE.Mesh(new THREE.TorusGeometry(0.40, 0.045, 10, 40).rotateX(Math.PI / 2).translate(0, 2.61, -2.65), new THREE.MeshBasicMaterial({ color: '#ffffff' })); brush.position.set(3.15, 0.16, -3.05); body.add(m, brush, name, lamp);
    // the seams of its lid, as fine dark lines
    const seam = new THREE.MeshBasicMaterial({ color: '#3b3a37', transparent: true, opacity: 0.75, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }), half = Math.acos(2.95 / 3.72); for (const s of [new THREE.RingGeometry(3.695, 3.745, 120), new THREE.PlaneGeometry(2 * 3.72 * Math.sin(half), 0.05).translate(0, -2.95, 0)]) body.add(new THREE.Mesh(s.rotateX(-Math.PI / 2).translate(0, 2.524, 0), seam)); const dark = shade(12.5, 12.5, 0.85); u.vac = { body, brush, lamp, dark, f: { p: f.p.clone(), t: f.t.clone(), r: V(f.r.x, 0, f.r.z).normalize() } }; g.add(body, dark); }

  // ---- the crane and its ball
  { const c = lit(T.ball.at), f = tr.frame(T.ball.at), t = V(f.t.x, 0, f.t.z).normalize(), r = V(f.r.x, 0, f.r.z).normalize(), hook = f.p.clone().setY(f.p.y + T.ball.high), reach = 11.8, way = r.clone().multiplyScalar(0.80).addScaledVector(t, 0.60), m = toy('crane', c); // it stands on the room's side of the track, a little further on, and its arm comes back over it
    m.position.set(hook.x + way.x * reach, 0, hook.z + way.z * reach); m.rotation.y = Math.atan2(way.x, way.z); const foot = shade(11, 11, 0.8); foot.position.set(m.position.x, 0.03, m.position.z);
    const swing = new THREE.Group(), ball = toy('ball', c), L = T.ball.rope, steel = new THREE.MeshStandardMaterial({ color: '#3b3d41', roughness: 0.5, metalness: 0.7 }), rope = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, L - 2.55, 8).translate(0, -(L - 2.55) / 2, 0), steel); rope.castShadow = true; ball.position.y = -L; swing.add(ball, rope); swing.position.copy(hook);
    const spot = shade(6, 6, 0.6); u.ball = { swing, spot, r, t, p: f.p.clone(), u: f.u.clone(), base: Math.atan2(t.x, t.z) }; g.add(m, foot, swing, spot); }

  // ---- the bucket on its stand, outside the bend
  { const c = lit(T.pail.at), f = tr.frame(T.pail.at), out = V(-f.r.x, 0, -f.r.z).normalize(), at = f.p.clone().addScaledVector(out, 6.9).setY(0), stand = toy('pail_stand', c), hang = new THREE.Group(), fill = toy('pail_fill', c), q = new THREE.Group(); // x towards the track
    hang.add(toy('pail', c), fill); hang.position.y = 9; q.add(stand, hang); for (const a of [-1, 1]) for (const b of [-1, 1]) { const s = shade(4, 4, 0.75); s.position.set(a * 1.95, 0.03, b * 3); q.add(s); } q.position.copy(at); q.rotation.y = Math.atan2(out.z, -out.x); g.add(q); u.pail = { hang, fill }; }

  // ---- the books: where each lies on the pile, and where it ends up
  { const K = T.book, c = lit(K.at), f = tr.frame((K.at + K.end) / 2), top = 42.3, slope = Math.atan(K.high / (K.end - K.at)), E = (x, y, z) => new THREE.Quaternion().setFromEuler(new THREE.Euler(x, y, z, 'YXZ')), y0 = f.p.y;
    // the ramp's upper face passes through the track at K.at and stands K.high above it at K.end. Its length runs along x here
    const L = 11.8, mid = L / 2, endX = f.p.x + (K.end - K.at) / 2, ramp = new THREE.Group(), art = new THREE.Mesh(new THREE.PlaneGeometry(7.2, 11.1).rotateX(-Math.PI / 2).translate(0.28, 0.315, 0), sticker(cover(), c, { roughness: 0.4 })); ramp.add(toy('book_ramp', c), art); art.receiveShadow = true;
    const centre = V(endX - Math.cos(slope) * mid, y0 + K.high - Math.sin(slope) * mid, f.p.z).add(V(Math.sin(slope) * 0.31, -Math.cos(slope) * 0.31, 0));
    const turned = (yaw, pitch) => new THREE.Quaternion().setFromAxisAngle(V(0, 0, 1), pitch).multiply(new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), yaw)); // the book's far end (-z) points along the track (+x)
    u.books = [
      { o: ramp, a: V(-60.4, top + 0.33, -93.0), qa: turned(-Math.PI / 2 + 0.06, 0), b: centre, qb: turned(-Math.PI / 2, slope), late: 0, wobble: 0.9, turns: 0 },
      { o: toy('book_prop', c), a: V(-59.0, top + 1.30, -92.7), qa: E(0, 0.12, 0), b: V(endX + 0.15, y0 + 0.66, f.p.z + 0.1), qb: E(0, Math.PI / 2 + 0.02, 0), late: -0.12, wobble: -1.1, turns: 0 },
      { o: toy('book_loose', c), a: V(-61.2, top + 2.48, -93.4), qa: E(0, -0.35, 0), b: V(-55.5, 29.5 + 0.54, -71.6), qb: E(0, 0.5, 0), late: 0.06, wobble: 0, turns: 1 },
    ];
    for (const b of u.books) g.add(b.o); }
  return g;
}

const q1 = new THREE.Quaternion(), X = V(1, 0, 0), UP = V(0, 1, 0), green = new THREE.Color('#35ff8a').multiplyScalar(2.2), red = new THREE.Color('#ff2a1a').multiplyScalar(3);
export function moveStunts(g, race, dt) {
  const u = g.userData, T = race.T, t = race.t;
  { const v = race.vac(t), k = u.vac, f = k.f, half = 4.28, floor = (d) => (d > 3 ? 0.3 : 0), over = (d) => mix(floor(d), 1.46, smooth((half + 0.9 - Math.abs(d)) / 1.5)); // the height of what one axle stands on
    const turn = v.turn, way = v.way, face = Math.atan2(-way * f.r.x, -way * f.r.z) + smooth(turn) * Math.PI, hf = over(v.d + way * 3.2), hb = over(v.d - way * 2.4), tip = Math.atan2(hf - hb, 5.6), shake = v.on ? Math.sin(t * 57) * 0.008 : 0;
    k.body.position.copy(f.p).addScaledVector(f.r, v.d).setY((hf * 2.4 + hb * 3.2) / 5.6 + shake); k.body.rotation.set(tip * Math.cos(smooth(turn) * Math.PI), face, 0, 'YXZ'); k.brush.rotation.y -= 16 * dt; k.lamp.material.color.copy(Math.abs(v.d) < 9.5 ? red : green).multiplyScalar(0.55 + 0.45 * Math.sin(t * 12));
    k.dark.position.copy(k.body.position).setY(floor(v.d) + 0.03); k.dark.material.opacity = 0.85 * (1 - 0.7 * smooth((9 - Math.abs(v.d)) / 4)); }
  { const b = race.ball(t), k = u.ball; k.swing.quaternion.setFromAxisAngle(k.t, 0).multiply(q1.setFromAxisAngle(UP, k.base)); k.swing.quaternion.premultiply(q1.setFromAxisAngle(k.t, ballSign(k) * b.a)); // round the way the track runs
    k.spot.position.copy(k.p).addScaledVector(k.r, b.d).addScaledVector(k.u, 0.05); k.spot.quaternion.setFromUnitVectors(UP, k.u); k.spot.material.opacity = Math.abs(b.d) < 3.6 ? 0.6 * smooth((3.6 - Math.abs(b.d)) / 1.2) : 0; }
  { const p = race.pail(t), k = u.pail, a = p.st === 'rest' ? 0.03 * Math.sin(t * 2.2) : p.st === 'tip' ? 0.5 * p.k * p.k : p.st === 'pour' ? 0.5 + 1.75 * smooth(p.k * 1.5) : p.st === 'hold' ? 2.25 + 0.09 * Math.sin(p.k * 14) * (1 - p.k) : 2.25 * (1 - smooth(p.k)); k.hang.rotation.z = -a;
    const full = p.st === 'rest' ? smooth(p.k * 2.2) : p.st === 'tip' ? 1 : p.st === 'pour' ? 1 - smooth(p.k * 1.6) : 0; k.fill.visible = full > 0.02; k.fill.position.y = -2.0 * (1 - full); const s = 1 - 0.2 * (1 - full); k.fill.scale.set(s, 1, s); }
  const since = race.fell < 0 ? -1 : t - race.fell, F = T.book.fall;
  for (const b of u.books) {
    const x = since < 0 ? 0 : Math.max(0, Math.min(1, (since - Math.max(0, b.late)) / (F - Math.abs(b.late)))), out = smooth(x * 1.15), o = b.o; // slides over the edge of the pile, then drops
    o.position.lerpVectors(b.a, b.b, out); const drop = smooth((x - 0.18) / 0.82) ** 1.6; o.position.y = mix(b.a.y, b.b.y, drop) + Math.sin(Math.min(1, x * 2) * Math.PI) * 0.7; o.quaternion.copy(b.qa).slerp(b.qb, smooth(x)); o.quaternion.premultiply(q1.setFromAxisAngle(X, Math.sin(x * Math.PI) * b.wobble + 2 * Math.PI * b.turns * smooth(x)));
    const after = since < 0 ? 0 : since - F; if (x === 1 && after >= 0 && after < 0.4) o.position.y += Math.abs(Math.sin(after * 16)) * 0.5 * (1 - after / 0.4) ** 2;
  }
}
// which way a positive angle swings, so that it agrees with the race: positive is to the right of the track
const ballSign = (k) => { if (k.sign === undefined) { const d = V(0, -1, 0).applyAxisAngle(k.t, 0.5); k.sign = d.dot(k.r) > 0 ? 1 : -1; } return k.sign; };
