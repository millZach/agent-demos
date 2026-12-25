// The electron microscope view: the true density of a thin slice, worked out live.
// Along each line of sight a closed solid is entered and left again. Adding min(depth, slice) for every way out and
// taking it away for every way in gives exactly how much of the slice that solid fills. No picture is stored anywhere.
import * as THREE from 'three/webgpu';
import { Fn, If, uniform, float, vec3, vec4, select, min, max, dot, positionWorld, positionGeometry, positionLocal, frontFacing, texture, screenUV, uv, attribute, exp, mx_noise_float, cross, screenCoordinate, smoothstep, mix } from 'three/tsl';
import { cut, micro, beyond, drifted } from './tissue.js';

export const gain = uniform(1), slice = uniform(0.5);                                      // thickness of the slice, in units of the part
const target = new THREE.RenderTarget(4, 4, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false });
const turn = (q, v) => v.add(cross(q.xyz, cross(q.xyz, v).add(v.mul(q.w))).mul(2));

export function density(em_grey, { copies = false, inside = null } = {}) {   // inside: grey of the filling that copies lie in; they only add the difference
  const m = new THREE.NodeMaterial(); m.side = THREE.DoubleSide; m.depthTest = m.depthWrite = false; m.transparent = true; m.toneMapped = false; m.fog = false; m.lights = false;
  m.blending = THREE.CustomBlending; m.blendEquation = THREE.AddEquation; m.blendSrc = THREE.OneFactor; m.blendDst = THREE.OneFactor; m.blendSrcAlpha = THREE.OneFactor; m.blendDstAlpha = THREE.OneFactor;
  const stain = (g) => -Math.log(Math.max(0.03, g)), amount = stain(em_grey) - (inside === null ? 0 : stain(inside));
  if (copies) { const a = attribute('iAt', 'vec4'), r = attribute('iQ', 'vec4'); m.positionNode = turn(r, positionGeometry.mul(a.w)).add(drifted(a.xyz)); } else m.positionNode = drifted(positionLocal);
  const deep = beyond().negate(), part = min(max(deep, 0), slice).div(slice);
  m.fragmentNode = vec4(vec3(part.mul(amount).mul(gain).mul(select(frontFacing, -1, 1))), 0); return m;
}

const quad = new THREE.QuadMesh(), screen = new THREE.NodeMaterial(); screen.transparent = true; screen.depthTest = screen.depthWrite = false; screen.toneMapped = false; screen.fog = false;
const px = screenCoordinate.xy, d = texture(target.texture, screenUV).r, shot = mx_noise_float(vec3(px.mul(0.93), 3.1)).mul(0.050).add(mx_noise_float(vec3(px.mul(0.31), 7.7)).mul(0.055)).add(mx_noise_float(vec3(px.mul(0.012), 1.3)).mul(0.030));
const stainy = mx_noise_float(vec3(px.mul(0.21), 5.5)).mul(0.10).add(1);
// the fluid around and inside: proteins and ribosomes in the slice, fixed in place, at their true size
export const grit = uniform(0), tint = uniform(new THREE.Vector3(1, 1, 1)); const eye = uniform(new THREE.Vector3()), across = uniform(new THREE.Vector3()), upward = uniform(new THREE.Vector3()), ahead = uniform(new THREE.Vector3()), dotSize = uniform(1);
const crowd = Fn(() => { const o = float(0).toVar(); If(grit.greaterThan(0), () => { const s = screenUV.mul(2).sub(1), ray = ahead.add(across.mul(s.x)).sub(upward.mul(s.y)), t = cut.d.sub(dot(eye, cut.n)).div(dot(ray, cut.n)), at = eye.add(ray.mul(t)).div(grit), seen = smoothstep(0.25, 1.1, grit.div(dotSize.mul(max(t, 0.0001))));
  const small = mx_noise_float(at.mul(1.15)), mid = mx_noise_float(at.mul(0.42).add(7.3)), wide = mx_noise_float(at.mul(0.13).add(3.1)), bits = smoothstep(0.16, 0.42, mx_noise_float(at.mul(0.72).add(19.7)));
  o.assign(max(float(0.20).add(small.mul(0.26).mul(seen)).add(mid.mul(0.26)).add(wide.mul(0.22)).add(bits.mul(0.24).mul(seen)), 0)); }); return o; })();
const g = exp(max(d, 0).add(crowd).mul(stainy).negate()).mul(0.80).add(0.045).add(shot);
screen.colorNode = vec4(vec3(g.clamp(0, 1).pow(2.2)).mul(tint), micro); quad.material = screen;

/** Prepares every material of a part ahead of time, also of things not yet in view, so that nothing stutters later. */
export async function warm(renderer, scene, camera, group) {
  const all = []; group.traverse((o) => { if (o.isMesh) { all.push([o, o.material, o.visible, o.frustumCulled]); o.visible = true; o.frustumCulled = false; } }); const jobs = [];
  jobs.push(renderer.compileAsync(group, camera, scene)); renderer.setRenderTarget(target); for (const [o] of all) if (o.userData.density) o.material = o.userData.density; jobs.push(renderer.compileAsync(group, camera, scene));
  renderer.setRenderTarget(null); for (const [o, m, v, f] of all) { o.material = m; o.visible = v; o.frustumCulled = f; } await Promise.all(jobs);
}
/** Draws the slice over the living picture, faded in by `micro`. */
export function drawMicro(renderer, scene, camera) {
  if (micro.value < 0.003) return;
  const s = renderer.getDrawingBufferSize(new THREE.Vector2()), k = Math.tan(camera.fov * Math.PI / 360), e = camera.matrixWorld.elements;
  eye.value.copy(camera.position); across.value.set(e[0], e[1], e[2]).multiplyScalar(k * camera.aspect); upward.value.set(e[4], e[5], e[6]).multiplyScalar(k); ahead.value.set(-e[8], -e[9], -e[10]); dotSize.value = 2 * k / s.y; if (target.width !== s.x || target.height !== s.y) target.setSize(s.x, s.y);
  const keep = { bg: scene.backgroundNode, b: scene.background, env: scene.environment, fog: scene.fogNode, clear: renderer.getClearColor(new THREE.Color()), a: renderer.getClearAlpha(), sh: renderer.shadowMap.enabled, auto: renderer.autoClear };
  scene.backgroundNode = null; scene.background = null; scene.fogNode = null; renderer.shadowMap.enabled = false; renderer.setClearColor(0x000000, 0);
  const swap = [], shown = []; scene.traverse((o) => { if (o.userData.onlyMicro || (o.userData.density && o.parent.parent === scene && !o.visible && !o.userData.until)) { shown.push(o); o.visible = true; } if (o.isMesh && o.userData.density) { swap.push([o, o.material]); o.material = o.userData.density; } });
  renderer.setRenderTarget(target); renderer.clear(); renderer.render(scene, camera); renderer.setRenderTarget(null);
  for (const [o, m] of swap) o.material = m; for (const o of shown) o.visible = false;
  scene.backgroundNode = keep.bg; scene.background = keep.b; scene.fogNode = keep.fog; renderer.shadowMap.enabled = keep.sh; renderer.setClearColor(keep.clear, keep.a);
  renderer.autoClear = false; quad.render(renderer); renderer.autoClear = keep.auto;
}
