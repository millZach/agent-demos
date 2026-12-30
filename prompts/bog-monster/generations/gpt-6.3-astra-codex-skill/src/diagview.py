exec(open('skim.py').read().split('for a,frames')[0])
for j in (7,24,50,53,56):
 choose('Attack',j)
 if j in (7,24):view('eye%d'%j,39,7,pixel(arm.pose.bones['Mandible'].head),253,789,566)
 if j in (24,50,53,56):view('chop%d'%j,-48,23,pixel(arm.pose.bones['UpperArm.R'].head),415,642,603)
 if j in (50,53):view('frontarm%d'%j,5,5,pixel(arm.pose.bones['UpperArm.R'].head),421,633,600)
 if j==50:
  # view pinched fingers from palm side
  for i in range(4):view('claw%d'%i,-43+85*i,-7 if i!=1 else 43,pixel(arm.pose.bones['Long.01.L'].head),163,534,468)
