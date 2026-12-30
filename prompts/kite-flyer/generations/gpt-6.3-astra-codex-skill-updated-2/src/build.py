import bpy,os,sys,numpy as np,math,pickle,json,struct
from math import sin,cos,pi,radians,sqrt
from mathutils import Matrix,Vector,Quaternion
sys.dont_write_bytecode=True
os.chdir('/path/to/kite')
sys.path.insert(0,'~/.agents/skills/blender-game-assets/hands')
import hands
argv=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.edit.use_global_undo=False
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.name='Kite | Flight line'
scene.render.fps=24
scene.unit_settings.system='METRIC'
scene.view_settings.view_transform='Standard'
scene.view_settings.look='None'
scene.render.engine='CYCLES'
scene.cycles.samples=4;scene.cycles.use_denoising=False;scene.cycles.max_bounces=0;scene.cycles.transparent_max_bounces=32
scene.render.resolution_x=820;scene.render.resolution_y=1100;scene.render.resolution_percentage=100
world=bpy.data.worlds.new('Warm paper');scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.716,.716,.716,1)
S=.00246;floor=750.4
def W(x,y,z):return Vector((x*S,y*S,(floor-z)*S))
def D(x,y,z):return Vector((x,y,-z))
def rot(axis,d):return Quaternion(Vector(axis),radians(d))
X=lambda a:rot((1,0,0),a)
Y=lambda a:rot((0,1,0),a)
Z=lambda a:rot((0,0,1),a)
sides=[(1,'L'),(-1,'R')]
mesh=pickle.load(open('work/mesh','rb'));hand=pickle.load(open('work/armdata','rb'))
rig=bpy.data.armatures.new('Kite | Rig')
arm=bpy.data.objects.new('Kite',rig)
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active=arm;arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
eb=rig.edit_bones
groups={}
def bone(n,h,t,par=None,roll=None,grp='Torso'):
 b=eb.new(n);b.head=W(*h);b.tail=W(*t)
 if par:b.parent=eb[par]
 if roll is not None:b.align_roll(D(*roll))
 groups[n]=grp
 return b
bone('Root',(0,0,floor),(0,0,floor-42))
bone('Hips',(0,0,330),(0,0,274),'Root')
bone('Spine.01',(0,0,274),(0,-2,226),'Hips')
bone('Spine.02',(0,-2,226),(0,0,183),'Spine.01')
bone('Chest',(0,0,183),(0,3,120),'Spine.02')
bone('Neck',(0,3,120),(0,4,92),'Chest')
bone('Head',(0,4,92),(0,2,41),'Neck')
for s,l in sides:
 def B(n,h,t,par,roll=None,group='Arms'):return bone(n+'.'+l,h,t,par,roll,group)
 B('Clavicle',(18*s,2,140),(68*s,3,161),'Chest')
 B('UpperArm',(68*s,3,161),(101*s,6,209),'Clavicle.'+l,(0,1,0))
 B('Forearm',(101*s,6,209),(151*s,-12,310),'UpperArm.'+l,(0,1,0))
 B('Roll',(108*s,3.48,223.14),(151*s,-12,310),'Forearm.'+l,(0,1,0))
 B('Hand',(151*s,-12,310),hand[l]['bones']['Middle1'][0],'Roll.'+l,(0,1,0))
 for n,(h,t,g) in hand[l]['bones'].items():
  if not n[-1].isdigit():continue
  B(n,h,t,('Hand' if n[-1]=='1' else n[:-1]+str(int(n[-1])-1))+'.'+l,g,'Fingers · '+l)
 arm['hand_shape_'+l]=.43
 B('Thigh',(31*s,0,330),(61*s,-6,495),'Hips',(0,-1,0),'Legs')
 B('Shin',(61*s,-6,495),(95*s,12,685),'Thigh.'+l,(0,-1,0),'Legs')
 B('Foot',(95*s,12,685),(s*112,-36,733),'Shin.'+l,None,'Legs')
 B('Toe',(s*112,-36,733),(s*124,-71,733),'Foot.'+l,None,'Legs')
 B('Brow',(s*10,-33,65),(s*10,-37,65),'Head',None,'Face')
 B('Lid',(s*10.78,-33,70.6),(s*10.78,-33,67.2),'Head',None,'Face')
 B('Lash',(s*10.78,-33,68),(s*10.78,-37,68),'Lid.'+l,None,'Face').inherit_scale='NONE'
 B('Eye',(s*10.78,-32,69),(s*10.78,-37,69),'Lid.'+l,None,'Face')
 B('Sweep',(s*13,0,43),(s*42,2,62),'Head',None,'Wind')
bone('Smile',(0,-33,89),(0,-33,95),'Head',None,'Face')
bone('Fringe',(-10,-30,42),(0,-39,72),'Head',None,'Wind')
bone('Crown',(-10,-10,35),(0,23,59),'Head',None,'Wind')
bone('Pouch',(53,-27,292),(65,-32,352),'Hips',None,'Equipment')
bone('Reel',(-52,-32,293),(-78,-38,330),'Hips',None,'Equipment')
bpy.ops.object.mode_set(mode='OBJECT');rig.display_type='OCTAHEDRAL';rig.show_names=False;arm.show_in_front=False
for k in dict.fromkeys(groups.values()):
 c=rig.collections.new(k)
 for n,g in groups.items():
  if g!=k:continue
  c.assign(rig.bones[n])
  rig.bones[n].color.palette={'Legs':'THEME04','Arms':'THEME03','Wind':'THEME09','Equipment':'THEME06','Face':'THEME05','Torso':'THEME01'}.get(g,'THEME07')
# single packed texture and internal ink swatch
image=bpy.data.images.load(os.path.abspath('work/Kite.png'));image.name='Kite · Gouache   2048';image.pack()
def material(cycles):
 mat=bpy.data.materials.new('Kite | Cel colour');mat.use_nodes=True;mat.use_backface_culling=True
 nt=mat.node_tree;nt.nodes.clear()
 def node(t,x,y):
  n=nt.nodes.new('ShaderNode'+t);n.location=(x,y);return n
 tex=node('TexImage',-620,60);tex.image=image;tex.interpolation='Linear';tex.extension='EXTEND'
 out=node('OutputMaterial',265,70)
 if cycles:
  path=node('LightPath',-303,-307);out.location.y=-380
  preview=node('MixShader',36,-408)
  out.label='Realtime and glTF'
  cyclesOut=node('OutputMaterial',265,70);cyclesOut.target='CYCLES';cyclesOut.label='Cycles'
  out.is_active_output=True
  em=node('Emission',-290,40);nt.links.new(tex.outputs[0],em.inputs[0])
  geo=node('NewGeometry',-290,380);blend=node('MixShader',36,100);trans=node('BsdfTransparent',-280,-128)
  nt.links.new(geo.outputs['Backfacing'],blend.inputs[0]);nt.links.new(em.outputs[0],blend.inputs[1]);nt.links.new(trans.outputs[0],blend.inputs[2]);nt.links.new(blend.outputs[0],cyclesOut.inputs['Surface'])
  nt.links.new(path.outputs['Is Camera Ray'],preview.inputs[0]);nt.links.new(trans.outputs[0],preview.inputs[1]);nt.links.new(em.outputs[0],preview.inputs[2]);nt.links.new(preview.outputs[0],out.inputs['Surface'])
 else:
  bs=node('BsdfPrincipled',-220,0);bs.inputs['Roughness'].default_value=1.;nt.links.new(tex.outputs[0],bs.inputs['Base Color']);nt.links.new(bs.outputs[0],out.inputs['Surface'])
 nt.nodes.active=tex
 return mat
mat=material(True)
pieces=bpy.data.collections.new('Kite  /  skinned artwork');scene.collection.children.link(pieces)
obs=[]
for n,(verts,faces,uv,w,inks) in mesh.items():
 me=bpy.data.meshes.new(n);v=(verts*[1,1,-1]+[0,0,floor])*S
 me.from_pydata(v.tolist(),[],[f[::-1] for f in faces])
 lay=me.uv_layers.new(name='Kite');lay.data.foreach_set('uv',np.asarray([q for row in uv for q in reversed(row)],'f').ravel())
 me.polygons.foreach_set('use_smooth',[True]*len(faces));me.update()
 ob=bpy.data.objects.new(n,me);pieces.objects.link(ob);ob.data.materials.append(mat)
 ob.parent=arm;obs.append(ob)
 gr={}
 def add(n,i,val):
  if n not in gr:gr[n]=ob.vertex_groups.new(name=n)
  gr[n].add([i],val,'REPLACE')
 for i,weights in enumerate(w):
  if 'Palm' in n:
   for b in list(weights):
    if b.startswith('Forearm'):
     a=weights.pop(b);r=max(0,min(1,(verts[i,2]-222)/61))
     if len(weights)>=3:r=1
     if r>.0001:weights['Roll.'+b[-1]]=a*r
     if r<.9999:weights[b]=a*(1-r)
  for b,val in weights.items():
   assert b in rig.bones,b
   add(b,i,val)
 outline=ob.vertex_groups.new(name='Outline')
 inkstart=next((i for i,c in enumerate(inks) if c),None)
 if inkstart is not None:outline.add(list(set(k for f in faces[inkstart:] for k in f)),1,'REPLACE')
 ob.modifiers.new('Kite | Deform','ARMATURE').object=arm
print('Armature',len(rig.bones),'pieces',len(obs),flush=True)
# motion
pb=arm.pose.bones
basis={b.name:b.matrix_local.to_quaternion() for b in rig.bones}
for b in pb:b.rotation_mode='QUATERNION'
def poseworld(n,q):
 b=pb[n];pr=worldq.get(b.parent.name,Quaternion()) if b.parent else Quaternion()
 b.rotation_quaternion=basis[n].inverted()@pr.inverted()@q@basis[n];worldq[n]=q
def inherit(n):
 worldq[n]=worldq.get(pb[n].parent.name,Quaternion())
def aim(n,v,twist=0):
 src=(rig.bones[n].tail_local-rig.bones[n].head_local).normalized();dest=v.normalized()
 q=rot(dest,twist)@src.rotation_difference(dest)
 poseworld(n,q)
def reset():
 for b in pb:b.matrix_basis=Matrix.Identity(4)
def action(name):
 arm.animation_data_create();arm.animation_data.action=None
 reset()
 a=bpy.data.actions.new(name);a.use_fake_user=True;arm.animation_data.action=a
 return a
def key(f):
 for p in pb:
  p.keyframe_insert(data_path='rotation_quaternion',frame=f,group=p.name)
  if p.name in ('Hips','Smile','Root'):p.keyframe_insert(data_path='location',frame=f,group=p.name)
  if p.name.startswith('Lid.'):p.keyframe_insert(data_path='scale',frame=f,group=p.name)
def herm(t,K):
 for i in range(1,len(K)):
  ta,va,ma=K[i-1];tb,vb,mb=K[i]
  if t<=tb:
   d=tb-ta;f=(t-ta)/d
   return (2*f**3-3*f*f+1)*va+(f**3-2*f*f+f)*ma*d+(-2*f**3+3*f*f)*vb+(f**3-f*f)*mb*d
 return K[-1][1]
def walk(t):
 global worldq
 worldq={};reset();t=t%1;a=math.tau*t;ct=cos(a);st=sin(a)
 hip=W(7.6*st,0,333.8+4.65*cos(2*a-1.05)-1.4*cos(4*a-.3))
 pb['Hips'].location=basis['Hips'].inverted()@(hip-rig.bones['Hips'].head_local)
 poseworld('Hips',Z(-5.7*ct)@Y(3.15*st)@X(2.6))
 poseworld('Spine.01',Z(-3.7*ct)@Y(1.6*st)@X(4.7))
 poseworld('Spine.02',Z(2*ct)@Y(-1.3*st)@X(4.1))
 poseworld('Chest',Z(6.8*ct)@Y(-2.6*st)@X(3.9-.92*sin(2*a)))
 poseworld('Neck',Z(3*ct)@Y(-1.6*st)@X(2.3))
 poseworld('Head',Z(1.9*ct)@Y(-.92*st)@X(1.2-.85*sin(2*a-.55)))
 for s,l in sides:
  ph=(t+(0 if s==1 else .5))%1
  roll=herm(ph,[(0,-12,80),(.09,0,0),(.41,0,0),(.52,12,198),(.62,31,55),(.72,26,-132),(.88,-4,-128),(.964,-14,0),(1,-12,80)])
  travel=herm(ph,[(0,-106,424),(.58,139.92,424),(.641,151,0),(.82,2,-1270),(.955,-116,0),(1,-106,424)])
  clearance=herm(ph,[(0,0,0),(.575,0,0),(.665,17,179),(.779,27,0),(.912,16,-143),(1,0,0)])
  yaw=s*8
  footrot=Z(yaw)@X(roll)@Z(-16*s)
  pivot=25 if roll<=0 else -76
  d=(X(roll)@Vector((0,pivot,-64.99)))-Vector((0,pivot,-64.99))
  # Place the lowest actual sole vertex on the floor. Maintain a fixed pivot as the toes leave the ground.
  shoe=mesh['13  •  Trail boot '+l][0]
  sref=(shoe[shoe[:,2]>728]-[95*s,12,685])*[1,1,-1]
  support=min(sref@np.asarray(footrot.to_matrix())[2])
  ank=W(s*(34+9*sin(pi*max(0,(ph-.58)/.42)))+d.y*sin(radians(yaw)),travel-d.y*cos(radians(yaw)),floor+support-clearance)
  head=hip+worldq['Hips']@(rig.bones['Thigh.'+l].head_local-rig.bones['Hips'].head_local)
  v=ank-head;length=v.length
  u,vv=[rig.bones[n+'.'+l].length for n in ('Thigh','Shin')]
  reach=min(length,u+vv-.00004)
  if length>u+vv:print('Overreach',t,l,(length-u-vv)/S)
  n=v.normalized();pole=Vector((.15*s,-1,0));side=(pole-n*n.dot(pole)).normalized()
  f=(u*u+reach*reach-vv*vv)/(2*reach)
  knee=head+n*f+side*sqrt(max(.0,u*u-f*f))
  aim('Thigh.'+l,knee-head);aim('Shin.'+l,ank-knee)
  poseworld('Foot.'+l,footrot);poseworld('Toe.'+l,footrot)
  poseworld('Clavicle.'+l,worldq['Chest']@Z(1.3*ct))
  swing=s*cos(a-.122)
  aim('UpperArm.'+l,Vector((s*(.39+.045*(1-swing**2)),.415*swing+.092,-1)),s*13)
  aim('Forearm.'+l,Vector((s*((.492 if s<0 else .34)-.094*swing**2+(.06*max(0,-swing) if s<0 else 0)),.452*swing-.15,-1)),s*22)
  q=worldq['Forearm.'+l];axis=q@(rig.bones['Forearm.'+l].tail_local-rig.bones['Forearm.'+l].head_local)
  poseworld('Roll.'+l,rot(axis,s*61)@q)
  poseworld('Hand.'+l,rot(axis,s*63)@q@Y(s*15))
  hands.pose(arm,l,'relaxed',.78)
  # light stagger in fingers on the return phase
  for i,fing in enumerate(('Little','Ring','Middle','Index')):
   phal=pb[fing+'2.'+l]
   phal.rotation_quaternion=phal.rotation_quaternion@X((-4,-5.5,-4.7,-2.7)[i]+1.6*sin(a*s))
   base=pb[fing+'1.'+l]
   base.rotation_quaternion=base.rotation_quaternion@Z(s*(6.5,1.8,-.8,-4.55)[i])@X((-5,-1.7,-2,-1)[i])
  # With a raised thigh the hip attachments rotate out a little, in character space.
  lifted=max(0,-(knee-head).y/(u*1.0))
  if s==1:
   poseworld('Pouch',worldq['Hips']@Y(-4.9*lifted)@X(-15*lifted+1.5*sin(a-.53)))
  else:
   poseworld('Reel',worldq['Hips']@Y(7.2*lifted)@X(-14*lifted+1.2*sin(a-.58)))
  pb['Sweep.'+l].rotation_quaternion=X(s*1.7*sin(2*a-.8))

 pb['Crown'].rotation_quaternion=X(1.38*sin(2*a-.64))
 pb['Fringe'].rotation_quaternion=X(1.58*sin(2*a-.35))@Z(1.41*ct)
Walk=action('Walk')
for f in range(25):
 walk(f/24);key(f+1)
Hands=action('Hands')
gestures={}
for f,name in [(1,'open'),(13,'open'),(19,'fist'),(31,'fist'),(37,'point'),(49,'point'),(55,'relaxed'),(67,'relaxed')]:
 reset()
 for s,l in sides:
  hands.pose(arm,l,name)
  if name in ('point','fist'):
   for i,fing in enumerate(('Little','Ring','Middle','Index')):
    if name=='point' and fing=='Index':continue
    pb[fing+'1.'+l].rotation_quaternion.rotate(X((-4,-3.4,-3.7,-4)[i]))
    pb[fing+'2.'+l].rotation_quaternion.rotate(X((-5,-4,-5,-3.4)[i]))
   pb['Thumb2.'+l].rotation_quaternion.rotate(X(-5.5))
   pb['Thumb3.'+l].rotation_quaternion.rotate(X(-4.8))
   # Correct the surface contact of the pads against the palm for this build.
   press={
    'fist':{'Index1': (-16.05, 1.14), 'Index2': (-16.05, 0.0), 'Index3': (-5.42, 0.0), 'Middle1': (-11.16, -0.29), 'Middle2': (-15.16, 0.0), 'Middle3': (-7.06, 0.0), 'Ring1': (-14.8, 0.36), 'Ring2': (-17.3, 0.0), 'Ring3': (-8.92, 0.0), 'Little1': (-15.15, -1.09), 'Little2': (-15.75, 0.0), 'Little3': (-6.06, 0.0), 'Thumb1': (0.21, 3.95), 'Thumb2': (1.17, 1.11), 'Thumb3': (0.27, 0.0)},
    'point':{'Middle1': (-6.64, 0.45), 'Middle2': (-7.14, 0.0), 'Middle3': (-4.86, 0.0), 'Ring1': (-16.29, 0.28), 'Ring2': (-18.99, 0.0), 'Ring3': (-7.72, 0.0), 'Little1': (-14.78, -0.52), 'Little2': (-15.28, 0.0), 'Little3': (-5.91, 0.0), 'Thumb1': (0.83, 3.63), 'Thumb2': (0.22, 1.44), 'Thumb3': (0.0, 0.0)}}
   for knuckle,(flex,side) in press[name].items():
    q=pb[knuckle+'.'+l]
    q.rotation_quaternion=q.rotation_quaternion@Quaternion(Vector((radians(flex),0,radians(s*side))).normalized(),radians(sqrt(flex*flex+side*side))) if flex or side else q.rotation_quaternion
  if name=='relaxed':
   for i,fing in enumerate(('Little','Ring','Middle','Index')):
    b=pb[fing+'1.'+l];b.rotation_quaternion=b.rotation_quaternion@Z(s*(4,1.8,-.7,-3)[i])@X((-5,-3,-2,-2)[i])
    pb[fing+'2.'+l].rotation_quaternion.rotate(X((-3,-3.5,-2,-2)[i]))
  if name=='open':
   n='Thumb1.'+l
   pb[n].rotation_quaternion=basis[n].inverted()@Y(26*s)@basis[n]@pb[n].rotation_quaternion
   # keep the broad fan, with the centre finger extending the forearm
   for dig,angle in [('Index',3.2),('Middle',-2.25),('Ring',-3.3),('Little',-6)]:
    n=dig+'1.'+l
    pb[n].rotation_quaternion=basis[n].inverted()@Y(angle*s)@basis[n]@pb[n].rotation_quaternion
 key(f)
 gestures[f]={b.name:b.rotation_quaternion.copy() for b in pb if groups[b.name].startswith('Fingers')}
# Stagger curl from the little finger toward the thumb. Release the thumb first.
for fa,fb in [(13,19),(31,37),(49,55)]:
 for n,q in gestures[fa].items():
  q2=gestures[fb][n]
  if q.rotation_difference(q2).angle<0.001:continue
  finger=n.split('.')[0][:-1]
  timing={'Little':.36,'Ring':.42,'Middle':.56,'Index':.64,'Thumb':.78}
  t=timing[finger]
  if fa==31:t=.25 if finger=='Thumb' else .64
  if fa==49:t=1-t
  pb[n].rotation_quaternion=q.slerp(q2,1-t)
  if n.split('.')[0]=='Thumb1':
   direction=1 if n.endswith('.L') else -1
   pb[n].rotation_quaternion=pb[n].rotation_quaternion@Z(direction*{13:7,31:10,49:7}[fa])
  pb[n].keyframe_insert(data_path='rotation_quaternion',frame=fa+3,group=n)
# Thumb pad arcs over the displaced knuckles and settles last on the fist.
for f,arc in [(18,2.7),(50,5.8)]:
 scene.frame_set(f)
 for s,l in sides:
  b=pb['Thumb1.'+l]
  b.rotation_quaternion=b.rotation_quaternion.normalized()@Z(s*arc)
  b.keyframe_insert(data_path='rotation_quaternion',frame=f,group=b.name)
if 'stress' in argv:
 stress=action('Range tests')
 for f in range(1,8):
  reset()
  if f==1:walk(.15)
  if f==2:
   for s,l in sides:
    pb['Thigh.'+l].rotation_quaternion=Z(s*0)@basis['Thigh.'+l].inverted()@X(-64)@basis['Thigh.'+l]
    pb['Shin.'+l].rotation_quaternion=basis['Shin.'+l].inverted()@X(95)@basis['Shin.'+l]
   pb['Spine.01'].rotation_quaternion=X(18)
   for b,side in [('Reel',-1),('Pouch',1)]:pb[b].rotation_quaternion=basis[b].inverted()@Y(-side*18)@X(-54)@basis[b]
  if f==3:
   worldq={}
   for s,l in sides:
    poseworld('Clavicle.'+l,Y(-18*s));aim('UpperArm.'+l,D(.35*s,-.2,-1));aim('Forearm.'+l,D(.3*s,-.06,-1))
  if f==4:pb['Spine.02'].rotation_quaternion=Y(38)
  if f==5:pb['Head'].rotation_quaternion=Y(55)
  if f==6:
   for s,l in sides:
    hands.pose(arm,l,'fist');pb['Lid.'+l].scale.y=.025
   pb['Smile'].location.y=.005
  if f==7:
   walk(.69)
   for s,l in sides:pb['Forearm.'+l].rotation_quaternion=basis['Forearm.'+l].inverted()@X(-47)@basis['Forearm.'+l]
  key(f)
def choose(a):
 arm.animation_data.action=a;arm.animation_data.action_slot=a.slots[0]
 scene.frame_start=1;scene.frame_end=int(a.frame_range[1]);scene.frame_set(1);bpy.context.view_layer.update()
for f,n in [(1,'Spread'),(19,'Fist'),(37,'Point'),(55,'Relax')]:
 mk=Hands.pose_markers.new(n);mk.frame=f
for f,n in [(1,'Left contact'),(7,'Pass'),(13,'Right contact'),(19,'Pass'),(25,'Loop')]:
 mk=Walk.pose_markers.new(n);mk.frame=f
choose(Walk)
scene.frame_end=24
def studio():
 cam=bpy.data.objects.new('Portrait | Camera',bpy.data.cameras.new('Portrait'));scene.collection.objects.link(cam)
 cam.location=(0,-4,.9);cam.rotation_euler=(pi/2,0,0);cam.data.type='ORTHO';cam.data.ortho_scale=1.98;cam.hide_set(True);scene.camera=cam
 for screen in bpy.data.screens:
  for a in screen.areas:
   if a.type=='VIEW_3D':
    sp=a.spaces.active;sh=sp.shading;sh.type='SOLID';sh.light='FLAT';sh.color_type='TEXTURE';sh.show_backface_culling=True;sh.show_shadows=False;sh.show_object_outline=False
    sh.background_type='WORLD';sp.overlay.show_overlays=False
    sp.region_3d.view_rotation=X(90);sp.region_3d.view_location=(0,0,.915);sp.region_3d.view_perspective='ORTHO';sp.region_3d.view_distance=2.75;sp.clip_start=.001
   if a.type=='DOPESHEET_EDITOR' and screen.name=='Layout':
    a.ui_type='DOPESHEET';a.spaces.active.mode='ACTION';a.spaces.active.show_region_ui=False
studio()
def save():
 bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('final/kite.blend'),compress=True)
if 'stress' not in argv:save()
# join skinned parts for delivery, two primitives sharing the atlas
for ob in obs:ob.select_set(True)
arm.select_set(False);bpy.context.view_layer.objects.active=obs[0]
bpy.ops.object.join();body=obs[0];body.name='Kite | Flight suit';body.data.name='Kite | Flight suit'
arm.select_set(True);bpy.context.view_layer.objects.active=arm
mat2=material(False);mat2.name='Kite | Colour';body.data.materials[0]=mat2
ink=mat2.copy();ink.name='Kite | Ink';body.data.materials.append(ink)
k=body.vertex_groups['Outline'].index
isink=set(v.index for v in body.data.vertices if any(g.group==k for g in v.groups))
for p in body.data.polygons:
 if p.vertices[0] in isink:p.material_index=1
body.vertex_groups.remove(body.vertex_groups['Outline'])
print('joined',len(body.data.vertices),'shell',len(isink),len(body.data.polygons),flush=True)
path='work/test.glb' if 'stress' in argv else 'final/kite.glb'
bpy.ops.export_scene.gltf(filepath=os.path.abspath(path),export_format='GLB',export_animations=True,export_animation_mode='ACTIONS',export_anim_single_armature=True,export_force_sampling=True,export_frame_range=False,export_yup=True,export_texcoords=True,export_normals=True,export_skins=True,export_influence_nb=4,export_image_format='AUTO',export_materials='EXPORT',export_current_frame=False,export_optimize_animation_size=True,export_anim_slide_to_zero=True,use_selection=True,export_extras=False)
# standard glTF unlit rendering with culling, no renderer-specific shader
data=open(path,'rb').read();length,=struct.unpack_from('<I',data,12);js=json.loads(data[20:20+length]);binary=data[20+length:]
js.setdefault('extensionsUsed',[]).append('KHR_materials_unlit')
for mat in js['materials']:
 mat['extensions']={'KHR_materials_unlit':{}};mat['doubleSided']=False
 assert 'baseColorTexture' in mat['pbrMetallicRoughness']
print('Export',[(a['name'],len(a['channels'])) for a in js['animations']],sum(js['accessors'][p['indices']]['count']//3 for m in js['meshes'] for p in m['primitives']),'triangles')
print(js['materials'])
for a in js['animations']:
 for name in ['Walk','Hands','Range tests']:
  if name in a['name']:a['name']=name
blob=json.dumps(js,separators=(',',':')).encode();blob+=b' '*(-len(blob)%4)
open(path,'wb').write(struct.pack('<4sIII4s',b'glTF',2,len(blob)+20+len(binary),len(blob),b'JSON')+blob+binary)
