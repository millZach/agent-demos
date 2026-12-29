import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from sculpt import *
def fromnp(kind,version):
 data=np.load(base+'build/'+kind+'_'+version+'.npz')
 v,f=data['vertices'],data['faces']
 me=bpy.data.meshes.new(kind+'_'+version)
 me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel())
 me.loops.add(f.size);me.loops.foreach_set("vertex_index",f.ravel())
 me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(len(f),dtype='i')*4)
 me.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool));me.update(calc_edges=True)
 ob=bpy.data.objects.new(kind+'_'+version,me);bpy.context.collection.objects.link(ob)
 return ob
def sculpts():
 clean();design()
 clay=mat('Limestone',(.50,.431,.374));ink=mat('Line',(.024,.015,.013));eye=mat('Amber',(.12,.072,.029),.20)
 for c in parts.values():
  ob=c.ob
  if c.kind in ('body','head'):
   bpy.data.objects.remove(ob,do_unlink=True)
   ob=fromnp(c.kind,'hi');ob.name='Sculpt | '+c.name
  else:
   ob.name='Sculpt | '+c.name;sub(ob,2 if c.kind!='hood' else 3)
  ob.data.materials.append(ink if c.kind=='mouth' else eye if c.kind=='eye' else clay)
 print('Sculpt',sum(len(o.data.polygons) for o in bpy.context.scene.objects))
 bpy.ops.wm.save_as_mainfile(filepath=base+'build/sculpt.blend',compress=True)
 if 'quiet' in sys.argv:return
 setup();views('master');render('masterBack',(1.96,2,4),(0,.518,.874),2.9,(790,660))
def shrink(c):
 obj=c.ob
 if c.kind in ('body','head'):
  ref=fromnp(c.kind,'base')
  if c.kind=='body':
   adj=[set() for _ in c.tags]
   for a,b in [e.vertices[:] for e in obj.data.edges]:
    adj[a].add(b);adj[b].add(a)
   def relax(n,amount):
    for it in range(n):
     pos=[x.co.copy() for x in obj.data.vertices]
     for v,(j,i,a,b) in zip(obj.data.vertices,c.tags):
      if j==0:fac=sm((abs(a)-.49)/.34)*sm((17-i)/3)
      else:fac=sm((4.5-i)/2.75)
      if fac>0:
       nei=adj[v.index]
       v.co=v.co.lerp(sum((pos[k] for k in nei),V())/len(nei),fac*amount)
   relax(6,.62)
  md=obj.modifiers.new('Fit to sculpt' ,'SHRINKWRAP');md.target=ref;md.wrap_method='NEAREST_SURFACEPOINT';md.wrap_mode='ABOVE_SURFACE'
  md.offset=.0034 if c.kind=='body' else .003
  apply(obj,md)
  if c.kind=='body':
   relax(4,.52)
   md=obj.modifiers.new('Fit again','SHRINKWRAP');md.target=ref;md.wrap_mode='ABOVE_SURFACE';md.offset=.005
   apply(obj,md);relax(1,.49)
  bpy.data.objects.remove(ref,do_unlink=True)
  if c.kind=='body':
   for v,t in zip(obj.data.vertices,c.tags):
    if t[0] and t[1]>12:
     v.co.z=max(.0,v.co.z-.0095)
 else:
  # fit low detail curves subtly to the evaluated limit surface
  md=obj.modifiers.new('Relax','SMOOTH');md.iterations=1
  md.factor={'eye':.065,'hood':.19,'mouth':.15,'nose':.18,'pad':.09,'petals':.25,'gold':.20}[c.kind];apply(obj,md)
 obj.data.update()
def low():
 design()
 for c in parts.values():shrink(c)
if __name__=='__main__':sculpts()
