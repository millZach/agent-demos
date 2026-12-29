# Pose matrices are expressed as rest-to-world deltas. Legs are solved from
# heel and toe contacts. All results are baked to FK for game runtimes.
ad=bpy.data.armatures.new('Harbour pilot | 70 joints')
arm=object_in(meshes[0].users_collection[0],'Pilot',ad)
arm.select_set(True);C.view_layer.objects.active=arm
bpy.ops.object.mode_set(mode='EDIT')
for name,h,t,par,roll in bones:
 b=ad.edit_bones.new(name);b.head=P(h);b.tail=P(t);b.roll=0.
for name,h,t,par,roll in bones:
 b=ad.edit_bones[name]
 if par:
  b.parent=ad.edit_bones[par]
  if (b.head-b.parent.tail).length<.00001:b.use_connect=True
bpy.ops.object.mode_set(mode='OBJECT')
ad.display_type='STICK'
arm.show_in_front=False
groups=[ad.collections.new(k) for k in ['Locomotion','Face & hair','Hands','Clothes & gear']]
for b in ad.bones:
 which=3 if b.name.startswith(('Front','Back','Glass','Hawser','Whistle','Scarf')) else 1 if b.name.startswith(('Eye','Knot','Tendril')) else 2 if b.name.startswith(('Index','Middle','Ring','Little','Thumb')) else 0
 groups[which].assign(b)
 b.color.palette=['THEME04','THEME03','THEME09','THEME02'][which]
for ob,(name,data) in zip(meshes,obs.items()):
 ob.parent=arm
 modifier=ob.modifiers.new('Deform','ARMATURE');modifier.object=arm
 vg={}
 for i,w in enumerate(data['w']):
  for name,value in w.items():
   if name not in ad.bones:raise ValueError(name)
   if name not in vg:vg[name]=ob.vertex_groups.new(name=name)
   vg[name].add([i],float(value),'REPLACE')
I=Matrix.Identity(4)
def T(o):return Matrix.Translation(o)
def R(d,axis):return Matrix.Rotation(radians(d),4,axis)
def X(d):return R(d,'X')
def Y(d):return R(d,'Y')
def Z(d):return R(d,'Z')
def about(o,r):return T(o)@r@T(-o)
def pivot(name,rot):return about(ad.bones[name].head_local,rot)
def shift(x,y,h):return T(Vector([x,y,-h])*unit)
def smooth(x,a,b):
 w=max(0,min(1,(x-a)/(b-a)));return w*w*(3-2*w)
def curve(x,keys):
 # cubic Hermite, slope in pixels or degrees per cycle
 for (x0,y0,a),(x1,y1,b) in zip(keys,keys[1:]):
  if x<=x1:
   w=(x-x0)/(x1-x0);v=1.-w
   return y0+(y1-y0)*w*w*(3-2*w)+(x1-x0)*w*v*(a*v-b*w)
 return keys[-1][1]
stride=470.
def plant(s,p,sd):
 offset=-115.
 x0=-28*s
 ref=ad.bones['Foot'+sd].head_local
 toe=ad.bones['Toe'+sd].head_local
 heel=P((s*74,604.6,822))
 move=shift(x0,offset+stride*p,0)
 if p<.395:
  ang=-10*(1-smooth(p,0,.113))
  correction=curve(ang,[(-10.,.156,-.06),(-7.,-.021,-.044),(-2.8,-.15,.006),(0.,0.,.07)])
  foot=shift(0,0,-correction)@move@about(heel,X(ang))
  return foot,foot
 if p<=.6:
  ang=curve(p,[(.395,0,0),(.484,9.3,190),(.6,37,196)])
  grounded=shift(0,0,-.339*sin(radians(2.4*ang)))@move
  return grounded@about(toe,X(ang)),grounded
 lift=shift(x0,offset+stride*.6,-.339)@about(toe,X(37))
 land=shift(x0,offset,-.156)@about(heel,X(-10))
 start=(lift@ref-ref)/unit;end=(land@ref-ref)/unit
 ay=curve(p,[(.6,start.y,270),(.65,142,0),(.745,84,-1180),(.849,-39,-1000),(.952,-120.4,0),(1.,end.y,470)])
 az=curve(p,[(.6,start.z,58),(.69,50,0),(.815,29,-232),(.93,10,-52),(1.,end.z,0)])
 ang=curve(p,[(.6,37,196),(.63,40,0),(.731,24,-186),(.83,2,-157),(.946,-10.6,0),(1,-10,0)])
 foot=shift(x0+3.4*s*sin(pi*(p-.6)/.4)**2,ay,-az)@about(ref,X(ang))
 return foot,foot@about(toe,X(-ang*(1-smooth(p,.6,.74))))
worst=0
def solve_leg(d,s,p,sd):
 global worst
 foot,toes=plant(s,p,sd)
 thigh=ad.bones['Thigh'+sd];shin=ad.bones['Shin'+sd]
 top=d['Hips']@thigh.head_local;bot=foot@shin.tail_local
 delta=bot-top;l=delta.length
 a=thigh.length;b=shin.length
 if l-a-b>0:worst=max(worst,(l-a-b)/unit)
 l=min(l,a+b-.00007)
 reach=(a*a-b*b+l*l)/(2*l)
 knee=top+delta.normalized()*reach
 pole=Vector((.109*s,-1.,0))
 bend=delta.cross(pole).cross(delta).normalized()
 knee+=bend*math.sqrt(max(0,a*a-reach*reach))
 for b,x,y in [(thigh,top,knee),(shin,knee,bot)]:
  rot=(b.tail_local-b.head_local).rotation_difference(y-x)
  d[b.name]=T(x)@rot.to_matrix().to_4x4()@T(-b.head_local)
 d['Foot'+sd]=foot;d['Toe'+sd]=toes
def walk(t,shrink=None):
 ph=2*pi*t
 a=cos(ph);sway=sin(ph-.08)
 d={'Root':I}
 d['Hips']=shift(12.2*sway,-.9*sin(2*ph),11+5.4*cos(2*ph-.98))@pivot('Hips',Z(-5.52*a)@Y(-2.6*sway)@X(1.2+.82*sin(2*ph)))
 d['Spine']=d['Hips']@pivot('Spine',Z(4.75*a)@X(1.1)@Y(.74*sway))
 d['Chest']=d['Spine']@pivot('Chest',Z(5.4*cos(ph-.26))@Y(3.41*sway)@X(-.57*sin(2*ph)))
 d['Neck']=d['Chest']@pivot('Neck',X(-.8)@Z(-1.75*cos(ph-.29))@Y(-.66*sway))
 d['Head']=d['Neck']@pivot('Head',Z(-2.06*cos(ph-.35))@Y(-.8*sway)@X(-1.24-1.47*sin(2*ph-.4)))
 d['Knot']=d['Head']@pivot('Knot',X(.97*sin(2*ph-1.6)))
 d['Whistle']=d['Chest']@pivot('Whistle',Y(3.25*sin(ph-.85))@X(-1.46*(1+cos(2*ph-.06))))
 d['Glass']=d['Spine']@pivot('Glass',X(-4.3-3.78*cos(ph-.09))@Y(2.1+1.96*sin(ph-.22)))
 d['Hawser']=d['Spine']@pivot('Hawser',X(-1.85-14.8*smooth(-cos(ph+.12),-.2,.72))@Y(-1.35-6.61*smooth(-cos(ph+.23),-.17,.7)))
 for s in [-1,1]:
  sd='.L' if s==1 else '.R'
  p=(t if s>0 else t+.5)%1
  h=p*2*pi
  solve_leg(d,s,p,sd)
  def rel(name,rot):
   k=name+sd;d[k]=d[ad.bones[k].parent.name]@pivot(k,rot)
  rel('Tendril',X(2.1*sin(2*h-.8))@Y(s*2.96*sin(h-.44)))
  rel('Scarf',X(-1.84+.93*sin(h-.91))@Y(.69*cos(ph-.54)))
  fore=cos(h+.38)
  rear=-cos(h-.04)
  rel('Front flap',X(-6.4-7.2*fore)@Y(-s*(1.98+1.75*fore)))
  rel('Front hem',X(-4.0*cos(h-.28))@Y(-s*2.0*sin(h-.41)))
  rel('Back flap',X(5.3+5.36*rear)@Y(-s*(.34+.55*rear)))
  rel('Back hem',X(1.63*-cos(h-.88))@Y(s*1.41*cos(h+.7)))
  a=cos(h-.26)
  rel('Clavicle',Z(1.1*s*a)@Y(1.05*sin(ph)))
  # The cuff swings clear of the oilskin, then arcs inward as the arm goes back
  close=shrink if shrink!=None else curve(p,[(0,.832,-.8),(4/28,.542,-4.1),(6/28,.279,-4.),(9.55/28,-.026,0),(12.5/28,.235,2.93),(17/28,.592,1.34),(23/28,.86,.48),(1,.832,-.8)])
  elbow=2.03*smooth(-cos(h-.26),.34,1.)
  rel('UpperArm',X(4.25+16.2*a)@Y((1.84+close*(4.5+4.76*a*a)-elbow)*s)@Z(-4*s))
  rel('Forearm',X(-13.76+7.06*cos(h-.69))@Y((.95+close*(2.78+1.3*cos(h-.56))+1.7*elbow)*s))
  wristAxis=(ad.bones['Hand'+sd].tail_local-ad.bones['Hand'+sd].head_local).normalized()
  rel('Hand',R(s*(79+3.2*sin(h-.3)),wristAxis)@X(-1.81+3.3*cos(h-.94))@Y((5.8+1.4*close)*s))
  for i,(n,spread) in enumerate([('Little',-15),('Ring',-7),('Middle',3.8),('Index',15.6)]):
   for j,angle in enumerate([9,17,9]):
    rel(n+'.0'+str(j+1),X(-angle-(4-i)*1.29+1.47*cos(h-.41))@Y(spread*s if j==0 else 0))
  rel('Thumb.01',Y(19*s)@Z(-9.5*s))
  rel('Thumb.02',Y(11*s))
  rel('Thumb.03',Y(6*s))
 return d
def pose(d,key=False):
 accum={}
 def matrix(b):
  if b.name not in accum:
   parent=matrix(b.parent) if b.parent else I
   target=d.get(b.name,parent)
   basis=b.matrix_local.inverted()@parent.inverted()@target@b.matrix_local
   pb=arm.pose.bones[b.name]
   quat=basis.to_quaternion()
   if quat.dot(pb.rotation_quaternion)<0:quat.negate()
   pb.rotation_quaternion=quat
   if b.name=='Hips':pb.location=basis.to_translation()
   if key:
    if b.name=='Hips':pb.keyframe_insert(data_path='location',frame=key,group='Hips')
    if b.name in d:pb.keyframe_insert(data_path='rotation_quaternion',frame=key,group=b.name)
   accum[b.name]=target
  return accum[b.name]
 for b in ad.bones:matrix(b)
S.frame_start=1;S.frame_end=29
for i in range(29):pose(walk(i/28 if i<28 else 0),i+1)
act=arm.animation_data.action;act.name='Walk';act.use_fake_user=True
for fcurve in act.layers[0].strips[0].channelbags[0].fcurves:
 for k in fcurve.keyframe_points:k.interpolation='LINEAR'
for f,name in [(1,'Left contact'),(8,'Pass'),(15,'Right contact'),(22,'Pass'),(29,'Loop')]:S.timeline_markers.new(name,frame=f)
print('Overreach in pixels',worst)
S.frame_set(1);C.view_layer.update()

