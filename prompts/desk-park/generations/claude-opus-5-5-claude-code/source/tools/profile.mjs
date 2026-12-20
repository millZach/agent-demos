// Print the park's height map along a straight line. usage: node tools/profile.mjs <x0> <z0> <x1> <z1> [step-mm]
import fs from 'node:fs';
const info = JSON.parse(fs.readFileSync(new URL('../game/assets/park.json', import.meta.url))).height;
const buf = fs.readFileSync(new URL('../game/assets/' + info.file, import.meta.url));
const d = new Uint16Array(buf.buffer, buf.byteOffset, buf.length / 2);
const at = (x, z) => { const i = Math.round((x - info.x0) / info.cell), j = Math.round((z - info.z0) / info.cell); const v = d[j * info.nx + i]; return v === 65535 ? 'void' : (v * info.unit * 1000).toFixed(1); };
const [x0, z0, x1, z1, st = 4] = process.argv.slice(2).map(Number);
const n = Math.ceil(Math.hypot(x1 - x0, z1 - z0) * 1000 / st);
let out = [];
for (let i = 0; i <= n; i++) { const x = x0 + (x1 - x0) * i / n, z = z0 + (z1 - z0) * i / n; out.push(`${(x * 1000).toFixed(0)},${(z * 1000).toFixed(0)}:${at(x, z)}`); }
console.log(out.join('  '));
