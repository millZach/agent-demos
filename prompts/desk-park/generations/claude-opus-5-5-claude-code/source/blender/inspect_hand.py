import bpy, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "checks", "hand_report.txt")
L = []
for cname in ("Realistic", "Body Male - Realistic"):
    for ob in bpy.data.collections[cname].objects:
        info = f"[{cname}] {ob.name!r} type={ob.type}"
        if ob.type == "MESH":
            me = ob.data
            xs = [ob.matrix_world @ v.co for v in me.vertices]
            mn = [round(min(p[i] for p in xs), 4) for i in range(3)]
            mx = [round(max(p[i] for p in xs), 4) for i in range(3)]
            info += (f" verts={len(me.vertices)} polys={len(me.polygons)} uvs={[u.name for u in me.uv_layers]}"
                     f" mods={[(m.type, getattr(m,'total_levels',None)) for m in ob.modifiers]}"
                     f" bbox={mn}..{mx} attrs={[a.name for a in me.attributes if not a.is_internal]}"
                     f" rot={tuple(round(a,3) for a in ob.rotation_euler)} scale={tuple(round(a,3) for a in ob.scale)}")
        L.append(info)
# skeleton hand pieces (left side)
for ob in sorted(bpy.data.collections["Skeleton - Realistic"].objects, key=lambda o: o.name):
    n = ob.name
    if n.endswith(".L") and any(k in n for k in ("hand", "metacarpal", "phalanx", "phalange", "carpal", "finger", "thumb", "radius", "ulna")):
        xs = [ob.matrix_world @ v.co for v in ob.data.vertices]
        mn = [round(min(p[i] for p in xs), 4) for i in range(3)]
        mx = [round(max(p[i] for p in xs), 4) for i in range(3)]
        L.append(f"[skel] {n} bbox={mn}..{mx}")
open(OUT, "w", encoding="utf-8").write("\n".join(L))
print("REPORT_WRITTEN")
