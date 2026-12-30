# Blender 5.2. Run via ./blender.sh background build.py
import bpy, os, sys, pickle, numpy as np, math, struct, json
from math import sin,cos,pi,radians,acos
from mathutils import Vector as V, Quaternion as Q, Matrix
sys.dont_write_bytecode=True
sys.path.insert(0,'~/.agents/skills/blender-game-assets/hands')
import hands
root=os.path.dirname(os.path.realpath(__file__));os.chdir(root)
args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.name='Kite  /  animation'
sc.render.fps=24;sc.frame_start=1;sc.frame_end=24
sc.view_settings.view_transform='Standard'
sc.view_settings.look='None'
sc.render.film_transparent=True
sc.render.engine='CYCLES';sc.cycles.samples=6;sc.cycles.use_denoising=False
sc.render.resolution_x=960;sc.render.resolution_y=960;sc.render.resolution_percentage=100
bpy.context.preferences.edit.use_global_undo=False
S=.0025
def p(q):return V((q[0],q[1],752-q[2]))*S
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
R=lambda a,x:Q(a,radians(x))
rx=lambda x:R(X,x)
ry=lambda x:R(Y,x)
rz=lambda x:R(Z,x)
clip=lambda t:min(1,max(0,t))
def ramp(t):
 t=clip(t);return t*t*(3-2*t)
def place(o):sc.collection.objects.link(o);return o
a=place(bpy.data.objects.new('Kite',bpy.data.armatures.new('Kite • FK')))
bpy.context.view_layer.objects.active=a;a.select_set(True)
a.data.display_type='STICK';a.show_in_front=False
a['hand_shape_L']=a['hand_shape_R']=.32
a['Walk']='24 fps  /  loop 1–25  /  travel at 1.10 m/s along −Y'
a['Hands']='Open 1–13  •  Fist 19–31  •  Point 37–49  •  Relax 55–67'
a['Face']='Lid.L or .R and Jaw translate along local -Y. Eyes move locally in X.'
bpy.ops.object.mode_set(mode='EDIT');eb=a.data.edit_bones
def bone(name,start,end,parent=None,roll=None,raw=False):
 b=eb.new(name);b.head=V(start)*S if raw else p(start);b.tail=V(end)*S if raw else p(end)
 if parent:b.parent=eb[parent]
 if roll is not None:b.align_roll(V(roll))
 return b
bone('Root',(0,0,752),(0,48,752))
bone('Pelvis',(0,0,329),(0,0,292),'Root')
bone('Spine',(0,0,292),(0,0,217),'Pelvis')
bone('Chest',(0,0,217),(0,3,123),'Spine')
bone('Neck',(0,3,123),(0,4,92),'Chest')
bone('Head',(0,4,92),(0,2,40),'Neck')
bone('Jaw',(0,-30,90),(0,-30,101),'Head')
for name,h,t in [('Crest',(-7,-23,42),(-14,-21,22)),('Tailwind',(15,4,43),(44,29,58)),('Fringe.L',(-3,-36,43),(3,-39,71)),('Fringe.R',(-15,-27,45),(-33,-31,59))]:bone(name,h,t,'Head')
bone('Spool',(-49,-37,294),(-77,-45,330),'Pelvis')
bone('Pouch',(45,-33,296),(54,-40,340),'Pelvis')
finger_rest={}
for side,s in [('L',1),('R',-1)]:
 l='.'+side
 bone('Thigh'+l,(s*33,0,329),(s*65,-6,498),'Pelvis',(0,-1,0))
 bone('Shin'+l,(s*65,-6,498),(s*94,6,694),'Thigh'+l,(0,-1,0))
 bone('Foot'+l,(s*94,6,694),(s*108,-40,738),'Shin'+l,(0,0,1))
 bone('Toe'+l,(s*108,-40,738),(s*116,-69,738),'Foot'+l,(0,0,1))
 bone('Clavicle'+l,(s*17,4,135),(s*66,6,157),'Chest',(0,0,1))
 bone('UpperArm'+l,(s*66,6,157),(s*97,3,220),'Clavicle'+l,(0,1,0))
 bone('Forearm'+l,(s*97,3,220),(s*148,-11,309),'UpperArm'+l,(0,1,0))
 H=pickle.load(open('work/'+side+'.pkl','rb'))
 bone('Radius'+l,(s*97,3,220),(s*148,-11,309),'Forearm'+l,(0,1,0))
 bone('Hand'+l,(s*148,-11,309),(s*170.3,-11.1,347),'Forearm'+l,(0,1,0))
 finger_rest.update({k+l:Q(q) for k,q in H['rest'].items()})
 for n in hands.BONES:
  if n[-1].isdigit():
   h,t,d=H['bones'][n]
   parent='Hand' if n[-1]=='1' else n[:-1]+str(int(n[-1])-1)
   bone(n+l,h,t,parent+l,d,True)
 for typ,v in [('Eye',69),('Lid',66.7),('Brow',63.5)]:
  bone(typ+l,(s*11,-26,v),(s*11,-26,v-3.4),'Head')
bpy.ops.object.mode_set(mode='OBJECT')
B=a.pose.bones
for b in B:b.rotation_mode='QUATERNION'
collections={}
for b in a.data.bones:
 name=b.name.split('.')[0]
 category=('Expression' if name in ['Eye','Brow','Lid','Jaw'] else 'Fingers' if name[-1].isdigit() else 'Secondary' if name in ['Fringe','Crest','Tailwind','Spool','Pouch'] else 'Body')
 if category not in collections:collections[category]=a.data.collections.new(category)
 collections[category].assign(b)
 b.color.palette={'Expression':'THEME09','Body':'THEME04','Secondary':'THEME03','Fingers':'THEME02'}[category]
def material(name,file):
 m=bpy.data.materials.new(name);m.use_nodes=True;m.use_backface_culling=True
 nt=m.node_tree;nt.nodes.clear();node=nt.nodes.new;link=nt.links.new
 tex=node('ShaderNodeTexImage');tex.location=(-680,110)
 im=bpy.data.images.load(root+'/work/'+file+'.png',check_existing=True)
 if not im.packed_file:im.pack()
 tex.image=im;tex.interpolation='Linear'
 output=node('ShaderNodeOutputMaterial');output.location=(400,40)
 flat=node('ShaderNodeEmission');flat.location=(-235,135);link(tex.outputs[0],flat.inputs[0])
 geom=node('ShaderNodeNewGeometry');geom.location=(-455,-200)
 transp=node('ShaderNodeBsdfTransparent');transp.location=(-50,-91)
 mix=node('ShaderNodeMixShader');mix.location=(171,66)
 link(geom.outputs['Backfacing'],mix.inputs[0]);link(flat.outputs[0],mix.inputs[1]);link(transp.outputs[0],mix.inputs[2]);link(mix.outputs[0],output.inputs['Surface'])
 nt.nodes.active=tex
 return m
mats=[material('01  •  Daybreak','Pigment'),material('02  •  Hands','Hands'),material('03  •  Ink','Pigment')]
def mesh(g,P,F,U,W):
 me=bpy.data.meshes.new(g);me.from_pydata([p(q) for q in P],[],[q[::-1] for q in F]);me.update()
 indices=[];uv=[]
 for u in U:
  hand=u[0][1]>=2048
  if hand:uv.extend([(x/1024,1-(y-2048)/1024) for x,y in u[::-1]])
  else:uv.extend([(x/2048,1-y/2048) for x,y in u[::-1]])
  indices.append(2 if g=='Ink' else 1 if hand else 0)
 mapping=sorted(set(indices))
 for idx in mapping:me.materials.append(mats[idx])
 me.polygons.foreach_set('material_index',np.array([mapping.index(i) for i in indices],dtype=np.int32));me.polygons.foreach_set('use_smooth',np.ones(len(F),'bool'))
 me.uv_layers.new(name='Illustration').data.foreach_set('uv',np.asarray(uv,'f').ravel())
 ob=place(bpy.data.objects.new(g,me));ob.parent=a;groups={}
 for i,w in enumerate(W):
  ww={w:1} if type(w)==str else w
  for k,x in ww.items():
   if x<1.e-5:continue
   assert k in B,k
   if k not in groups:groups[k]=ob.vertex_groups.new(name=k)
   groups[k].add([i],float(x/sum(ww.values())),'REPLACE')
 ob.modifiers.new('Bind','ARMATURE').object=a
 return ob
data=pickle.load(open('work/geo.bin','rb'));obs=[mesh(g,*d) for g,d in data.items()];del data
P={b.name:b.head_local.copy() for b in a.data.bones}
T={b.name:b.tail_local.copy() for b in a.data.bones}
q0={b.name:b.matrix_local.to_quaternion() for b in a.data.bones}
par={b.name:b.parent.name if b.parent else None for b in a.data.bones}
def action(name):
 a.animation_data_create();ac=bpy.data.actions.new(name);ac.use_fake_user=True
 a.animation_data.action=ac
 for b in B:b.matrix_basis=Matrix.Identity(4)
 return ac
def update_pose(fr,globalq={},localq={},translate={},fingers='relaxed',amount=1.,allbones=False):
 for b in B:
  n=b.name
  if n in globalq:
   diff=globalq.get(par[n],Q()).inverted()@globalq[n]
   b.rotation_quaternion=q0[n].inverted()@diff@q0[n]
  elif n in localq:b.rotation_quaternion=q0[n].inverted()@localq[n]@q0[n]
  if n in translate:b.location=q0[n].inverted()@(V(translate[n])*S)
 for side in 'LR':
  hands.pose(a,side,fingers,amount)
  if fingers=='relaxed':
   for n in [1,2,3]:
    little=B['Little'+str(n)+'.'+side]
    little.rotation_quaternion=Q().slerp(little.rotation_quaternion,.83)
 for n,q in finger_rest.items():B[n].rotation_quaternion=q.inverted()@B[n].rotation_quaternion
 for b in B:
  n=b.name
  if n in translate or allbones:b.keyframe_insert('location',frame=fr,group=n)
  if n in globalq or n in localq or allbones or n.split('.')[0][-1].isdigit():
   q=b.rotation_quaternion.copy()
   if q.w<0:q.negate();b.rotation_quaternion=q
   b.keyframe_insert('rotation_quaternion',frame=fr,group=n)
def interpolation(act,mode):
 for layer in act.layers:
  for strip in layer.strips:
   for bag in strip.channelbags:
    for c in bag.fcurves:
     for k in c.keyframe_points:
      k.interpolation=mode
      if mode=='BEZIER':k.handle_left_type=k.handle_right_type='AUTO_CLAMPED'
def foot(u):
 # stance at constant belt speed between heel-strike and release
 if u<.55:
  ang=-10*(1-ramp(u/.11))+25*ramp((u-.39)/.18)
  pivot=V((0,31.8 if u<.25 else -80.0,-57.90 if u<.25 else -56.03))
  shift=pivot-rx(ang)@pivot
  return -109+440*u+shift.y,max(0,shift.z- (min(1.96,.32*ang) if u>.25 else 0)),ang
 t=(u-.55)/.45
 keys=[(.55,103.0,25.88,24.14),(.60,115,42,34),(.67,99,59,37),(.76,43,55,25),(.84,-32,31,5),(.93,-102,14,-13),(1,-98.5,4.66,-10)]
 j=min(len(keys)-2,sum(step[0]<u for step in keys)-1);j=max(0,j);h=keys[j+1][0]-keys[j][0];t=(u-keys[j][0])/h
 def point(k):
  a,b=keys[j][k],keys[j+1][k]
  m=(b-keys[j-1][k])/(keys[j+1][0]-keys[j-1][0])*h if j else [0,330,240,80][k]*h
  n=(keys[j+2][k]-a)/(keys[j+2][0]-keys[j][0])*h if j+2<len(keys) else [0,440,0,0][k]*h
  return (2*t**3-3*t**2+1)*a+(t**3-2*t*t+t)*m+(-2*t**3+3*t*t)*b+(t**3-t*t)*n
 return tuple(map(point,[1,2,3]))
def walkframe(i):
 t=(i%24)/24;phase=2*pi*t;c=cos(phase);s=sin(phase)
 mov=V((8*sin(phase-.22),1.2*sin(phase*2),-10.6-6.5*cos(phase*2-.59)))
 hip=rz(-5.4*c)@ry(-2.4*s)
 chest=rz(6.6*cos(phase-.16))@ry(-1.85*sin(phase-.23))@rx(4.2+1.2*sin(phase*2-.4))
 G={'Pelvis':hip,'Spine':ry(-1.4*s)@rx(2.2),'Chest':chest,'Neck':rz(2*c)@rx(2),'Head':rz(.9*c)@rx(.65*sin(phase*2-.83))}
 L={}
 for side,k in [('L',1),('R',-1)]:
  l='.'+side;th='Thigh'+l;sh='Shin'+l;ft='Foot'+l
  # two-link leg solve. rotations stored on FK joints
  u=(t+(.5 if k<0 else 0))%1
  y,z,angle=foot(u)
  A=P['Pelvis']+mov*S+hip@(P[th]-P['Pelvis'])
  C=V((k*(30+3*ramp((u-.55)/.15)*(1-ramp((u-.83)/.17))),y,58+z))*S
  v0=P[sh]-P[th];w0=P[ft]-P[sh];p0=v0.length;p1=w0.length
  D=C-A;d=min(D.length,p0+p1-.00005);axis=D.normalized()
  pole=V((k*.10,-1,0));perp=(pole-axis.dot(pole)*axis).normalized()
  m=.5*(p0*p0-p1*p1+d*d)/d
  v=m*axis+perp*math.sqrt(max(0,p0*p0-m*m));w=d*axis-v
  G[th]=v0.rotation_difference(v);G[sh]=w0.rotation_difference(w)
  G[ft]=rx(angle)@rz(-k*12.9)
  if i<=12 and k==1: print('CONTACT',i,tuple(round(x,1) for x in (y,z,angle,(D.length-d)/S)),flush=True)
  swing=cos(phase-.11)*k;arm='UpperArm'+l;fore='Forearm'+l
  G['Clavicle'+l]=chest@rz(2.5*swing)
  clear=max(0,cos(phase-5.1))**3
  G[arm]=rz(1.2*k)@rx(22*swing+4)@ry(k*(8.5 if k>0 else 6.25-1.7*clear))
  G[fore]=rx(21*swing-8+3*sin(phase*2))@ry(k*(11.4 if k>0 else 4.3-4.65*clear))
  L['Radius'+l]=R((T[fore]-P[fore]).normalized(),k*63)
  G['Hand'+l]=G[fore]@R((T['Hand'+l]-P['Hand'+l]).normalized(),k*72)@rz(k*-5)
  L['Fringe'+l]=rx(2.5*sin(phase*2-1.6))@ry(2.4*s)
 L['Pouch']=rx(-12-11*c+2.6*sin(phase*2-.5))@ry(-6+1.1*s)
 L['Spool']=rx(-9+9*c+2*sin(phase*2-.65))@ry(6+2*s)
 L['Tailwind']=rx(4*sin(phase*2-1.1))@rz(2*s)
 L['Crest']=ry(-3*s)@rx(3.6*sin(2*phase-.8))
 update_pose(i+1,G,L,{'Pelvis':mov},amount=.96)
def make_actions():
 walk=action('Walk')
 for i in range(25):walkframe(i)
 interpolation(walk,'LINEAR')
 hand=action('Hands')
 for i,pose in enumerate(['open','fist','point','relaxed']):
  for f in [1+18*i,13+18*i]:update_pose(f,fingers=pose,allbones=True)
 interpolation(hand,'BEZIER')
 for tag,fr in [('Spread',1),('Fist',19),('Point',37),('Relax',55)]:hand.pose_markers.new(tag).frame=fr
 return walk,hand
walk,hand=make_actions()
def activate(act):
 a.animation_data.action=act;a.animation_data.action_slot=act.slots[0]
 for b in B:b.matrix_basis=Matrix.Identity(4)
 sc.frame_set(1);bpy.context.view_layer.update()
activate(walk)
# saved viewport. Texture mode honors the inverted outline normals
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   sp=area.spaces.active;sp.shading.type='SOLID';sp.shading.light='FLAT';sp.shading.color_type='TEXTURE';sp.shading.show_backface_culling=True
   sp.shading.background_type='WORLD';sp.shading.show_shadows=False;sp.shading.show_cavity=False;sp.overlay.show_overlays=False
   sp.region_3d.view_location=(0,0,.925);sp.region_3d.view_distance=2.54;sp.region_3d.view_perspective='ORTHO'
   sp.region_3d.view_rotation=rz(26)@rx(86)
sc.world=bpy.data.worlds.new('Studio');sc.world.color=(.72,.70,.68)
sc.render.film_transparent=False
cam=place(bpy.data.objects.new('Portrait camera',bpy.data.cameras.new('Ortho')))
cam.data.type='ORTHO';cam.data.ortho_scale=2.08
cam.rotation_mode='QUATERNION';cam.rotation_quaternion=rz(18)@rx(86)
cam.location=V((0,0,.928))+cam.rotation_quaternion@V((0,0,4))
cam.hide_set(True);sc.camera=cam
sc.render.resolution_x=760;sc.render.resolution_y=1120
sc.world.color=(.7,.685,.665);sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.72,.70,.68,1);sc.cycles.transparent_max_bounces=32
a.select_set(True);bpy.context.view_layer.objects.active=a
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=root+'/final/kite.blend',compress=True)
# give the exporter an ordinary baseColorTexture graph for each material
for m in mats:
 nt=m.node_tree;pr=nt.nodes.new('ShaderNodeBsdfPrincipled');tex=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
 out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
 nt.links.new(tex.outputs[0],pr.inputs[0]);nt.links.new(pr.outputs[0],out.inputs[0])
a.select_set(False);bpy.context.view_layer.objects.active=obs[0]
for o in obs:o.select_set(True)
bpy.ops.object.join()
ob=bpy.context.object;ob.name='Kite • costume and skin';ob.data.name=ob.name
a.select_set(True);bpy.context.view_layer.objects.active=a
def export(filename):
 path=root+'/'+filename
 bpy.ops.export_scene.gltf(filepath=path,export_format='GLB',export_image_format='AUTO',export_animation_mode='ACTIONS',export_rest_position_armature=True,export_force_sampling=True,export_frame_range=False,export_optimize_animation_size=True,export_optimize_animation_keep_anim_armature=False,export_anim_slide_to_zero=True,export_yup=True,export_vertex_color='NONE',export_influence_nb=4,export_cameras=False,export_lights=False)
 raw=open(path,'rb').read();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);end=raw[20+n:]
 for m in g['materials']:
  assert 'baseColorTexture' in m['pbrMetallicRoughness']
  m['extensions']={'KHR_materials_unlit':{}};m['doubleSided']=False
  m['pbrMetallicRoughness']['metallicFactor']=0;m['pbrMetallicRoughness']['roughnessFactor']=1
  m.pop('alphaMode',None)
 g['extensionsUsed']=sorted(set(g.get('extensionsUsed',[])+['KHR_materials_unlit']))
 buf=json.dumps(g,separators=(',',':')).encode('utf8');buf+=b' '*(-len(buf)%4)
 with open(path,'wb') as out:out.write(struct.pack('<4sIII4s',b'glTF',2,20+len(buf)+len(end),len(buf),b'JSON')+buf+end)
 print('EXPORTED',filename,len(g['meshes']),[(ani['name'],len(ani['channels'])) for ani in g['animations']],[(pr['material'],g['accessors'][pr['indices']]['count']//3) for pr in g['meshes'][0]['primitives']])
export('final/kite.glb')
if 'qa' in args:exec(open('stress.py').read())
