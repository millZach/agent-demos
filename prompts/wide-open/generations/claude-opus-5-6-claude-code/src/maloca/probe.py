import bpy
print(bpy.app.version_string)
m=bpy.data.materials.new("x"); 
try: m.use_nodes=True
except Exception as e: print(e)
nt=m.node_tree; print([n.bl_idname for n in nt.nodes])
b=[n for n in nt.nodes if n.bl_idname=="ShaderNodeBsdfPrincipled"][0]
print([(i.name,i.type) for i in b.inputs]); print([p.identifier for p in b.bl_rna.properties if p.identifier not in bpy.types.ShaderNode.bl_rna.properties])
a=bpy.data.actions.new("a"); print([x for x in dir(a) if not x.startswith("_")])
n=nt.nodes.new("ShaderNodeTexNoise"); print([i.name for i in n.inputs],[o.name for o in n.outputs])
n=nt.nodes.new("ShaderNodeBump"); print([i.name for i in n.inputs])
n=nt.nodes.new("ShaderNodeObjectInfo"); print([o.name for o in n.outputs])
n=nt.nodes.new("ShaderNodeMix"); n.data_type="RGBA"; print([(i.name,i.type,i.enabled) for i in n.inputs],[(o.name,o.enabled) for o in n.outputs])
n=nt.nodes.new("ShaderNodeAttribute"); print([o.name for o in n.outputs])
n=nt.nodes.new("ShaderNodeTexVoronoi"); print([i.name for i in n.inputs],[o.name for o in n.outputs])
