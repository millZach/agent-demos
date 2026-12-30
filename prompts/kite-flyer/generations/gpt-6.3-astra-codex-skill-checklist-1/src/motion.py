pb=rig.pose.bones
def qset(name,delta):
 b=pb[name];q=b.bone.matrix_local.to_quaternion()
 b.rotation_mode='QUATERNION';local=q.inverted()@delta@q
 if local.w<0:local.negate()
 b.rotation_quaternion=local
def turn(name,axis,deg):
 qset(name,Q(axis,radians(deg)))
def handrot(s,pose):
 sf=side(s);qs={}
 base=Matrix([D(v).normalized() for v in axes(s)]).transposed()
 for k,name in enumerate(fingers+['thumb']):
  mats,centers,names=fingerbase[name+sf];dest=mats
  if name=='thumb':
   if pose=='clear':dest=[orient(72,37),orient(46,39),orient(8,30)]
   if pose=='open':dest=[orient(60,24),orient(48,12),orient(44,3)]
   if pose=='relax':dest=[orient(42,39),orient(23,24),orient(17,14)]
   if pose=='carry':dest=[orient(42,39),orient(17,29),orient(4,19)]
   if pose=='fist':dest=[orient(48,47),orient(-10,70),orient(-50,25)]
   if pose=='point':dest=[orient(42,44),orient(2,38),orient(-28,26)]
  else:
   if pose=='open':
    a=[-23,-8,7,21][k]
    dest=[orient(a,t) for t in [-6,-7,-5]]
   if pose=='relax':
    a=[-6.7,-2.2,1.8,5.5][k]
    dest=[orient(a,t+4.25*(3-k)) for t in [9,24,36]]
   if pose=='carry':
    a=[-3.5,-1,1.6,3.7][k]
    dest=[orient(a,t) for t in [[20,46,62],[17,42,56],[14,33,51],[11,23,36]][k]]
   if pose=='fist' or pose=='point':
    a=[2,1,.3,-1][k]
    dest=[orient(a,t) for t in [[76,165,241],[75,171,247],[74.5,171,247],[72,169,244]][k]]
    if pose=='point' and k==3:dest=[orient(2,t) for t in [-4,-3,2]]
  prev=Q((1,0,0,0))
  for b,src,target in zip(names,mats,dest):
   rot=(base@target@src.inverted()@base.inverted()).to_quaternion()
   qs[b]=prev.inverted()@rot;prev=rot
 return qs
def posehands(pose):
 for s in [-1,1]:
  for b,rot in handrot(s,pose).items():qset(b,rot)
 bpy.context.view_layer.update()
from mathutils import Euler
def ang(x=0,y=0,z=0):
 return Euler((radians(x),radians(y),radians(z)),'XYZ').to_quaternion()
def rot(axis,degrees):return Q(axis.normalized(),radians(degrees))
def clear():
 for b in pb:b.matrix_basis=Matrix.Identity(4)
def pose_delta(name,q):
 qset(name,q)
def location(name,shift):
 pb[name].location=pb[name].bone.matrix_local.to_3x3().inverted()@shift
def action(name):
 rig.animation_data_create()
 a=bpy.data.actions.new(name);a.use_fake_user=True;rig.animation_data.action=a
 return a
def keys(f):
 for b in pb:
  b.keyframe_insert('rotation_quaternion',frame=f,group=b.name)
  if b.name=='pelvis':b.keyframe_insert('location',frame=f,group=b.name)
def pose_mix(p1,p2,r,s):
 sf=side(s)
 for b,q in handrot(s,p1).items():qset(b,q.slerp(handrot(s,p2)[b],r))
def hands_animation():
 a=action('Hands')
 clear()
 for f,po in [(0,'open'),(12,'open'),(20,'fist'),(32,'fist'),(40,'point'),(52,'point'),(60,'relax'),(72,'relax')]:
  posehands(po)
  keys(f)
 for f in [12,16,18,20,32,34,36,40,52,55,60]:
  for sideval in [1,-1]:
   plan={12:('open','open',0),16:('open','clear',.8),18:('clear','fist',.24),20:('fist','fist',0),32:('fist','fist',0),34:('fist','clear',.72),36:('point','clear',.67),40:('point','point',0),52:('point','point',0),55:('point','clear',.21),60:('relax','relax',0)}
   x,y,t=plan[f]
   r1=handrot(sideval,x);r2=handrot(sideval,y)
   for k,q in r1.items():
    if k.startswith('thumb'):
     qset(k,q.slerp(r2[k],t));pb[k].keyframe_insert('rotation_quaternion',frame=f,group=k)
 return a
def phase(x,pts):
 # smooth, periodic interpolation through a stride
 u=x%24
 for i,((f,a),(g,b)) in enumerate(zip(pts,pts[1:])):
  if u<=g:
   x0,y0=pts[i-1] if i>0 else (pts[-2][0]-24,pts[-2][1])
   x3,y3=pts[i+2] if i+2<len(pts) else (pts[1][0]+24,pts[1][1])
   t=(u-f)/(g-f)
   return lerp(a,b,smooth(t))+(g-f)*t*(1-t)*((1-t)*(b-y0)/(g-x0)-t*(y3-a)/(x3-f))
def hs(name):return C(bones[name][0])
def ts(name):return C(bones[name][1])
def legik(s,hip,target,rfoot,rtoe,absolute,kpole=None):
 sf=side(s);th='thigh'+sf;sh='shin'+sf;fo='foot'+sf;to='toe'+sf
 A=hs(th);B=hs(sh);E=hs(fo)
 d=target-hip;l=d.length;L=(B-A).length;R=(E-B).length
 if l>L+R:print('overreach',round((l-L-R)/U,2),s)
 l=min(l,L+R-.00001);d.normalize()
 pole=kpole or V((s*.104,-1,0))
 perp=(pole-d*pole.dot(d)).normalized()
 along=(L*L-R*R+l*l)/(2*l)
 knee=hip+d*along+perp*sqrt(max(.00001,L*L-along*along))
 absolute(th,(B-A).rotation_difference(knee-hip))
 absolute(sh,(E-B).rotation_difference(target-knee))
 absolute(fo,rfoot);absolute(to,rtoe)
def walkpose(f):
 clear()
 t=f*2*pi/24
 shift=D((7.5*sin(t+.05),-2.5,6.96+1.13*cos(2*t)+5.15*sin(2*t)))
 pelvis=ang(.8,-3.0*sin(t),-5.6*cos(t+.1))
 absolute_q={}
 def absolute(b,q):
  parent=bones[b][2]
  qset(b,absolute_q.get(parent,Q((1,0,0,0))).inverted()@q)
  absolute_q[b]=q
 location('pelvis',shift);absolute('pelvis',pelvis)
 absolute('spine',ang(7.9+1.3*sin(2*t-.3),-1.46*sin(t+.16),-.75*cos(t+.1)))
 chest=ang(7.4+1.2*sin(2*t-.62),2.2*sin(t-.2),6*cos(t-.21))
 absolute('chest',chest)
 absolute('neck',ang(2.0-.4*cos(2*t),.72*sin(t-.1),2.4*cos(t-.46)))
 absolute('head',ang(-.46-.7*cos(2*t-.67),.76*sin(t-.63),-1.08*cos(t-.86)))
 for i,n in enumerate(['crest','fringe','nape','sweep.R','sweep.L']):
  turn(n,(1,.094,.3),sin(2*t-.44-.41*i)*[5.2,2.3,3.9,4.4,-4.4][i])
 for s in [1,-1]:
  u=(f+(0 if s==1 else 12))%24;sf=side(s);r=u*pi/12
  # contacts and foot roll. Work from the ground up, through the toe and ankle to the knee.
  pitch=phase(u,[(0,-12),(2,0),(8,0),(10,4),(12,15),(14,30),(16,36),(18,24),(20,2),(22,-12),(24,-12)])
  if 2<=u<=8:pitch=0
  heelroll=clamp((u-8)/2)*clamp((17-u)/3)
  toeang=pitch*(1-heelroll*.96)
  rise=phase(u,[(0,0),(14,0),(16,12),(18,22),(20,18),(22,9),(24,0)]) if u>14 else 0
  aft=112*(u-6)/6 if u<=14 else phase(u,[(0,-112),(2,-74.667),(12,112),(14,149.33),(16,131),(18,52),(20,-24),(22,-94),(23,-119),(24,-112)])
  if 15<=u<=23:
   aft=[150,135,104,62,12,-36,-78,-109,-122][u-15]
  yaw=ang(z=-s*16.8)
  rf=ang(pitch)@yaw;rt=ang(toeang)@yaw
  hip=hs('pelvis')+shift+pelvis@(hs('thigh'+sf)-hs('pelvis'))
  ankle=hs('foot'+sf);toe=hs('toe'+sf)
  toe0=C((s*120,-59,752));heel=C((s*82,31.6,752))
  if pitch<=0:
   floor=yaw@(heel-ankle)-rf@(heel-ankle)
  else:
   floor=yaw@(toe0-ankle)-rf@(toe-ankle)-rt@(toe0-toe)
  target=V((s*(36.2+3.6*clamp(sin(r-pi)))*U,aft*U,(69.88+rise+max(0,pitch)*.031)*U))+floor
  legik(s,hip,target,rf,rt,absolute)
  # set the shoulders against the hip turn, let the wrist trail
  swing=cos(r-.25)
  arm=ang(9.5+20.8*swing,s*((9.3 if s<0 else 13.1)-1.6*sin(r)),2.4*cos(t-.2))
  absolute('clavicle'+sf,chest@ang(-1.2*cos(2*r),s*1.2,s*2.1*swing))
  absolute('upper_arm'+sf,arm)
  lower=ang(-10+21.4*cos(r-.44),s*((7-8.55*exp(-((u-9.28)/2.68)**2)-8.4*exp(-((u-18)/2.7)**2) if s<0 else 11.6)+1.6*cos(r-.8)),2*cos(t))
  absolute('forearm'+sf,lower)
  axis=(ts('forearm'+sf)-hs('forearm'+sf)).normalized()
  qset('wrist_twist'+sf,rot(axis,s*(78+4.2*cos(r-.3))))
  qset('hand'+sf,ang(-2+5.5*cos(r-.81),s*3.2,0))
  pose_mix('carry','fist',.087-.055*sin(r-.58),s)
  qset('jacket'+sf,ang(2.1*sin(r*2-1.2),s*(1.9*sin(r-.7)),s*3.9*cos(r-.56)))
  if s<0:
   qset('reel.R',ang(-3-4.7*cos(r-.24),4.6-1.8*sin(r*2-.45),-1.8*sin(r+.4)))
   qset('spindle.R',rot(D(ax),6.7*cos(r-.86)))
  else:qset('pouch.L',ang(-9-8*cos(r-.26),-4.6-1.6*sin(r*2-.55),-1.5*sin(r)))
 bpy.context.view_layer.update()
def walking():
 a=action('Walk')
 for f in range(25):
  walkpose(f);keys(f)
 return a
def useact(a,f0=0):
 rig.animation_data.action=a
 if a.slots:rig.animation_data.action_slot=a.slots[0]
 sc.frame_set(int(f0),subframe=f0-int(f0))
if not ('grip' in args or 'static' in args):
 HA=hands_animation()
 WA=walking()
 sc.frame_start=0;sc.frame_end=23
 useact(WA)
 if 'rest' in args:rig.data.pose_position='REST'
