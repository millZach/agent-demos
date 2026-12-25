// raw arrays to a meshopt-compressed glb. Positions stay plain float32 in part units, so no hidden node scale.
import { createRequire } from 'module'; import fs from 'fs'; import { pathToFileURL } from 'url';
const root = '/root/work/insideyou/web/node_modules/', imp = async p => import(pathToFileURL(createRequire(root + 'x.js').resolve(p)).href);
const { Document, NodeIO } = await imp('@gltf-transform/core'), { EXTMeshoptCompression, KHRMeshQuantization } = await imp('@gltf-transform/extensions'), { reorder, quantize } = await imp('@gltf-transform/functions'), { MeshoptEncoder } = await imp('meshoptimizer');
await MeshoptEncoder.ready; const [, , man, out] = process.argv, d = new Document(), buf = d.createBuffer(), scene = d.createScene('mito'); d.getRoot().setDefaultScene(scene);
const rd = (f, T) => { const b = fs.readFileSync(f); return new T(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); };
for (const m of JSON.parse(fs.readFileSync(man))) {
  const v = rd(m.file + '.v', Float32Array), i = rd(m.file + '.f', Uint32Array), idx = v.length / 3 < 65535 ? new Uint16Array(i) : i;
  const mat = d.createMaterial(m.name).setBaseColorFactor([...m.colour, 1]).setRoughnessFactor(0.45).setMetallicFactor(0);
  const p = d.createPrimitive().setMaterial(mat).setIndices(d.createAccessor().setType('SCALAR').setArray(idx).setBuffer(buf)).setAttribute('POSITION', d.createAccessor().setType('VEC3').setArray(v).setBuffer(buf)).setAttribute('NORMAL', d.createAccessor().setType('VEC3').setArray(rd(m.file + '.n', Float32Array)).setBuffer(buf));
  scene.addChild(d.createNode(m.name).setMesh(d.createMesh(m.name).addPrimitive(p)));
}
await d.transform(reorder({ encoder: MeshoptEncoder, target: 'size' }), quantize({ pattern: /^NORMAL$/, quantizeNormal: 12 }));
d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
const io = new NodeIO().registerExtensions([EXTMeshoptCompression, KHRMeshQuantization]).registerDependencies({ 'meshopt.encoder': MeshoptEncoder }); await io.write(out, d); console.log('wrote', out, fs.statSync(out).size);
