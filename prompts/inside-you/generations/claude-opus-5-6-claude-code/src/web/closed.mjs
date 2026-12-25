// node closed.mjs <file.glb>: lists the meshes that are not closed solids (the cut and the microscope view need closed ones)
import { NodeIO } from "@gltf-transform/core"; import { ALL_EXTENSIONS } from "@gltf-transform/extensions"; import { MeshoptDecoder } from "meshoptimizer";
await MeshoptDecoder.ready; const d = await new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ "meshopt.decoder": MeshoptDecoder }).read(process.argv[2]); let all = 0;
for (const n of d.getRoot().listNodes()) { const m = n.getMesh(); if (!m) continue; const p = m.listPrimitives()[0], a = p.getAttribute("POSITION"), ix = p.getIndices(), id = new Map(), at = [], e = [0, 0, 0]; all++;
  for (let i = 0; i < a.getCount(); i++) { a.getElement(i, e); const k = e.map((x) => Math.round(x * 1e6)).join(); if (!id.has(k)) id.set(k, id.size); at.push(id.get(k)); }
  const edges = new Map(); let f = 0; for (let i = 0; i < ix.getCount(); i += 3) { const t = [0, 1, 2].map((k) => at[ix.getScalar(i + k)]); if (new Set(t).size < 3) continue; f++; for (let k = 0; k < 3; k++) { const x = t[k], y = t[(k + 1) % 3], q = x < y ? x + "," + y : y + "," + x; edges.set(q, (edges.get(q) || 0) + (x < y ? 1 : -1)); } }
  const bad = [...edges.values()].filter((x) => x !== 0).length; if (bad) console.log(n.getName(), f, "triangles,", bad, "open edges"); }
console.log(all, "meshes looked at");
