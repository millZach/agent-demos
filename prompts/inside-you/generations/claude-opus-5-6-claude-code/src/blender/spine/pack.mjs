// node pack.mjs in.glb out.glb : quantise and meshopt-compress. Names stay.
import { createRequire } from 'module'; const r = createRequire('/root/work/insideyou/web/node_modules/'); const { pathToFileURL } = await import('url');
const load = async n => import(pathToFileURL('/root/work/insideyou/web/node_modules/' + n));
const core = await load('@gltf-transform/core/dist/index.js').catch(() => load('@gltf-transform/core/dist/index.cjs')); const ext = await load('@gltf-transform/extensions/dist/index.js').catch(() => load('@gltf-transform/extensions/dist/index.cjs')); const fn = await load('@gltf-transform/functions/dist/index.js').catch(() => load('@gltf-transform/functions/dist/index.cjs'));
const { MeshoptEncoder, MeshoptDecoder } = r('meshoptimizer'); await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new core.NodeIO().registerExtensions(ext.ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(process.argv[2]); await doc.transform(fn.reorder({ encoder: MeshoptEncoder }), fn.quantize({ quantizePosition: 16, quantizeNormal: 10, quantizationVolume: 'mesh' }));
doc.createExtension(ext.EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: ext.EXTMeshoptCompression.EncoderMethod.QUANTIZE }); await io.write(process.argv[3], doc);
