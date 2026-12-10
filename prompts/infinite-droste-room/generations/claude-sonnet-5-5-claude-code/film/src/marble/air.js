// The air of the temple: the evening sky, the window shapes the sun is cut into, shafts of
// dusty light, candle flames, steam and drifting motes.
import * as THREE from 'three';
import { V, rng, backdrop, motes, additive, clock, DUR, NOISE } from '../common.js';
import { MUG } from '../layout.js';

// toward the sun: from high on the left, a little behind the viewer
export const SUN = V(-0.55, 0.6, 0.58).normalize();
export const SUN_AT = V(0, 0, -3);

// ---- the sky ------------------------------------------------------------------------------------
export function sky(scene) {
  backdrop(scene, `
    float h = d.y;
    float az = atan(d.x, -d.z);
    vec3 sun = normalize(vec3(-0.88, 0.04, -0.47));
    c = mix(vec3(0.72, 0.36, 0.16), vec3(0.07, 0.13, 0.32), smoothstep(-0.12, 0.14, h));
    float n = fbm(vec3(d.x*5.0, h*14.0, d.z*5.0));
    float n2 = fbm(vec3(d.x*14.0 + 3.0, h*36.0, d.z*14.0));
    float cloud = smoothstep(0.5, 0.68, n + 0.35*(n2 - 0.5));
    float under = smoothstep(0.45, 0.7, fbm(vec3(d.x*5.0, h*14.0 + 0.55, d.z*5.0)));
    vec3 lit = mix(vec3(0.98, 0.66, 0.42), vec3(0.34, 0.19, 0.22), under*0.85);
    c = mix(c, lit, cloud*smoothstep(-0.2, -0.1, h)*smoothstep(0.6, 0.2, h));
    float s = max(dot(d, sun), 0.0);
    c += vec3(0.45, 0.22, 0.08)*pow(s, 30.0) + vec3(2.0, 1.3, 0.6)*pow(s, 600.0);
    // far hills, then a nearer ridge with its cypresses and a campanile
    float ridge = -0.085 + 0.07*(fbm(vec3(az*6.0, 1.0, 0.0)) - 0.5);
    c = mix(c, mix(vec3(0.34, 0.24, 0.27), vec3(0.75, 0.45, 0.3), pow(s, 6.0)), smoothstep(ridge + 0.002, ridge - 0.002, h));
    float ridge2 = ridge - 0.045 + 0.05*(fbm(vec3(az*13.0, 4.0, 0.0)) - 0.5);
    vec3 near = vec3(0.13, 0.095, 0.075)*(0.8 + 0.5*fbm(vec3(az*60.0, h*60.0, 2.0)));
    c = mix(c, near, smoothstep(ridge2 + 0.002, ridge2 - 0.002, h));
    float k = az*52.0, cell = floor(k), f = fract(k) - 0.5;
    float top = ridge2 + 0.025 + 0.06*h31(vec3(cell, 5.0, 1.0));
    float cyp = step(0.6, h31(vec3(cell, 2.0, 7.0))) * step(h, top) * step(ridge2 - 0.03, h)
      * smoothstep(0.03, -0.03, abs(f) - 0.27*pow(clamp((top - h)/(top - ridge2 + 0.02), 0.0, 1.0), 0.6));
    c = mix(c, vec3(0.045, 0.048, 0.032), cyp);
    float tw = step(abs(az - 0.56), 0.012) * step(h, ridge2 + 0.075) * step(ridge2 - 0.02, h);
    tw = max(tw, step(abs(az - 0.56), 0.016*clamp((ridge2 + 0.1 - h)/0.025, 0.0, 1.0)) * step(ridge2 + 0.075, h) * step(h, ridge2 + 0.1));
    c = mix(c, vec3(0.5, 0.3, 0.2), tw);
    c = mix(c, vec3(0.085, 0.06, 0.042), smoothstep(-0.3, -0.45, h));
    // behind the viewer there are only reflections: the tall windows at the far end of the nave
    float back = smoothstep(0.02, 0.3, d.z);
    if (back > 0.0) {
      float g = atan(d.x, d.z)*3.1 + 0.5;
      float fx = fract(g) - 0.5;
      float head = 0.34 + 0.2*sqrt(max(0.0, 1.0 - pow(fx/0.24, 2.0)));
      float win = smoothstep(0.25, 0.22, abs(fx)) * smoothstep(-0.05, -0.02, h) * smoothstep(head + 0.02, head - 0.02, h);
      win *= smoothstep(0.012, 0.03, abs(fx)) * smoothstep(0.02, 0.06, abs(fract(h*6.5) - 0.5));
      vec3 hall = mix(vec3(0.1, 0.062, 0.036), vec3(0.3, 0.19, 0.1), smoothstep(-0.2, 0.7, h));
      hall *= 0.7 + 0.6*fbm(d*5.0);
      hall += vec3(0.5, 0.3, 0.13)*pow(max(0.0, 1.0 - abs(abs(fx) - 0.42)*9.0), 2.0);
      hall = mix(hall, vec3(3.4, 2.4, 1.35), win);
      hall += vec3(2.2, 1.35, 0.6)*pow(max(dot(d, normalize(vec3(0.15, 0.82, 0.55))), 0.0), 60.0);
      c = mix(c, hall, back);
    }`);
}

// ---- the sun's windows --------------------------------------------------------------------------
/**
 * An unseen screen between the sun and the temple, pierced like a clerestory. The openings are
 * drawn where their light should land on the back wall, then carried up the sun's rays.
 */
export function gobo(scene) {
  const v2 = ([x, y]) => new THREE.Vector2(x, y);
  const shape = new THREE.Shape([[-90, -70], [90, -70], [90, 90], [-90, 90]].map(v2));
  const hole = (pts) => shape.holes.push(new THREE.Path(pts.map(v2)));
  // the broad opening that falls on the altar table
  hole([[-3.6, -17], [25, -17], [26, -4], [17, 1.6], [9, 3.4], [2, 2.2], [-3.6, -4.5]]);
  // tall leaded lights: x0 is the left edge at the head, lean is the rake per unit of fall
  const lancet = (x0, top, w, bottom, cols, rows, lean = 0.62, bar = 0.34) => {
    const pw = w / cols, ph = (top - bottom) / rows, R = w / 2;
    const at = (u, y) => [x0 + u + (top - y) * lean, y];
    const headY = (u) => top - R + Math.sqrt(Math.max(0, R * R - (u - R) * (u - R)));
    for (let i = 0; i < cols; i++) {
      for (let j = 0; j < rows; j++) {
        const u0 = i * pw + bar / 2, u1 = (i + 1) * pw - bar / 2;
        const y0 = top - (j + 1) * ph + bar / 2, y1 = top - j * ph - bar / 2;
        const upper = [];
        for (let k = 0; k <= 8; k++) {
          const u = u1 - ((u1 - u0) * k) / 8;
          upper.push(at(u, j === 0 ? Math.max(y0 + 0.2, headY(u) - bar / 2) : y1));
        }
        hole([at(u0, y0), at(u1, y0), ...upper]);
      }
    }
  };
  lancet(-41, 16, 6.0, -5, 2, 6);
  lancet(-28.5, 16.5, 7.6, -9, 3, 7);
  lancet(-12.5, 18.5, 7.4, 4.4, 3, 4);
  lancet(3.6, 19.5, 6.4, 3.9, 2, 4);
  // two more for the pavement
  lancet(-34, -18.5, 9, -29, 3, 3, 0.62, 0.45);
  lancet(-19, -19, 11, -30, 4, 3, 0.62, 0.45);

  const g = new THREE.ShapeGeometry(shape);
  const p = g.attributes.position, q = V(0, 0, 0);
  for (let i = 0; i < p.count; i++) {
    q.set(p.getX(i), p.getY(i), -9);
    q.addScaledVector(SUN, 42 - q.clone().sub(SUN_AT).dot(SUN));
    p.setXYZ(i, q.x, q.y, q.z);
  }
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false, side: THREE.DoubleSide }));
  m.castShadow = true;
  m.frustumCulled = false;
  scene.add(m);
}

/** Shapes the sun's shadow box to what the camera can actually see. */
export function fitShadow(light) {
  const points = [];
  for (const x of [-37, 29]) for (const y of [-9, 19.5]) points.push(V(x, y, -11));
  for (const x of [-31, 24]) for (const z of [-11, 13]) points.push(V(x, -8, z));
  for (const x of [-15, 15]) for (const z of [-3, 7]) points.push(V(x, 8, z));
  const z = light.position.clone().sub(light.target.position).normalize();
  const x = V(0, 1, 0).cross(z).normalize(), y = z.clone().cross(x);
  const lo = [1e9, 1e9], hi = [-1e9, -1e9];
  let far = 0;
  for (const p of points) {
    const d = p.clone().sub(light.position);
    [d.dot(x), d.dot(y)].forEach((v, i) => { lo[i] = Math.min(lo[i], v); hi[i] = Math.max(hi[i], v); });
    far = Math.max(far, -d.dot(z));
  }
  const c = light.shadow.camera;
  c.left = lo[0]; c.right = hi[0]; c.bottom = lo[1]; c.top = hi[1];
  c.near = 1; c.far = far + 4;
  c.updateProjectionMatrix();
}

// ---- shafts of light ----------------------------------------------------------------------------
function sunbeams(scene) {
  // where each shaft meets the wall, its width, length and strength
  const list = [
    [-31, 5, 3.6, 13, 1.0], [-33, 1, 1.3, 12, 0.8],
    [-19.5, 8, 4.6, 14, 1.0], [-15.5, 2, 1.7, 12, 0.9], [-22, 11, 1.2, 11, 0.7],
    [-4.5, 11, 3.8, 12, 0.7], [-2.5, 8.4, 1.3, 12, 0.6],
    [12.4, 10.4, 3.4, 12, 0.7], [14.4, 8.6, 1.2, 11, 0.6],
  ];
  const quad = new THREE.PlaneGeometry(1, 1);
  const g = new THREE.InstancedBufferGeometry();
  g.index = quad.index;
  g.setAttribute('position', quad.attributes.position);
  g.setAttribute('uv', quad.attributes.uv);
  g.setAttribute('aFrom', new THREE.InstancedBufferAttribute(new Float32Array(list.flatMap(([x, y]) => [x, y, -10])), 3));
  g.setAttribute('aShape', new THREE.InstancedBufferAttribute(new Float32Array(list.flatMap(([, , w, len, k], i) => [w, len, k, i * 3.7])), 4));
  g.instanceCount = list.length;
  const mat = additive(new THREE.ShaderMaterial({
    uniforms: { uTime: clock, uSun: { value: SUN } },
    side: THREE.DoubleSide, forceSinglePass: true,
    vertexShader: `attribute vec3 aFrom; attribute vec4 aShape; uniform vec3 uSun; varying vec2 vUv; varying float vSeed, vK;
      void main(){
        vec3 mid = aFrom + uSun*aShape.y*0.5;
        vec3 side = normalize(cross(uSun, cameraPosition - mid));
        vec3 w = aFrom + uSun*aShape.y*uv.y + side*(uv.x - 0.5)*aShape.x;
        vUv = uv; vSeed = aShape.w;
        // gone before the camera reaches the glass
        vK = aShape.z * smoothstep(6.8, 11.0, distance(cameraPosition, vec3(0.0, 3.4, 0.0)));
        gl_Position = projectionMatrix*viewMatrix*vec4(w, 1.0); }`,
    fragmentShader: `varying vec2 vUv; varying float vSeed, vK; uniform float uTime; ${NOISE}
      void main(){
        float ph = uTime/${DUR.toFixed(1)}*6.2831853;
        float x = vUv.x - 0.5;
        float edge = max(0.0, exp(-x*x*16.0) - 0.0183);
        float streak = 0.25 + 1.5*vnoise(vec3(vUv.x*11.0 + vSeed, cos(ph*2.0)*1.3 + vUv.y*0.7, sin(ph*2.0)*1.3));
        float ends = smoothstep(0.0, 0.3, vUv.y)*smoothstep(1.0, 0.5, vUv.y);
        gl_FragColor = vec4(1.0, 0.68, 0.34, edge*streak*ends*vK*0.15); }`,
  }));
  const m = new THREE.Mesh(g, mat);
  m.frustumCulled = false;
  m.renderOrder = 4;
  scene.add(m);
}

// ---- candle flames ------------------------------------------------------------------------------
function instancedQuad(list, lift) {
  const quad = new THREE.PlaneGeometry(1, 1);
  quad.translate(0, lift, 0);
  const g = new THREE.InstancedBufferGeometry();
  g.index = quad.index;
  g.setAttribute('position', quad.attributes.position);
  g.setAttribute('uv', quad.attributes.uv);
  g.setAttribute('aAt', new THREE.InstancedBufferAttribute(new Float32Array(list.flatMap((f) => [f.x, f.y, f.z])), 3));
  g.setAttribute('aPrm', new THREE.InstancedBufferAttribute(new Float32Array(list.flatMap((f) => [f.s, f.seed])), 2));
  g.instanceCount = list.length;
  return g;
}

// every term is a whole number of cycles per loop
const FLICKER = `float ph = uTime/${DUR.toFixed(1)}*6.2831853;
  float fl = 0.55*sin(ph*217.0 + aPrm.y*31.0) + 0.3*sin(ph*391.0 + aPrm.y*57.0) + 0.15*sin(ph*83.0 + aPrm.y*11.0);`;

function candleFlames(scene, list) {
  const flame = additive(new THREE.ShaderMaterial({
    uniforms: { uTime: clock },
    vertexShader: `attribute vec3 aAt; attribute vec2 aPrm; uniform float uTime; varying vec2 vUv;
      void main(){ ${FLICKER}
        vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), cameraPosition - aAt));
        float tall = aPrm.x*(1.5 + 0.2*fl);
        float lean = sin(ph*151.0 + aPrm.y*19.0)*0.09*aPrm.x*uv.y*uv.y;
        vec3 w = aAt + side*(position.x*aPrm.x*0.85 + lean) + vec3(0.0, (position.y - 0.12)*tall, 0.0);
        vUv = uv;
        gl_Position = projectionMatrix*viewMatrix*vec4(w, 1.0); }`,
    fragmentShader: `varying vec2 vUv;
      void main(){
        float y = vUv.y, x = (vUv.x - 0.5)*2.0;
        float w = 1.35*pow(max(y, 0.0), 0.55)*pow(max(0.0, 1.0 - y), 0.95) + 0.02;
        float d = abs(x)/w;
        float body = smoothstep(1.0, 0.45, d);
        float core = smoothstep(0.75, 0.1, length(vec2(x*2.1, (y - 0.32)*2.4)));
        vec3 c = mix(vec3(1.9, 0.62, 0.1), vec3(3.2, 1.7, 0.5), smoothstep(0.85, 0.15, d));
        c = mix(c, vec3(6.5, 5.0, 2.8), core);
        c = mix(vec3(0.2, 0.4, 1.4), c, smoothstep(0.04, 0.22, y));
        gl_FragColor = vec4(c, body*smoothstep(1.0, 0.75, y)); }`,
  }));
  // the glow round each flame is left to the bloom pass: cards of overlapping halo made the
  // frame differ by a level here and there from one rendering to the next
  const m = new THREE.Mesh(instancedQuad(list, 0.5), flame);
  m.frustumCulled = false;
  m.renderOrder = 6;
  scene.add(m);
}

// ---- steam off the basin ------------------------------------------------------------------------
// Thin turbulent threads that rise, stretch and fray; each scrolls a whole number of cells per loop.
// All of them are composed in one shader on one card: several overlapping cards made the frame
// differ by a level here and there from one rendering to the next.
function vapour(scene) {
  const r = rng(33);
  const wisps = Array.from({ length: 5 }, () => new THREE.Vector2(r() * 17, (r() - 0.5) * 0.7));
  const geo = new THREE.PlaneGeometry(2.0, 2.6, 16, 48);
  geo.translate(0, 1.3, 0);
  const mat = new THREE.ShaderMaterial({
    uniforms: { uTime: clock, uWisps: { value: wisps } },
    transparent: true, depthWrite: false, side: THREE.DoubleSide, forceSinglePass: true,
    blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    vertexShader: `varying vec2 vUv; varying float vX;
      void main(){ vUv = uv;
        vec3 base = (modelMatrix*vec4(0.0,0.0,0.0,1.0)).xyz;
        vec3 side = normalize(cross(vec3(0.0,1.0,0.0), cameraPosition - base));
        vX = position.x*(0.45 + uv.y*1.15);
        vec3 w = base + side*vX + vec3(0.0, position.y, 0.0);
        gl_Position = projectionMatrix*viewMatrix*vec4(w, 1.0); }`,
    fragmentShader: `varying vec2 vUv; varying float vX; uniform float uTime; uniform vec2 uWisps[5];
      float seed;
      float h(vec2 p){ p.y = mod(p.y, 40.0); p = fract((p + seed)*vec2(0.3183, 0.3679)); p += dot(p, p + 19.19); return fract(p.x*p.y*47.0); }
      float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
      void main(){
        float ph = uTime/${DUR.toFixed(1)}*6.2831853;
        float rise = smoothstep(0.0, 0.12, vUv.y)*smoothstep(1.0, 0.25, vUv.y);
        float clear = 1.0;
        for (int k = 0; k < 5; k++) {
          seed = uWisps[k].x;
          float sway = (sin(vUv.y*7.0 - ph*12.0 + seed)*0.24 + sin(vUv.y*17.0 - ph*21.0 + seed*2.0)*0.09)*vUv.y;
          float u = 0.5 + (vX - uWisps[k].y*(1.0 - 0.4*vUv.y) - sway)/(1.2*(0.45 + vUv.y*1.15));
          float edge = smoothstep(0.0, 0.38, u)*smoothstep(1.0, 0.62, u);
          if (edge <= 0.0) continue;
          vec2 p = vec2(u*2.6, vUv.y*8.0 - uTime*80.0/${DUR.toFixed(1)});
          vec2 q = vec2(n(p), n(p*0.5 + vec2(5.2, 0.0)));
          vec2 s = p + (q - 0.5)*vec2(3.2, 1.6);
          s.y = p.y;
          float f = n(s*vec2(1.6, 1.0))*0.62 + n(s*vec2(3.2, 2.0))*0.38;
          float thread = pow(max(0.0, 1.0 - abs(f*2.0 - 1.0)), 4.0);
          float body = smoothstep(0.45, 0.85, f);
          float patch1 = smoothstep(0.2, 0.75, n(p*vec2(1.1, 0.5) + vec2(11.0, 0.0)));
          clear *= 1.0 - (thread*0.13 + body*0.12)*patch1*edge*rise;
        }
        gl_FragColor = vec4(vec3(1.0, 0.92, 0.8), 1.0 - clear); }`,
  });
  const m = new THREE.Mesh(geo, mat);
  m.position.set(MUG.x, 1.3, MUG.z);
  m.renderOrder = 7;
  m.frustumCulled = false;
  scene.add(m);
}

export function air(scene, flames) {
  gobo(scene);
  sunbeams(scene);
  candleFlames(scene, flames);
  const R = rng(51);
  vapour(scene);
  motes(scene, { count: 300, center: [0, 5, 2], box: [28, 14, 12], color: '#ffd08a', k: 1.2, size: 0.032, drift: 0.35, seed: 1 + Math.floor(R() * 90) });
  // dust turning in the light behind the altar
  motes(scene, { count: 420, center: [-12, 6, -5], box: [16, 12, 6], color: '#ffc880', k: 0.9, size: 0.026, drift: 0.3, seed: 7 });
}
