import bmesh
# Weld patch boundaries and close end-fans into the same mesh.
def weld(o):
 bm=bmesh.new()
 bm.from_mesh(o.data)
 bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0000009)
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context="VERTS")
 bm.to_mesh(o.data)
 bm.free()
 o.data.update()
def ink_material():
 m=bpy.data.materials.new('Ink   /   Silhouette')
 m.use_nodes=True;m.use_backface_culling=True
 m.diffuse_color=(.006,.004,.007,1)
 t=m.node_tree;t.nodes.clear()
 geo=t.nodes.new('ShaderNodeNewGeometry');geo.location=(-380,140)
 em=t.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(.006,.004,.007,1);em.location=(-300,-250)
 trans=t.nodes.new('ShaderNodeBsdfTransparent');trans.location=(-320,-420)
 out=t.nodes.new('ShaderNodeOutputMaterial');out.location=(150,0)
 mix=t.nodes.new('ShaderNodeMixShader');mix.location=(-80,0)
 t.links.new(geo.outputs['Backfacing'],mix.inputs[0]);t.links.new(em.outputs[0],mix.inputs[1]);t.links.new(trans.outputs[0],mix.inputs[2]);t.links.new(mix.outputs[0],out.inputs[0])
 return m
widths={'Cheeks':.53,'Ear':.48,'Neck':.57,'Rollneck':.47,'Ribbed waistband':.78,'Cargos':1.1,'Fingerless mitt':.61,'Wrist':.42,'Little':.39,'Ring':.39,'Middle':.39,'Index':.39,'Thumb':.39,'Binding':.61,'Nape feather':.47,'Bob foundation':.52,'Braid':.44,'Tassel':.4,'Hair tie':.52,'Shell':.78,'Standing collar':.65,'Fold':.81,'Elastic':.8,'Windbreaker':.98,'Cuff':.76,'Rib':.78,'Bellows':.83,'Storm flap':.78,'Satchel':.89,'Lid':.83,'Sling • front':.75,'Sling • back':.8,'Boot':.97,'Padded collar':.74,'Rubber sole':.85,'Broadhead':.29,'Pivot':.29,'Shaft':.28,'Fletching':.2,'Drop end':.25,'Drop':.23,'Cowlick':.36}
def strokes(model):
 ink=ink_material()
 vs=[];fs=[];weights={};spread=[]
 for grp,meshes in model.items():
  for name,xyz,f,tc,ws in meshes:
   finish=' • finish' in name
   name=name.split(' • finish')[0]
   width=widths.get(name,.41 if grp.startswith('11') else 0.)
   if width<=0:continue
   of=len(vs)
   fs.extend([tuple(i+of for i in face) for face in f])
   for k,ww in ws.items():
    d=weights.setdefault(k,{})
    for i,w in enumerate(ww):
     if w>.00001:d.setdefault(round(w,5),[]).append(of+i)
   vs.extend([tuple(point(p)) for p in xyz])
   spread.extend([width/480.]*len(xyz))
 me=bpy.data.meshes.new('Contours');me.from_pydata(vs,[],fs)
 obj=bpy.data.objects.new('15   /   Ink',me);char.objects.link(obj);obs.append(obj)
 me.materials.append(ink)
 for k,d in weights.items():
  vg=obj.vertex_groups.new(name=k)
  for w,ii in d.items():vg.add(ii,w,'REPLACE')
 bm=bmesh.new();bm.from_mesh(me)
 widthattr=bm.verts.layers.float.new('radius')
 for v in bm.verts:v[widthattr]=spread[v.index]
 bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0000009)
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context="VERTS")
 bm.normal_update()
 print("Radius",[(round(v[widthattr]*480,3),v.normal.length) for v in list(bm.verts)[0:100:10]])
 offsets=[v.normal.copy()*v[widthattr] for v in bm.verts]
 for v,offset in zip(bm.verts,offsets):v.co+=offset
 bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
 bm.verts.layers.float.remove(widthattr)
 bm.to_mesh(me);bm.free();me.update()
 active(obj)
 print('Ink full',sum(len(f.vertices)-2 for f in me.polygons))
 dec=obj.modifiers.new('Simplify','DECIMATE');dec.ratio=.425
 bpy.ops.object.modifier_apply(modifier=dec.name)
 me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
 print('Ink final',sum(len(f.vertices)-2 for f in me.polygons))
 return obj
for obj in obs:weld(obj)
if 'ink' in args:outline=strokes(model)
for o in obs:
 active(o);bpy.ops.object.vertex_group_clean(group_select_mode='ALL',limit=.0001,keep_single=True)
 bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
 bpy.ops.object.vertex_group_normalize_all(lock_active=False)
print('Total triangles',sum(len(p.vertices)-2 for o in obs for p in o.data.polygons))
