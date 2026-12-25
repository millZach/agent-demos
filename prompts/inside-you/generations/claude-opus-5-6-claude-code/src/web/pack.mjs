// node pack.mjs in.glb out.glb   joins equal points, closes pinholes, reorders and compresses for the browser
import { NodeIO } from "@gltf-transform/core"; import { ALL_EXTENSIONS } from "@gltf-transform/extensions"; import { weld, meshopt } from "@gltf-transform/functions"; import { MeshoptEncoder, MeshoptDecoder } from "meshoptimizer";
await MeshoptEncoder.ready; const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.encoder": MeshoptEncoder, "meshopt.decoder": MeshoptDecoder });
const d = await io.read(process.argv[2]); await d.transform(weld());
// Blender's importer drops one of two triangles that lie back to back. The one left over has three open edges: drop it too, and the solid is closed again.
for (const m of d.getRoot().listMeshes()) for (const p of m.listPrimitives()) { const a = p.getAttribute("POSITION"), ix = p.getIndices(), id = new Map(), at = [], e = [0, 0, 0]; let src = ix.getArray(), gone = 0;
  for (let i = 0; i < a.getCount(); i++) { a.getElement(i, e); const k = e.join(); if (!id.has(k)) id.set(k, id.size); at.push(id.get(k)); } const N = id.size;
  for (let pass = 0; pass < 6; pass++) { const open = new Map(), key = (x, y) => x < y ? x * N + y : y * N + x; for (let i = 0; i < src.length; i += 3) for (let k = 0; k < 3; k++) { const x = at[src[i + k]], y = at[src[i + (k + 1) % 3]]; if (x !== y) { const q = key(x, y); open.set(q, (open.get(q) || 0) + (x < y ? 1 : -1)); } }
    const keep = []; for (let i = 0; i < src.length; i += 3) { let n = 0; const v = [at[src[i]], at[src[i + 1]], at[src[i + 2]]]; if (new Set(v).size === 3) for (let k = 0; k < 3; k++) { const x = v[k], y = v[(k + 1) % 3]; if ((open.get(key(x, y)) || 0) * (x < y ? 1 : -1) > 0) n++; }
      if (n === 3) { gone++; for (let k = 0; k < 3; k++) { const x = v[k], y = v[(k + 1) % 3], q = key(x, y); open.set(q, open.get(q) - (x < y ? 1 : -1)); } } else keep.push(src[i], src[i + 1], src[i + 2]); }
    if (keep.length === src.length) break; src = new Uint32Array(keep); } if (gone) { ix.setArray(src); console.log(m.getName(), "leftover triangles dropped:", gone); } }
if (!process.env.RAW) await d.transform(meshopt({ encoder: MeshoptEncoder, level: "high", quantizePosition: 16, quantizeNormal: 10 })); await io.write(process.argv[3], d);
