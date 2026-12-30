def tests():
 a=action('Test')
 for t in range(6):
  clear()
  if t==0:
   # faster running pose
   location('pelvis',D((0,0,43)))
   qset('chest',ang(14,2,-10));qset('head',ang(-11))
   for s in [-1,1]:
    sf=side(s)
    qset('thigh'+sf,ang(-51 if s>0 else 29,s*8,0))
    qset('shin'+sf,ang(72 if s>0 else 49,0,0))
    qset('foot'+sf,ang(-25 if s>0 else -34))
    qset('upper_arm'+sf,ang(s*43+7,s*9,0))
    qset('forearm'+sf,ang(-59,0,0))
    qset('wrist_twist'+sf,rot((ts('forearm'+sf)-hs('forearm'+sf)).normalized(),s*65))
   qset('pouch.L',ang(-45,-6,0));qset('reel.R',ang(2,6,3));posehands('fist')
  elif t==1:
   # loaded squat
   location('pelvis',D((0,41,106)))
   qset('spine',ang(16));qset('chest',ang(7));qset('head',ang(-18))
   for s in [-1,1]:
    sf=side(s)
    qset('thigh'+sf,ang(-57,s*1.5,s*9));qset('shin'+sf,ang(85));qset('foot'+sf,ang(-28))
    qset('upper_arm'+sf,ang(-62,-s*2));qset('forearm'+sf,ang(-24))
   qset('pouch.L',ang(-49,-14,0));qset('reel.R',ang(-25,20,0));posehands('relax')
  elif t==2:
   for s in [-1,1]:
    sf=side(s)
    qset('clavicle'+sf,ang(0,-s*26,0))
    qset('upper_arm'+sf,ang(-10,-s*101,0))
    qset('forearm'+sf,ang(-11,-s*7))
   posehands('open')
  elif t==3:
   qset('spine',ang(6,0,24));qset('chest',ang(0,0,20));qset('neck',ang(0,0,-25));posehands('point')
  elif t==4:
   qset('neck',ang(0,2,23));qset('head',ang(-6,6,36));posehands('fist')
  elif t==5:
   qset('neck',ang(4,0,-19));qset('head',ang(9,-8,-31));posehands('relax')
  keys(t*4)
 return a
TA=tests();useact(WA,0)
