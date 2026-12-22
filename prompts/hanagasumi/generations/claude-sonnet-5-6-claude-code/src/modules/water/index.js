// WATER module. Owner: water builder. Lake, canals, rivers and pond; waterfalls and mist; harbour;
// boats and wakes; petals, lilies, stepping stones and floating lanterns. All motion is a pure function of t.
import { slopeTexture, foamTexture, heightTexture } from './util.js';
import { buildSurfaces } from './surface.js';
import { buildBoats } from './boats.js';
import { buildHarbour } from './harbour.js';
import { buildFalls } from './falls.js';
import { buildDecor } from './decor.js';

export default async function build(ctx) {
  const r = ctx.rng('textures');
  const tex = { slope: slopeTexture(r), foam: foamTexture(r), heights: heightTexture(ctx.layout) };
  const water = buildSurfaces(ctx, tex, ctx.look);
  // the koi pond: people and animals go here
  // several small schools in open water, clear of the stepping stones and the lantern rock
  for (const p of ctx.layout.ponds) for (const [dx, dz, radius] of [[-3.6, -3, 2.8], [5, -1.5, 2.4], [-1.5, 6.4, 2], [-2, -6, 1.8]]) {
    ctx.spots.add({ type: 'koi', position: [p.x + dx, p.level - 0.16, p.z + dz], radius, depth: 0.9, surface: p.level });
  }
  buildBoats(ctx, tex, water);
  buildHarbour(ctx);
  const falls = buildFalls(ctx, tex, water);
  buildDecor(ctx, water, falls);
}
