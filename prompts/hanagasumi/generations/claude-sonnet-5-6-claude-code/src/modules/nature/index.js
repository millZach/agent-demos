// NATURE module. Cherry trees first, then everything else that grows, falls or clings.
import { createAtlas, createCarpet, createSprayAtlas, createFlowerAtlas } from './textures.js';
import { createNatureMaterials } from './materials.js';
import { createGrove } from './grove.js';
import { createSpecies, plantAll } from './place.js';
import { sprayGeometry, whipGeometry, twigGeometry, bloomGeometry, whipBloomGeometry } from './trees.js';
import { giantSakura } from './giant.js';
import { placeRocks, placePlants, petalCarpets } from './ground.js';
import { createGrass, paintMask, heightTexture } from './grass.js';
import { createPetals, densityTexture } from './petals.js';
import { stoneLanterns, picnics, animalSpots } from './props.js';
import { underside } from './underside.js';

export default async function build(ctx) {
  const { root, rng, renderer, quality, layout } = ctx;
  const atlas = createAtlas(rng('atlas'), renderer);
  const carpet = createCarpet(rng('carpet'), renderer);
  const mats = createNatureMaterials(ctx, atlas, carpet, createSprayAtlas(rng('sprays'), renderer), createFlowerAtlas(rng('flowers'), renderer));

  const factor = quality === 'ultra' ? 1.5 : quality === 'medium' ? 0.7 : ctx.capture ? 1.2 : 1;
  const grove = createGrove({ root, mats, factor });
  createSpecies(grove, mats);

  // the ancient tree claims its ground first
  const giant = giantSakura(ctx, mats, grove);
  const planted = plantAll(ctx, grove);

  // every warm pool of lamp light in one pass, so they share meshes
  ctx.kit.lightPools([...giant.pools, ...stoneLanterns(ctx, planted.bambooPath), ...picnics(ctx)], root);
  animalSpots(ctx);

  placeRocks(ctx, mats);
  placePlants(ctx, mats, planted);
  petalCarpets(ctx, mats, planted.blossoms, giant);
  underside(ctx, mats, grove);

  // Round the camera the blossom cards give way to smaller pieces: within 14 m to domed sprays of
  // large flowers, and within 2.8 m (by the card's centre) to flowers one by one.
  const reach = 2.8;
  for (let v = 0; v < 4; v++) {
    grove.addLayer(`spray${v}`, { geometry: sprayGeometry(v), material: mats.spray, capacity: 9000, radius: 14, min: reach, bound: 0.45, sway: true });
    grove.addLayer(`bloom${v}`, { part: `spray${v}`, geometry: bloomGeometry(v), material: mats.flower, capacity: 500, radius: reach, bound: 0.35, sway: true });
  }
  grove.addLayer('whip', { geometry: whipGeometry(), material: mats.spray, capacity: 16000, radius: 14, min: reach, bound: 0.3, sway: true, twin: { geometry: twigGeometry(), material: mats.stem } });
  grove.addLayer('whipbloom', { part: 'whip', geometry: whipBloomGeometry(), material: mats.flower, capacity: 900, radius: reach, bound: 0.2, sway: true, twin: { geometry: twigGeometry(), material: mats.stem } });
  grove.finalize();

  // grass knows where everything else already stands
  const height = heightTexture(layout);
  const grass = createGrass(ctx, { mask: paintMask(ctx), height });

  // petals shed by the trees, plus a great many from the ancient one
  const r = rng('shed');
  const shed = [...planted.blossoms];
  for (let i = 0; i < 46; i++) {
    const a = r.float(0, 6.28), d = 24 * Math.sqrt(r());
    shed.push({ x: giant.x + Math.cos(a) * d, y: giant.y, z: giant.z + Math.sin(a) * d, radius: 6, height: r.float(11, 24) / 0.68 });
  }
  const petals = createPetals(ctx, { height, density: densityTexture(planted.blossoms, giant), blossoms: shed });

  ctx.onUpdate((t, camera) => {
    grove.update(camera);
    giant.update(camera);
    grass(camera);
    petals(camera);
  });
}
