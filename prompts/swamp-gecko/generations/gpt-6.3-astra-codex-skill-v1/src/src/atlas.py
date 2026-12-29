import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from surface import *
def makeuv():
 clean();low()
 if "refresh" in sys.argv:readuv()
 else:prepare()
 save()
def prepare():
 for c in parts.values():
  o=c.ob;m=o.data
  m.uv_layers.new(name="Skin")
  o.select_set(True)
 bpy.context.view_layer.objects.active=next(iter(parts.values())).ob
 for c in parts.values():c.ob.select_set(True)
 bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
 bpy.ops.uv.unwrap(method='ANGLE_BASED',fill_holes=True,margin=.0001)
 bpy.ops.uv.select_all(action='SELECT')
 bpy.ops.uv.average_islands_scale()
 bpy.ops.object.mode_set(mode='OBJECT')
 for c in parts.values():
  m=c.ob.data
  fac={'eye':1.38,'mouth':1.65,'nose':1.62,'head':1.115,'petals':1.12,'pad':1.1,'gold':1.2}.get(c.kind,1)
  for l in m.uv_layers.active.data:l.uv*=fac
 bpy.ops.object.mode_set(mode='EDIT')
 bpy.ops.uv.select_all(action='SELECT')
 bpy.ops.uv.pack_islands(rotate=True,rotate_method='ANY',margin_method='FRACTION',margin=7.5/2048,shape_method='CONCAVE')
 bpy.ops.object.mode_set(mode='OBJECT')
def save():
 # Save exact topology for the procedural paint pass
 rows=[];f=[];kind=[];tri=[]
 for i,c in enumerate(parts.values()):
  m=c.ob.data
  uv=np.array([list(l.uv) for l in m.uv_layers.active.data])
  m.calc_loop_triangles()
  v=np.array([list(v.co) for v in m.vertices])
  n=np.array([list(v.normal) for v in m.vertices])
  t=np.array(c.tags)
  a=np.array([list(p.loops) for p in m.loop_triangles]);verts=np.array([list(p.vertices) for p in m.loop_triangles])
  par=np.concatenate((uv[a],v[verts],n[verts],t[verts]),axis=2)
  tri.append(par);kind.extend([c.kind]*len(a))
  v1,v2=(uv[a[:,1]]-uv[a[:,0]]).T,(uv[a[:,2]]-uv[a[:,0]]).T
  area=(v1[0]*v2[1]-v2[0]*v1[1])*.5
  flips=np.flatnonzero(area<=0)
  print(c.name,'faces',len(a),'negative areas',len(flips),'area',sum(area).round(5),'min px',np.min(area).round(9)*2048**2, 'max px',np.max(area).round(8)*2048**2)
  if len(flips):
   print([t[verts[u,0]].tolist() for u in flips[:12]])
  np.save(base+'build/uv%02d'%i,uv)
 np.savez(base+'build/atlas',tris=np.vstack(tri).astype('f'),kind=kind)
 bpy.ops.wm.save_as_mainfile(filepath=base+'build/low.blend',compress=True)
def readuv():
 for i,c in enumerate(parts.values()):
  me=c.ob.data;uv=np.load(base+'build/uv%02d.npy'%i)
  me.uv_layers.new(name='Skin');me.uv_layers.active.data.foreach_set("uv",uv.ravel().astype('f'))
if __name__=='__main__':makeuv()
