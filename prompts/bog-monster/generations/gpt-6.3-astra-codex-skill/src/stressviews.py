exec(open('skim.py').read().split('for a,frames')[0])
for j in range(9):
 choose('QA',j*5)
 view('test%d'%j,32 if j in (0,1,2,4,6) else 5,3,(0,664,238 if j==3 else 314),1040 if j in (3,8) else 856,674,715)
 if j in (5,7,8):
  view('qa%d'%j,31,6,pixel(arm.pose.bones['Mandible'].head),238,765,593)
 if j==6:
  view('qa6',65,-13,pixel(arm.pose.bones['Long.01.L'].head),168,546,550)
 if j==3:
  view('qa3',48,10,pixel(arm.pose.bones['UpperArm.L'].head),369,560,600)
