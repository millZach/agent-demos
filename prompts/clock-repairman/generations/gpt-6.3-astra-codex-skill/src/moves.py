# Authored at 24 fps, +Y is the ground travel in character space
I3=Matrix.Identity(3)
def rot(a=0,b=0,c=0):
 return Euler(tuple(radians(float(u)) for u in (a,b,c)),'XYZ').to_matrix()
def fromto(u,w):
 return Vector(u).rotation_difference(Vector(w)).to_matrix()
def local(bone,d,par):
 R=bone.bone.matrix_local.to_3x3()
 return (R.transposed()@par.transposed()@d@R).to_quaternion()
def keyed(b,q,f):
 b.rotation_mode='QUATERNION'
 if q.dot(b.rotation_quaternion)<0:q.negate()
 b.rotation_quaternion=q
 b.keyframe_insert(data_path="rotation_quaternion",frame=f,group=b.name)
def start(name):
 for b in arm.pose.bones:b.matrix_basis=Matrix.Identity(4);b.rotation_mode='QUATERNION'
 arm.animation_data_create();A=D.actions.new(name);A.use_fake_user=True
 arm.animation_data.action=A
 return A
def loc(b,p,f):
 b.location=b.bone.matrix_local.to_3x3().transposed()@Vector(p)
 b.keyframe_insert(data_path='location',frame=f,group=b.name)
def fcurves(act):
 return act.layers[0].strips[0].channelbag(act.slots[0]).fcurves
def linear(act):
 for c in fcurves(act):
  for k in c.keyframe_points:k.interpolation='LINEAR'
def walkTo(t):
 # support heel, full sole, toe roll and a bent-knee recovery
 def base(r):
  y=-111+444*r
  angle=-11*(1-sm(r/.108)) if r<.15 else 28*sm((r-.407)/.185)
  pivot=35 if r<.15 else -59
  a=radians(angle)
  return arr([y+pivot*(1-cos(a))-53*sin(a),689+pivot*sin(a)+53*(1-cos(a)),angle])
 if t<=.57:return base(t)
 # cubic Hermite interpolation through the swing
 samples=[(.57,base(.57),(base(.5701)-base(.5699))/.0002),(.643,arr([111,646,34]),arr([-348,-226,4])),(.755,arr([26,643,19]),arr([-1010,104,-180])),(.875,arr([-86,659,-7]),arr([-615,160,-136])),(.937,arr([-109,671,-13]),arr([-20,220,0])),(1,base(0),arr([444,0,0]))]
 for (u,a,k),(u1,b,k1) in zip(samples,samples[1:]):
  if t<=u1:
   d=u1-u;r=(t-u)/d
   return a+(b-a)*sm(r)+k*(d*r*(1-r)**2)-k1*(d*r*r*(1-r))
def gait(f,T):
 P=arm.pose.bones;u=2*pi*T;heading=cos(u);sway=sin(u-.18)
 DQ={}
 def setrot(n,d):
  b=P[n];parent=DQ.get(b.parent.name,I3) if b.parent else I3
  keyed(b,local(b,d,parent),f);DQ[n]=d
 def relative(n,d):setrot(n,DQ.get(P[n].parent.name,I3)@d)
 d=366.56+7.15*cos(2*u-1.57)-.87*cos(4*u)
 O=Vector((12.3*sway,0,-(d-356)))
 loc(P['Hips'],O*S,f)
 pel=rot(1.3+.72*sin(2*u-.55),-2.4*sin(u+.19),-5.8*heading)
 setrot('Hips',pel)
 setrot('Spine',rot(-1.5,-1.1*sway,-1.1*heading))
 setrot('Chest',rot(2.45+.72*cos(2*u-.1),2.2*sway,5.7*heading))
 setrot('Neck',rot(1.45+.73*cos(2*u-.5),1.2*sway,2.3*heading))
 setrot('Head',rot(-.65+.84*sin(2*u-1.1),-.47*sway,.67*heading))
 relative('Crown',rot(1.7*sin(2*u-.8),-1.6*sin(u-.24),0))
 for s,L in sides:
  t=(T+(0 if s==1 else .5))%1
  y,z,theta=walkTo(t)
  a=O+pel@Vector((s*hip[0],0,2))+Vector((0,3,0))
  dest=Vector((s*(35.7+6*sin(pi*max(0,(t-.57)/.43))**2),y,356-z))
  h=dest-a;length=h.length;h.normalize()
  leg=Vector(direction(mirror(knee-hip,s)));calf=Vector(direction(mirror(ankle-knee,s)))
  L1,L2=leg.length,calf.length
  forward=Vector((s*.129,-1,0));forward=(forward-h*forward.dot(h)).normalized()
  reach=min(length,L1+L2-.17)
  projection=(L1*L1-L2*L2+reach*reach)/(2*reach)
  K=h*projection+forward*sqrt(max(.02,L1**2-projection**2))
  setrot('Thigh'+L,fromto(leg,K))
  setrot('Shin'+L,fromto(calf,h*reach-K))
  setrot('Foot'+L,rot(theta,0,-s*10))
  setrot('Toe'+L,rot(theta if theta<0 else theta*.27,0,-s*10))
  b=s*cos(u-.16);e=s*sin(u-.21)
  relative('Clavicle'+L,rot(-3.1*b,s*.92*cos(2*u),2.6*heading))
  armA=Vector(direction(mirror(elbow-shoulder,s)));armF=Vector(direction(mirror(wrist-elbow,s)))
  # Keep the thumb edge forward, let the elbows and wrists follow the stride.
  A=Vector((s*(.35-.025*b+.087*max(0,e)*max(0,e)),.13+.375*b,-1)).normalized()
  F=Vector((s*(.147+.012*b),-.184+.43*b-.058*e,-1)).normalized()
  ua=fromto(armA,A);fa=fromto(armF,F)
  setrot('UpperArm'+L,ua)
  setrot('Forearm'+L,fa)
  setrot('Twist'+L,fa)
  setrot('Hand'+L,fa)
  relative('Fringe'+L,rot(-1.3*sin(2*u-.57),s*1.7*cos(2*u-.26)+2*sin(u-.5),1.2*sin(u)))
 # secondary swing of suspended tools, anchored at the belt
 relative('Coil',rot(4.15+2.6*sin(2*u-.4),-6.3*sin(u-.69),1.2*cos(u)))
 relative('Spanner',rot(-2.5-17*sm((.60-cos(u+.52))/1.06)-2.25*sm((.12-cos(u+.96))/.91),2.5+2*sway,-1.9*cos(u)))
 for i in range(2):relative('Case.'+str(i+1),rot(-3.2-11*max(0,cos(u+.76)),-2.86-1.18*sin(2*u-.47),0))
def moves():
 sc.render.fps=24;sc.frame_start=1;sc.frame_end=25;P=arm.pose.bones
 for s,L in sides:arm['hand_shape_'+L[1]]=.73
 H=start("Hands")
 for f in [1,67]:
  for b in P:
   if b.name.split('.')[0][-1].isdigit() or b.name.startswith('Hand'):continue
   keyed(b,Quaternion(),f)
  loc(P['Hips'],(0,0,0),f)
 for frame,k in [(1,'open'),(13,'open'),(19,'fist'),(31,'fist'),(37,'point'),(49,'point'),(55,'relaxed'),(67,'relaxed')]:
  for s,L in sides:
   hands.pose(arm,L[1],k,1.,frame)
   if k in ('fist','point'):
    for finger,ratio in [('Little',.915),('Ring',.976),('Middle',.965),('Thumb',.968)]:
     for jj in [1,2,3]:
      b=P[finger+str(jj)+L]
      keyed(b,Quaternion().slerp(b.rotation_quaternion,ratio),frame)
    correction={'fist':[(-11,-6,0),(-23,-19.5,-10),(-9,-21,0),(-17,-22,-5),(-21,-10,-5)],'point':[(-7,-9,0),(0,0,0),(-9,-9,0),(-21,-22,0),(-18,-15,0)]}
    for finger,r in zip(hands.FINGERS,correction[k]):
     for jj,d in enumerate(r,1):
      b=P[finger+str(jj)+L]
      keyed(b,b.rotation_quaternion@Quaternion((1,0,0),radians(d)),frame)
    b=P['Little1'+L];keyed(b,b.rotation_quaternion@Quaternion((0,0,s),radians(-.86)),frame)
   if k in ('open','fist'):
    adjust={'open':[(6,-4),(1,0),(0,0),(2,-1),(6,-1.5)],'fist':[(7,4)]}
    for name,(bend,spread) in zip(hands.FINGERS,adjust[k]):
     b=P[name+'1'+L]
     keyed(b,b.rotation_quaternion@Quaternion((1,0,0),radians(bend))@Quaternion((0,0,s),radians(spread)),frame)
     if name!='Thumb' and bend>1:
      b=P[name+'2'+L];keyed(b,b.rotation_quaternion@Quaternion((1,0,0),radians(bend*.72)),frame)
   keyed(P['Hand'+L],local(P['Hand'+L],rot(1,s*2,0),I3),frame)
 for n,f in [('Spread',1),('Fists',19),('Point',37),('Relax',55)]:H.pose_markers.new(n).frame=f
 linear(H)
 # The thumb lifts first so that the index can clear it before extending.
 thumbq={}
 for f in range(32,36):
  sc.frame_set(f);C.view_layer.update()
  for b in P:
   if b.name.startswith('Thumb'):thumbq[f,b.name]=b.rotation_quaternion.copy()
 for s,L in sides:
  for f,w in [(32,.76),(33,1),(34,.72),(35,.34)]:
   for n,amt in [(1,-21),(2,-14)]:
    b=P['Thumb'+str(n)+L];q=thumbq[f,b.name]
    keyed(b,q@Quaternion((1,0,0),radians(amt*w)),f)
 compensate(H);linear(H);arm.animation_data.action=None
 W=start('Walk')
 for f in range(1,26):gait(f,(f-1)/24)
 linear(W)
 for s,L in sides:
  hands.hang(arm,L[1],range(1,26),turn=83,trail=5,twist_bone='Twist.{side}')
 compensate(W);linear(W)
 for n,f in [('Left contact',1),('Pass',7),('Right contact',13),('Pass ',19),('Loop',25)]:W.pose_markers.new(n).frame=f
 sc.frame_set(1)
 if "motion" in args:
  for i in range(1,25,3):
   sc.frame_set(i)
   for k,theta,w in [('f',0,395),('s',90,446)]:
    camera(0,0,380,w,780,theta,0,660,'walk'+k+str(i))
  for i in [1,7,13,19]:
   sc.frame_set(i);camera(0,0,300,520,498,156,8,660,'game'+str(i))
 if 'manual' in args:
  arm.animation_data.action=H;arm.animation_data.action_slot=H.slots[0]
  for i in [1,19,37,55]:
   sc.frame_set(i)
   for k,theta in [('f',0),('s',82),('r',180),('a',-46)]:
    camera(188,-20,359,145,147,theta,12 if k=='a' else 0,550,'hand'+k+str(i))
  arm.animation_data.action=W;arm.animation_data.action_slot=W.slots[0];sc.frame_set(1)
 if 'save' not in args:arm.data.pose_position='REST'

