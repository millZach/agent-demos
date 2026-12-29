import sys,os
base=os.path.dirname(os.path.abspath(__file__))
os.chdir(base)
sys.path.insert(0,base)
import bpy, numpy as np, math
from numpy import pi,sin,cos
from mathutils import Vector,Matrix,Quaternion
import shape
from shape import sm,g,unit,xyz,Z,X,Y
args=sys.argv[sys.argv.index('--')+1:]
stage=int(args[0]) if args else 1
phase=args[1] if len(args)>1 else 'clay'
sc=bpy.context.scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.threads_mode='FIXED'
sc.render.threads=8
sc.render.engine='CYCLES'
sc.cycles.samples=5
sc.cycles.max_bounces=4
sc.cycles.diffuse_bounces=2
sc.cycles.use_denoising=True
sc.cycles.device='GPU'
pref=bpy.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX'
pref.get_devices_for_type('OPTIX')
for dev in pref.devices:dev.use=dev.type=='OPTIX'
sc.world=bpy.data.worlds.new('Midday • fill')
sc.world.use_nodes=True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.58,.69,.83,1)
sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.51
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
def obj(name,data,coll=None):
 ob=bpy.data.objects.new(name,data)
 (coll or sc.collection).objects.link(ob)
 return ob
def color(name,rgb,rough=.53):
 m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1)
 m.use_nodes=True
 s=m.node_tree.nodes.get('Principled BSDF')
 s.inputs['Base Color'].default_value=(*rgb,1)
 s.inputs['Roughness'].default_value=rough
 return m
clay=color('Clay | shell',(.471,.528,.49))
ink=color('Clay | ink',(.07,.063,.059),.27)
blush=color('Clay | rose',(.398,.244,.204))
def meshpart(p,res=1):
 n,m=p.n*res,p.m*res
 U,V=np.meshgrid(np.linspace(0,1,n+1),np.linspace(0,1,m+1))
 verts=p.f(U,V)
 if phase=='relief':
  import surface
  p.reverse=surface.orientation(p)
  verts,_,_=surface.sculpt(p,U,V,verts)
  if not getattr(p,'open',False):
   verts[:,-1]=verts[:,0]
 grid=np.arange((n+1)*(m+1)).reshape((m+1,n+1))
 opened=getattr(p,'open',False)
 if not opened:
  grid[:,-1]=grid[:,0]
  grid[0,:]=grid[0,0];grid[-1,:]=grid[-1,0]
 else:
  grid[:,0]=grid[0,0];grid[:,-1]=grid[0,-1];grid[-1,:]=grid[0,:]
 idx=np.unique(grid.flatten())
 coords=verts.reshape((-1,3))[idx]
 grid=np.searchsorted(idx,grid)
 uvs=np.dstack([U,V])
 F=np.stack([grid[:-1,:-1],grid[:-1,1:],grid[1:,1:],grid[1:,:-1]],2).reshape((-1,4))
 UV=np.stack([uvs[:-1,:-1],uvs[:-1,1:],uvs[1:,1:],uvs[1:,:-1]],2).reshape((-1,4,2))
 pts=coords[F]
 reverse=(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])*(pts[:,0]-coords.mean(0))).sum()<0
 if opened:
  reverse=(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])*(pts[:,0]-p.center)).sum()<0
 if reverse:
  F=F[:,::-1];UV=UV[:,::-1]
 faces=[];uv=[]
 for f,t in zip(F,UV):
  if len(set(f))<4:
   a=[];b=[]
   for j,k in enumerate(f):
    if k not in a:
     a.append(k); b.append(t[j] if (f==k).sum()==1 else t[f==k].mean(axis=0))
   faces.append(a);uv.extend(b)
  else:
   faces.append(f);uv.extend(t)
 p.coords=coords;p.grid=grid;p.uv=np.array(uv);p.faces=faces
 p.params=uvs.reshape((-1,2))[idx];p.reverse=reverse
 me=bpy.data.meshes.new(p.key)
 me.from_pydata(coords,[],faces)
 me.update()
 me.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype='bool'))
 ob=obj(p.key,me,asset);p.ob=ob
 me.materials.append(ink if p.group in ('eye','nose','mouth') else blush if p.group in ('tongue','petal') else clay)
def point(ob,at):ob.rotation_euler=(Vector(at)-ob.location).to_track_quat('-Z','Y').to_euler()
def studio():
 global cam,floor
 lights=bpy.data.collections.new('STUDIO   /   render only');sc.collection.children.link(lights)
 cam=obj('Portrait',bpy.data.cameras.new('Portrait'),lights)
 sc.camera=cam
 cam.data.clip_start=.015
 def area(key,loc,at,power,size,rgb):
  data=bpy.data.lights.new(key,'AREA');data.energy=power;data.color=rgb
  data.shape='DISK';data.size=size
  ob=obj(key,data,lights);ob.location=loc;point(ob,at)
 area('Softbox',(-3.8,-4.6,6.8),(0,0,.55),825,4.5,(1,.894,.734))
 area('Pool bounce',(4.,-3.45,3.6),(0,-.9,.78),380,3.4,(.67,.858,1.))
 area('Rim',(1,4.75,5.8),(0,.4,.7),1060,3.6,(1.,.921,.712))
 me=bpy.data.meshes.new('Ground')
 me.from_pydata([(-180,-180,0),(180,-180,0),(180,180,0),(-180,180,0)],[],[(0,1,2,3)])
 me.materials.append(color('Ground',(.151,.181,.198)))
 floor=obj('Shadow stage',me,lights)
 lights.hide_viewport=True
def photo(name,loc,at,wid,size=(620,480),persp=False,samp=5):
 sc.cycles.samples=samp;sc.render.resolution_x,sc.render.resolution_y=size
 cam.location=loc;point(cam,at)
 cam.data.type='PERSP' if persp else 'ORTHO';cam.data.ortho_scale=wid
 if persp:cam.data.lens=wid
 sc.render.filepath=os.path.abspath('checks/'+name+'.png')
 bpy.ops.render.render(write_still=True)
def sheet(tag):
 photo(tag+'front',(0,-8,1.26),(0,0,1.15),4.55,(640,420))
 photo(tag+'side',(8,.7,1.14),(0,.7,1.14),6,(860,410))
 photo(tag+'top',(0, .7,9),(0,.7,0),6.06,(520,760))
 photo(tag+'back',(0,8,1.63),(0,0,1.13),4.54,(640,420))
 photo(tag+'three',(4.4,-7.6,3.84),(0,.13,.806),50,(860,620),True)
 photo(tag+'chase',(-3.2,6,4.1),(0,.86,.713),5.52,(630,600))
asset=bpy.data.collections.new('MALLOW  /  marsh gecko');sc.collection.children.link(asset)
parts=shape.parts(stage)
for p in parts:meshpart(p,3 if phase=='clay' else (7 if p.group in ('body','leg','head','jaw','brow','lid') else 3) if phase=='relief' else 1)
print('TRIS',sum(len(p.ob.data.loop_triangles) for p in parts),flush=True)
studio()
if phase=='clay':sheet('c%d_'%stage)
if phase=='test':
 import rig
 r=rig.rig_asset(parts,asset,1.)
 for part in parts:
  assert len([e for e in part.ob.data.edges if e.is_loose])==0
  wire=part.ob.modifiers.new('Topology','WIREFRAME')
  part.ob.data.materials.append(ink)
  wire.thickness=.003;wire.use_replace=False;wire.material_offset=1
 photo('wire',(4.2,-4.7,3.85),(0,.05,.68),5.22,(1270,855))
 photo('wireleg',(4.26,-.54,1.63),(.86,.38,.39),3.53,(1192,611))
 for part in parts:part.ob.modifiers.remove(part.ob.modifiers[-1])
 for mode in ['stretch','blink']:
  rig.pose(r,.25,mode)
  photo(mode,(3.25 if mode=='stretch' else -3.25,-6.2,2.6),(0,-1.06,1.14),3.55,(910,656))
  photo(mode+'side',(5.8 if mode=='stretch' else -5.8,1.,2.34),(0,.44,.741),5.94,(952,540))
 for i in range(32):
  rig.pose(r,i/32,frame=i)
  if i%4==0:photo('step%02d'%i,(4.87,-2.95,1.85),(0,.43,.81),5.98,(648,334))
if phase=='range':exec(open('poses.py').read())
if phase=='paint':
 import rig,art
 art.attach_uv(parts)
 art.material(parts)
 r=rig.rig_asset(parts,asset,1.)
 rig.pose(r,0.,'rest')
 sheet('p%d'%stage)
 for f in [0,12,22]:
  rig.pose(r,f/32.)
  photo('stride%02d'%f,(4.61,-6.92,3.612),(0,.18,.835),51,(1120,775),True,13)
 rig.pose(r,0.,'blink')
 photo('wink',(-2.86,-5.95,2.85),(0,-1.,1.17),3.2,(859,588),samp=10)
if phase=='relief':
 import art
 art.attach_uv(parts)
 art.material(parts)
 photo('high',(4.4,-7.6,3.84),(0,.13,.806),50,(860,620),True,10)
 photo('highback',(-3.2,6,4.1),(0,.86,.713),5.52,(630,600),samp=10)
 bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('work/relief.blend'),compress=True)
 art.bake_ambient(parts,asset,sc)
 art.process_ao()
if phase=='geo':exec(open('geo.py').read())
if phase in ('game','deliver'):exec(open('game.py').read())
if phase=='qa':
 exec(open('geo.py').read())
 for i in range(33):
  rig.pose(r,i/32,frame=i)
  bpy.context.view_layer.update()
  dep=bpy.context.evaluated_depsgraph_get()
  minima={}
  for p in parts:
   ev=p.ob.evaluated_get(dep)
   z=min(v.co.z for v in ev.data.vertices)
   minima[p.group]=min(z,minima.get(p.group,100))
  print('CHECK',i,'body',minima['body'],'digit',minima['digit'],'leg',minima['leg'])
