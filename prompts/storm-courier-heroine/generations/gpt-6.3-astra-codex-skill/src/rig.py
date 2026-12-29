from mathutils import Vector,Quaternion,Matrix,Euler
armdata=bpy.data.armatures.new('Heroine • locomotion')
rig=bpy.data.objects.new('Heroine',armdata);char.objects.link(rig)
active(rig);bpy.ops.object.mode_set(mode='EDIT')
def bone(name,h,t,par=None):
 e=armdata.edit_bones.new(name);e.head=point(h);e.tail=point(t)
 if par:
  e.parent=armdata.edit_bones[par]
  e.use_connect=(e.head-e.parent.tail).length<.00001
 if name in ('Pelvis','Root'):e.use_connect=False
 return e
bone('Root',(0,0,866),(0,-78,866))
bone('Pelvis',(0,2,394),(0,3,334),'Root')
bone('Spine',(0,3,334),(0,3,264),'Pelvis')
bone('Chest',(0,3,264),(0,4,186),'Spine')
bone('Neck',(0,4,186),(0,4,134),'Chest')
bone('Head',(0,4,134),(0,7,50),'Neck')
bone('Bag',(-71,-5,359),(-87,-10,430),'Pelvis')
bp=[(36,14,128),(43,-37,161),(44,-49,196),(43,-55,235),(45,-56,283)]
for i in range(4):bone('Braid.0'+str(i+1),bp[i],bp[i+1],'Braid.0'+str(i) if i else 'Head')
FINGERS=['Little','Ring','Middle','Index','Thumb']
for s,a in [(1,'.L'),(-1,'.R')]:
 hip=(42*s,2,394);knee=(61*s,-5,577);ankle=(81*s,6,802);toe=(81*s,-48,850)
 bone('Thigh'+a,hip,knee,'Pelvis');bone('Shin'+a,knee,ankle,'Thigh'+a)
 bone('Foot'+a,ankle,toe,'Shin'+a);bone('Toe'+a,toe,(81*s,-80,854),'Foot'+a)
 shoulder=(55*s,2,201);elbow=(97*s,4,294);wrist=(137*s,-5,388)
 bone('Clavicle'+a,(11*s,3,191),shoulder,'Chest')
 bone('Arm'+a,shoulder,elbow,'Clavicle'+a)
 bone('Forearm'+a,elbow,wrist,'Arm'+a);bone('Hand'+a,wrist,(154*s,-7,425),'Forearm'+a)
 paths=[[(139,-7,424),(139,-8,442),(138,-10,458)],[(147,-7,427),(151,-8,445),(154,-11,463)],[(157,-7,425),(164,-8,444),(172,-12,460)],[(166,-7,422),(176,-7,438),(188,-11,452)],[(155,-4,404),(172,-3,413),(188,-6,418)]]
 for f,(A,B,C) in zip(FINGERS,paths):
  sgn=lambda p:(p[0]*s,p[1],p[2])
  bone(f+'.01'+a,sgn(A),sgn(B),'Hand'+a)
  bone(f+'.02'+a,sgn(B),sgn(C),f+'.01'+a)
bpy.ops.object.mode_set(mode='OBJECT')
rig.show_in_front=True;armdata.display_type='OCTAHEDRAL';armdata.show_names=False
for title,names,color in [
 ('Core',['Root','Pelvis','Spine','Chest','Neck','Head'],'THEME04'),
 ('Secondary',['Bag']+['Braid.0'+str(i+1) for i in range(4)],'THEME09')]:
 c=armdata.collections.new(title)
 for n in names:c.assign(armdata.bones[n]);armdata.bones[n].color.palette=color
for side,palette in [('.L','THEME03'),('.R','THEME02')]:
 for typ in ['Arm','Hand','Leg']:
  grp=armdata.collections.new(typ+side)
  for b in armdata.bones:
   if not b.name.endswith(side):continue
   k=b.name.split('.')[0]
   part='Hand' if k in FINGERS else ('Leg' if k in ['Thigh','Shin','Foot','Toe'] else 'Arm')
   if part==typ:grp.assign(b);b.color.palette=palette
for o in obs:
 o.parent=rig
 mod=o.modifiers.new('Skin • four influences','ARMATURE');mod.object=rig
 for vg in o.vertex_groups:
  assert vg.name in armdata.bones,vg.name
 for v in o.data.vertices:
  assert len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<.00005,(o.name,v.index,len(v.groups))
print('Rig',len(armdata.bones),'bones')
def q(x=0,y=0,z=0):
 return Euler(tuple(radians(a) for a in (x,y,z)),'XYZ').to_quaternion()
def vec(x,y,z):return Vector((x,y,z))/480
def blend(a,b,t):return a+(b-a)*t
def ease(a,b,t):
 s=max(0,min(1,(t-a)/(b-a)));return s*s*(3-2*s)
def keys(t,a):
 for (t0,v0),(t1,v1) in zip(a,a[1:]):
  if t<=t1:return blend(v0,v1,ease(t0,t1,t))
 return a[-1][1]
def feet(t,s):
 # ground contact, heel rise, toe release, recovery, extension
 phase=t%1
 pitch=keys(phase,[(0,-10),(.105,0),(.4167,0),(.6,34),(.68,46),(.76,31),(.892,-5),(.95,-13),(1,-10)])
 f=radians(pitch)
 heel=31;ball=-88
 Y=-133+500*phase
 if phase>.6:
  u=(phase-.6)/.4
  Y-=500*(u*u*(3-2*u))
 # rotate about the point of contact
 dy=(heel if pitch<0 else ball)*(cos(f)-1)+64*sin(f)
 dy*=1-ease(.61,.83,phase)+ease(.85,.98,phase)
 Y-=dy
 H=max(-heel*sin(f),-ball*sin(f))+64*cos(f)
 H+=keys(phase,[(0,0),(.578,0),(.7,21),(.8,29),(.91,13),(1,0)])
 return vec(s*(41+5.3*ease(.59,.73,phase)*ease(.98,.82,phase)),Y,H+.12),q(pitch,0,s*3.2)
rest=armdata.bones
pose=rig.pose.bones
previous={}
def gait(t,frame,record=True,stress=None):
 A=2*pi*t;C=cos(A);S=sin(A)
 world={};heads={}
 def h(k):
  par=rest[k].parent
  if par is None:return rest[k].head_local.copy()
  return heads[par.name]+world[par.name]@(rest[k].head_local-par.head_local)
 def put(k,rot,off=None):
  par=rest[k].parent;R=rest[k].matrix_local.to_quaternion();b=pose[k]
  heads[k]=h(k)
  if off is not None:heads[k]+=off;b.location=R.inverted()@off
  p=world[par.name] if par else q()
  world[k]=rot
  local=R.inverted() @ p.inverted() @ rot @ R
  if k in previous and previous[k].dot(local)<0:local.negate()
  previous[k]=local.copy();b.rotation_quaternion=local
  if record:
   b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=k)
   if off is not None:b.keyframe_insert(data_path='location',frame=frame,group=k)
 put('Root',q())
 down=12.7+8.75*cos(2*A-.85)
 put('Pelvis',q(2.4+.8*cos(A*2),-2.2*S,-6.5*C),vec(10.8*sin(A-.35),1.8*cos(2*A),-down))
 put('Spine',q(4.4,1.2*S,-.7*C))
 put('Chest',q(4.9,1.85*S,6.6*cos(A-.14)))
 put('Neck',q(1.8,-.61*S,2.5*C))
 put('Head',q(-.9+1.22*cos(2*A-.45),-.73*sin(A-.53),-1.5*cos(A-.23)))
 put('Bag',q(3.1+5.6*cos(A-.64),3.4-1.8*sin(A-.4),-4.8*C))
 for i in range(4):
  put('Braid.0'+str(i+1),q(3.25+1.2*cos(A*2-.6*i)+i*.34+3.6*C-6.0*(i==0),1.2*sin(A-.43*i)+.5*i-1.9*(i==0),5.7*cos(A-.18*i)))
 for s,a in [(1,'.L'),(-1,'.R')]:
  leg='Thigh'+a;shin='Shin'+a;foot='Foot'+a
  target,fr=feet(t+(0 if s==1 else .5),s)
  H=h(leg);d=target-H;D=d.length;d.normalize()
  l1=rest[leg].length;l2=rest[shin].length
  if D>l1+l2+.001:print('Reach',frame,a,round((D-l1-l2)*480,2))
  D=min(D,l1+l2-.0002)
  cosA=(D*D+l1*l1-l2*l2)/(2*D*l1)
  pole=Vector((s*.12,-1,0));pole=(pole-d*pole.dot(d)).normalized()
  K=H+l1*(cosA*d+math.sqrt(max(0,1-cosA*cosA))*pole)
  for n,v in [(leg,K-H),(shin,target-K)]:
   aimdir=v.normalized()
   base=(rest[n].tail_local-rest[n].head_local).normalized()
   put(n,Quaternion(aimdir,radians(-s*3.2))@base.rotation_difference(aimdir))
  put(foot,fr);put('Toe'+a,fr)
  armcos=s*cos(A-.22)
  put('Clavicle'+a,q(4,1.6*S,6.4*cos(A-.14)))
  swing=4.1+17.35*armcos
  clearance=math.exp(-((armcos-.12)/.75)**2)
  bring=(8.9-5.1*clearance+2.6*S if s==1 else 2.8-6.8*clearance+.75*S-2.6*math.exp(-((armcos-.59)/.45)**2))
  put('Arm'+a,q(swing,s*bring,3.8*C))
  elbow=swing-11.5-3.5*(1-armcos)
  put('Forearm'+a,q(elbow,s*(bring+2),s*1.6))
  handr=q(elbow+3,s*(bring+6.5),s*1.5) @ Quaternion(Vector((s*.34,-.065,-1)).normalized(),radians(s*(72+5*armcos)))
  put('Hand'+a,handr)
  for j,f in enumerate(FINGERS):
   for i in [1,2]:
    k=f+'.0'+str(i)+a
    bend=-14-2.5*(3-j) if j<4 else -8
    if i==2:bend*=1.8
    put(k,handr@q(bend,s*(2.25*j-4),0))
 return heads
sc.frame_start=1;sc.frame_end=24
active(rig)
for F in range(1,26):gait((F-1)/24,F)
clip=rig.animation_data.action
clip.name='Walk'
for fc in clip.layers[0].strips[0].channelbags[0].fcurves:
 for key in fc.keyframe_points:key.interpolation='LINEAR'
for frame,name in [(1,'L • Heel'),(4,'Down'),(7,'Pass'),(10,'Up'),(13,'R • Heel'),(16,'Down'),(19,'Pass'),(22,'Up')]:sc.timeline_markers.new(name,frame=frame)
sc.frame_set(1)
