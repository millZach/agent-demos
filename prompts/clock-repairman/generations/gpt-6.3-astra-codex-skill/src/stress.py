# Temporary range-of-motion tests, not delivered with the game clips
def stress():
 A=start('Fit tests')
 P=arm.pose.bones;states=['Rest','Reach','Twist','Turn','Squat','Run','Expression']
 for f,title in enumerate(states,1):
  for b in P:
   b.matrix_basis=Matrix.Identity(4);keyed(b,Quaternion(),f)
   loc(b,(0,0,0),f)
  def rotpose(n,a=0,b=0,c=0):
   keyed(P[n],local(P[n],rot(a,b,c),I3),f)
  if title=='Reach':
   for s,L in sides:
    rotpose('Clavicle'+L,0,-s*20,0)
    rotpose('UpperArm'+L,10,-s*93,0)
    rotpose('Forearm'+L,-22,-s*12,0)
  if title=='Twist':
   rotpose('Spine',4,5,21);rotpose('Chest',0,2,23)
   rotpose('Neck',0,0,12);rotpose('Head',0,0,20)
  if title=='Turn':
   rotpose('Neck',0,0,20);rotpose('Head',4,-7,38)
  if title=='Squat':
   loc(P['Hips'],(0,.102,-.209),f);rotpose('Chest',14);rotpose('Spine',16)
   for s,L in sides:
    rotpose('Thigh'+L,-48,s*6,0);rotpose('Shin'+L,85);rotpose('Foot'+L,-37)
    rotpose('UpperArm'+L,-38,s*12,0);rotpose('Forearm'+L,-28)
   rotpose('Spanner',-43,9);rotpose('Case.1',-34);rotpose('Case.2',-25,-20);rotpose('Coil',6)
  if title=='Run':
   rotpose('Chest',13);rotpose('Head',-8);rotpose('Spine',7,0,9)
   for s,L in sides:
    rotpose('Thigh'+L,-48 if s>0 else 23,s*6,0);rotpose('Shin'+L,55 if s>0 else 68);rotpose('Foot'+L,-24)
    rotpose('UpperArm'+L,18 if s>0 else -22,s*19,0);rotpose('Forearm'+L,-65)
    hands.pose(arm,L[1],'grip',1,f)
   rotpose('Case.1',-28);rotpose('Case.2',-22,-17);rotpose('Coil',10)
  if title=='Expression':
   for s,L in sides:
    loc(P['Lid'+L],(0,-1*S,-3.67*S),f);loc(P['Brow'+L],(0,-.36*S,1.8*S),f)
   loc(P['Jaw'],(0,-1*S,-3.74*S),f)
  sc.frame_set(f);C.view_layer.update()
  if title=='Expression':
   camera(0,0,83,92,92,0,0,610,'exp',7)
   camera(0,0,83,92,92,50,0,610,'exp2',7)
  elif title=='Turn':
   camera(0,0,108,210,210,0,0,610,'turn0')
   camera(0,0,108,210,210,149,0,610,'turn1')
  else:
   for a in [0,65,165]:
    camera(0,0,348,619,873,a,4,805,title+str(a))
 camera(0,0,100,155,156,-55,-34,590,'below')
 sc.frame_set(1);linear(A)
