// The four materials swirling together: a spiral arm of each winding down toward the monitor,
// splinters of crystal adrift at the sides and geodes turning far off.
import * as THREE from 'three';
import { V, rng, mesh, tube, instanced, motes, clock, PI2, DUR } from '../common.js';
import { shard, quartz, brilliant } from './geo.js';

const CY = 3.4;
const FAR = -34, NEAREST = -3.6;

// where arm j is at u (0 far, 1 beside the monitor); it never comes inside the glass's view
const place = (j, u, spin, out = V(0, 0, 0)) => {
  const a = (j / 4) * PI2 + u * 4.3 + spin;
  const k = 1 - u;
  return out.set(Math.cos(a) * (7.5 + k * k * 24), CY + Math.sin(a) * (4.7 + k * k * 15), FAR + (NEAREST - FAR) * u);
};

/** A twisted strip following an arm. */
function ribbon(j, width, offset, twist, tile) {
  const N = 220;
  const pos = [], uv = [], idx = [];
  const p = V(0, 0, 0), q = V(0, 0, 0), side = V(0, 0, 0), t = V(0, 0, 0), radial = V(0, 0, 0);
  for (let i = 0; i <= N; i++) {
    const u = i / N;
    place(j, u, 0, p); place(j, Math.min(1, u + 0.004), 0, q);
    if (i === N) { place(j, u - 0.004, 0, q); t.subVectors(p, q); } else t.subVectors(q, p);
    t.normalize();
    radial.set(p.x, p.y - CY, 0).normalize();
    const a = u * twist + j;
    side.crossVectors(t, radial).normalize().multiplyScalar(Math.cos(a)).addScaledVector(radial, Math.sin(a));
    p.addScaledVector(radial, offset * (1.4 - u));
    const w = width * Math.pow(Math.sin(Math.PI * Math.min(0.995, 0.03 + u * 0.95)), 0.6) * (1.5 - u * 0.75);
    for (const s of [-1, 1]) {
      pos.push(p.x + side.x * w * s, p.y + side.y * w * s, p.z + side.z * w * s);
      uv.push(u * tile, s * 0.5 + 0.5);
    }
    if (i < N) { const n = i * 2; idx.push(n, n + 1, n + 2, n + 1, n + 3, n + 2); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

// ink moving through water: dense blue-black with bright, curling threads
function inkFlow() {
  return new THREE.ShaderMaterial({
    uniforms: { uTime: clock },
    side: THREE.DoubleSide, transparent: true, depthWrite: false,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    vertexShader: 'varying vec2 vUv; varying vec3 vW; void main(){ vUv = uv; vec4 w = modelMatrix*vec4(position,1.0); vW = w.xyz; gl_Position = projectionMatrix*viewMatrix*w; }',
    fragmentShader: `varying vec2 vUv; varying vec3 vW; uniform float uTime;
      float h(vec2 p){ p.x = mod(p.x, 45.0); return fract(sin(dot(p, vec2(127.1, 311.7)))*43758.5453); }
      float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0 - 2.0*f); return mix(mix(h(i), h(i + vec2(1,0)), f.x), mix(h(i + vec2(0,1)), h(i + vec2(1,1)), f.x), f.y); }
      void main(){
        vec2 p = vec2(vUv.x*9.0 - uTime, vUv.y*3.0); // 45 cells per loop
        vec2 w = vec2(n(p), n(p + vec2(0.0, 5.0))) - 0.5;
        float body = n(p*vec2(1.0, 1.0) + w*3.0)*0.65 + n(p*2.0 + w*5.0)*0.35;
        float thread = pow(1.0 - abs(body*2.0 - 1.0), 6.0);
        float edge = smoothstep(0.0, 0.4, vUv.y + (body - 0.5)*0.7)*smoothstep(0.0, 0.4, 1.0 - vUv.y + (body - 0.5)*0.7);
        float a = edge*(0.35 + 0.55*smoothstep(0.3, 0.7, body));
        vec3 c = vec3(0.006, 0.02, 0.11)*a + vec3(0.14, 0.42, 1.0)*thread*edge*0.75 + vec3(0.6, 0.8, 1.0)*pow(thread, 4.0)*edge*0.6;
        float haze = 1.0 - exp(-pow(0.0048*distance(cameraPosition, vW), 2.0));
        gl_FragColor = vec4(c*(1.0 - haze), a*(1.0 - haze));
      }`,
  });
}

export function buildSwirl(scene, M, S, leafGeometry) {
  const R = rng(2718);
  const rr = (a, b) => a + R() * (b - a);
  const two = (m) => { const c = m.clone(); c.side = THREE.DoubleSide; return c; };

  // the ribbons themselves wind slowly with their splinters
  const arms = new THREE.Group();
  arms.position.y = CY;
  scene.add(arms);
  const add = (geo, mat) => { geo.translate(0, -CY, 0); return mesh(arms, geo, mat, { cast: false }); };
  const veneer = two(M.walnut);
  const chips = M.marble.clone();
  chips.color.multiplyScalar(0.5);
  add(ribbon(0, 0.55, 0, 13, 9), veneer);
  add(ribbon(0, 0.09, 1.5, 21, 12), M.gold);
  add(ribbon(1, 1.05, 0, 9, 1), inkFlow()).renderOrder = 1;
  add(ribbon(1, 0.45, 1.8, 17, 1), inkFlow()).renderOrder = 1;
  add(ribbon(2, 0.5, 0, 11, 9), two(M.marble));
  add(ribbon(2, 0.07, -1.2, 19, 12), M.gold);
  // the fourth arm is a living vine
  for (const [phase, thick, mat, off] of [[0, 0.17, M.bark, 0.2], [Math.PI, 0.11, M.bark, 0.34], [1.6, 0.04, M.sap, 0.55]]) {
    const pts = [];
    for (let i = 0; i <= 300; i++) {
      const u = i / 300, p = place(3, u, 0);
      const a = u * 130 + phase;
      p.x += Math.cos(a) * off; p.y += Math.sin(a) * off; p.z += Math.sin(a * 0.7) * off;
      pts.push(p);
    }
    const g = tube(pts, (u) => thick * (1.7 - u) * Math.min(1, u * 14, (1 - u) * 14 + 0.05), 600, 7);
    const uv = g.attributes.uv;
    for (let i = 0; i < uv.count; i++) uv.setX(i, uv.getX(i) * 40);
    add(g, mat);
  }

  // splinters flowing down each arm
  const groups = [
    { arm: 0, geo: shard(rng(5), 8, [2.2, 0.5, 0.8]), mat: M.walnut, n: 80, size: [0.14, 0.52] },
    { arm: 1, geo: new THREE.SphereGeometry(1, 20, 14), mat: S.ink, n: 55, size: [0.04, 0.17] },
    { arm: 2, geo: shard(rng(9), 18), mat: chips, n: 48, size: [0.1, 0.38] },
    { arm: 2, geo: shard(rng(13), 7, [1, 0.4, 0.7]), mat: M.gold, n: 35, size: [0.08, 0.28] },
    { arm: 3, geo: leafGeometry, mat: M.leaf, n: 170, size: [0.4, 1.15] },
    { arm: 3, geo: brilliant(1), mat: M.amber, n: 30, size: [0.05, 0.14] },
  ];
  const flows = groups.map((g) => {
    const items = Array.from({ length: g.n }, (_, i) => ({
      u: (i + R() * 0.9) / g.n, dx: rr(-1, 1), dy: rr(-1, 1), dz: rr(-1, 1), s: rr(...g.size),
      rx: rr(0, 6.28), ry: rr(0, 6.28), rz: rr(0, 6.28), kx: Math.floor(rr(-5, 6)), ky: Math.floor(rr(-6, 7)),
    }));
    const mesh_ = instanced(scene, g.geo, g.mat, items.map(() => ({ p: V(0, 0, 0), s: 1 })));
    return { ...g, items, mesh: mesh_ };
  });

  // crystal splinters adrift well off to the sides
  const drifters = [];
  const pieces = [shard(rng(21), 9, [0.5, 1.8, 0.5]), shard(rng(23), 12), quartz(0.35, 1.2, 0.7, 0.3).translate(0, -0.8, 0), shard(rng(27), 8, [1.5, 0.45, 0.8])];
  const stones = [S.drift, S.drift, S.drift, S.heavy];
  for (let i = 0; i < 76; i++) {
    const side = i % 2 ? 1 : -1;
    const front = i < 26;
    const p = front ? V(side * rr(11.5, 23), rr(-6, 13), rr(-1, 15)) : V(side * rr(11, 52), rr(-9, 30), rr(-40, -6));
    drifters.push({ p, s: front ? rr(0.16, 0.6) : rr(0.35, 1.5), k: i % pieces.length, rx: rr(0, 6.28), ry: rr(0, 6.28), rz: rr(-0.8, 0.8), ky: Math.floor(rr(1, 5)) * side, kb: 2 + Math.floor(rr(0, 7)), ph: rr(0, 6.28) });
  }
  const drift = pieces.map((geo, k) => {
    const list = drifters.filter((d) => d.k === k);
    return { list, mesh: instanced(scene, geo, stones[k], list.map((d) => ({ p: d.p, s: d.s }))) };
  });

  // far geodes: rough marble hearts bristling with points
  const geodes = [];
  const spikes = quartz(0.3, 1.5, 0.7, 0.2);
  const rock = shard(rng(31), 22);
  [[-27, -4.5, -24, 3.1, S.ink], [31, 17, -33, 3.8, S.walnut], [-34, 22, -38, 2.7, S.vine], [24, -7, -20, 2.0, S.diamond], [-15.5, 13.5, -15, 1.1, S.marble], [17.5, 12.5, -23, 1.5, S.ink]].forEach(([x, y, z, s, mat], i) => {
    const g = new THREE.Group();
    g.position.set(x, y, z);
    g.scale.setScalar(s);
    scene.add(g);
    mesh(g, rock, M.marble, { s: [1, 0.7, 1], cast: false });
    const list = [];
    for (let k = 0; k < 30; k++) {
      const dir = V(rr(-1, 1), rr(-0.15, 1), rr(-0.6, 1)).normalize();
      list.push({ p: dir.clone().multiplyScalar(0.45), q: new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), dir), s: rr(0.25, 0.8) });
    }
    instanced(g, spikes, mat, list);
    const ring = mesh(g, new THREE.TorusGeometry(1.75, 0.018, 8, 90), M.gold, { r: [1.25, 0.3 + i, 0], cast: false });
    geodes.push({ g, ring, i, y });
  });

  motes(scene, { count: 170, center: [0, 4, -4], box: [34, 18, 26], color: '#ffcf8a', k: 1.5, size: 0.04, drift: 0.5, seed: 71 });
  motes(scene, { count: 170, center: [0, 3, 0], box: [30, 14, 22], color: '#8fc4ff', k: 1.5, size: 0.035, drift: 0.5, seed: 83 });

  for (const f of flows) f.mesh.receiveShadow = false;
  for (const d of drift) d.mesh.receiveShadow = false;
  arms.traverse((x) => { x.receiveShadow = false; });

  const o = new THREE.Object3D();
  const p = V(0, 0, 0);
  const update = (t) => {
    const loop = t / DUR, ph = loop * PI2;
    arms.rotation.z = 0.2 * Math.sin(ph * 3 - 1.0);
    const spin = arms.rotation.z;
    for (const f of flows) {
      f.items.forEach((it, i) => {
        const u = (it.u + loop * 2) % 1;
        place(f.arm, u, spin, p);
        const spread = 0.55 + (1 - u) * 2.2;
        o.position.set(p.x + it.dx * spread, p.y + it.dy * spread * 0.8, p.z + it.dz * spread * 0.5);
        o.rotation.set(it.rx + ph * it.kx, it.ry + ph * it.ky, it.rz);
        // born small at the far end and gone before the near one, so the loop never shows
        o.scale.setScalar(it.s * THREE.MathUtils.smoothstep(u, 0, 0.12) * (1 - THREE.MathUtils.smoothstep(u, 0.9, 1)));
        o.updateMatrix();
        f.mesh.setMatrixAt(i, o.matrix);
      });
      f.mesh.instanceMatrix.needsUpdate = true;
    }
    for (const d of drift) {
      d.list.forEach((it, i) => {
        o.position.set(it.p.x + 0.25 * Math.sin(ph * it.kb + it.ph), it.p.y + 0.45 * Math.sin(ph * (it.kb + 1) + it.ph * 2), it.p.z);
        o.rotation.set(it.rx, it.ry + ph * it.ky, it.rz);
        o.scale.setScalar(it.s);
        o.updateMatrix();
        d.mesh.setMatrixAt(i, o.matrix);
      });
      d.mesh.instanceMatrix.needsUpdate = true;
    }
    for (const g of geodes) {
      g.g.rotation.set(0.18 * Math.sin(ph * 2 + g.i), ph * (g.i % 2 ? 1 : -1), 0.12 * Math.sin(ph * 3 + g.i * 2));
      g.g.position.y = g.y + 0.5 * Math.sin(ph * 4 + g.i);
      g.ring.rotation.z = ph * 3 * (g.i % 2 ? -1 : 1);
    }
  };
  return { update };
}
