import bpy,os,sys,numpy as np
base='/path/to/kite'
os.chdir(base)
bpy.ops.wm.open_mainfile(filepath=base+'/final/kite.blend')
scene=bpy.context.scene;arm=bpy.data.objects['Kite']
assert all(a.name in {'Walk','Hands'} for a in bpy.data.actions)
assert sorted(a.name for a in bpy.data.actions)==['Hands','Walk']
assert sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in scene.objects if o.type=='MESH')>20000
print('Default',arm.animation_data.action.name,scene.frame_start,scene.frame_end,'fps',scene.render.fps)
print('Rig',arm.name,len(arm.data.bones),'Editor',bpy.context.screen.name)
print('Triangles',sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in scene.objects if o.type=='MESH'))
assert scene.render.fps==24 and len([i for i in bpy.data.images if i.packed_file])==1
def sample(frame):
 scene.frame_set(frame);bpy.context.view_layer.update()
 dep=bpy.context.evaluated_depsgraph_get();p=[]
 for name in ('Complexion','Tailoring','Rigging','Windswept','Fingers to elbow','Brush outline','Expression'):
  o=bpy.data.objects[name].evaluated_get(dep);a=np.empty(len(o.data.vertices)*3,'f');o.data.vertices.foreach_get('co',a);p.append(a.reshape(-1,3))
 return np.concatenate(p)
def play(name):
 a=bpy.data.actions[name]
 arm.animation_data.action=a;arm.animation_data.action_slot=a.slots[0]
 p=[sample(f) for f in range(1,int(a.frame_range[1])+1)]
 assert np.isfinite(p).all()
 if name=='Walk':
  assert np.allclose(p[0],p[-1],atol=.000001)
  print('walk loop max difference',abs(p[0]-p[-1]).max())
  v=np.linalg.norm(np.diff(p,axis=0),axis=2)
  print('walk vertex velocity maximum per frame, mm',np.round(v.max(1)*1000,2))
 else:
  for a in [0,18,36,54]:
   dif=np.abs(np.asarray(p[a:a+13])-p[a]).max()
   print('hand pose at',a+1,'max hold deviation',dif)
   assert dif<1e-5
  for i,j in [(12,18),(30,36),(48,54)]:
   dist=np.linalg.norm(p[j]-p[i],axis=1)
   print('hand transition',i+1,j+1,'moved vertices',(dist>.001).sum(),'max displacement',dist.max())
   assert dist.max()>.03
 for i in ([0,3,6,12,18,24] if name=='Walk' else [0,15,18,36,54,66]):
  np.save('check/'+name+str(i)+'_reference.npy',p[i])
play('Hands');play('Walk')
