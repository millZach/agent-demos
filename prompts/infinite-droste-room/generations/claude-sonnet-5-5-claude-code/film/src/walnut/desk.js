// The walnut desk and everything on it. Positions come from layout.js, shared by every reality.
import * as THREE from 'three';
import { V, col, rng, mesh, roundedBox, curvedFrame, tube, instanced, canvasTexture, bend, liquid, clock, DUR } from '../common.js';
import { SCREEN, DESK, KB, KEYS, MUG, LAMP, MOUSE } from '../layout.js';
import { lathe, rod, coil, planarUV, slab, roundRect } from '../kit.js';
import { page, sticky, spine, pageEdges, phoneScreen, watchDial, leafSkin } from './draw.js';

const UP = V(0, 1, 0);
const flat = (g) => g.rotateX(-Math.PI / 2); // a shape drawn in XY, laid on the desk
const glassMaterial = (color = '#cfe4ff', opacity = 0.14) => new THREE.MeshPhysicalMaterial({
  color: col(color), roughness: 0.03, metalness: 0, clearcoat: 1, transparent: true, opacity, depthWrite: false,
  blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
});
const group = (scene, x, y, z, ry = 0) => {
  const g = new THREE.Group();
  g.position.set(x, y, z);
  g.rotation.y = ry;
  scene.add(g);
  return g;
};

// ---- desk ---------------------------------------------------------------------------------
function desk(scene, M) {
  const width = DESK.x1 - DESK.x0, depth = DESK.z1 - DESK.z0, midZ = (DESK.z0 + DESK.z1) / 2;
  const top = planarUV(roundedBox(width, DESK.thick, depth, 0.12, 5), 1 / width, 1 / depth, 0.5, 0.5);
  mesh(scene, top, M.desktop, { p: [0, -DESK.thick / 2, midZ] });
  const apron = planarUV(roundedBox(16.2, 0.75, 6.8, 0.06), 0.22, 0.4, 0.3, 0.4);
  mesh(scene, apron, M.wood, { p: [0, -0.92, 1.3] });
  for (const x of [-5.2, 5.2]) {
    mesh(scene, planarUV(roundedBox(4.4, 0.5, 0.06, 0.02), 0.22, 0.4), M.wood, { p: [x, -0.92, 4.72] });
    rod(scene, V(x - 0.7, -0.92, 4.86), V(x + 0.7, -0.92, 4.86), 0.06, M.brass);
    for (const dx of [-0.7, 0.7]) rod(scene, V(x + dx, -0.92, 4.7), V(x + dx, -0.92, 4.86), 0.045, M.brass);
  }
  for (const x of [-8.1, 8.1]) {
    for (const z of [-1.8, 4.5]) {
      mesh(scene, lathe([[0, 0], [0.2, 0.02], [0.24, 0.5], [0.33, 6.2], [0.36, 6.5], [0.3, 6.75], [0.34, 6.9], [0, 6.9]], 32), M.wood, { p: [x, -7.45, z] });
      mesh(scene, lathe([[0, 0], [0.23, 0.03], [0.21, 0.55], [0, 0.55]], 32), M.brass, { p: [x, -8, z] });
    }
  }
}

// ---- keyboard -----------------------------------------------------------------------------
const SUB = { 1: '!', 2: '@', 3: '#', 4: '$', 5: '%', 6: '^', 7: '&', 8: '*', 9: '(', 0: ')', '-': '_', '=': '+', '[': '{', ']': '}', '\\': '|', ';': ':', "'": '"', ',': '<', '.': '>', '/': '?' };
const CAP_H = 0.2, DISH = 0.022;

function keyboard(scene, M) {
  const w = KB.w + 0.34, d = KB.d + 0.34;
  // case: floor, then a raised rim with a window for the keys
  mesh(scene, flat(slab(roundRect(w, d, 0.16), KB.caseTop, 0.035)), M.alu, { p: [KB.cx, KB.caseTop / 2, KB.cz] });
  const rim = new THREE.Shape(roundRect(w, d, 0.16).map(([x, y]) => new THREE.Vector2(x, y)));
  rim.holes.push(new THREE.Path(roundRect(KB.w + 0.04, KB.d + 0.04, 0.05).reverse().map(([x, y]) => new THREE.Vector2(x, y))));
  const frame = new THREE.ExtrudeGeometry(rim, { depth: 0.08, bevelEnabled: true, bevelThickness: 0.025, bevelSize: 0.025, bevelOffset: -0.025, bevelSegments: 3 });
  mesh(scene, flat(frame), M.alu, { p: [KB.cx, KB.caseTop + 0.005, KB.cz] });
  mesh(scene, new THREE.PlaneGeometry(KB.w, KB.d), new THREE.MeshStandardMaterial({ color: col('#7a5a26'), metalness: 0.9, roughness: 0.38, emissive: col('#ff7a1a'), emissiveIntensity: 0.42 }),
    { p: [KB.cx, KB.caseTop + 0.004, KB.cz], r: [-Math.PI / 2, 0, 0], cast: false });
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
    const x = KB.cx + sx * (w / 2 - 0.085), z = KB.cz + sz * (d / 2 - 0.085);
    mesh(scene, new THREE.CylinderGeometry(0.036, 0.036, 0.012, 20), M.steel, { p: [x, KB.caseTop + 0.109, z] });
    mesh(scene, new THREE.BoxGeometry(0.046, 0.006, 0.01), M.black, { p: [x, KB.caseTop + 0.117, z], r: [0, 0.6 * sx + sz, 0] });
  }
  mesh(scene, new THREE.BoxGeometry(KB.w * 0.2, 0.004, 0.014), M.brass, { p: [KB.cx + w * 0.3, KB.caseTop + 0.108, KB.cz - d / 2 + 0.08] });

  const shapes = new Map();
  const capGeometry = (kw, kd) => {
    const id = kw.toFixed(3);
    if (!shapes.has(id)) {
      const g = roundedBox(kw, CAP_H, kd, 0.045, 4, 10);
      const p = g.attributes.position;
      for (let i = 0; i < p.count; i++) {
        let x = p.getX(i), y = p.getY(i), z = p.getZ(i);
        const rise = Math.max(0, (y + CAP_H / 2) / CAP_H); // sides lean in toward the top
        x *= 1 - (0.062 / kw) * rise;
        z *= 1 - (0.075 / kd) * rise;
        if (y > CAP_H * 0.2) y -= DISH * Math.max(0, 1 - (x / (kw / 2 - 0.03)) ** 2) * ((y / (CAP_H / 2)) ** 3);
        p.setXYZ(i, x, y, z);
      }
      g.computeVertexNormals();
      shapes.set(id, g);
    }
    return shapes.get(id);
  };
  const cap = new THREE.MeshPhysicalMaterial({ color: col('#232227'), roughness: 0.62, clearcoat: 0.18, clearcoatRoughness: 0.5, normalMap: M.sets.paper.normalMap, normalScale: new THREE.Vector2(0.25, 0.25) });
  const mod = cap.clone(); mod.color = col('#17171c');
  const accent = cap.clone(); accent.color = col('#a4642a'); accent.roughness = 0.45;
  KEYS.forEach((k) => {
    const material = ['Esc', 'Enter'].includes(k.label) ? accent : k.label.length > 1 || k.units > 1 ? mod : cap;
    mesh(scene, capGeometry(k.w, k.d), material, { p: [k.x, KB.caseTop + 0.13, k.z] });
  });

  // legends: one atlas, each laid into the dish of its key
  const cols = 8, cw = 256, ch = 224;
  const atlas = canvasTexture(cols * cw, 8 * ch, (g) => {
    g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle';
    KEYS.forEach((k, i) => {
      const x = (i % cols) * cw + cw / 2, y = Math.floor(i / cols) * ch + ch / 2;
      const font = (px) => `600 ${px}px "Segoe UI", "DejaVu Sans", Arial, sans-serif`;
      if (SUB[k.label]) {
        g.font = font(66); g.fillText(SUB[k.label], x - 34, y - 40);
        g.font = font(84); g.fillText(k.label, x - 34, y + 46);
      } else {
        g.font = font(k.label.length > 1 ? 62 : 108);
        g.fillText(k.label, x, y);
      }
    });
  });
  const pos = [], uv = [], idx = [];
  const STEPS = 6, hw = 0.15, hd = 0.132;
  KEYS.forEach((k, i) => {
    const n = pos.length / 3, cu = (i % cols) / cols, cv = 1 - Math.floor(i / cols) / 8, half = k.w / 2 - 0.061;
    for (let s = 0; s <= STEPS; s++) {
      const x = -hw + (2 * hw * s) / STEPS;
      const y = KB.caseTop + 0.13 + CAP_H / 2 - DISH * Math.max(0, 1 - (x / half) ** 2) + 0.0035;
      pos.push(k.x + x, y, k.z - hd, k.x + x, y, k.z + hd);
      uv.push(cu + s / STEPS / cols, cv, cu + s / STEPS / cols, cv - 1 / 8);
    }
    for (let s = 0; s < STEPS; s++) {
      const a = n + s * 2;
      idx.push(a, a + 1, a + 2, a + 2, a + 1, a + 3);
    }
  });
  const legends = new THREE.BufferGeometry();
  legends.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  legends.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  legends.setIndex(idx);
  mesh(scene, legends, new THREE.MeshBasicMaterial({ color: col('#ffc27a', 1.5), map: atlas, transparent: true, depthWrite: false }), { cast: false, receive: false });

  // coiled cable with its aviator plug, running back under the monitor
  const back = KB.cz - d / 2;
  const plug = V(KB.cx - 1.3, 0.12, back - 0.05);
  rod(scene, plug, V(plug.x, 0.12, back - 0.3), 0.085, M.steel);
  mesh(scene, new THREE.TorusGeometry(0.085, 0.016, 8, 24), M.brass, { p: [plug.x, 0.12, back - 0.17] });
  mesh(scene, coil([V(plug.x, 0.12, back - 0.28), V(plug.x - 0.35, 0.1, back - 0.55), V(plug.x - 0.1, 0.1, back - 0.92), V(plug.x + 0.45, 0.1, back - 0.95)], 0.07, 0.024, 22), M.rubber);
  mesh(scene, tube([V(plug.x + 0.45, 0.1, back - 0.95), V(plug.x + 1.1, 0.04, back - 1.35), V(0.5, 0.04, -1.4), V(0.9, 0.04, -2.3), V(0.95, -0.4, -2.75)], 0.03, 48, 8), M.rubber);
}

// ---- mouse and mat ------------------------------------------------------------------------
function mouse(scene, M) {
  mesh(scene, planarUV(flat(slab(roundRect(1.75, 2.15, 0.14), 0.04, 0.012)), 0.55, 0.55), M.leather, { p: [MOUSE.x, 0.022, MOUSE.z + 0.3] });
  const stitches = [];
  for (const [a, b] of [[[-1, -1], [1, -1]], [[1, -1], [1, 1]], [[1, 1], [-1, 1]], [[-1, 1], [-1, -1]]]) {
    const n = a[1] === b[1] ? 22 : 28;
    for (let i = 1; i < n; i++) {
      const t = i / n;
      stitches.push({ p: V(MOUSE.x + (a[0] + (b[0] - a[0]) * t) * 0.8, 0.045, MOUSE.z + 0.3 + (a[1] + (b[1] - a[1]) * t) * 1.0), s: [a[1] === b[1] ? 0.04 : 0.009, 0.006, a[1] === b[1] ? 0.009 : 0.04] });
    }
  }
  instanced(scene, new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ color: col('#9a7648'), roughness: 0.6 }), stitches);
  const body = new THREE.SphereGeometry(0.5, 64, 40);
  const p = body.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const back = z + 0.5;
    p.setXYZ(i, x * (0.62 + 0.1 * back) * (1 - 0.1 * Math.max(0, y) * Math.max(0, -x * 2)), y > 0 ? y * (0.34 + 0.24 * back - 0.14 * back * back) : y * 0.1, z * 1.08);
  }
  body.computeVertexNormals();
  const at = { x: MOUSE.x, y: 0.092, z: MOUSE.z + 0.28 };
  mesh(scene, body, new THREE.MeshPhysicalMaterial({ color: col('#1b1c21'), roughness: 0.38, clearcoat: 0.5, clearcoatRoughness: 0.3 }), { p: [at.x, at.y, at.z] });
  const wheel = group(scene, at.x, at.y + 0.16, at.z - 0.24);
  mesh(wheel, new THREE.CylinderGeometry(0.085, 0.085, 0.07, 32), M.rubber, { r: [0, 0, Math.PI / 2] });
  for (let i = 0; i < 22; i++) {
    const a = (i / 22) * Math.PI * 2;
    mesh(wheel, new THREE.BoxGeometry(0.074, 0.007, 0.012), M.gunmetal, { p: [0, Math.sin(a) * 0.085, Math.cos(a) * 0.085], r: [-a, 0, 0], cast: false });
  }
  mesh(wheel, new THREE.TorusGeometry(0.087, 0.006, 6, 32), M.brass, { p: [0.038, 0, 0], r: [0, Math.PI / 2, 0] });
  mesh(scene, tube([V(at.x, at.y + 0.1, at.z - 0.53), V(at.x, at.y + 0.155, at.z - 0.36), V(at.x, at.y + 0.162, at.z - 0.14)], 0.005, 16, 5), M.black, { cast: false });
  mesh(scene, tube([V(at.x, 0.09, at.z - 0.54), V(at.x - 0.1, 0.05, at.z - 1.2), V(at.x - 0.9, 0.03, at.z - 2.2), V(1.9, 0.03, -1.9), V(1.7, -0.4, -2.75)], 0.024, 56, 6), M.rubber);
}

// ---- coffee -------------------------------------------------------------------------------
// Thin turbulent threads that rise, stretch and fray; scrolls a whole number of cells per loop.
function vapour(scene) {
  const r = rng(21);
  for (let i = 0; i < 5; i++) {
    const geo = new THREE.PlaneGeometry(0.85, 3.2, 10, 48);
    geo.translate(0, 1.6, 0);
    const mat = new THREE.ShaderMaterial({
      uniforms: { uTime: clock, uSeed: { value: r() * 17 } },
      transparent: true, depthWrite: false, side: THREE.DoubleSide,
      blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
      vertexShader: `varying vec2 vUv; uniform float uTime, uSeed;
        void main(){ vUv = uv;
          vec3 base = (modelMatrix*vec4(0.0,0.0,0.0,1.0)).xyz;
          vec3 side = normalize(cross(vec3(0.0,1.0,0.0), cameraPosition - base));
          float ph = uTime/${DUR.toFixed(1)}*6.2831853;
          float sway = (sin(uv.y*6.0 - ph*12.0 + uSeed)*0.2 + sin(uv.y*14.0 - ph*21.0 + uSeed*2.0)*0.07)*uv.y;
          vec3 w = base + side*(position.x*(0.5 + uv.y*1.25) + sway) + vec3(0.0, position.y, 0.0);
          gl_Position = projectionMatrix*viewMatrix*vec4(w, 1.0); }`,
      fragmentShader: `varying vec2 vUv; uniform float uTime, uSeed;
        float h(vec2 p){ p.y = mod(p.y, 40.0); return fract(sin(dot(p, vec2(41.3, 289.1)) + uSeed)*43758.5453); }
        float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
        void main(){
          vec2 p = vec2(vUv.x*3.2, vUv.y*5.0 - uTime*40.0/${DUR.toFixed(1)});
          vec2 q = vec2(n(p), n(p + vec2(5.2, 0.0)));
          vec2 s = p + (q - 0.5)*vec2(1.9, 0.0);
          float f = n(s*vec2(1.7, 1.0))*0.62 + n(s*vec2(3.4, 2.0))*0.38;
          float thread = pow(1.0 - abs(f*2.0 - 1.0), 5.0);
          float body = smoothstep(0.35, 0.9, f);
          float edge = smoothstep(0.0, 0.32, vUv.x)*smoothstep(1.0, 0.68, vUv.x);
          float rise = smoothstep(0.0, 0.07, vUv.y)*smoothstep(1.0, 0.22, vUv.y);
          gl_FragColor = vec4(vec3(0.82, 0.77, 0.72), (thread*0.2 + body*0.1)*edge*rise); }`,
    });
    const m = new THREE.Mesh(geo, mat);
    m.position.set(MUG.x + (r() - 0.5) * 0.4, 1.36, MUG.z + (r() - 0.5) * 0.4);
    m.renderOrder = 5;
    m.frustumCulled = false;
    scene.add(m);
  }
}

function mug(scene, M) {
  const body = lathe([[0, 0.015], [0.45, 0.015], [0.55, 0.025], [0.6, 0.07], [0.628, 0.18], [0.632, 0.7], [0.634, 1.24], [0.636, 1.305], [0.622, 1.348], [0.597, 1.368], [0.57, 1.358], [0.556, 1.32], [0.55, 1.1], [0.545, 0.34], [0.49, 0.22], [0, 0.2]], 96);
  const p = body.attributes.position, uv = body.attributes.uv;
  for (let i = 0; i < p.count; i++) uv.setY(i, p.getY(i) / 1.4);
  mesh(scene, body, M.glaze, { p: [MUG.x, 0.08, MUG.z] });
  const handle = mesh(scene, tube([V(0.6, 1.12, 0), V(0.92, 1.12, 0), V(1.09, 0.9, 0), V(1.04, 0.56, 0), V(0.86, 0.34, 0), V(0.6, 0.33, 0)], (u) => 0.078 + 0.035 * Math.pow(Math.abs(u * 2 - 1), 6), 64, 20), M.glaze, { p: [MUG.x, 0.08, MUG.z] });
  handle.scale.z = 1.35;
  mesh(scene, new THREE.CylinderGeometry(0.92, 0.9, 0.08, 72), M.cork, { p: [MUG.x, 0.04, MUG.z] });
  mesh(scene, new THREE.TorusGeometry(0.906, 0.014, 8, 96), M.leather, { p: [MUG.x, 0.072, MUG.z], r: [Math.PI / 2, 0, 0], cast: false });
  liquid(scene, { x: MUG.x, y: 1.34, z: MUG.z, r: 0.556, a: '#170a05', b: '#a5672f' });
  const r = rng(77);
  const bubbles = [];
  for (let i = 0; i < 150; i++) {
    const cluster = i < 100 ? 2.3 + (r() - 0.5) * 1.7 : r() * Math.PI * 2;
    const rad = 0.545 - Math.pow(r(), 2.2) * (i < 100 ? 0.17 : 0.05);
    bubbles.push({ p: V(MUG.x + Math.cos(cluster) * rad, 1.341, MUG.z + Math.sin(cluster) * rad), s: 0.004 + Math.pow(r(), 3) * 0.017 });
  }
  instanced(scene, new THREE.SphereGeometry(1, 10, 6, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshPhysicalMaterial({ color: col('#b98552'), roughness: 0.08, clearcoat: 1 }), bubbles);
  vapour(scene);
  // teaspoon on the coaster's edge
  const spoon = group(scene, MUG.x + 0.72, 0.105, MUG.z + 0.62, -0.62);
  mesh(spoon, new THREE.SphereGeometry(0.17, 32, 16, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2), M.plain('#c9ccd2', 0.18, 1, { side: THREE.DoubleSide }), { p: [0, 0.055, 0], s: [0.72, 0.4, 1.0] });
  mesh(spoon, tube([V(0, 0.05, -0.15), V(0, 0.045, -0.3), V(0, 0.012, -0.55), V(0, 0.012, -0.98)], (u) => 0.016 + 0.024 * u * u, 40, 10), M.steel);
}

// ---- lamp ---------------------------------------------------------------------------------
function knob(parent, M, at, radius, depth, axis) {
  const g = new THREE.Group();
  g.position.copy(at);
  g.quaternion.setFromUnitVectors(UP, axis.clone().normalize());
  parent.add(g);
  mesh(g, lathe([[0, -depth / 2], [radius * 0.92, -depth / 2], [radius, -depth * 0.32], [radius, depth * 0.32], [radius * 0.92, depth / 2], [radius * 0.6, depth / 2], [radius * 0.5, depth * 0.62], [0, depth * 0.64]], 40), M.brass);
  const teeth = [];
  const n = Math.round(radius * 220);
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2;
    teeth.push({ p: V(Math.sin(a) * radius, 0, Math.cos(a) * radius), r: [0, a, 0], s: [radius * 0.07, depth * 0.62, 0.014] });
  }
  instanced(g, new THREE.BoxGeometry(1, 1, 1), M.brass, teeth);
}

function lamp(scene, M) {
  const { base, elbow, head, aim } = LAMP;
  const at = [base.x, 0, base.z];
  mesh(scene, lathe([[0, 0.01], [0.98, 0.01], [1.0, 0.05], [0.99, 0.11], [0.93, 0.15], [0.86, 0.16], [0.82, 0.2], [0.66, 0.235], [0.34, 0.26], [0.2, 0.3], [0.17, 0.4], [0, 0.4]], 96), M.brass, { p: at });
  mesh(scene, new THREE.CylinderGeometry(0.96, 0.96, 0.02, 64), M.leather, { p: [base.x, 0.01, base.z], cast: false });
  mesh(scene, new THREE.TorusGeometry(0.76, 0.011, 8, 96), M.gunmetal, { p: [base.x, 0.212, base.z], r: [Math.PI / 2, 0, 0] });
  knob(scene, M, V(base.x + 0.4, 0.31, base.z + 0.46), 0.13, 0.1, UP);
  rod(scene, V(base.x - 0.2, 0.24, base.z + 0.58), V(base.x - 0.26, 0.42, base.z + 0.66), 0.028, M.steel);
  mesh(scene, new THREE.SphereGeometry(0.045, 16, 12), M.steel, { p: [base.x - 0.26, 0.42, base.z + 0.66] });

  const root = V(base.x, 0.36, base.z);
  const side = V(0, 0, 1);
  for (const [a, b] of [[root, elbow], [elbow, head]]) {
    const dir = b.clone().sub(a).normalize();
    const out = V().crossVectors(dir, side).normalize();
    for (const dz of [-0.14, 0.14]) {
      rod(scene, a.clone().addScaledVector(side, dz), b.clone().addScaledVector(side, dz), 0.045, M.brass, 24);
      // balancing spring with its two hooks
      const from = a.clone().lerp(b, 0.1).addScaledVector(side, dz), to = a.clone().lerp(b, 0.56).addScaledVector(side, dz);
      const s0 = from.clone().addScaledVector(out, 0.15), s1 = to.clone().addScaledVector(out, 0.15);
      mesh(scene, coil([s0, s0.clone().lerp(s1, 0.5), s1], 0.04, 0.009, 46, 5), M.steel);
      rod(scene, from, s0, 0.012, M.steel, 8);
      rod(scene, to, s1, 0.012, M.steel, 8);
    }
    for (const k of [0.1, 0.56, 0.9]) rod(scene, a.clone().lerp(b, k).addScaledVector(side, -0.17), a.clone().lerp(b, k).addScaledVector(side, 0.17), 0.028, M.gunmetal, 12);
  }
  for (const p of [root, elbow, head]) {
    rod(scene, p.clone().addScaledVector(side, -0.23), p.clone().addScaledVector(side, 0.23), 0.07, M.gunmetal);
    knob(scene, M, p.clone().addScaledVector(side, 0.29), 0.15, 0.11, side);
    knob(scene, M, p.clone().addScaledVector(side, -0.27), 0.11, 0.08, side.clone().negate());
  }
  // braided flex, looped along the arm and away off the back of the desk
  mesh(scene, tube([head.clone().add(V(-0.12, 0.2, 0)), head.clone().lerp(elbow, 0.3).add(V(-0.3, 0.18, 0.05)), head.clone().lerp(elbow, 0.75).add(V(-0.25, 0.14, 0)), elbow.clone().add(V(-0.33, 0.05, 0)), elbow.clone().lerp(root, 0.5).add(V(-0.24, 0, -0.05)), V(base.x - 0.35, 0.5, base.z - 0.2), V(base.x - 0.75, 0.08, base.z - 0.7), V(base.x - 0.9, 0.04, -2.4), V(base.x - 0.9, -0.6, -2.75)], 0.032, 120, 8), M.rubber);

  const aimDir = aim.clone().sub(head).normalize();
  const shade = new THREE.Group();
  shade.position.copy(head);
  shade.quaternion.setFromUnitVectors(V(0, -1, 0), aimDir);
  scene.add(shade);
  mesh(shade, lathe([[0.985, -1.17], [0.975, -1.1], [0.93, -1.03], [0.7, -0.68], [0.5, -0.42], [0.35, -0.24], [0.3, -0.1], [0.3, 0.06], [0.26, 0.1], [0.24, 0.22], [0.17, 0.27], [0.07, 0.29], [0, 0.29]], 96), M.brassShell, { cast: false });
  mesh(shade, lathe([[0, 0.02], [0.24, -0.02], [0.32, -0.24], [0.48, -0.43], [0.68, -0.69], [0.9, -1.04], [0.95, -1.13]], 96),
    new THREE.MeshBasicMaterial({ color: col('#ffbc6e', 1.5), side: THREE.BackSide }), { cast: false });
  mesh(shade, new THREE.TorusGeometry(0.975, 0.024, 10, 96), M.brass, { p: [0, -1.155, 0], r: [Math.PI / 2, 0, 0], cast: false });
  mesh(shade, new THREE.TorusGeometry(0.305, 0.016, 8, 64), M.brass, { p: [0, -0.06, 0], r: [Math.PI / 2, 0, 0], cast: false });
  const slots = [];
  for (let i = 0; i < 18; i++) {
    const a = (i / 18) * Math.PI * 2;
    slots.push({ p: V(Math.sin(a) * 0.302, 0.0, Math.cos(a) * 0.302), r: [0, a, 0], s: [0.035, 0.1, 0.012] });
  }
  instanced(shade, new THREE.BoxGeometry(1, 1, 1), new THREE.MeshBasicMaterial({ color: col('#ff9a3c', 3) }), slots);
  // an old filament bulb: socket, glass and a glowing hairpin coil
  mesh(shade, new THREE.CylinderGeometry(0.11, 0.11, 0.22, 24), M.steel, { p: [0, -0.18, 0], cast: false });
  mesh(shade, lathe([[0.09, -0.28], [0.13, -0.38], [0.24, -0.56], [0.25, -0.68], [0.2, -0.8], [0.1, -0.87], [0, -0.89]], 48), glassMaterial('#ffd9a8', 0.22), { cast: false });
  const glow = new THREE.MeshBasicMaterial({ color: col('#ffd9a0', 14) });
  mesh(shade, coil([V(-0.1, -0.72, 0), V(-0.04, -0.58, 0.03), V(0.04, -0.58, -0.03), V(0.1, -0.72, 0)], 0.022, 0.006, 20, 5), glow, { cast: false });
  for (const x of [-0.1, 0.1]) rod(shade, V(x, -0.72, 0), V(x * 0.4, -0.32, 0), 0.006, M.steel, 6, { cast: false });
  return aimDir;
}

// ---- monitor ------------------------------------------------------------------------------
function monitor(scene, M) {
  curvedFrame(scene, M.gunmetal, { t: 0.17, d: 0.34, z: -0.07 });
  curvedFrame(scene, M.alu, { t: 0.035, d: 0.38, z: -0.09, grow: 0.17, r: 0.015 });
  curvedFrame(scene, M.black, { t: 0.028, d: 0.05, z: 0.09, r: 0.008 });
  const back = roundedBox(SCREEN.w + 0.3, SCREEN.h + 0.3, 0.14, 0.05, 2, 40);
  back.translate(0, SCREEN.cy, -0.27);
  mesh(scene, bend(back), M.gunmetal);
  const neck = flat(slab(roundRect(0.78, 0.24, 0.1), 2.6, 0.03));
  mesh(scene, neck, M.alu, { p: [0, 1.45, -0.62] });
  mesh(scene, new THREE.TorusGeometry(0.16, 0.035, 12, 40), M.black, { p: [0, 0.72, -0.49] });
  mesh(scene, flat(slab(roundRect(3.2, 1.75, 0.3), 0.13, 0.05)), M.alu, { p: [0, 0.075, -0.62] });
  for (const x of [-1.35, 1.35]) mesh(scene, new THREE.CylinderGeometry(0.05, 0.05, 0.012, 20), M.black, { p: [x, 0.142, 0.05] });

  const chin = SCREEN.cy - SCREEN.h / 2 - 0.09;
  const logo = canvasTexture(512, 64, (g, w, h) => {
    g.strokeStyle = '#fff'; g.lineWidth = 6;
    for (let i = 0; i < 3; i++) g.strokeRect(14 + i * 9, 10 + i * 7, 64 - i * 18, 44 - i * 14);
    g.fillStyle = '#fff'; g.font = '600 34px "Segoe UI", "DejaVu Sans", Arial, sans-serif'; g.textBaseline = 'middle';
    g.fillText('D R O S T E', 108, h / 2 + 2);
  });
  mesh(scene, new THREE.PlaneGeometry(1.0, 0.125), new THREE.MeshStandardMaterial({ color: col('#8d909a'), map: logo, transparent: true, metalness: 0.8, roughness: 0.35, depthWrite: false }), { p: [0, chin - 0.005, 0.104], cast: false });
  mesh(scene, new THREE.SphereGeometry(0.022, 12, 8), new THREE.MeshBasicMaterial({ color: col('#58a6ff', 5) }), { p: [3.55, chin, 0.275], cast: false });
  for (let i = 0; i < 3; i++) mesh(scene, new THREE.CylinderGeometry(0.03, 0.03, 0.025, 16), M.black, { p: [2.7 + i * 0.17, chin - 0.01, 0.27], r: [Math.PI / 2, 0, 0], cast: false });

  const top = SCREEN.cy + SCREEN.h / 2 + 0.2;
  const cam = group(scene, 0, top + 0.13, -0.02);
  mesh(cam, roundedBox(1.0, 0.24, 0.28, 0.1), M.black);
  mesh(cam, new THREE.TorusGeometry(0.085, 0.016, 10, 40), M.steel, { p: [0, 0, 0.142] });
  mesh(cam, new THREE.SphereGeometry(0.075, 32, 20), new THREE.MeshPhysicalMaterial({ color: col('#0a1430'), roughness: 0.02, clearcoat: 1, metalness: 0.4 }), { p: [0, 0, 0.12], s: [1, 1, 0.45] });
  mesh(cam, new THREE.SphereGeometry(0.014, 8, 6), new THREE.MeshBasicMaterial({ color: col('#52ff8a', 3) }), { p: [0.3, 0, 0.145], cast: false });
  mesh(scene, roundedBox(0.4, 0.14, 0.34, 0.03), M.black, { p: [0, top + 0.005, -0.12] });

  // notes stuck to the bottom bezel, curling a little; they stay below the glass, or the pass through it would cut them off
  for (const [x, y, rz, color, seed] of [[3.5, 0.9, -0.07, '#f4d35e', 3], [-3.62, 0.9, 0.09, '#f29e8e', 8]]) {
    const note = new THREE.PlaneGeometry(0.6, 0.6, 1, 10);
    const p = note.attributes.position;
    for (let i = 0; i < p.count; i++) p.setZ(i, 0.07 * Math.pow(Math.max(0, -p.getY(i) / 0.3), 2.5));
    note.computeVertexNormals();
    mesh(scene, note, new THREE.MeshStandardMaterial({ map: sticky(seed, color), roughness: 0.85, side: THREE.DoubleSide }), { p: [x, y - 0.12, 0.3], r: [0, x > 0 ? -0.09 : 0.09, rz] });
  }
}

// ---- stationery ---------------------------------------------------------------------------
function notebook(scene, M) {
  const g = group(scene, -4.95, 0, 3.55, 0.2);
  mesh(g, planarUV(flat(slab(roundRect(2.66, 2.12, 0.07), 0.07, 0.02)), 0.5, 0.5), M.leather, { p: [0, 0.035, 0] });
  const edges = pageEdges();
  for (const side of [-1, 1]) {
    const lift = (x) => 0.082 + 0.085 * Math.sin(Math.min(1, x / 1.24) * Math.PI * 0.62) * (1 - 0.35 * (x / 1.24));
    const leaf = new THREE.PlaneGeometry(1.24, 1.96, 28, 1);
    leaf.rotateX(-Math.PI / 2);
    const p = leaf.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i) + side * 0.62;
      p.setXYZ(i, x, lift(Math.abs(x)), p.getZ(i));
    }
    leaf.computeVertexNormals();
    mesh(g, leaf, new THREE.MeshStandardMaterial({ color: col('#8f887e'), map: page(side > 0 ? 41 : 7, side > 0), normalMap: M.sets.paper.normalMap, normalScale: new THREE.Vector2(0.4, 0.4), roughness: 0.9 }), { cast: false });
    // the stacked edges of the pages
    const profile = [[0, 0.06]];
    for (let i = 0; i <= 14; i++) { const x = (1.24 * i) / 14; profile.push([side * x, lift(x) - 0.002]); }
    profile.push([side * 1.24, 0.06]);
    if (side < 0) profile.reverse();
    const block = new THREE.ShapeGeometry(new THREE.Shape(profile.map(([x, y]) => new THREE.Vector2(x, y))));
    mesh(g, block, new THREE.MeshStandardMaterial({ map: edges, roughness: 0.9, side: THREE.DoubleSide }), { p: [0, 0, 0.98], cast: false });
  }
  mesh(g, tube([V(0.06, 0.09, -0.98), V(0.1, 0.1, 0.5), V(0.14, 0.09, 1.04), V(0.3, 0.02, 1.34)], 0.022, 24, 6), new THREE.MeshStandardMaterial({ color: col('#9c2330'), roughness: 0.6 }));

  // fountain pen across the pages
  const pen = group(scene, -4.3, 0.24, 3.85, 0.0);
  pen.rotation.set(Math.PI / 2, 0, -0.42);
  const lacquer = M.gloss('#0c1830', 0.22);
  mesh(pen, lathe([[0, -0.82], [0.045, -0.8], [0.065, -0.7], [0.07, 0.12], [0.064, 0.14]], 32), lacquer);
  mesh(pen, lathe([[0.075, 0.14], [0.078, 0.62], [0.062, 0.76], [0, 0.78]], 32), lacquer);
  for (const y of [0.15, 0.19, -0.66]) mesh(pen, new THREE.TorusGeometry(0.07, 0.01, 8, 32), M.brass, { p: [0, y, 0], r: [Math.PI / 2, 0, 0] });
  mesh(pen, roundedBox(0.028, 0.46, 0.016, 0.007), M.brass, { p: [0, 0.4, -0.09] });
  mesh(pen, new THREE.SphereGeometry(0.024, 12, 8), M.brass, { p: [0, 0.18, -0.092] });
}

function pencil(parent, M, { color, length = 1.7, sharpTop = true }) {
  const g = new THREE.Group();
  parent.add(g);
  mesh(g, new THREE.CylinderGeometry(0.052, 0.052, length, 6), M.gloss(color, 0.3), { p: [0, length / 2, 0] });
  mesh(g, new THREE.CylinderGeometry(0.018, 0.052, 0.19, 6), new THREE.MeshStandardMaterial({ color: col('#caa070'), roughness: 0.75, flatShading: true }), { p: [0, length + 0.095, 0] });
  mesh(g, new THREE.CylinderGeometry(0.001, 0.018, 0.075, 8), M.plain('#33353c', 0.3, 0.7), { p: [0, length + 0.227, 0] });
  mesh(g, new THREE.CylinderGeometry(0.056, 0.056, 0.15, 16), M.brass, { p: [0, -0.06, 0] });
  mesh(g, new THREE.CylinderGeometry(0.05, 0.05, 0.12, 16), new THREE.MeshStandardMaterial({ color: col('#c8707a'), roughness: 0.9 }), { p: [0, -0.19, 0] });
  if (!sharpTop) g.rotation.x = Math.PI;
  return g;
}

function stationery(scene, M) {
  const R = rng(55);
  // pencil cup
  const cx = 6.75, cz = 3.4;
  mesh(scene, lathe([[0, 0.0], [0.4, 0.0], [0.43, 0.04], [0.47, 0.98], [0.455, 1.01], [0.43, 0.98], [0.395, 0.08], [0, 0.08]], 64), M.gunmetal, { p: [cx, 0, cz] });
  mesh(scene, new THREE.TorusGeometry(0.455, 0.014, 8, 64), M.brass, { p: [cx, 1.0, cz], r: [Math.PI / 2, 0, 0] });
  ['#c9923a', '#8d2f22', '#2d5b73', '#d6c9a8', '#2f5a3c', '#c9923a', '#31323a'].forEach((color, i) => {
    const a = i * 0.9, holder = group(scene, cx + Math.cos(a) * 0.19, 0.34, cz + Math.sin(a) * 0.19);
    holder.rotation.set(Math.sin(a) * 0.2, R() * 3, -Math.cos(a) * 0.2);
    pencil(holder, M, { color, length: 1.25 + R() * 0.45 });
  });
  for (const s of [-1, 1]) {
    const blade = group(scene, cx - 0.05 + s * 0.06, 0.55, cz + 0.12);
    blade.rotation.z = -s * 0.09 - 0.05;
    mesh(blade, roundedBox(0.055, 0.8, 0.02, 0.01), M.steel, { p: [0, 0.15, s * 0.012] });
    mesh(blade, new THREE.TorusGeometry(0.14, 0.032, 10, 32), M.gloss('#7a1f18', 0.3), { p: [s * 0.09, 0.68, 0], s: [0.85, 1.15, 1] });
  }
  // a pencil laid down, its shavings and an eraser
  const loose = group(scene, 5.35, 0.052, 4.45);
  loose.rotation.set(0, 0.45, Math.PI / 2);
  pencil(loose, M, { color: '#c9923a', length: 1.5 });
  const curl = new THREE.TorusGeometry(0.055, 0.02, 3, 14, 4.2);
  curl.scale(1, 1, 0.25);
  const shavings = [];
  for (let i = 0; i < 26; i++) shavings.push({ p: V(6.0 + (R() - 0.5) * 0.75, 0.012 + R() * 0.01, 4.55 + (R() - 0.5) * 0.5), r: [-1.4 + R() * 0.5, R() * 6, R() * 6], s: 0.55 + R() * 0.7, c: col(i % 4 ? '#c99a62' : '#c9923a') });
  instanced(scene, curl, new THREE.MeshStandardMaterial({ roughness: 0.7, side: THREE.DoubleSide }), shavings);
  mesh(scene, roundedBox(0.46, 0.16, 0.24, 0.045), new THREE.MeshStandardMaterial({ color: col('#e6e0d4'), roughness: 0.85 }), { p: [4.9, 0.08, 4.65], r: [0, -0.5, 0] });
  mesh(scene, roundedBox(0.27, 0.168, 0.248, 0.02), M.gloss('#1f4a8c', 0.35), { p: [4.9, 0.08, 4.65], r: [0, -0.5, 0] });
  // crumbs, paper clips and loose change
  const crumbs = [];
  for (let i = 0; i < 90; i++) {
    const x = -2 + R() * 7.5, z = 4.15 + R() * 1.0;
    crumbs.push({ p: V(x, 0.006, z), r: [R() * 3, R() * 3, R() * 3], s: 0.006 + Math.pow(R(), 4) * 0.026, c: col(R() < 0.5 ? '#b98a50' : '#7a5530') });
  }
  instanced(scene, new THREE.IcosahedronGeometry(1, 0), new THREE.MeshStandardMaterial({ roughness: 0.8, flatShading: true }), crumbs);
  const clip = [[0.02, -0.13], [0.02, 0.1], [-0.04, 0.1], [-0.04, -0.15], [0.06, -0.15], [0.06, 0.15], [-0.065, 0.15], [-0.065, -0.07]];
  for (const [x, z, ry] of [[-2.85, 4.5, 0.7], [-2.5, 4.72, 2.4], [-3.55, 1.45, 1.2]]) {
    const c = group(scene, x, 0.012, z, ry);
    mesh(c, tube(new THREE.CatmullRomCurve3(clip.map(([a, b]) => V(a, 0, b)), false, 'catmullrom', 0.2), 0.009, 90, 6), M.steel);
  }
  for (const [x, z, r, m] of [[2.62, 1.28, 0.17, M.brass], [2.95, 1.52, 0.14, M.steel], [2.83, 1.12, 0.12, M.brass]]) {
    mesh(scene, lathe([[0, 0], [r, 0.004], [r, 0.028], [r * 0.92, 0.036], [r * 0.82, 0.028], [0, 0.03]], 48), m, { p: [x, 0, z] });
  }
}

function glasses(scene, M) {
  const g = group(scene, -3.9, 0.0, 1.35, 0.5);
  const wire = M.plain('#b9924e', 0.22, 1);
  const lens = glassMaterial('#bfe0ff', 0.12);
  for (const s of [-1, 1]) {
    const eye = group(g, 0, 0, 0);
    eye.position.set(s * 0.42, 0.28, 0);
    eye.rotation.x = -0.22;
    mesh(eye, new THREE.TorusGeometry(0.3, 0.021, 10, 64), wire, { s: [1.1, 0.88, 1] });
    mesh(eye, new THREE.CircleGeometry(0.295, 48), lens, { s: [1.1, 0.88, 1], cast: false });
    mesh(g, tube([V(s * 0.75, 0.34, -0.01), V(s * 0.8, 0.28, -0.18), V(s * 0.62, 0.08, -0.7), V(s * 0.16, 0.03, -0.92), V(-s * 0.3, 0.025, -0.78)], 0.018, 40, 8), wire);
    mesh(g, new THREE.SphereGeometry(0.032, 10, 8), wire, { p: [s * 0.14, 0.2, 0.07] });
  }
  mesh(g, tube([V(-0.1, 0.36, 0), V(0, 0.42, 0.015), V(0.1, 0.36, 0)], 0.019, 20, 8), wire);
}

function watch(scene, M) {
  const g = group(scene, 2.55, 0, 0.78, -0.55);
  mesh(g, lathe([[0, 0.02], [0.3, 0.02], [0.33, 0.05], [0.33, 0.13], [0.3, 0.16], [0.27, 0.15], [0, 0.15]], 64), M.steel);
  mesh(g, new THREE.CircleGeometry(0.268, 64), new THREE.MeshStandardMaterial({ map: watchDial(), roughness: 0.4 }), { p: [0, 0.153, 0], r: [-Math.PI / 2, 0, 0], cast: false });
  mesh(g, new THREE.SphereGeometry(0.4, 48, 16, 0, Math.PI * 2, 0, 0.74), glassMaterial('#ffffff', 0.08), { p: [0, -0.137, 0], cast: false });
  rod(g, V(0.33, 0.09, 0), V(0.41, 0.09, 0), 0.04, M.brass);
  for (const s of [-1, 1]) {
    const strap = new THREE.PlaneGeometry(0.32, 0.9, 1, 16);
    strap.rotateX(-Math.PI / 2);
    const p = strap.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const u = (p.getZ(i) * s) / 0.9 + 0.5;
      p.setXYZ(i, p.getX(i) * (1 - 0.18 * u), 0.012 + 0.08 * Math.pow(1 - u, 2), s * (0.29 + u * 0.82));
    }
    strap.computeVertexNormals();
    const m = M.leather.clone(); m.side = THREE.DoubleSide;
    mesh(g, planarUV(strap, 1.6, 1.6), m);
    for (const x of [-0.12, 0.12]) mesh(g, roundedBox(0.07, 0.06, 0.12, 0.025), M.steel, { p: [x, 0.07, s * 0.33] });
  }
  mesh(g, new THREE.TorusGeometry(0.14, 0.018, 8, 4), M.steel, { p: [0, 0.02, 1.1], r: [Math.PI / 2, 0, Math.PI / 4] });
}

function phone(scene, M) {
  const g = group(scene, -2.75, 0, 0.7, 0.28);
  mesh(g, flat(slab(roundRect(0.78, 1.56, 0.11), 0.085, 0.022)), M.plain('#2b2d36', 0.22, 0.9), { p: [0, 0.045, 0] });
  const screen = phoneScreen();
  mesh(g, new THREE.PlaneGeometry(0.71, 1.48), new THREE.MeshPhysicalMaterial({ color: col('#000000'), emissive: col('#ffffff', 0.55), emissiveMap: screen, roughness: 0.05, clearcoat: 1 }), { p: [0, 0.0895, 0], r: [-Math.PI / 2, 0, 0], cast: false });
  mesh(g, new THREE.CircleGeometry(0.022, 20), M.black, { p: [0, 0.0905, -0.66], r: [-Math.PI / 2, 0, 0], cast: false });
  // earbud case beside it
  const pod = group(scene, -1.85, 0, 0.35, -0.35);
  mesh(pod, roundedBox(0.62, 0.26, 0.5, 0.125, 6), M.gloss('#e8e6e0', 0.2), { p: [0, 0.13, 0] });
  mesh(pod, new THREE.BoxGeometry(0.625, 0.008, 0.5), M.plain('#9a978f', 0.5), { p: [0, 0.17, 0], cast: false });
  mesh(pod, new THREE.SphereGeometry(0.014, 8, 6), new THREE.MeshBasicMaterial({ color: col('#7aff9a', 4) }), { p: [0, 0.115, 0.252], cast: false });
}

// ---- books and plant ------------------------------------------------------------------------
function bookStack(scene, M) {
  const edges = pageEdges();
  const paper = new THREE.MeshStandardMaterial({ map: edges, roughness: 0.9 });
  let y = 0;
  [[2.5, 0.44, 1.8, '#1d3b57', 0.12, 2], [2.3, 0.3, 1.7, '#7a3b1c', -0.1, 7], [2.05, 0.38, 1.55, '#243f2d', 0.04, 4]].forEach(([w, h, d, color, rot, seed]) => {
    const g = group(scene, -7.35, y, 3.0, rot);
    const board = new THREE.MeshStandardMaterial({ color: col(color), roughness: 0.7, normalMap: M.sets.paper.normalMap });
    for (const dy of [0.022, h - 0.022]) mesh(g, roundedBox(w, 0.044, d, 0.018), board, { p: [0, dy, 0] });
    mesh(g, roundedBox(w - 0.14, h - 0.088, d - 0.12, 0.012), paper, { p: [0, h / 2, -0.045] });
    const label = spine(seed);
    label.center.set(0.5, 0.5); label.rotation = Math.PI / 2;
    const rounded = new THREE.CylinderGeometry(h / 2, h / 2, w, 24, 1, false, 0, Math.PI);
    rounded.rotateZ(Math.PI / 2);
    rounded.scale(1, 1, 0.34);
    mesh(g, rounded, new THREE.MeshStandardMaterial({ color: col(color), roughness: 0.7 }), { p: [0, h / 2, d / 2 - 0.03] });
    mesh(g, new THREE.PlaneGeometry(w * 0.86, h * 0.66), new THREE.MeshStandardMaterial({ map: label, roughness: 0.55 }), { p: [0, h / 2, d / 2 - 0.03 + h * 0.172], cast: false });
    y += h;
  });
  // a smaller notebook and a brass magnifier on top
  const top = group(scene, -7.3, y, 3.05, -0.35);
  mesh(top, roundedBox(1.05, 0.09, 1.3, 0.025), M.leather, { p: [0, 0.045, 0] });
  mesh(top, new THREE.TorusGeometry(0.3, 0.04, 12, 48), M.brass, { p: [0.1, 0.13, -0.15], r: [Math.PI / 2, 0, 0] });
  mesh(top, new THREE.CircleGeometry(0.29, 48), glassMaterial('#e8f4ff', 0.16), { p: [0.1, 0.13, -0.15], r: [-Math.PI / 2, 0, 0], cast: false });
  rod(top, V(0.32, 0.125, 0.06), V(0.72, 0.125, 0.46), 0.055, M.wood);
}

// a grid from stalk to tip, so the blade can curve, with deep rounded splits in its outline
function leafBlade(rows = 56, cols = 8) {
  const pos = [], uv = [], idx = [];
  for (let i = 0; i <= rows; i++) {
    const v = i / rows;
    let wide = 0.5 * Math.pow(Math.sin(Math.PI * Math.min(1, v * 0.93 + 0.05)), 0.62);
    for (const [at, depth, span] of [[0.27, 0.55, 0.035], [0.5, 0.62, 0.032], [0.72, 0.5, 0.028]]) wide *= 1 - depth * Math.exp(-Math.pow((v - at) / span, 2));
    for (let j = -cols; j <= cols; j++) {
      const u = j / cols, x = u * wide, sweep = Math.abs(u) * Math.abs(u) * 0.11; // splits run toward the tip
      const z = v * 1.04 + sweep * (1 - v);
      pos.push(x, 0.3 * x * x - 0.28 * z * z + 0.05 * z + 0.012 * Math.sin(v * 19) * Math.abs(u), z);
      uv.push(x + 0.5, z / 1.04);
    }
  }
  const n = cols * 2 + 1;
  for (let i = 0; i < rows; i++) {
    for (let j = 0; j < n - 1; j++) {
      const a = i * n + j, b = a + n;
      idx.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

function plant(scene, M) {
  const R = rng(61);
  const x = 6.6, z = -0.9;
  mesh(scene, lathe([[0, 0], [0.74, 0], [0.82, 0.12], [0.76, 0.14], [0.68, 0.09], [0, 0.09]], 64), M.terracotta, { p: [x, 0, z] });
  mesh(scene, lathe([[0, 0.09], [0.52, 0.09], [0.56, 0.14], [0.72, 1.06], [0.8, 1.08], [0.81, 1.28], [0.77, 1.31], [0.71, 1.27], [0.69, 1.1], [0, 1.1]], 64), M.terracotta, { p: [x, 0, z] });
  mesh(scene, new THREE.CircleGeometry(0.7, 48), M.plain('#160d08', 1), { p: [x, 1.15, z], r: [-Math.PI / 2, 0, 0], cast: false });
  const grit = [];
  for (let i = 0; i < 260; i++) {
    const a = R() * Math.PI * 2, d = Math.sqrt(R()) * 0.67;
    grit.push({ p: V(x + Math.cos(a) * d, 1.15 + R() * 0.035, z + Math.sin(a) * d), r: [R() * 6, R() * 6, 0], s: 0.018 + R() * 0.036, c: col(R() < 0.12 ? '#9a8a78' : '#2a1a10') });
  }
  instanced(scene, new THREE.DodecahedronGeometry(1, 0), new THREE.MeshStandardMaterial({ roughness: 0.95, flatShading: true }), grit);

  // broad split leaves, each cupped along its midrib, on their own stalks
  const blade = leafBlade();
  const skin = leafSkin();
  const leafMat = new THREE.MeshPhysicalMaterial({ map: skin, roughness: 0.42, clearcoat: 0.4, clearcoatRoughness: 0.35, side: THREE.DoubleSide });
  const stalk = M.plain('#2f4a26', 0.6);
  for (let i = 0; i < 19; i++) {
    const a = i * 2.4 + R() * 0.4, rise = 1.75 + (i / 19) * 1.9 + R() * 0.35, reach = 0.35 + (1 - i / 19) * 0.7;
    const tip = V(x + Math.cos(a) * reach, rise, z + Math.sin(a) * reach);
    mesh(scene, tube([V(x, 1.12, z), V(x + Math.cos(a) * reach * 0.25, rise * 0.86, z + Math.sin(a) * reach * 0.25), tip], (u) => 0.036 - 0.02 * u, 24, 8), stalk);
    const leaf = mesh(scene, blade, leafMat, { p: tip, s: 0.62 + (1 - i / 19) * 0.5 + R() * 0.2 });
    leaf.rotation.set(0.25 + R() * 0.45, Math.PI / 2 - a, (R() - 0.5) * 0.5, 'YXZ');
  }
}

export function buildDesk(scene, M, screen) {
  desk(scene, M);
  keyboard(scene, M);
  mouse(scene, M);
  mug(scene, M);
  const aimDir = lamp(scene, M);
  monitor(scene, M);
  notebook(scene, M);
  stationery(scene, M);
  glasses(scene, M);
  watch(scene, M);
  phone(scene, M);
  bookStack(scene, M);
  plant(scene, M);
  return { aimDir };
}
