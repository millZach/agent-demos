// CITY module: the metropolis, its bridges, castle, pagodas, shrine, temple and the festival street.
import { Mesher } from './mesher.js';
import { createAtlas } from './atlas.js';
import { createRoofs } from './roofs.js';
import { createProps } from './props.js';
import { createBuildings, glazeFor, SHOPS, PLASTER } from './building.js';
import { createLandmarks } from './landmarks.js';
import { createPagodas } from './pagoda.js';
import { createStreets } from './streets.js';
import { createCastle } from './castle.js';
import { createSacred } from './sacred.js';
import { createBridges } from './bridges.js';

export default async function build(ctx) {
  const { kit, layout, root, spots, rng } = ctx;
  const atlas = createAtlas(kit);
  const roofs = createRoofs(kit);
  const props = createProps(kit, atlas);
  const bellMat = kit.mat.bronze.clone();
  bellMat.name = 'city-bell';
  bellMat.color.set(0xb89858);
  kit.wind.patch(bellMat);
  const M = new Mesher(kit, { name: 'city', cell: 170, fineDistance: 230, swayMaterials: [atlas.cloth, atlas.lantern, bellMat] });
  const pools = [];
  const env = { ctx, THREE: ctx.THREE, kit, atlas, roofs, props, spots, pools, M, layout, rng, root, bellMat };
  const buildings = createBuildings(env);
  env.buildings = buildings;

  // ---------- pagodas ----------
  env.pagodas = createPagodas(env);
  const { pagoda } = env.pagodas;
  const G = layout.GRAND_PAGODA;
  pagoda(M.frame(G.x, G.y, G.z, G.yaw), { size: G.size, height: G.height, tiers: 5, detail: true, grand: true });
  for (const p of layout.SMALL_PAGODAS) pagoda(M.frame(p.x, layout.heightAt(p.x, p.z), p.z), { size: p.size, height: p.height, tiers: p.tiers });
  spots.add({ type: 'sweep', position: [G.x - 8.5, G.y, G.z + 11], yaw: 0.4 });
  spots.add({ type: 'pray', position: [G.x, G.y, G.z + 14.2], yaw: Math.PI });
  spots.add({ type: 'pray', position: [G.x + 1.6, G.y, G.z + 14.6], yaw: Math.PI - 0.15 });

  // ---------- the town lots ----------
  const MAIN = new Set(['grand-street', 'sakura-dori', 'north-street']);
  const landmarks = createLandmarks(env);
  // towers that stand out of the roofs: each takes the roomiest lot near its mark
  const towers = new Map();
  for (const t of [
    { at: [64, 100], tiers: 5, glaze: 'jade', wall: 0xf2eee4 },
    { at: [152, 118], tiers: 4, glaze: 'red', wall: 0xf2eee4 },
    { at: [234, 68], tiers: 5, glaze: 'char', wall: 0xb03a22 },
    { at: [60, 6], tiers: 4, glaze: 'terra', wall: 0xf2eee4 },
    { at: [208, -6], tiers: 4, glaze: 'jade', wall: 0xb03a22 },
    { at: [264, 10], tiers: 4, glaze: 'ochre', wall: 0x4a3a38 },
    { at: [150, 172], tiers: 4, glaze: 'terra', wall: 0xd8b880 },
    { at: [246, 124], tiers: 4, glaze: 'silver', wall: 0xb03a22 },
  ]) {
    let best = null, score = 48;
    for (const l of layout.lots) {
      if (l.kind === 'kura' || l.w < 7.2 || l.d < 8.4 || towers.has(l)) continue;
      const q = Math.hypot(l.x - t.at[0], l.z - t.at[1]) - (l.w + l.d) * 0.5;
      if (q < score) { score = q; best = l; }
    }
    if (best) towers.set(best, t);
  }
  const poles = [];
  let gardens = 0;
  const recent = [];
  let lastWall = -1;
  for (const lot of layout.lots) {
    const rnd = rng(`lot${lot.seed}`);
    const fx = lot.x + Math.sin(lot.yaw) * (lot.d / 2 + 0.5), fz = lot.z + Math.cos(lot.yaw) * (lot.d / 2 + 0.5);
    const near = layout.roadDistance(fx, fz);
    const hero = near.edge < 2 && near.road && MAIN.has(near.road.name);
    const F = M.frame(lot.x, lot.y, lot.z, lot.yaw);
    if (towers.has(lot)) { landmarks.tower(F, lot, rnd, towers.get(lot)); continue; }
    const paint = rng(`paint${lot.seed}`);
    const glaze = glazeFor(lot.x, lot.z, paint);
    // some of the back-street houses and storehouses give their plot to a courtyard garden
    if (!hero && (lot.kind === 'house' || lot.kind === 'kura') && lot.w >= 6.9 && lot.d >= 7.9 && paint.chance(0.58)) {
      const tree = ['sakura', 'sakura', 'maple', 'sakura', 'pine'][gardens % 5];
      landmarks.garden(F, lot, paint, { tree, glaze: paint.pick(['terra', 'silver', 'jade', 'slate', 'brown']) });
      if (gardens % 3 === 1) poles.push([lot.x - 1.8, lot.z - 0.6]);
      gardens++;
      continue;
    }
    let shop = null;
    if (lot.kind === 'shop' || (lot.kind === 'machiya' && hero && rnd.chance(0.35))) {
      for (let k = 0; k < 8; k++) { shop = rnd.pick(SHOPS); if (!recent.includes(shop)) break; }
      recent.push(shop); if (recent.length > 7) recent.shift();
    }
    let w = rnd.int(0, PLASTER.length - 1); if (w === lastWall) w = (w + 1 + rnd.int(0, 2)) % PLASTER.length; lastWall = w;
    rnd.int(0, 6); // one draw the old tile choice made: keeps the shop fronts where the film found them
    const raise = !hero && lot.floors < 3 && lot.kind !== 'kura' && paint.chance(0.17);
    buildings.lot(F, lot, rnd, { hero, shop, wallColor: PLASTER[w], glaze, raise });
  }

  createCastle(env).build();
  createSacred(env).build();
  createBridges(env).build();

  const streets = createStreets(env);
  env.streets = streets;
  streets.buildAll();
  for (const [x, z] of poles) streets.koinobori(x, z, 1.0);

  M.build(root);
  streets.buildPinwheels();
  if (pools.length) kit.lightPools(pools, root);
}
