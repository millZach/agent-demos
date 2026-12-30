def trial(f):
 f=(f+2)//5
 if f==0:attack(0)
 if f==1:
  walk(11)
  place('Ribcage',rot(21,1,-11))
  place('Neck',rot(4,0,-5))
  place('Skull',rot(3,0,3))
  place('Thigh.R',rot(-33,-5,0)@world['Thigh.R'])
  place('Shin.R',rot(25,4,-3)@world['Shin.R'])
  place('Hock.R',rot(17,0,0))
  place('UpperArm.L',rot(-36,-11,-6))
  place('Forearm.L',rot(-61,-7,-14))
  place('UpperArm.R',rot(39,9,6))
  place('Forearm.R',rot(18,7,6))
 if f==2:
  attack(9)
  place('Pelvis',rot(10,-1,0),xyz(0,20,-73)*scl)
  place('Spine',rot(18))
  place('Ribcage',rot(28))
  for s in (1,-1):leg(s,attack=True,load=1.85)
 if f==3:
  attack(0)
  shoulder(1,rot(0,-135),xyz(19,0,13)*scl)
  place('Forearm.L',rot(1,-148))
  trailing(1,2,-4)
 if f==4:
  attack(0)
  place('Spine',rot(2,0,-24))
  place('Ribcage',rot(-5,0,-56))
 if f==5:
  attack(0)
  place('Neck',rot(-4,0,18))
  place('Skull',rot(-2,0,56))
 if f==6:attack(50)
 if f==7:attack(7)
 if f==8:attack(24)
qa=action('QA_Poses',40,trial)
qa.use_frame_range=True;qa.frame_start=0;qa.frame_end=40
scene.frame_set(0)
doexport('stress.glb')
