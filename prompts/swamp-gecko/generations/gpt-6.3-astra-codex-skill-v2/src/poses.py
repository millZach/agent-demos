import rig
r=rig.rig_asset(parts,asset,1.)
for mode in ['blink','stretch']:
 rig.pose(r,0,mode)
 photo('test_'+mode,(-3.2 if mode=='blink' else 3.1,-6.4,2.66),(0,-.87,1.38),3.44,(854,537))
mins={}
for i in range(33):
 rig.pose(r,i/32,frame=i)
 bpy.context.view_layer.update()
 deps=bpy.context.evaluated_depsgraph_get()
 for p in parts:
  ev=p.ob.evaluated_get(deps)
  v=np.empty(3*len(ev.data.vertices),dtype=np.float32)
  ev.data.vertices.foreach_get('co',v);v=v.reshape((-1,3))
  minz=v[:,2].min()
  mins[p.group]=min(mins.get(p.group,100.),float(minz))
  if p.key=='Mantle':
   print('height',i,'belly %.4f'%v[:240,2].min(),'tail %.4f'%v[250:,2].min())
  if minz<-.001:print('CLIP',i,p.key,minz)
print('Minima',mins)
