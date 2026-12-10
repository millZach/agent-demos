// Reality 5: a desk of cut crystal adrift over a glass sea, ringed by moulded frames of every
// material before it, receding into deep space.
import * as THREE from 'three';
import { V, col, leafGeo, shadowLight } from '../common.js';
import { LAMP } from '../layout.js';
import { makePortal } from '../portal.js';
import { makeSky } from '../prism/sky.js';
import { makeSurfaces, FOG } from '../prism/materials.js';
import { makeStones, buildDesk } from '../prism/desk.js';
import { buildFrames } from '../prism/frames.js';
import { buildSwirl } from '../prism/swirl.js';
import { buildLight } from '../prism/fx.js';

export async function build(renderer) {
  const scene = new THREE.Scene();
  const large = new URLSearchParams(location.search).has('render') || Math.max(innerWidth, innerHeight) * devicePixelRatio > 1300;
  const { studio, env } = makeSky(renderer, scene, large);
  scene.environment = env;
  scene.environmentIntensity = 0.85;
  scene.fog = new THREE.FogExp2(FOG.color, FOG.density);

  const M = await makeSurfaces(renderer, large);
  const S = makeStones(studio);
  const screen = makePortal(scene, '#ffc070');
  const leaf = leafGeo(1.0, 0.55, 0.22);
  const desk = buildDesk(scene, M, S, leaf);
  const frames = buildFrames(scene, M);
  const swirl = buildSwirl(scene, M, S, leaf);
  buildLight(scene);

  scene.add(new THREE.HemisphereLight(col('#6b7ac8'), col('#35200f'), 0.55));
  const key = new THREE.DirectionalLight(col('#ffd0a0'), 2.5);
  key.position.set(-10, 13, 12);
  scene.add(shadowLight(key, 2048, 13));
  key.shadow.radius = 5;
  const rim = new THREE.DirectionalLight(col('#6fa8ff'), 2.1);
  rim.position.set(13, 5, -4);
  scene.add(rim);
  const point = (color, intensity, distance, at) => {
    const l = new THREE.PointLight(col(color), intensity, distance, 2);
    l.position.copy(at);
    scene.add(l);
  };
  point('#ffbc70', 38, 22, LAMP.head.clone().addScaledVector(desk.aimDir, 1.0));
  point('#ffae66', 22, 16, V(0.4, 2.7, 1.5));

  const update = (t) => {
    frames.update(t);
    swirl.update(t);
    desk.update(t);
  };
  return { scene, screen, exposure: 1.0, fallback: '#ffc070', ao: 0.6, update };
}
