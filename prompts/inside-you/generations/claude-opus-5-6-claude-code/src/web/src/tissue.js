// Wet living tissue, the cutting plane and the microscope view, in one material.
// Every layer is a closed solid. Behind the cutting plane, the first surface a ray meets from its inside
// means the ray entered that solid through the cut: it is painted as the cut face of that layer.
import * as THREE from 'three/webgpu';
import { Fn, uniform, float, vec3, vec4, select, mix, dot, normalize, positionWorld, positionLocal, positionGeometry, normalGeometry, normalWorld, cameraPosition, cameraViewMatrix,
  modelWorldMatrix, frontFacing, mx_fractal_noise_float, mx_noise_float, smoothstep, attribute, time, sin, cos, cross, pow, saturate, varying, max, abs, fract, distance, If, mx_worley_noise_float } from 'three/tsl';

export const TONES = { ivory: [0.62, 0.52, 0.39], amber: [0.44, 0.285, 0.145], rose: [0.50, 0.335, 0.285], liver: [0.20, 0.105, 0.075], grey: [0.36, 0.35, 0.33], bone: [0.70, 0.64, 0.54] };
export const INNER = { ivory: [0.80, 0.45, 0.24], amber: [0.74, 0.40, 0.19], rose: [0.74, 0.36, 0.26], liver: [0.52, 0.20, 0.12], grey: [0.50, 0.42, 0.34], bone: [0.80, 0.58, 0.38] };

export const cut = { n: uniform(new THREE.Vector3(0, 0, 1)), d: uniform(1e6) };   // hidden where dot(p, n) > d
// Drift: one smooth field moves everything, so neighbours move together and never pass through each other
export const drift = { size: uniform(0), waves: uniform(1) };
export const drifted = (p) => { const q = p.mul(drift.waves), t = time; return p.add(vec3(
  sin(q.y.mul(1.7).add(t.mul(0.53))).add(sin(q.z.mul(2.9).add(t.mul(0.81)).add(1.3)).mul(0.5)),
  sin(q.x.mul(1.3).add(t.mul(0.47)).add(2.1)).add(sin(q.z.mul(2.3).add(t.mul(0.67))).mul(0.5)),
  sin(q.x.mul(1.9).add(t.mul(0.59)).add(0.7)).add(sin(q.y.mul(2.7).add(t.mul(0.73)).add(4.0)).mul(0.5))).mul(drift.size)); };
export const micro = uniform(0);                                                    // 0 living colour, 1 electron micrograph
export const keyDir = uniform(new THREE.Vector3(-0.70, 0.66, 0.05).normalize());
export const quality = { cheap: false };                                             // set before the first material: simpler light and less noise for weak graphics chips
export const fine = uniform(1);                                                      // 0: no fine surface grain, for slow graphics chips
export const pixel = uniform(0.001);                                                // size of one dot on the screen at distance 1
export const fluid = { colour: uniform(new THREE.Color(0.0085, 0.0072, 0.0062)), near: uniform(1), far: uniform(100) };

// distance in front of the cutting plane. Centroid: edge pixels must not guess beyond their triangle, that leaves stray dots
export const beyond = () => { const v = varying(dot(positionWorld, cut.n).sub(cut.d)); v.setInterpolation(THREE.InterpolationSamplingType.PERSPECTIVE, THREE.InterpolationSamplingMode.CENTROID); return v; };
export const edgeCool = uniform(new THREE.Vector3(1, 0.3, -0.6)), edgeWarm = uniform(new THREE.Vector3(-0.8, -0.4, -0.8));   // where the two edge lights stand, seen from the eye
export const vivid = uniform(1);                                                     // 1: strong colours for showing, 0: natural colours
const both = (real, strong) => strong ? mix(uniform(real), uniform(new THREE.Color(...strong)), vivid) : uniform(real);
const tone = (c, table) => new THREE.Color(...(Array.isArray(c) ? c : table[c] || table.ivory));

/** grain: bumps per unit. depth: how far light travels inside, 0 to 1. */
export function tissue({ colour = 'ivory', cap = null, em_grey = 0.5, grain = 6, bump = 0.25, rough = 0.42, wet = 0.5, depth = 0.6, scale = 1, shade = false, recess = 0, capBump = 0, mask = null, vary = null, glow = null, packed = 0, first = false, show = null, normal = null }) {
  const cheap = quality.cheap, turned = normal || normalWorld; if (cheap) { bump = 0; capBump = 0; }
  const m = cheap ? new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide, metalness: 0 }) : new THREE.MeshPhysicalNodeMaterial({ side: THREE.DoubleSide, clearcoat: wet, clearcoatRoughness: 0.22, roughness: rough, metalness: 0 });
  const base = both(tone(colour, TONES), show && show.colour), inner = both(glow ? new THREE.Color(...glow) : Array.isArray(colour) ? new THREE.Color(...colour.map((c, i) => c ** 0.55 * [0.95, 0.78, 0.62][i])) : tone(colour, INNER), show && show.colour.map((c) => 0.95 * c ** 0.6)), capC = both(tone(cap || colour, TONES), show && show.cap);
  const p = positionWorld.mul(scale), view = normalize(cameraPosition.sub(positionWorld));
  const hit = Fn(() => {                                                            // where the ray went through the cutting plane
    const t = cut.d.sub(recess).sub(dot(cameraPosition, cut.n)).div(dot(view.negate(), cut.n)); return cameraPosition.sub(view.mul(t)).mul(scale); })();
  const mott = (cheap ? mx_noise_float(p.mul(grain * 0.16)) : mx_fractal_noise_float(p.mul(grain * 0.12), 3)).mul(0.5).add(0.5).toVar();
  const capGrain = cheap ? mott.sub(0.5) : mx_noise_float(hit.mul(grain * 2.4)).mul(0.5).add(mx_noise_float(hit.mul(grain * 7)).mul(0.35));
  // packed: a filling crowded with proteins. Its cut face shows them sliced, each about `packed` units wide; far away they blend into one tone
  const proteins = !packed ? null : Fn(() => { const base = select(frontFacing, turned, cut.n), where = select(frontFacing, p, hit), o = vec4(base, 0.5).toVar(); {
    const q = where.div(packed), f = (v) => mx_worley_noise_float(v, 0.9), d0 = f(q), e = 0.14, near = smoothstep(0.55, 0.16, distance(where, cameraPosition).mul(pixel).div(packed));
    if (cheap) o.assign(vec4(base, mix(0.5, smoothstep(0.80, 0.22, d0), near))); else {
    const g = vec3(f(q.add(vec3(e, 0, 0))).sub(d0), f(q.add(vec3(0, e, 0))).sub(d0), f(q.add(vec3(0, 0, e))).sub(d0)).div(e);
    o.assign(vec4(normalize(base.add(g.sub(base.mul(dot(g, base))).mul(near).mul(0.8))), mix(0.5, smoothstep(0.80, 0.22, d0), near))); } } return o; })().toVar();
  // crease: soft shading in folds, baked in Blender over a short distance (0 deep fold, 1 open)
  const crease = shade ? (shade === true ? attribute('color', 'vec3').r : shade) : float(1), warmth = mix(inner.mul(0.55), vec3(1), smoothstep(0.15, 0.95, crease));
  const living = (vary ? base.mul(vary) : base).mul(mix(0.62, 1.18, mott)).mul(warmth).mul(mix(mix(0.35, 0.18, vivid), 1, crease)), capLive = packed ? mix(capC.mul(0.55), mix(capC.mul(vec3(2.9, 2.5, 2.0)), capC.mul(vec3(1.7, 1.9, 2.1)), smoothstep(-0.25, 0.25, mx_noise_float(select(frontFacing, p, hit).div(packed * 1.9)))), proteins.w) : capC.mul(float(0.80).add(capGrain.mul(0.30)));
  const outside = beyond().add(recess).greaterThan(0);                              // soft fillings are cut a little lower, so membranes stand proud
  const bumped = Fn(() => { const o = select(frontFacing, turned, cut.n).toVar(); If(fine.greaterThan(0.5), () => {
    const e = float(0.35 / grain), n = select(frontFacing, turned, cut.n), at = select(frontFacing, p, hit), h = (q) => mx_fractal_noise_float(q.mul(grain), 2), h0 = h(at), k = select(frontFacing, mix(bump, bump * 1.15, vivid), capBump);
    const g = vec3(h(at.add(vec3(e, 0, 0))).sub(h0), h(at.add(vec3(0, e, 0))).sub(h0), h(at.add(vec3(0, 0, e))).sub(h0));
    o.assign(normalize(n.sub(g.sub(n.mul(dot(g, n))).mul(k)))); }); return o; });
  const nWorld = packed ? proteins.xyz : bump > 0 || capBump > 0 ? bumped() : select(frontFacing, turned, cut.n);
  m.normalNode = normalize(cameraViewMatrix.mul(vec4(nWorld, 0)).xyz);
  if (!cheap) m.clearcoatNormalNode = m.normalNode;
  m.colorNode = vec4(packed ? capLive : select(frontFacing, living, capLive), 1);
  // light that comes through thin tissue from the lamp behind it
  const facing = saturate(dot(nWorld, view)), edge = pow(facing.oneMinus(), 2.4), lit = dot(nWorld, keyDir);
  const back = pow(saturate(dot(view, keyDir.negate().add(nWorld.mul(0.30)).normalize())), 2.5);
  const turnover = smoothstep(-0.55, 0.10, lit).mul(smoothstep(0.75, 0.0, lit));                    // warm glow where light turns into shadow
  const through = inner.mul(base).mul(back.mul(1.1).add(turnover.mul(0.85)).add(edge.mul(smoothstep(-0.9, 0.5, lit)).mul(1.1))).mul(depth).mul(glowPower).mul(mix(0.5, 1, crease));
  // strong colours: a cool light behind the right edge and a warm one behind the left, so every shape stands off the dark water
  const side = facing.oneMinus(), standOff = mix(base, vec3(0.45, 0.80, 1.0), 0.45).mul(pow(saturate(dot(nWorld, edgeCool)), 1.6)).mul(pow(side, 1.6)).mul(1.5).add(mix(base, vec3(1.0, 0.45, 0.25), 0.35).mul(pow(saturate(dot(nWorld, edgeWarm)), 1.8)).mul(pow(side, 1.8)).mul(0.9)).mul(vivid).mul(mix(0.15, 1, crease));
  m.emissiveNode = select(frontFacing, through.add(standOff), capLive.mul(mix(0.20, 0.03, smoothstep(-0.2, 0.7, dot(cut.n, keyDir)))));   // a cut face turned away from the lamp stays readable
  m.maskNode = mask || outside.not(); m.positionNode = drifted(positionLocal);
  if (first) { m.polygonOffset = true; m.polygonOffsetFactor = -1; m.polygonOffsetUnits = -8; }       // a filling touches its membrane: where both end, the filling is seen
  m.roughnessNode = select(frontFacing, float(cheap ? rough * (1 - 0.35 * wet) : rough), mix(float(cheap ? rough * (1 - 0.35 * wet) : rough), 0.85, vivid)).add(mott.sub(0.5).mul(0.25));   // strong light: a cut face is dull, so no lamp mirrors in it
  if (!cheap) { m.clearcoatNode = float(wet).mul(select(frontFacing, mix(1, 0.6, vivid), mix(0.35, 0, vivid))); m.clearcoatRoughnessNode = mix(float(0.22), 0.42, vivid); }
  return m;
}

const turn = (q, v) => v.add(cross(q.xyz, cross(q.xyz, v).add(v.mul(q.w))).mul(2));

/** Many copies of one mesh. data: x y z, quaternion, scale. spin: turns a second about the copy's own z axis. shake: jitter in units. */
export function many(geometry, data, look, { spin = 0, shake = 0, shade = null, tile = 0, sunk = 0, whole = false, far = null, farAt = 0, dot: dots = null, dotAt = 0, near = 0 } = {}) {
  const total = data.length / 8, tiles = new Map(), group = new THREE.Group();        // tiles: only what is in view and near is drawn in full
  for (let i = 0; i < total; i++) { const id = tile ? `${Math.floor(data[i * 8] / tile)},${Math.floor(data[i * 8 + 1] / tile)},${Math.floor(data[i * 8 + 2] / tile)}` : ''; if (!tiles.has(id)) tiles.set(id, []); tiles.get(id).push(i); }
  const r = (geometry.computeBoundingSphere(), geometry.boundingSphere.radius), set = { spin, shake, shade: !!shade, sunk, whole, r }, m = copies({ ...look, shade: !!geometry.attributes.color }, set), mf = far && copies({ ...look, shade: !!far.attributes.color }, { ...set, near });
  for (const list of tiles.values()) { const o = one(geometry, data, list, shade, m); group.add(o); Object.assign(o.userData, { sunk, r });
    if (far) { const f = one(far, data, list, shade, mf, o.geometry); group.add(f); Object.assign(f.userData, { sunk, r, from: farAt, to: dotAt || Infinity }); o.userData.to = farAt; }
    if (dots) { const f = one(dots, data, list, shade, mf, o.geometry); group.add(f); Object.assign(f.userData, { sunk, r, from: dotAt }); } }
  return group;
}
/** Molecules, chosen one by one for every picture that needs it: in view, near the cut if they lie in a filling, near or far mesh by distance. */
export function swarm(geometry, data, look, { spin = 0, shake = 0, sunk = 0, whole = false, far = null, farAt = 0 } = {}) {
  geometry.computeBoundingSphere(); const n = data.length / 8, r = geometry.boundingSphere.radius, group = new THREE.Group(), set = { spin, shake, shade: false, sunk, whole, r }, meshes = [];
  for (const q of far ? [geometry, far] : [geometry]) {
    const g = new THREE.InstancedBufferGeometry(); g.index = q.index; for (const k of ['position', 'normal', 'color']) if (q.attributes[k]) g.setAttribute(k, q.attributes[k]);
    for (const k of ['iAt', 'iQ']) g.setAttribute(k, new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4).setUsage(THREE.DynamicDrawUsage)); g.instanceCount = 0;
    const o = new THREE.Mesh(g, copies({ ...look, shade: !!q.attributes.color }, set)); o.frustumCulled = false; meshes.push(o); group.add(o); }
  const f = new THREE.Frustum(), mat = new THREE.Matrix4(); let warm = 0;        // the first pictures draw every kind once at size zero, so nothing stutters later
  group.userData.pick = (camera, part, slab) => {                                       // about 1 ms for 100,000 molecules
    f.setFromProjectionMatrix(mat.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)); const P = f.planes.map((p) => [p.normal.x, p.normal.y, p.normal.z, p.constant]).slice(0, 4), { x: nx, y: ny, z: nz } = cut.n.value, d = cut.d.value, { x: cx, y: cy, z: cz } = camera.position;
    const sway = drift.size.value * 2.2, top = (whole ? 0 : r * 1.5) + sway, low = sunk ? -Math.max(sunk + r * 1.5, slab + r) - sway : -Infinity, away = farAt * farAt, count = [0, 0], to = meshes.map((m) => [m.geometry.attributes.iAt.array, m.geometry.attributes.iQ.array]), last = Math.round(n * part);
    next: for (let i = 0, o = 0; i < last; i++, o += 8) { const x = data[o], y = data[o + 1], z = data[o + 2], h = x * nx + y * ny + z * nz - d, s = r * data[o + 7]; if (h > top || h < low) continue;
      for (let k = 0; k < 4; k++) { const p = P[k]; if (x * p[0] + y * p[1] + z * p[2] + p[3] < -s) continue next; }
      const w = far && (x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2 > away ? 1 : 0, t = to[w], j = count[w]++ * 4;
      t[0][j] = x; t[0][j + 1] = y; t[0][j + 2] = z; t[0][j + 3] = data[o + 7]; t[1][j] = data[o + 3]; t[1][j + 1] = data[o + 4]; t[1][j + 2] = data[o + 5]; t[1][j + 3] = data[o + 6]; }
    meshes.forEach((m, k) => { const g = m.geometry; if (!count[k] && warm < 4) { to[k][0].fill(0, 0, 4); count[k] = 1; warm++; } g.instanceCount = count[k]; m.visible = count[k] > 0; for (const a of [g.attributes.iAt, g.attributes.iQ]) { a.clearUpdateRanges(); a.addUpdateRange(0, count[k] * 4); if (count[k]) a.needsUpdate = true; } }); };
  return group;
}
function one(geometry, data, list, shade, m, like = null) {
  const n = list.length, g = new THREE.InstancedBufferGeometry(), sphere = new THREE.Box3(), v = new THREE.Vector3(); g.index = geometry.index;
  for (const k of ['position', 'normal', 'color']) if (geometry.attributes[k]) g.setAttribute(k, geometry.attributes[k]);
  if (like) { for (const k of ['iAt', 'iQ', 'iShade']) g.setAttribute(k, like.attributes[k]); g.instanceCount = n; g.boundingSphere = like.boundingSphere; const o = new THREE.Mesh(g, m); o.userData.full = n; return o; }
  const at = new Float32Array(n * 4), q = new Float32Array(n * 4);
  const dim = new Float32Array(n).fill(1);
  list.forEach((s, i) => { at.set([data[s * 8], data[s * 8 + 1], data[s * 8 + 2], data[s * 8 + 7]], i * 4); q.set(data.subarray(s * 8 + 3, s * 8 + 7), i * 4); if (shade) dim[i] = shade[s] / 255; sphere.expandByPoint(v.fromArray(at, i * 4)); });
  g.setAttribute('iAt', new THREE.InstancedBufferAttribute(at, 4)); g.setAttribute('iQ', new THREE.InstancedBufferAttribute(q, 4)); g.setAttribute('iShade', new THREE.InstancedBufferAttribute(dim, 1)); g.instanceCount = n;
  geometry.computeBoundingSphere(); g.boundingSphere = sphere.getBoundingSphere(new THREE.Sphere()); g.boundingSphere.radius += geometry.boundingSphere.radius * 3 + g.boundingSphere.radius * 0.02;
  const o = new THREE.Mesh(g, m); o.userData.full = n; return o;
}
export const thin = uniform(1), glowPower = uniform(1);                                                      // how far the full number of copies reaches, 1 = as written in the part
function copies(look, { spin, shake, shade, sunk, whole, r: radius, near = 0 }) {
  const a = attribute('iAt', 'vec4'), r = attribute('iQ', 'vec4'), mid = drifted(a.xyz), wide = near ? pow(max(distance(cameraPosition, mid).div(thin.mul(near)), 1), 0.8).min(3.2) : float(1), high = dot(mid, cut.n).sub(cut.d);
  // whole: a small molecule is there or not, never sliced. sunk: it lies in a filling whose cut face is that much lower, and only what stands out of it is seen
  const shown = whole ? high.lessThan(0).and(sunk ? high.greaterThan(-sunk - radius * 1.2) : true) : null, onCap = Fn(() => { const v = positionWorld.sub(cameraPosition), t = cut.d.sub(sunk).sub(dot(cameraPosition, cut.n)).div(dot(v, cut.n)); return cameraPosition.add(v.mul(t)); })(),   // where the ray enters the filling: inside a big hollow thing one looks into it, beside it the filling hides it
    mask = !whole ? (sunk ? beyond().lessThan(0).and(beyond().greaterThan(-sunk).or(distance(onCap, varying(mid)).lessThan(varying(a.w).mul(radius)))) : null) : sunk ? beyond().greaterThan(-sunk) : beyond().greaterThan(-1e9);
  const rolled = (v) => { if (!spin) return v; const w = time.mul(spin * 6.2832).add(dot(a.xyz, vec3(12.99, 78.23, 37.72))); return vec3(v.x.mul(cos(w)).sub(v.y.mul(sin(w))), v.x.mul(sin(w)).add(v.y.mul(cos(w))), v.z); };
  const nw = normalize(varying(normalize(modelWorldMatrix.mul(vec4(turn(r, rolled(normalGeometry)), 0)).xyz)));
  const m = tissue({ ...look, normal: nw, mask, vary: whole ? varying(mix(0.72, 1.22, fract(sin(dot(a.xyz, vec3(41.3, 17.7, 29.9))).mul(437.5)))) : near ? varying(mix(1, 1.45, wide.sub(1).div(1.5).min(1))) : null, shade: shade ? varying(attribute('iShade', 'float')) : look.shade }), seed = dot(a.xyz, vec3(12.99, 78.23, 37.72));
  const j = shake ? vec3(sin(time.mul(7.1).add(seed)).add(sin(time.mul(17.3).add(seed.mul(1.7)))), sin(time.mul(8.3).add(seed.mul(2.1))), sin(time.mul(9.7).add(seed.mul(0.7))).add(sin(time.mul(13.9).add(seed)))).mul(shake) : vec3(0);
  const body = vec3(positionGeometry.xy.mul(wide), positionGeometry.z);   // far away fewer copies are drawn, each of them thicker, so together they cover the same
  m.positionNode = turn(r, rolled(body).mul(whole ? select(shown, a.w, 0) : a.w)).add(mid).add(j);
  return m;
}
