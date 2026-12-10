// Reality 4: a night glasshouse. The same desk, left to grow: orchids, ferns, glass flowers,
// moss and glowing vine under wrought iron, with rain and moonlight beyond the panes.
import * as THREE from 'three';
import { V, col, makeEnv, shadowLight, procMaterial } from '../common.js';
import { LAMP, MUG } from '../layout.js';
import { captureEnv } from '../kit.js';
import { makePortal } from '../portal.js';
import { Batch } from '../greenhouse/lib.js';
import { makeTextures } from '../greenhouse/textures.js';
import { makeMaterials } from '../greenhouse/materials.js';
import { Garden } from '../greenhouse/flora.js';
import { buildDesk } from '../greenhouse/desk.js';
import { buildHouse } from '../greenhouse/house.js';
import { buildAir, MOON } from '../greenhouse/fx.js';

export const vineMat = (key, base = '#123d22', glow = '#2affc8', k = 1.0) => procMaterial({ color: col(base), roughness: 0.5 }, {
  key,
  body: `float n = fbm(vW*5.0);
    float line = pow(1.0 - abs(sin(dot(vW, vec3(2.3,3.1,1.7)) + n*7.0)), 14.0);
    float pulse = pow(0.5 + 0.5*sin(dot(vW, vec3(0.8,1.1,0.9)) - uTime/45.0*6.2831853*18.0), 4.0);
    diffuseColor.rgb *= 0.6 + 0.9*n;
    pEmit = vec3(${col(glow).toArray().map((v) => v.toFixed(4))}) * line * (0.25 + 2.2*pulse) * ${k.toFixed(2)};
    pHeight = n*0.02*aa(vW.x*5.0);`,
});

export async function build(renderer) {
  const scene = new THREE.Scene();
  scene.environment = makeEnv(renderer, '#04100f', [
    [[8, 10, -6], [5, 5], '#a8d8ff', 3.5],
    [[-10, 3, 6], [8, 8], '#17a07a', 1.0],
    [[0, 5, 12], [14, 4], '#2a1c48', 1.2],
    [[-6, 8, 2], [3, 3], '#ffc860', 3.0],
  ]);
  scene.environmentIntensity = 0.8;
  scene.fog = new THREE.FogExp2(col('#0e2e3a'), 0.011);

  const large = new URLSearchParams(location.search).has('render') || Math.max(innerWidth, innerHeight) * devicePixelRatio > 1300;
  const T = makeTextures(renderer, large);
  const M = makeMaterials(T);
  const batch = new Batch();
  const garden = new Garden(M, batch);
  garden.scene = scene;

  buildAir(scene, T);
  const screen = makePortal(scene, '#2affc8');
  const desk = buildDesk(scene, M, garden);
  const house = buildHouse(scene, M, garden);
  garden.build(scene);
  batch.build(scene);

  // moonlight through the roof, from behind: it rims the leaves and lights them through
  scene.add(new THREE.HemisphereLight(col('#3a7894'), col('#0a1c10'), 1.15));
  const moon = new THREE.DirectionalLight(col('#a8d4ff'), 2.1);
  moon.position.set(11, 19, -8);
  moon.target.position.set(0, 0, 1);
  scene.add(shadowLight(moon, large ? 4096 : 2048, 17), moon.target);
  const fill = new THREE.DirectionalLight(col('#5a8aa8'), 0.65);
  fill.position.set(-9, 7, 14);
  scene.add(fill);

  // the lamp: the one warm key, down through the leaded glass onto the keys
  const lamp = new THREE.SpotLight(col('#ffb868'), 270, 34, 1.05, 0.75, 2);
  lamp.position.copy(LAMP.head).addScaledVector(desk.dir, 0.62);
  lamp.target.position.set(-1.8, 0, 2.7);
  scene.add(shadowLight(lamp, large ? 2048 : 1024), lamp.target);

  for (const [color, power, reach, p] of [
    ['#ffb04a', 22, 14, [LAMP.head.x + 0.7, LAMP.head.y - 0.9, LAMP.head.z + 0.8]],
    ['#2affd8', 10, 9, [MUG.x + 0.2, 2.0, MUG.z + 0.4]],
    ['#b070ff', 34, 15, [8.6, 4.4, 2.6]],
    ['#2ac8ff', 60, 20, [13.5, -3.5, 5.5]],
    ['#ffa850', 42, 22, [-9.4, 5.2, -2.6]],
    ['#ffae5a', 11, 8, [2.9, -3.7, 3.9]],
  ]) {
    const l = new THREE.PointLight(col(color), power, reach, 2);
    l.position.set(...p);
    scene.add(l);
  }

  await T.ready;
  const prepare = () => captureEnv(renderer, scene, V(0, 2.4, 3.4), 1.0);
  const update = (t) => house.update(t);
  return { scene, screen, prepare, update, exposure: 1.12, fallback: '#2affc8', ao: 0.85 };
}
