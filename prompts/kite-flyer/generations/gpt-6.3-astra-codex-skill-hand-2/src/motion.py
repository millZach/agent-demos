from core import *
from outfit import hip,knee,ankle,shoulder,elbow,wrist
I=np.eye(3);S=np.diag([1,1,-1])
def local(p,mat):
 R=A(p.bone.matrix_local.to_3x3())
 return Matrix(R.T@S@mat@S@R).to_quaternion()
def reset(rig):
 for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
def start(rig,name):
 if rig.animation_data is None:rig.animation_data_create()
 rig.animation_data.action=None;reset(rig)
 act=bpy.data.actions.new(name);act.use_fake_user=True
 rig.animation_data.action=act
 return act
def make_pose(rig,relocs,absolute,displacement):
 world0={}
 for p in rig.pose.bones:
  n=p.name;parent=world0.get(p.parent.name,I) if p.parent else I
  if n in absolute:
   world0[n]=absolute[n];r=parent.T@absolute[n]
  else:
   r=relocs.get(n,I);world0[n]=parent@r
  p.rotation_mode='QUATERNION';p.rotation_quaternion=local(p,r)
  if n=='Hips':p.location=p.bone.matrix_local.to_3x3().inverted()@Vector(scale*S@displacement)
def keys(rig,frame,names=None):
 for pb in rig.pose.bones:
  if names and pb.name not in names:continue
  pb.keyframe_insert('rotation_quaternion',frame=frame,group=pb.name)
  if pb.name=='Hips':pb.keyframe_insert('location',frame=frame,group=pb.name)
def arm_targets(s,abduction,upper,lower,twist,handroll):
 suffix='.L' if s==1 else '.R'
 mir=A([s,1,1])
 d=rotate(X,upper)@A([s*sin(rad(abduction)),0,cos(rad(abduction))])
 a=spin(mir*(elbow-shoulder),d)
 l=rotate(X,lower)@A([s*sin(rad(abduction-5)),0,cos(rad(abduction-5))])
 b=spin(mir*(wrist-elbow),l)
 return {'UpperArm'+suffix:a,'Forearm'+suffix:rotate(l,-s*twist)@b,'Hand'+suffix:rotate(l,-s*(twist+handroll))@b}
def footpath(f,s):
 # motion of the planted foot relative to a character travelling at 420 drawing units/s.
 angle=np.interp(f,[0,1,2,8,9,10,11,12,13,14,15,17,19,21,22,23,24],[10,4,0,0,0,-3,-10,-21,-32,-38,-37,-23,-7,7,12,13,10])
 yaw=rotate(Z,-s*14.8)
 toe=max(-angle,0)*.73
 pitch=rotate(X,angle);toe_base=A([s*10,-47,23])
 contact=A([s*21,-73,44]) if angle<0 else A([-s*3,23,45.6])
 if f<=13 or f>=24:
  orig=yaw@contact
  if angle<0:delta=pitch@(yaw@toe_base+rotate(X,toe)@yaw@(contact-toe_base))-orig
  else:delta=pitch@orig-orig
  v=A([s*36,-99+17.5*(f%24),706.05])-delta
  v[2]+=np.interp(f%24,[0,1,2,9,10,11,12,13],[-1.53,-.61,0,0,.12,.385,.555,.555])
  if f==13:v[2]-=2
 else:
  def anchor(k):return footpath(k,s)[0].tolist()
  coords=[anchor(12),anchor(13),[s*37,98,668],[s*39,85,660],[s*41,64,656],[s*42,41,659],[s*43,10,668],[s*42,-23,676],[s*41,-54,684],[s*40,-81,690],[s*38,-101,694.4],[s*37,-109,697.1],anchor(24)]
  v=A(coords[int(f)-12])
 return v,pitch@yaw,rotate(X,toe)
def legpose(a,h,target,s):
 mir=A([s,1,1]);v=target-h;d=unit(v)
 l1=np.linalg.norm(knee-hip);l2=np.linalg.norm(ankle-knee);length=np.linalg.norm(v)
 reach=min(length,l1+l2-.05)
 x=(l1*l1-l2*l2+reach*reach)/(2*reach);y=sqrt(max(0,l1*l1-x*x))
 front=A([s*.1,-1,0]);right=unit(np.cross(d,front))
 q=h+d*x+unit(np.cross(right,d))*y
 def limb(u,t):
  v=unit(t);u=unit(u)
  ax=unit(np.cross(u,A([s*.04,-1,0])))
  return np.stack([right,np.cross(v,right),v],1)@np.stack([ax,np.cross(u,ax),u])
 tag='.L' if s==1 else '.R'
 a['Thigh'+tag]=limb((knee-hip)*mir,q-h)
 a['Shin'+tag]=limb((ankle-knee)*mir,target-q)
 if length>reach+.15:print('reach short',s,round(length-reach,2))
def walkframe(rig,f):
 t=f*pi/12;c=cos(t);sn=sin(t);d=A([6*sin(t-.42),.1,[2.01,4.18,6.22,6.91,5.4,2.5,-.5,-1.92,-1.07,1.02,2.03,1.62][f%12]])
 pelvis=rotate(Z,-5.3*c)@rotate(Y,2.45*sin(t-.21))
 torso=rotate(X,-5.2+.89*sin(2*t-.64))@rotate(Y,-1.65*sin(t))@rotate(Z,6.6*cos(t-.17))
 a={'Hips':pelvis,'Spine':rotate(X,-3.48)@rotate(Z,.9*sin(t)),'Chest':torso,'Neck':rotate(X,-1.25)@rotate(Z,1.8*c),'Head':rotate(X,-1.19+.68*sin(2*t-1.7))@rotate(Z,1.5*cos(t-.5))@rotate(Y,-.7*sn)}
 r={'Fringe':rotate(X,3.8*sin(2*t-.34))@rotate(Y,2.5*sn),'Crown':rotate(X,-3*cos(2*t+.1))@rotate(Z,-2*sn),'Sail':rotate(Y,-2.8*cos(2*t-.6))@rotate(Z,-3*sn),'Nape':rotate(X,3*sin(2*t)-2)}
 for s in [1,-1]:
  tag='.L' if s==1 else '.R';q=(f+(12 if s==-1 else 0))%24
  v,fo,tr=footpath(q,s)
  h=pelvis@(hip*[s,1,1]-bones['Hips'][0])+bones['Hips'][0]+d
  legpose(a,h,v,s)
  a['Foot'+tag]=fo;a['Toe'+tag]=tr@fo
  swing=s*cos(t-.25);bend=14.0+12.1*(1-swing)
  a.update(arm_targets(s,14.8+(4.25+3.4*(1-swing**2) if s==-1 else 0)+1.4*swing,-10-17.1*swing,-10-17.1*swing+bend*.95,48-4.6*swing,28.4+4.8*sin(t+.2)))
  r['Clavicle'+tag]=rotate(Z,s*2.0*swing)@rotate(Y,s*sin(2*t)*1.5)
  r['Temple'+tag]=rotate(X,3.5*sin(2*t+.25))@rotate(Y,2.4*sin(t+.23))
  n='Satchel.L' if s==1 else 'Winder.R'
  r[n]=rotate(X,5.7*s*cos(t-.19)-1.45*sin(2*t))@rotate(Y,s*(2.7+2.15*cos(2*t-1.98)))
 make_pose(rig,r,a,d)
 for tag in 'LR':
  handpose(rig,tag,'fist')
  qs={n:rig.pose.bones[n+'.'+tag].rotation_quaternion.copy() for n in hands.BONES if n[-1].isdigit()}
  hands.pose(rig,tag,'relaxed',1)
  for n,q in qs.items():
   pb=rig.pose.bones[n+'.'+tag];pb.rotation_quaternion=pb.rotation_quaternion.slerp(q,.252+.033*sin(t))
def handpose(rig,s,n):
 hands.pose(rig,s,n,1)
 def flex(label,v,z=0):
  pb=rig.pose.bones[label+'.'+s]
  pb.rotation_quaternion=pb.rotation_quaternion@Euler((rad(v),0,rad(z if s=='L' else -z))).to_quaternion()
 if n in ('fist','point'):
  for f in ['Middle','Ring']+(['Index'] if n=='fist' else []):
   flex(f+'1',-4.5);flex(f+'2',-2.6);flex(f+'3',-1.74)
  flex('Little1',-1.9,-2);flex('Little2',-4);flex('Little3',-5)
  flex('Thumb1',-.2,1)
 elif n=='open':
  flex('Thumb1',11.3,-11.3);flex('Thumb2',5.7)
  flex('Index1',3.3,-.8);flex('Ring1',1.6,-.6);flex('Middle2',2);flex('Little2',6.5)
 elif n=='relaxed':
  flex('Index1',2.9);flex('Ring2',4.4);flex('Thumb1',4.9)
def linearize(act):
 for l in act.layers:
  for st in l.strips:
   for ch in st.channelbags:
    for curve in ch.fcurves:
     for k in curve.keyframe_points:k.interpolation='LINEAR'
def actions(rig):
 scene=bpy.context.scene
 walk=start(rig,'Walk')
 for f in range(25):
  walkframe(rig,f%24);keys(rig,f+1)
 linearize(walk)
 for name,frame in [('Left contact',1),('Left support',7),('Right contact',13),('Right support',19),('Loop',25)]:walk.pose_markers.new(name).frame=frame
 act=start(rig,'Hands')
 # 12 frame holds, 6 frame ease
 for f,n in [(1,'open'),(13,'open'),(19,'fist'),(31,'fist'),(37,'point'),(49,'point'),(55,'relaxed'),(67,'relaxed')]:
  for s in 'LR':handpose(rig,s,n)
  keys(rig,f)
  if f in [1,19,37,55]:act.pose_markers.new(n.title()).frame=f
 if 'stress' in sys.argv:
  stress=start(rig,'Study')
  for i in range(7):
   stresspose(rig,i);keys(rig,1+6*i)
  linearize(stress)
 reset(rig);rig.animation_data.action=walk;rig.animation_data.action_slot=walk.slots[0]
 scene.frame_start=1;scene.frame_end=25;scene.frame_set(1);bpy.context.view_layer.update()
def stresspose(rig,i):
 r={};d=np.zeros(3);a={}
 if i==0:
  for s in [1,-1]:a.update(arm_targets(s,17,60*s,60*s+58,35,32))
  r['Thigh.L']=rotate(X,59);r['Shin.L']=rotate(X,-79);r['Thigh.R']=rotate(X,-23);r['Shin.R']=rotate(X,-50)
  d[2]=55;r['Chest']=rotate(X,-9)
 elif i==1:
  for s in [1,-1]:
   tag='.L' if s==1 else '.R'
   r['Thigh'+tag]=rotate(X,66);r['Shin'+tag]=rotate(X,-95);r['Foot'+tag]=rotate(X,29)
   a.update(arm_targets(s,19,55,73,40,32))
  d[2]=132;r['Chest']=rotate(X,-28)
 elif i==2:
  for s in [1,-1]:
   a.update(arm_targets(s,151,0,0,15,28));r['Clavicle.L' if s==1 else 'Clavicle.R']=rotate(Y,33*s)
 elif i==3:r={'Spine':rotate(Z,23),'Chest':rotate(Z,22)}
 elif i==4:r={'Neck':rotate(Z,16),'Head':rotate(Z,39)}
 make_pose(rig,r,a,d)
 if i==5:
  for s in 'LR':hands.pose(rig,s,'fist',1)
def presentation(rig,cam):
 scene=bpy.context.scene
 cam.data.ortho_scale=scale*825;cam.location=Vector(world([0,0,383]))+Vector([0,-4,0]);cam.rotation_euler=(pi/2,0,0);cam.hide_set(True)
 scene.render.resolution_x=720;scene.render.resolution_y=960;scene.cycles.samples=12;scene.render.filepath='//Kite-'
 scene.frame_end=24;scene.frame_set(1)
 rig.select_set(True);bpy.context.view_layer.objects.active=rig
 rig['scale_note']='1.85 m including crest. 24 fps. Walk 1-25, loop 1-24. Hands 1-67.'
 rig['facing']='Front is -Y. Walk moves in place. Travel 1.0584 m per loop.'
 rig['expressions']='Use the shape keys on Expression for eyes, mouth and blinks.'
 for label,branches in [('Core',('Root','Hips','Spine','Chest','Neck','Head')),('Arms',('Clavicle','UpperArm','Forearm','Hand')),('Fingers',('Thumb','Index','Middle','Ring','Little')),('Feet and legs',('Thigh','Shin','Foot','Toe')),('Hair',('Nape','Fringe','Temple','Sail','Crown')),('Equipment',('Winder','Satchel'))]:
  group=rig.data.collections.new(label)
  for b in rig.data.bones:
   if b.name.startswith(branches):group.assign(b)
 for ac in bpy.data.actions:
  ac.use_frame_range=True;ac.frame_start=1;ac.frame_end=25 if ac.name=='Walk' else 67
  ac.use_cyclic=ac.name=='Walk'
  ac.asset_mark()
  ac.asset_data.description='In-place step, 24 fps. Duplicate contact at 25.' if ac.name=='Walk' else 'Both hands • open, fist, point, relax. 12-frame holds at 24 fps.'
 
 for area in bpy.context.screen.areas:
  if area.type=='VIEW_3D':
   s=area.spaces.active;s.shading.type='SOLID';s.shading.light='FLAT';s.shading.color_type='TEXTURE';s.shading.show_backface_culling=True;s.shading.show_shadows=False;s.shading.show_cavity=False;s.shading.show_object_outline=False;s.shading.background_type='VIEWPORT';s.shading.background_color=(.64,.63,.62);s.overlay.show_overlays=False;s.shading.show_specular_highlight=False
   s.region_3d.view_perspective='ORTHO';s.region_3d.view_location=Vector(world([0,0,379]));s.region_3d.view_distance=2.39
   s.region_3d.view_rotation=Euler((pi/2,0,rad(-21))).to_quaternion()
  if area.type=='DOPESHEET_EDITOR':
   area.spaces.active.mode='ACTION'
 bpy.context.preferences.view.show_splash=False
