walk=action('Walk',25);walk.use_cyclic=True
def R(axis,degrees):return rot(axis,degrees)
def pos0(b):return ad.bones[b].head_local/sc
def tail0(b):return ad.bones[b].tail_local/sc
def direction0(b):return tail0(b)-pos0(b)
def leg_pose(q,shift,s,suf,phase):
 a,b,c=['Thigh'+suf,'Shin'+suf,'Boot'+suf]
 hip=pos0('Pelvis')+shift+q['Pelvis']@(pos0(a)-pos0('Pelvis'))
 v1=direction0(a);v2=direction0(b);l1=v1.length;l2=v2.length
 yaw=R('Z',-6*s)
 # heel, sole and toe contacts; toe joint rolls up after foot flat
 base=-131+phase*21.5
 if phase<=13:
  if phase<3:
   pitch=[-13,-7,-2][phase]
   anklePivot=vv((0,24.91,-69))
   toePitch=pitch
  else:
   pitch=[0,0,0,0,0,0,1,4,10,19,30][phase-3]
   anklePivot=yaw@direction0(c)
   toePitch=0
  correction=anklePivot-R('X',pitch)@anklePivot
  d=base+correction.y
  z=69+correction.z + max(0,pitch)*.043
  x=32
 else:
  # free foot path in the air
  x,d,z,pitch,toePitch=[
   (33,117,96,40,15),(34,114,107,44,27),(35,101,114,43,33),
   (36,71,114,38,34),(36,31,109,31,30),(35,-14,100,21,21),
   (34,-57,92,8,8),(33,-94,87,-4,-4),(32,-119,84,-12,-12),(32,-127,80,-15,-15)][phase-14]
 goal=vv((s*x,d,z))
 dif=goal-hip;dist=dif.length
 if dist>l1+l2:print('REACH',phase,dist-l1-l2)
 u=dif.normalized()
 sidePole=vv((.16*s,-1,0))
 v=(sidePole-u*sidePole.dot(u)).normalized()
 along=min((dist**2+l1**2-l2**2)/(2*dist),l1-.001)
 advance=math.sqrt(max(l1*l1-along*along,0))
 knee=hip+u*along+v*advance
 # preserve a slight outward knee bend
 q[a]=aim(v1,knee-hip)@R('Z',-2*s)
 q[a]=aim(q[a]@v1,knee-hip)@q[a]
 q[b]=aim(v2,goal-knee)@R('Z',-3*s)
 q[b]=aim(q[b]@v2,goal-knee)@q[b]
 q[c]=R('X',pitch)@yaw
 q['Toe'+suf]=R('X',toePitch)@yaw
def arm_pose(q,s,suf,t):
 swing=s*cos(t-.08)
 lift=s*sin(t)
 q['Clavicle'+suf]=q['Chest']@R('Z',2.1*s*swing)@R('Y',s*(1.15-1.6*lift))
 upper=vv((s*(.305-.025*lift+(.116*lift*lift if s<0 else .0)),.33*swing+.113,-1)).normalized()
 fore=vv((s*(.276+.014*lift+(.088*lift*lift if s<0 else .0)),.415*s*cos(t-.17)-.258,-1)).normalized()
 q['UpperArm'+suf]=aim(direction0('UpperArm'+suf),upper)
 orig=direction0('Forearm'+suf)
 # roll around forearm axis as palm turns in
 q['ForearmBase'+suf]=Matrix.Rotation(s*rad(13),3,fore)@aim(orig,fore)
 q['Forearm'+suf]=Matrix.Rotation(s*rad(65),3,fore)@aim(orig,fore)
 h=vv((s*.138,.39*s*cos(t-.32)-.16,-1)).normalized()
 q['Hand'+suf]=Matrix.Rotation(s*rad(75+4*lift),3,h)@aim(direction0('Hand'+suf),h)
 fingers(q,s,suf,'Walk')
for k in range(25):
 t=(k%24)*pi/12
 sway=sin(t-.11)
 shift=vv((10.6*sway,1.5*sin(2*t),-5.35-5.9*sin(2*t+.42)))
 Q={'Pelvis':R('Z',-6.5*cos(t))@R('Y',-2.4*sway)@R('X',1.5),
    'Spine':R('Z',.7*cos(t))@R('Y',1.4*sway)@R('X',3.6+.55*sin(t*2)),
    'Chest':R('Z',6.5*cos(t-.09))@R('Y',1.9*sway)@R('X',3.1+.68*sin(2*t-.48)),
    'Neck':R('Z',2*cos(t-.06))@R('X',2.1+.65*sin(2*t-.9)),
    'Head':R('Z',.87*cos(t-.22))@R('Y',.65*sway)@R('X',.7+.75*sin(2*t-1.28))}
 for s,suf in sides:
  leg_pose(Q,shift,s,suf,(k+(12 if s<0 else 0))%24)
  arm_pose(Q,s,suf,t)
 key(1+k,Q,shift)
linear(walk)
for nm,n in [('Left heel',1),('Pass R',7),('Right heel',13),('Pass L',19)]:walk.pose_markers.new(nm).frame=n
scene.frame_start=1;scene.frame_end=24;scene.frame_set(1)
