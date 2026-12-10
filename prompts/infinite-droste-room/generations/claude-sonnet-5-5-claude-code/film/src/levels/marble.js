// Reality 3: a baroque temple of Carrara marble and 24k gold in the low evening sun.
import * as THREE from 'three';
import { V, col, makeEnv, shadowLight, procMaterial } from '../common.js';
import { makePortal } from '../portal.js';
import { captureEnv } from '../kit.js';
import { makeMaterials } from '../marble/materials.js';
import { Batch, Instances } from '../marble/util.js';
import { buildArchitecture } from '../marble/architecture.js';
import { buildDesk } from '../marble/desk.js';
import { buildProps } from '../marble/props.js';
import { air, sky, fitShadow, SUN, SUN_AT } from '../marble/air.js';

// marble and gold in world space, for the frames the prism borrows
export const marbleMat = (key, base = [0.72, 0.69, 0.63], vein = [0.12, 0.13, 0.15], scale = 1, rough = 0.3) => procMaterial(
  { color: col('#ffffff'), roughness: rough, clearcoat: 0.45, clearcoatRoughness: 0.22 },
  {
    key,
    physical: true,
    body: `
    vec3 q = vW * ${scale.toFixed(3)};
    vec3 w = vec3(fbm(q*0.55), fbm(q*0.55 + 19.0), fbm(q*0.55 + 37.0)) - 0.5;
    float a = abs(sin(dot(q, vec3(0.55, 0.8, 0.9)) + w.x*9.0 + w.y*4.0));
    float b = abs(sin(dot(q, vec3(-1.5, 0.6, 1.1)) + w.z*13.0 + 1.7));
    float big = pow(1.0 - a, 9.0) * smoothstep(0.25, 0.6, fbm(q*0.8 + 3.0));
    float thin = pow(1.0 - b, 26.0) * 0.75;
    float cloud = smoothstep(0.35, 0.75, fbm(q*1.7 + w*2.0));
    vec3 m = vec3(${base.join(',')}) * (0.86 + 0.2*cloud);
    m = mix(m, vec3(${vein.join(',')}), clamp(big*1.15 + thin*aa(dot(q, vec3(2.0))*3.0), 0.0, 0.92));
    float au = pow(1.0 - abs(sin(dot(q, vec3(0.9, -0.4, 0.5)) + w.y*11.0 + 4.0)), 60.0) * smoothstep(0.5, 0.62, fbm(q*0.4 + 8.0));
    diffuseColor.rgb = mix(m, vec3(1.0, 0.66, 0.24), au);
    pMetal = au;
    pRough = roughness + 0.12*cloud*0.4 + au*0.08;`,
  },
);

export const goldMat = (key, rough = 0.26) => procMaterial({ color: col('#ffc45e'), metalness: 1, roughness: rough }, {
  key,
  body: `float t = fbm(vW*3.1), s = fbm(vW*14.0);
    diffuseColor.rgb *= 0.72 + 0.5*t;
    pRough = roughness*0.6 + 0.3*t*t + 0.08*s;
    pHeight = s*0.006*aa(vW.x*14.0);`,
});

export async function build(renderer) {
  const scene = new THREE.Scene();
  scene.environment = makeEnv(renderer, '#33210f', [
    [[-9, 8, 7], [9, 9], '#ffe2b0', 3.6],
    [[10, 4, 8], [4, 9], '#ffcf94', 1.8],
    [[0, 16, -2], [20, 14], '#8fa8e0', 0.7],
    [[0, -3, 12], [20, 4], '#8a6a46', 0.8],
  ]);
  scene.environmentIntensity = 0.55;
  sky(scene);

  const large = new URLSearchParams(location.search).has('render') || Math.max(innerWidth, innerHeight) * devicePixelRatio > 1300;
  const M = await makeMaterials(renderer, large);
  const screen = makePortal(scene, '#ffc46a');

  const B = new Batch(), I = new Instances(), flames = [];
  buildArchitecture(scene, B, I, M, flames);
  buildDesk(scene, B, I, M);
  const { lampAt } = buildProps(scene, B, I, M, flames);
  B.build(scene);
  I.build(scene);
  air(scene, flames);

  // light
  scene.add(new THREE.HemisphereLight(col('#9db4ee'), col('#5c3b22'), 0.22));
  const sun = new THREE.DirectionalLight(col('#ffd39a'), 4.3);
  sun.position.copy(SUN_AT).addScaledVector(SUN, 62);
  sun.target.position.copy(SUN_AT);
  scene.add(shadowLight(sun, 4096), sun.target);
  fitShadow(sun);
  const point = (color, intensity, distance, x, y, z) => {
    const l = new THREE.PointLight(col(color), intensity, distance, 2);
    l.position.set(x, y, z);
    scene.add(l);
  };
  point('#ffab48', 22, 16, lampAt.x + 0.5, lampAt.y + 0.5, lampAt.z + 2.0); // the obelisk's capstone
  point('#ff9a42', 11, 11, -5.15, 4.7, -1.1); // candelabra
  point('#ff9a42', 11, 11, 5.7, 4.7, -1.1);

  // photographed once the shaders are ready (main.js), so it does not stall the load
  const prepare = () => captureEnv(renderer, scene, V(0, 3.2, 3.6), 0.78);
  return { scene, screen, prepare, exposure: 0.92, ao: 0.85, fallback: '#ffc46a' };
}
