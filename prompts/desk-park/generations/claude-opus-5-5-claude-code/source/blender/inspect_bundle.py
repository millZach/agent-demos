"""Report on the realistic hand and skeleton in the human base meshes bundle.

Writes a short text report next to this script instead of printing, because the
bundle holds hundreds of objects.
"""
import os
import bpy

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "checks", "bundle_report.txt")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
lines = []

for ob in sorted(bpy.data.objects, key=lambda o: o.name):
    n = ob.name.lower()
    if not (n.startswith("hand - ") or "skelet" in n or "bone" in n or ob.type == "ARMATURE"):
        continue
    info = f"{ob.name!r} type={ob.type}"
    if ob.type == "MESH":
        me = ob.data
        xs = [ob.matrix_world @ v.co for v in me.vertices]
        mn = [round(min(p[i] for p in xs), 4) for i in range(3)]
        mx = [round(max(p[i] for p in xs), 4) for i in range(3)]
        info += (
            f"\n   verts={len(me.vertices)} polys={len(me.polygons)}"
            f" uvs={[u.name for u in me.uv_layers]}"
            f"\n   mods={[(m.type, getattr(m, 'total_levels', None), getattr(m, 'levels', None)) for m in ob.modifiers]}"
            f"\n   bbox min={mn} max={mx}"
            f"\n   attrs={[a.name for a in me.attributes if not a.is_internal]}"
            f"\n   vgroups={[g.name for g in ob.vertex_groups][:40]}"
            f"\n   materials={[m.name if m else None for m in me.materials]}"
            f"\n   shapekeys={[k.name for k in me.shape_keys.key_blocks] if me.shape_keys else None}"
        )
    elif ob.type == "ARMATURE":
        info += f" bones={[b.name for b in ob.data.bones][:80]}"
    info += f"\n   parent={ob.parent.name if ob.parent else None} collections={[c.name for c in ob.users_collection]}"
    lines.append(info)

lines.append("COLLECTIONS: " + ", ".join(f"{c.name}({len(c.objects)})" for c in bpy.data.collections))
lines.append(f"Blender {bpy.app.version_string}")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("REPORT_WRITTEN", len(lines))
