/**
 * Model preview sheet: loads ONE model module by URL, builds it, and renders six views with the
 * game's own lighting, environment map and post-processing so what you see matches the game.
 *
 * Query: ?module=/src/ships/aurora/kestrel.ts&fn=buildKestrel&args=["hero"]&label=Kestrel
 * Sets window.__SHOT__ = { ok, error?, stats } when the sheet canvas is ready.
 */
import * as THREE from 'three';
import { SpaceEnvironment } from '../../src/engine/SpaceEnvironment';
import { PostProcessing } from '../../src/engine/PostProcessing';

declare global {
  interface Window {
    __SHOT__?: { ok: boolean; error?: string; stats?: Record<string, unknown> };
  }
}

const CELL_W = 800;
const CELL_H = 600;
const COLS = 3;
const ROWS = 2;

interface View {
  name: string;
  /** Direction from model centre to camera (model space: -Z is the nose, +Y up, +X starboard). */
  dir: [number, number, number];
  fit: number;
}

const VIEWS: View[] = [
  { name: 'FRONT 3/4 HIGH', dir: [0.72, 0.45, -1], fit: 0.74 },
  { name: 'REAR 3/4 HIGH', dir: [-0.8, 0.42, 1], fit: 0.74 },
  { name: 'SIDE (starboard)', dir: [1, 0.06, 0], fit: 0.72 },
  { name: 'TOP (nose up)', dir: [0, 1, 0.0001], fit: 0.72 },
  { name: 'FRONT', dir: [0, 0.08, -1], fit: 0.72 },
  { name: 'LOW HERO 3/4', dir: [-0.9, -0.28, -1], fit: 0.7 },
];

async function run(): Promise<void> {
  const q = new URLSearchParams(location.search);
  const modulePath = q.get('module') ?? '';
  const fn = q.get('fn') ?? '';
  const args = JSON.parse(q.get('args') ?? '[]') as unknown[];
  const label = q.get('label') ?? fn;

  const gl = document.getElementById('gl') as HTMLCanvasElement;
  const sheet = document.getElementById('sheet') as HTMLCanvasElement;
  sheet.width = CELL_W * COLS;
  sheet.height = CELL_H * ROWS;
  const ctx = sheet.getContext('2d')!;

  const renderer = new THREE.WebGLRenderer({ canvas: gl, antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1);
  renderer.setSize(CELL_W, CELL_H, false);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(32, CELL_W / CELL_H, 0.1, 20000);
  const post = new PostProcessing(renderer, scene, camera);
  const env = new SpaceEnvironment(scene, renderer);
  env.setHangarMode(false, 'light');
  env.setDistantPlanetsVisible(false);
  post.setHangarMode(false);
  post.resize(CELL_W, CELL_H);

  const mod = (await import(/* @vite-ignore */ modulePath)) as Record<string, unknown>;
  const builder = mod[fn];
  if (typeof builder !== 'function') throw new Error(`export "${fn}" not found in ${modulePath}`);
  const t0 = performance.now();
  const handle = (builder as (...a: unknown[]) => { root: THREE.Object3D } & Record<string, unknown>)(...args);
  const buildMs = performance.now() - t0;
  const root = handle.root;
  if (!root) throw new Error('builder result has no .root');
  scene.add(root);
  root.updateMatrixWorld(true);

  const update = handle.updateAnimation as ((dt: number, t: number, s?: unknown) => void) | undefined;
  if (update) {
    for (let i = 0; i < 30; i++) update(1 / 60, i / 60, { throttle: 0.8, boosting: false, combatMode: true });
    root.updateMatrixWorld(true);
  }

  const box = new THREE.Box3().setFromObject(root);
  const size = box.getSize(new THREE.Vector3());
  const centre = box.getCenter(new THREE.Vector3());
  const radius = 0.5 * size.length();

  let tris = 0;
  let meshes = 0;
  root.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh) return;
    meshes++;
    const g = m.geometry;
    const count = g.index ? g.index.count : g.attributes.position.count;
    const inst = (m as unknown as THREE.InstancedMesh).isInstancedMesh ? (m as unknown as THREE.InstancedMesh).count : 1;
    tris += (count / 3) * inst;
  });

  const camParam = q.get('cam');
  if (camParam) {
    // Single custom 4:5 film-frame view: ?cam=x,y,z&look=x,y,z&fov=55 (model-local coordinates).
    const cam = camParam.split(',').map(Number);
    const look = (q.get('look') ?? '0,0,0').split(',').map(Number);
    const W = 1080;
    const H = 1350;
    sheet.width = W;
    sheet.height = H;
    renderer.setSize(W, H, false);
    post.resize(W, H);
    camera.aspect = W / H;
    camera.fov = Number(q.get('fov') ?? 55);
    camera.position.set(cam[0], cam[1], cam[2]);
    camera.up.set(0, 1, 0);
    camera.near = 0.4;
    camera.far = 9000;
    camera.lookAt(look[0], look[1], look[2]);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld(true);
    env.update(0, camera);
    post.update(0);
    post.render();
    ctx.drawImage(gl, 0, 0, W, H);
    ctx.fillStyle = 'rgba(0,0,0,0.55)';
    ctx.fillRect(0, 0, W, 26);
    ctx.fillStyle = '#e8eef7';
    ctx.font = '15px monospace';
    ctx.fillText(`${label} — cam ${camParam} look ${look.join(',')} fov ${camera.fov}`, 8, 18);
    window.__SHOT__ = { ok: true, stats: { custom: true, triangles: Math.round(tris), meshes } };
    return;
  }

  for (let i = 0; i < VIEWS.length; i++) {
    const v = VIEWS[i];
    const dir = new THREE.Vector3(...v.dir).normalize();
    const vFov = THREE.MathUtils.degToRad(camera.fov);
    const hFov = 2 * Math.atan(Math.tan(vFov / 2) * camera.aspect);
    const dist = (radius * v.fit) / Math.sin(Math.min(vFov, hFov) / 2);
    camera.position.copy(centre).addScaledVector(dir, dist);
    camera.up.set(0, 1, 0);
    if (Math.abs(dir.y) > 0.99) camera.up.set(0, 0, -1);
    camera.near = Math.max(0.1, dist - radius * 1.6);
    camera.far = dist + radius * 40 + 6000;
    camera.lookAt(centre);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld(true);
    env.update(0, camera);
    post.update(0);
    post.render();
    const cx = (i % COLS) * CELL_W;
    const cy = Math.floor(i / COLS) * CELL_H;
    ctx.drawImage(gl, cx, cy, CELL_W, CELL_H);
    ctx.fillStyle = 'rgba(0,0,0,0.55)';
    ctx.fillRect(cx, cy, CELL_W, 26);
    ctx.fillStyle = '#e8eef7';
    ctx.font = '15px monospace';
    ctx.fillText(`${label} — ${v.name}`, cx + 8, cy + 18);
  }
  ctx.fillStyle = 'rgba(0,0,0,0.6)';
  ctx.fillRect(0, sheet.height - 26, sheet.width, 26);
  ctx.fillStyle = '#9fe0ff';
  ctx.font = '15px monospace';
  const stats = {
    sizeXYZ: [size.x, size.y, size.z].map((n) => Number(n.toFixed(2))),
    centre: [centre.x, centre.y, centre.z].map((n) => Number(n.toFixed(2))),
    triangles: Math.round(tris),
    meshes,
    buildMs: Math.round(buildMs),
    boundingRadius: handle.boundingRadius ?? null,
    muzzles: Array.isArray(handle.muzzles) ? handle.muzzles.length : null,
    engineMeshes: Array.isArray(handle.engineMeshes) ? handle.engineMeshes.length : null,
  };
  ctx.fillText(
    `size X/Y/Z ${stats.sizeXYZ.join(' / ')}u   centre ${stats.centre.join(', ')}   tris ${stats.triangles}   meshes(draw calls) ${meshes}   build ${stats.buildMs}ms`,
    8,
    sheet.height - 8
  );
  window.__SHOT__ = { ok: true, stats };
}

run().catch((err) => {
  console.error(err);
  window.__SHOT__ = { ok: false, error: String(err?.stack ?? err) };
});
