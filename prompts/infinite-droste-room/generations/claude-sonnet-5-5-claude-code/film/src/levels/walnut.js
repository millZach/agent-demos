// Reality 1: warm late-night studio in walnut and brass.
import * as THREE from 'three';
import { V, col, rng, mesh, backdrop, makeEnv, shadowLight, motes, procMaterial, additive, clock, DUR } from '../common.js';
import { LAMP } from '../layout.js';
import { makePortal } from '../portal.js';
import { captureEnv } from '../kit.js';
import { makeMaterials } from '../walnut/materials.js';
import { buildDesk } from '../walnut/desk.js';
import { buildRoom } from '../walnut/room.js';

// walnut in world space, for the frames the prism borrows
export const walnutMaterial = (key, scale = 1, tint = '#ffffff', physical = true) => procMaterial(
  physical ? { color: col(tint), roughness: 0.4, clearcoat: 0.55, clearcoatRoughness: 0.28 } : { color: col(tint), roughness: 0.45 },
  {
    key,
    physical,
    body: `
    vec3 q = vW * ${scale.toFixed(3)};
    float warp = fbm(vec3(q.x*0.22, q.z*0.55, q.y*0.55));
    float figure = fbm(vec3(q.x*0.55 + 7.0, q.z*1.6, q.y*1.6));
    float rings = fract((q.z*1.25 + q.y*0.9) + warp*4.2);
    float late = smoothstep(0.0, 0.18, rings) * smoothstep(0.75, 0.3, rings);
    float f1 = q.z*34.0 + warp*70.0;
    float fine = mix(0.5, vnoise(vec3(q.x*2.2, f1, q.y*34.0)), aa(f1));
    float f2 = q.z*95.0 + warp*180.0;
    float pores = smoothstep(0.7, 0.85, vnoise(vec3(q.x*13.0, f2, q.y*95.0))) * aa(f2);
    vec3 dark = vec3(0.026, 0.011, 0.005), mid = vec3(0.10, 0.042, 0.016), lite = vec3(0.25, 0.115, 0.042);
    vec3 w = mix(mid, dark, late*0.85);
    w = mix(w, lite, smoothstep(0.5, 0.78, figure) * 0.75);
    w *= 0.72 + 0.56*fine;
    w *= 1.0 - 0.45*pores;
    diffuseColor.rgb *= w;
    pRough = 0.34 + 0.22*fine + 0.2*pores;
    pHeight = (fine*0.004 - pores*0.004) / ${scale.toFixed(3)};`,
  },
);

// the shaft of light under the shade, thick with drifting dust
function lampBeam(scene, aimDir) {
  const length = 6.4;
  const geo = new THREE.CylinderGeometry(0.92, 3.4, length, 48, 1, true);
  geo.translate(0, -length / 2, 0);
  const mat = additive(new THREE.ShaderMaterial({
    uniforms: { uTime: clock },
    side: THREE.DoubleSide,
    vertexShader: `varying vec3 vN, vV, vP; varying float vA, vNear;
      void main(){ vec4 mv = modelViewMatrix*vec4(position,1.0); vN = normalize(normalMatrix*normal); vV = -mv.xyz; vP = position; vA = -position.y/${length.toFixed(1)};
        // the shaft hangs in front of the monitor: it has to be gone before the camera passes through the glass
        vNear = smoothstep(6.3, 10.5, distance(cameraPosition, vec3(0.0, 3.4, 0.0)));
        gl_Position = projectionMatrix*mv; }`,
    fragmentShader: `varying vec3 vN, vV, vP; varying float vA, vNear; uniform float uTime;
      void main(){
        // clamped: edge samples can land a hair outside [0,1], and pow() of a negative is not a number
        float facing = pow(clamp(abs(dot(normalize(vN), normalize(vV))), 0.0, 1.0), 2.2);
        float ph = uTime/${DUR.toFixed(1)}*6.2831853;
        float haze = 0.75 + 0.25*sin(vP.x*3.1 + ph*3.0)*sin(vP.y*2.3 - ph*2.0)*sin(vP.z*2.7 + ph);
        float a = facing*haze*smoothstep(0.0, 0.08, vA)*pow(max(0.0, 1.0 - vA), 1.4)*vNear*0.075;
        gl_FragColor = vec4(vec3(1.0, 0.62, 0.28), a); }`,
  }));
  const beam = mesh(scene, geo, mat, { p: LAMP.head.clone().addScaledVector(aimDir, 1.1), cast: false, receive: false });
  beam.quaternion.setFromUnitVectors(V(0, -1, 0), aimDir);
  beam.renderOrder = 7;
}

export async function build(renderer) {
  const scene = new THREE.Scene();
  scene.environment = makeEnv(renderer, '#0a0709', [
    [[-8, 9, 7], [9, 7], '#ffbf80', 2.6],
    [[12, 5, -2], [5, 9], '#6f93ff', 1.3],
    [[0, 14, 2], [12, 8], '#5a4030', 1.0],
    [[1, 3, 12], [16, 3], '#3a2c22', 1.0],
  ]);
  scene.environmentIntensity = 0.55;
  backdrop(scene, `
    c = mix(vec3(0.012,0.007,0.008), vec3(0.03,0.022,0.035), smoothstep(-0.4,0.5,d.y));
    c += vec3(0.05,0.022,0.008) * exp(-pow(d.y*5.0, 2.0));
    c += vec3(0.05,0.04,0.03) * pow(vnoise(d*11.0), 5.0);`);

  const large = new URLSearchParams(location.search).has('render') || Math.max(innerWidth, innerHeight) * devicePixelRatio > 1300;
  const M = await makeMaterials(renderer, large);
  const screen = makePortal(scene, '#3a82ff');
  const { aimDir } = buildDesk(scene, M, screen);
  buildRoom(scene, M);

  // light
  scene.add(new THREE.HemisphereLight(col('#33406a'), col('#2a160c'), 0.7));
  const key = new THREE.SpotLight(col('#ffa95a'), 330, 40, 1.05, 0.75, 2);
  key.position.copy(LAMP.head).addScaledVector(aimDir, 0.75);
  key.target.position.copy(LAMP.aim);
  scene.add(shadowLight(key), key.target);
  key.shadow.radius = 6;
  // the arm's springs and flex sit centimetres from the bulb: they must not shade the desk
  key.shadow.camera.near = 2.2;
  key.shadow.camera.updateProjectionMatrix();
  const point = (color, intensity, distance, x, y, z) => {
    const l = new THREE.PointLight(col(color), intensity, distance, 2);
    l.position.set(x, y, z);
    scene.add(l);
    return l;
  };
  const glowAt = LAMP.head.clone().addScaledVector(aimDir, 1.4);
  point('#ff9a4a', 22, 22, glowAt.x, glowAt.y, glowAt.z);
  const rim = new THREE.DirectionalLight(col('#6f8fff'), 1.1);
  rim.position.set(14, 11, 3);
  rim.target.position.set(0, 0, 0);
  scene.add(shadowLight(rim, 2048, 13));
  rim.shadow.radius = 4;
  const fill = new THREE.DirectionalLight(col('#ffd2a6'), 0.5);
  fill.position.set(5, 8, 14);
  scene.add(fill);
  point('#2f6bff', 14, 14, 0.3, 2.6, 1.6); // the screen
  point('#ff8a30', 26, 14, 0, 2.4, -3.6); // bias strip behind the monitor
  point('#ffb766', 10, 8, -7.35, 6.4, -4.0); // pinboard light
  point('#ffab57', 11, 11, 5.2, 6.3, -3.8); // string lights and pegboard
  point('#ff9c52', 55, 18, -13.5, 10, -2);
  point('#ffa24d', 260, 34, -24.5, 6.4, -2.0);
  point('#ffa24d', 260, 34, 24, 6.4, -1.0);
  point('#ff9d55', 170, 46, -3, 15, 5);

  mesh(scene, new THREE.BoxGeometry(6.4, 0.06, 0.04), new THREE.MeshBasicMaterial({ color: col('#ff8a30', 3) }), { p: [0, 2.3, -0.36], cast: false });
  lampBeam(scene, aimDir);
  const R = rng(31);
  motes(scene, { count: 260, center: [-3.5, 3, 1.5], box: [6, 5, 4], color: '#ffb468', k: 0.5, size: 0.022, drift: 0.35, seed: 1 + Math.floor(R() * 50) });

  // photographed once the shaders are ready (main.js), so it does not stall the load
  const prepare = () => captureEnv(renderer, scene, V(0, 2.4, 3.4), 0.9);
  return { scene, screen, prepare, exposure: 1.1, fallback: '#3a82ff' };
}
