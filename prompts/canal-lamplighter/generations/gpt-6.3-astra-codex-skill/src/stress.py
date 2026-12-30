# Temporary inspection action, only in the re-imported QA scene.
arm.animation_data.action=None
I=Quat();B=arm.pose.bones
for b in B:b.matrix_basis=Mat.Identity(4)
test=bpy.data.actions.new('QA');arm.animation_data.action=test
def R(x=0,y=0,z=0):return Quat((0,0,1),rad(z))@Quat((0,1,0),rad(y))@Quat((1,0,0),rad(x))
def r(bn,q):
 b=B[bn];b.rotation_mode='QUATERNION'
 basis=b.bone.matrix_local.to_quaternion()
 b.rotation_quaternion=basis.inverted()@q@basis
def key(t):
 for b in B:b.keyframe_insert('rotation_quaternion',frame=t)
 B['Hips'].keyframe_insert('location',frame=t)
def zero():
 for b in B:b.matrix_basis=Mat.Identity(4)
def offset(z):
 b=B['Hips'];b.location=b.bone.matrix_local.to_quaternion().inverted()@Vec((0,0,z))
for k in range(7):
 zero()
 if k in (1,2,3,4):
  for l in ['L','R']:r('Tendril.'+l,R(-11.8));r('Tip.'+l,R(-7))
 if k==0:
  r('Head',R(-3,0,46));r('Neck',R(0,0,9));r('Pony',R(8))
  r('Tendril.L',R(-12));r('Tendril.R',R(-12))
 if k==1:
  r('Spine',R(5,0,-18));r('Chest',R(-4,0,-21));r('Head',R(7,0,18))
 if k==2:
  for s,l in [(1,'L'),(-1,'R')]:
   r('Clavicle.'+l,R(0,-24*s));r('UpperArm.'+l,R(10,-101*s));r('Forearm.'+l,R(16,-21*s))
 if k==3:
  offset(-.276);r('Hips',R(-5));r('Spine',R(22));r('Chest',R(4));r('Head',R(-18))
  for s,l in [(1,'L'),(-1,'R')]:
   r('Thigh.'+l,R(-48,-s*8));r('Shin.'+l,R(95));r('Foot.'+l,R(-42))
   r('Hem.Front.'+l,R(-4));r('Hem.Back.'+l,R(7))
   r('UpperArm.'+l,R(-37,s*14));r('Forearm.'+l,R(-53));r('Sash.'+('A' if s>0 else 'B'),R(-51))
  r('Ring',R(-32));r('Lantern',R(-17));r('Pony',R(20))
 if k==4:
  offset(.034);r('Spine',R(10));r('Chest',R(6));r('Head',R(-13));r('Pony',R(13))
  for s,l in [(1,'L'),(-1,'R')]:
   r('Thigh.'+l,R(-49 if s>0 else 21));r('Shin.'+l,R(54 if s>0 else 73));r('Foot.'+l,R(-6 if s>0 else -46))
   r('Hem.Front.'+l,R(-3 if s>0 else -64));r('Hem.Back.'+l,R(42 if s>0 else 57));r('Gore.'+l,R(-5,0))
   r('UpperArm.'+l,R(18 if s>0 else -66,s*22));r('Forearm.'+l,R(-64 if s>0 else -75));r('Sash.'+('A' if s>0 else 'B'),R(-49))
  r('Ring',R(-26));r('Lantern',R(-20))
 if k==5 or k==6:
  for l in ['L','R']:
   for bn in B:
    if bn.name.startswith(('Index','Little','Middle','Thumb','Ring1','Ring2','Ring3')):
     val=next((fc.evaluate(20) for fc in []),None)
 key(k+1)
 change(test,k+1)
 if k<5:
  for j,a in enumerate([32,112]):render('stress'+str(k)+str(j),V(0,0,386),880,a,4,(600,880))
 if k>=5:
  for sh in ['Blink.L','Blink.R','Talk']:facial.key_blocks[sh].value=float(k==5)
  render('expression'+str(k),V(0,0,105),134,20,0,(630,630))
for sh in ['Blink.L','Blink.R','Talk']:facial.key_blocks[sh].value=0
if 'clip' in args:
 code=open('~/.agents/skills/blender-game-assets/scripts/clip_check.py').read()
 code=code[:code.index('args = sys.argv')]+'steps=48\nonly=""\n'+code[code.index('scene = bpy.context.scene'):]
 exec(code,globals())
