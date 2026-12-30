import bpy,os,numpy as np,bmesh
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('final/lamp.blend'))
sc=bpy.context.scene
A=bpy.context.view_layer.objects.active
print("SCENE", sc.name, sc.frame_start, sc.frame_end, sc.frame_current, sc.render.fps, A.name, A.type, A.animation_data.action.name)
print("RIG",len(A.data.bones),[b.name for b in A.data.collections])
print("IMAGES",[(i.name,i.size[:],i.packed_file is not None) for i in bpy.data.images])
print("TEXT",list(bpy.data.texts.keys()))
print("ANIMS",[(a.name,a.frame_range[:],len(a.slots),list((k.name,k.frame) for k in a.pose_markers)) for a in bpy.data.actions])
tri=0
for ob in sc.objects:
 if ob.type!='MESH':continue
 assert ob.find_armature()==A and ob.parent==A
 m=ob.data;tri+=len(m.loop_triangles)
 assert not m.validate(verbose=True)
 if m.shape_keys:print("SHAPE",list(m.shape_keys.key_blocks.keys()))
 if 'Palm' not in ob.name:continue
 b=bmesh.new();b.from_mesh(m);b.faces.ensure_lookup_table()
 for f in list(b.faces):
  if f.material_index==1:b.faces.remove(f)
 shell=[e for e in b.edges if e.is_boundary]
 bad=[e for e in b.edges if not e.is_manifold and not e.is_boundary and not e.is_wire]
 reversed_edges=[e for e in b.edges if e.is_manifold and not e.is_contiguous]
 print(ob.name,'single surface',len([v for v in b.verts if v.link_faces]),len(b.faces),'open edge count',len(shell),'z min/max',min(e.verts[0].co.z for e in shell),max(e.verts[0].co.z for e in shell),'bad edges',len(bad),'flipped',len(reversed_edges))
 print('Hand Euler characteristic',len([v for v in b.verts if v.link_faces])-len([e for e in b.edges if not e.is_wire])+len(b.faces))
 b.free()
print('TOTAL',tri)
for act in bpy.data.actions:
 A.animation_data.action=act;A.animation_data.action_slot=act.slots[0]
 sc.frame_set(1)
 c=A.pose.bones['Middle2.L']
 print(act.name,'middle heights',[(sc.frame_set(i),i,round(c.tail.z,4)) for i in (1,21,41,61)])

