// What moves or stands on the track: boosters, shark, cat, start gate. The room and the track themselves are in room.js.
import * as THREE from 'three';
import { HALF } from './track.js';
import { toy, furry, catEye, sticker, glowAt, furTime, toys } from './toys.js';

function canvas(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
// fixes an object to the track at s
const at = (o, tr, s, up = 0) => { const f = tr.frame(s); o.matrixAutoUpdate = false; o.matrix.makeBasis(f.r, f.u, f.t.clone().negate()).setPosition(f.p.clone().addScaledVector(f.u, up)); o.matrixWorldNeedsUpdate = true; return o; };
const worn = (x, w, h, n, a) => { x.globalAlpha = a; x.strokeStyle = '#fff'; for (let k = 0; k < n; k++) { const X = Math.random() * w, Y = Math.random() * h; x.lineWidth = Math.random() * 1.6; x.beginPath(); x.moveTo(X, Y); x.lineTo(X + (Math.random() - 0.5) * 10, Y + Math.random() * h * 0.3); x.stroke(); } x.globalAlpha = 1; };
const HEAVY = "900 %px 'Segoe UI Black', 'Arial Black', Impact, sans-serif";
// the same flat piece several times, each turned its own way, as one mesh
const turned = (g, ...turns) => { const o = new THREE.BufferGeometry(), n = g.attributes.position.count, parts = turns.map((m) => g.clone().applyMatrix4(m)); for (const k of ['position', 'normal', 'uv']) { const s = g.attributes[k].itemSize, A = new Float32Array(n * s * parts.length); parts.forEach((p, i) => A.set(p.attributes[k].array, i * n * s)); o.setAttribute(k, new THREE.BufferAttribute(A, s)); } o.setIndex(parts.flatMap((_, i) => [...g.index.array].map((v) => v + i * n))); return o; };
const ry = (a) => new THREE.Matrix4().makeRotationY(a), rx = (a) => new THREE.Matrix4().makeRotationX(a), both = (g) => turned(g, ry(0), ry(Math.PI));
// heavy lettering with a coloured drop behind it, as on the sticker sheet of a track set
const heavy = (x, text, cx, cy, px, fill, drop, off, edge) => { x.font = HEAVY.replace('%', px); x.textAlign = 'center'; x.textBaseline = 'alphabetic'; const m = x.measureText(text), y = cy + (m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2; x.lineJoin = 'round'; x.fillStyle = x.strokeStyle = drop; x.lineWidth = edge * 2; for (let k = off; k >= 0; k--) { x.strokeText(text, cx + k, y + k); } x.fillStyle = fill; x.fillText(text, cx, y); };
// the question marks on a pickup: six square stickers
export function boxSticker() {
  const map = canvas(256, 256, (x, w, h) => { const g = x.createRadialGradient(w * 0.5, h * 0.42, 10, w * 0.5, h * 0.5, w * 0.72); g.addColorStop(0, '#8a3be0'); g.addColorStop(1, '#3d1391'); x.fillStyle = g; x.fillRect(0, 0, w, h); x.strokeStyle = 'rgba(255,255,255,.16)'; x.lineWidth = 9; for (let k = 0; k < 12; k++) { const a = (k / 12) * Math.PI * 2; x.beginPath(); x.moveTo(w / 2 + Math.cos(a) * 92, h / 2 + Math.sin(a) * 92); x.lineTo(w / 2 + Math.cos(a) * 190, h / 2 + Math.sin(a) * 190); x.stroke(); } heavy(x, '?', w / 2 - 4, h / 2 - 3, 205, '#fffaf0', '#f29a12', 8, 5); });
  const face = new THREE.PlaneGeometry(0.80, 0.80).translate(0, 0, 0.529); return [turned(face, ry(0), ry(Math.PI / 2), ry(Math.PI), ry(-Math.PI / 2), rx(Math.PI / 2), rx(-Math.PI / 2)), sticker(map, new THREE.Color(1, 1, 1), { roughness: 0.34 })];
}
const K = 1.18; // the size of the cat's head, as in tools/props.py

export function hazards(tr, race) {
  const g = new THREE.Group(), ud = (g.userData = { boosters: [], chew: 0 }), lit = (s) => glowAt(s, new THREE.Color());
  // arrows on a printed sticker, worn by wheels
  const arrows = canvas(256, 512, (x, w, h) => { x.fillStyle = '#17191d'; x.fillRect(0, 0, w, h); x.fillStyle = '#f2b40f'; for (let k = 0; k < 4; k++) { const y = 20 + k * 124; x.beginPath(); x.moveTo(14, y + 100); x.lineTo(w / 2, y + 22); x.lineTo(w - 14, y + 100); x.lineTo(w - 14, y + 56); x.lineTo(w / 2, y - 18); x.lineTo(14, y + 56); x.closePath(); x.fill(); } worn(x, w, h, 90, 0.10); });
  // the name across a booster's arch, bent to follow it
  const boost = canvas(1536, 180, (x, w, h) => {
    x.fillStyle = '#0c2a80'; x.fillRect(0, 0, w, h); for (const s of [-1, 1]) for (let k = 0; k < 7; k++) { const X = w / 2 + s * (330 + k * 62), c = ['#ffd21a', '#ffbf14', '#ff9f10', '#ff7d0c', '#f25a0a', '#d23c0c', '#9c2a1c'][k]; x.fillStyle = c; x.beginPath(); x.moveTo(X, h * 0.12); x.lineTo(X + s * 34, h * 0.12); x.lineTo(X + s * 78, h / 2); x.lineTo(X + s * 34, h * 0.88); x.lineTo(X, h * 0.88); x.lineTo(X + s * 44, h / 2); x.closePath(); x.fill(); }
    x.save(); x.transform(1, 0, -0.16, 1, 14, 0); heavy(x, 'BOOST', w / 2, h / 2 - 3, 168, '#ffffff', '#ff6a0a', 7, 4); x.restore(); x.strokeStyle = '#f4f1e8'; x.lineWidth = 7; x.strokeRect(5, 5, w - 10, h - 10); worn(x, w, h, 26, 0.10);
  });
  const band = new THREE.PlaneGeometry(13.1, 1.66, 28, 1), bp = band.attributes.position; for (let i = 0; i < bp.count; i++) bp.setY(i, bp.getY(i) + 7.05 + 0.55 * (1 - (bp.getX(i) / 8) ** 2)); const bands = both(band.translate(0, 0, 0.64));
  for (const p of race.pads) {
    const w = p.wheels ? HALF * 1.86 : p.w * 2, l = p.wheels ? 5 : 4, m = new THREE.Mesh(new THREE.PlaneGeometry(w, l).rotateX(-Math.PI / 2).translate(p.d, 0.03, 0), sticker(arrows, lit(p.s))); m.receiveShadow = true; g.add(at(m, tr, p.s + 0.6));
    if (!p.wheels) continue; const b = new THREE.Group(), c = lit(p.s); b.userData.spin = []; const name = new THREE.Mesh(bands, sticker(boost, c, { roughness: 0.34 })); name.receiveShadow = true; b.add(toy('booster', c), name); for (const s of [-1, 1]) { const q = toy('spinner', c); q.position.set(s * (HALF + 1.75), 1.5, 0); q.userData.s = s; b.add(q); b.userData.spin.push(q); } ud.boosters.push(b); g.add(at(b, tr, p.s));
  }
  const sk = new THREE.Group(), sc = lit(tr.tagS.shark + 3.6), jaw = toy('shark_jaw', sc); jaw.position.y = 0.1; sk.add(jaw, toy('shark_neck', sc)); sk.userData.jaw = jaw; ud.shark = at(sk, tr, tr.tagS.shark + 3.6, -0.1); g.add(sk);

  // the cat
  const cf = (ud.catF = tr.frame(tr.tagS.cat)), glow = lit(tr.tagS.cat), L = toys.phone ? 9 : 18, cat = (ud.cat = new THREE.Group()), head = new THREE.Group(), pupil = { value: 0.2 }, bend = { uA: { value: new THREE.Vector3() }, uB: { value: new THREE.Vector3() }, uC: { value: new THREE.Vector3() } };
  const body = furry('cat_body', glow, L), face = furry('cat_head', glow, L), arm = furry('cat_arm', glow, L, bend), paw = furry('cat_paw', glow, Math.ceil(L * 0.7)), claws = toy('claws', glow); paw.add(claws); paw.scale.setScalar(1.22);
  const eyes = [-1, 1].map((s) => { const e = new THREE.Mesh(new THREE.SphereGeometry(1.30 * K, 40, 28), catEye(glow, pupil)); e.position.set(s * 1.92 * K, 0.70 * K, -2.66 * K); e.rotation.y = -s * 0.16; e.receiveShadow = true; return e; });
  head.add(face, toy('cat_bits', glow), ...eyes); head.position.set(0, 21.6, -2.9); cat.add(body, head); cat.position.set(cf.p.x + 0.5, 4.35, cf.p.z + 24); g.add(cat, arm, paw);
  cat.userData = { head, arm, paw, claws, pupil, bend, eyes, hair: [body, face, arm, paw].map((x) => x.userData.hair), full: L };

  // start gate and line
  const s0 = tr.tagS.start; const start = canvas(768, 264, (x, w, h) => { const q = x.createLinearGradient(0, 0, 0, h); q.addColorStop(0, '#e2261c'); q.addColorStop(1, '#b3130f'); x.fillStyle = q; x.fillRect(0, 0, w, h); x.save(); x.transform(1, 0, -0.14, 1, 18, 0); heavy(x, 'START', w / 2, h / 2 - 4, 200, '#ffffff', '#4a0806', 9, 4); x.restore(); x.strokeStyle = '#ffd21a'; x.lineWidth = 9; x.strokeRect(13, 13, w - 26, h - 26); worn(x, w, h, 20, 0.10); });
  const gate = new THREE.Group(), word = new THREE.Mesh(both(new THREE.PlaneGeometry(4.95, 1.70).translate(0, 7.6, 0.375)), sticker(start, lit(s0), { roughness: 0.34 })); word.receiveShadow = true; gate.add(toy('gate', lit(s0)), word); g.add(at(gate, tr, s0));
  const line = new THREE.Mesh(new THREE.PlaneGeometry(HALF * 1.9, 1.6).rotateX(-Math.PI / 2).translate(0, 0.03, 0), sticker(canvas(512, 112, (x, w, h) => { for (let a = 0; a < 16; a++) for (let b = 0; b < 4; b++) { x.fillStyle = (a + b) % 2 ? '#15161a' : '#f2efe6'; x.fillRect(a * 32, b * 28, 32, 28); } worn(x, w, h, 40, 0.12); }), lit(s0))); line.receiveShadow = true; g.add(at(line, tr, s0));
  return g;
}

// moves the hazards to where the race says they are
const a = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
export function moveWorld(world, race, dt, camera) {
  const u = world.userData, sh = race.shark(), t = race.t; furTime.value = t;
  for (const q of u.boosters) for (const w of q.userData.spin) w.rotation.y += w.userData.s * 26 * dt;
  const jig = sh.st === 'warn' ? Math.sin(t * 55) * 0.05 : 0, chew = u.chew > 0 ? Math.abs(Math.sin(t * 16)) * 0.16 : 0; u.chew = Math.max(0, u.chew - dt);
  const want = -0.15 - 0.72 * (sh.st === 'shut' ? 0 : sh.st === 'reopen' ? sh.jaw : 1) + jig - chew, j = u.shark.userData.jaw; j.rotation.x += (want - j.rotation.x) * Math.min(1, (sh.st === 'shut' ? 30 : 14) * dt);
  const c = race.cat(t), f = u.catF, ud = u.cat.userData, d = race.pawD(), k = Math.min(1, 5 * dt), clamp = (x, lo, hi) => Math.max(lo, Math.min(hi, x));
  const lift = c.st === 'warn' ? 5 + Math.sin(t * 40) * 0.2 : c.st === 'rest' ? 2.9 + Math.sin(t * 1.6) * 0.4 : c.st === 'swipe' ? 5 - 3.5 * Math.min(1, c.k * 1.6) : c.st === 'hold' ? 1.5 : 1.5 + 2 * c.k;
  ud.paw.position.copy(f.p).addScaledVector(f.r, d).addScaledVector(up, lift); ud.paw.rotation.x = c.st === 'warn' ? 0.55 : c.st === 'rest' ? 0.25 : 0.05; const open = /warn|swipe|hold/.test(c.st) ? 1 : 0.72; ud.claws.scale.z += (open - ud.claws.scale.z) * Math.min(1, 12 * dt);
  // the foreleg: from the shoulder, over the elbow, to the wrist
  const A = ud.bend.uA.value.set(u.cat.position.x - 3.1, u.cat.position.y + 14.4, u.cat.position.z - 2.6), C = ud.bend.uC.value.set(0, 1.15, 2.35).multiplyScalar(1.22).applyEuler(ud.paw.rotation).add(ud.paw.position), B = ud.bend.uB.value.lerpVectors(A, C, 0.5); B.y += 2.2 - 0.10 * A.distanceTo(C); B.x -= 1.6; B.z -= 0.5;
  a.copy(race.cars[0].pos).sub(u.cat.position); a.y -= 21; const look = Math.hypot(a.x, a.z);
  ud.head.rotation.y += (clamp(Math.atan2(-a.x, -a.z), -1.1, 1.1) - ud.head.rotation.y) * k; ud.head.rotation.x += (clamp(Math.atan2(a.y, look), -0.5, 0.3) - ud.head.rotation.x) * k; ud.head.rotation.z = Math.sin(t * 0.7) * 0.05;
  const tight = c.st === 'warn' || c.st === 'swipe' ? 0.42 : 0.17 + 0.05 * Math.sin(t * 0.9); ud.pupil.value += (tight - ud.pupil.value) * Math.min(1, 7 * dt); u.cat.scale.y = 1 + Math.sin(t * 2.1) * 0.004;
  if (camera) { const far = camera.position.distanceTo(u.cat.position), n = Math.round(ud.full * clamp(1.35 - far / 130, 0.35, 1)); for (const h of ud.hair) { const s = h.geometry.attributes.layer; if (h.geometry.instanceCount !== n) { for (let i = 0; i < n; i++) s.array[i] = (i + 1) / n; s.needsUpdate = true; h.geometry.instanceCount = n; } } }
}
