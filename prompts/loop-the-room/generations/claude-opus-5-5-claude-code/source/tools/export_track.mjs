// Writes the circuit's shape for Blender: work/track.json, every half unit. usage: node tools/export_track.mjs
import './three-node.mjs';
import fs from 'node:fs';
const { Race } = await import('../game/src/sim.js'); const { HALF } = await import('../game/src/track.js');
const r = new Race({ seed: 1 }), t = r.track, a = (v) => [v.x, v.y, v.z].map((x) => +x.toFixed(4));
fs.writeFileSync(new URL('../work/track.json', import.meta.url), JSON.stringify({ half: HALF, step: t.step, length: t.L, tags: t.tagS, pads: r.pads, P: t.P.map(a), T: t.T.map(a), U: t.U.map(a), R: t.R.map(a), gap: [...t.gap], open: [...t.open], cross: [...t.cross], loop: [...t.loop] }));
console.log('samples', t.N, 'length', t.L.toFixed(1));
