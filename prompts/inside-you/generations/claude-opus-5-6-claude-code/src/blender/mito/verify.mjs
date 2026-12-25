// reads the finished browser files back and checks them: node verify.mjs <dir>
import { createRequire } from 'module'; import fs from 'fs'; import { pathToFileURL } from 'url';
const root = '/root/work/insideyou/web/node_modules/', imp = async p => import(pathToFileURL(createRequire(root + 'x.js').resolve(p)).href);
const { NodeIO } = await imp('@gltf-transform/core'), { EXTMeshoptCompression, KHRMeshQuantization } = await imp('@gltf-transform/extensions'), { MeshoptDecoder } = await imp('meshoptimizer'); await MeshoptDecoder.ready;
const dir = process.argv[2], io = new NodeIO().registerExtensions([EXTMeshoptCompression, KHRMeshQuantization]).registerDependencies({ 'meshopt.decoder': MeshoptDecoder }), d = await io.read(dir + '/mito.glb'), j = JSON.parse(fs.readFileSync(dir + '/mito.json')), M = {}; let tot = 0, bad = 0;
for (const n of d.getRoot().listNodes()) { const p = n.getMesh().listPrimitives()[0], a = p.getAttribute('POSITION'), nn = p.getAttribute('NORMAL'), t = p.getIndices().getCount() / 3; tot += t; M[n.getName()] = { a, nn, t }; if (n.getScale().some(s => s !== 1) || n.getTranslation().some(s => s)) { bad++; console.log('HIDDEN TRANSFORM', n.getName()); } }
for (const l of j.layers) { if (!M[l.name]) bad++; console.log(l.name, M[l.name] ? M[l.name].t + ' triangles, box ' + M[l.name].a.getMinNormalized([]).map(x => x.toFixed(2)) + ' to ' + M[l.name].a.getMaxNormalized([]).map(x => x.toFixed(2)) : 'MISSING'); }
for (const i of j.instances) {
  const b = fs.readFileSync(dir + '/' + i.file), f = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); let msg = ''; if (f.length !== i.count * 8) msg += ' WRONG LENGTH'; if (!M[i.mesh]) msg += ' NO MESH'; if (f.some(x => !isFinite(x))) msg += ' NOT A NUMBER';
  if (msg) bad++; console.log(i.name, i.count, M[i.mesh]?.t + ' tri', msg);
}
console.log('total triangles', tot, 'glb MB', (fs.statSync(dir + '/mito.glb').size / 1e6).toFixed(2), 'drawn with every molecule', Math.round(j.instances.reduce((s, i) => s + i.count * M[i.mesh].t, 0) / 1e6) + ' M');
if (tot > 600000) bad++; console.log(bad ? 'FAULTS ' + bad : 'PASS'); process.exit(bad ? 1 : 0);
