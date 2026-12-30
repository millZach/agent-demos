import os,bpy,sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps=24
bpy.ops.import_scene.gltf(filepath=os.path.abspath("final/kite.glb"))
scene=bpy.context.scene
print("IMPORT",[(ob.name,ob.type) for ob in scene.objects])
for a in bpy.data.actions:print('Action',a.name,a.frame_range,a.slots[:])
rig=next(o for o in scene.objects if o.type=='ARMATURE')
print('RIG',rig.name,rig.animation_data.action,[(t.name,t.mute) for t in rig.animation_data.nla_tracks])
for m in bpy.data.materials:
    print(m.name,m.use_backface_culling,[x.type for x in m.node_tree.nodes])
    for link in m.node_tree.links:print(link.from_node.name,link.from_socket.name,link.to_node.name,link.to_socket.name)
print('mesh',[(o.name,len(o.data.vertices),len(o.data.polygons)) for o in scene.objects if o.type=='MESH'])

