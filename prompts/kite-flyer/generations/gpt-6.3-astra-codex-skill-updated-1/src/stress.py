# Executed at end of build; this action is deliberately excluded from the deliverables.
stress=action('Exercise')
for i in range(9):
 for b in B:b.matrix_basis=Matrix.Identity(4)
 G={};L={};D={};f='relaxed'
 if i==1:
  # full running stride
  G={'Chest':rx(14),'Neck':rx(3),'UpperArm.L':rx(48)@ry(11),'Forearm.L':rx(-14)@ry(14),'UpperArm.R':rx(-28)@ry(-9),'Forearm.R':rx(-85)@ry(-15),
     'Thigh.L':rx(-48)@ry(7),'Shin.L':rx(5)@ry(5),'Thigh.R':rx(23)@ry(-7),'Shin.R':rx(78)@ry(-4),'Foot.L':rx(-5),'Foot.R':rx(52)}
  L={'Pouch':rx(-42)@ry(-18),'Spool':rx(-4)@ry(6)};D={'Pelvis':(0,0,-10)}
 if i==2:
  G={'Pelvis':rx(9),'Spine':rx(15),'Chest':rx(23),'Neck':rx(5),'Head':rx(0)}
  D={'Pelvis':(0,63,-96)}
  for s,l in [(1,'.L'),(-1,'.R')]:
   G.update({'UpperArm'+l:rx(-23)@ry(6*s),'Forearm'+l:rx(-54)@ry(13*s),'Thigh'+l:rx(-55)@ry(1*s),'Shin'+l:rx(29)@ry(4*s),'Foot'+l:rx(0)})
  L={'Pouch':rx(-58)@ry(-24),'Spool':rx(-52)@ry(18)}
 if i==3:
  for s,l in [(1,'.L'),(-1,'.R')]:
   G.update({'Clavicle'+l:ry(-s*23),'UpperArm'+l:ry(-s*137),'Forearm'+l:ry(-s*143)})
  f='open'
 if i==4:
  G={'Spine':rz(19),'Chest':rz(39)}
 if i==5:G={'Neck':rz(16),'Head':rz(54)@rx(5)}
 if i==6:f='fist'
 if i==7:
  D={'Lid.L':(0,0,-3.58),'Lid.R':(0,0,-3.58),'Jaw':(0,-.24,-2.45)}
 update_pose(i+1,G,L,D,f,allbones=True)
interpolation(stress,'CONSTANT')
activate(walk)
export('work/qa.glb')
