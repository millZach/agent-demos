import os,sys,bpy,math,numpy as np
from mathutils import Vector as V
root='/path/to/kite/'
file=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.open_mainfile(filepath=root+file)
sc=bpy.context.scene
print('clip',bpy.data.objects['Kite'].animation_data.action.name)
print([(m.name,m.use_backface_culling) for m in bpy.data.materials])
print('TEX',[(i.name,i.size[:]) for i in bpy.data.images])
sc.render.resolution_percentage=68
sc.render.filepath=root+'views/studio.png'
sc.cycles.samples=6
bpy.ops.render.render(write_still=True)
for m in bpy.data.materials:
 t=m.node_tree
 output=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL');e=next(n for n in t.nodes if n.type=='BACKGROUND')
 t.links.new(e.outputs[0],output.inputs[0])
sc.render.engine='CYCLES'
# also check data attributes, flow and duplicate weights
import bmesh
for o in sc.objects:
 if o.type!='MESH':continue
 b=bmesh.new();b.from_mesh(o.data)
 print(o.name,'Degenerate faces',sum(f.calc_area()<1.e-13 for f in b.faces),'boundary edges',sum(e.is_boundary for e in b.edges),'Non-contiguous',sum(e.is_manifold and not e.is_contiguous for e in b.edges),'weights missing',sum(not v.groups for v in o.data.vertices))
 b.free()
