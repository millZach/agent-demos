// The shared kit every builder uses: materials, textures, geometry, roofs, parts, batching, signs, wind.
import * as THREE from 'three';
import * as geo from './geo.js';
import * as noise from './noise.js';
import { makeRng, hash01 } from './rng.js';
import { createBaker, SURFACES } from './textures.js';
import { createMaterials } from './materials.js';
import { createWind } from './wind.js';
import { createLod, createBatching } from './batch.js';
import { createRoof } from './roof.js';
import { createArch } from './arch.js';
import { createSigns, loadFonts } from './text.js';

export async function createKit(renderer, { uTime, warn = console.warn }) {
  try { await loadFonts(); } catch (e) { warn(`font load failed: ${e.message}`); }
  const baker = createBaker(renderer);
  const { mat, surface, translucent } = createMaterials(baker);
  const wind = createWind(uTime);
  wind.patch(mat.cloth); // noren geometry carries aSway; everything else reads 0 and stays still
  const lod = createLod();
  const { Batch, instances } = createBatching(lod);
  const roof = createRoof(mat);
  const arch = createArch(mat);
  const signs = createSigns();

  let poolMaterial = null;
  /** Warm pools of lamplight painted on the ground. items = [{x,y,z,r,color}]. */
  function lightPools(items, parent) {
    if (!poolMaterial) {
      const c = document.createElement('canvas');
      c.width = c.height = 128;
      const g = c.getContext('2d');
      const grad = g.createRadialGradient(64, 64, 0, 64, 64, 64);
      grad.addColorStop(0, 'rgba(255,255,255,1)'); grad.addColorStop(0.35, 'rgba(255,255,255,0.45)'); grad.addColorStop(1, 'rgba(255,255,255,0)');
      g.fillStyle = grad; g.fillRect(0, 0, 128, 128);
      poolMaterial = new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), color: new THREE.Color(0.5, 0.22, 0.07), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 });
    }
    const transforms = items.map((p) => ({ x: p.x, y: p.y + 0.06, z: p.z, scale: [(p.r || 1.6) * 2, 1, (p.r || 1.6) * 2], color: p.color }));
    return instances(geo.plane(1, 1), poolMaterial, transforms, { parent, name: 'light-pools', cast: false, receive: false, maxDistance: 320, farShadow: false });
  }

  return {
    geo, noise, rng: makeRng, hash01,
    mat, surface, translucent, baker, SURFACES,
    wind, lod, Batch, instances, roof, arch, signs, lightPools,
  };
}
