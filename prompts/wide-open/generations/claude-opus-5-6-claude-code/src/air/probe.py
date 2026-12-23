import bpy
m=bpy.data.materials.new("x"); m.use_nodes=True
n=m.node_tree.nodes.new("ShaderNodeRaycast"); print([p.identifier+":"+p.type for p in n.bl_rna.properties][-12:])
for k in dir(n):
    if "item" in k or "attr" in k or "capture" in k: print(k, getattr(n,k))
c=[getattr(n,k) for k in dir(n) if k.endswith("_items")]
for x in c:
    print([f.identifier for f in x.bl_rna.functions])
    for f in x.bl_rna.functions: print(f.identifier,[(p.identifier,p.type,[e.identifier for e in p.enum_items] if p.type=="ENUM" else "") for p in f.parameters])
