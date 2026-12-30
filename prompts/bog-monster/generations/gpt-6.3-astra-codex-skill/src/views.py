exec(open('skim.py').read().split('for a,frames')[0])
for f in [0,8,22,24,33,41,47,49,50,51,53,57,66,75,84]:
 choose('Attack',f)
 view('finala%d'%f,0,1,(0,650,289),1050,535,432)
 if f in (24,50,57):
  view('finalp%d'%f,43,5,(0,650,271),1090,776,626,persp=6.35)
 if f in (24,50):
  view('finalhead%d'%f,36,4,pixel(arm.pose.bones['Mandible'].head),254,745,531)
 if f==50:
  view('finalfist',-48,-17,pixel(arm.pose.bones['Long.01.L'].head),193,473,431)
for f in (0,10,20,30,37):
 choose('Walk',f)
 view('finalw%d'%f,0,0,(0,681,343),795,399,525)
 view('finalsw%d'%f,90,0,(0,713,343),793,462,530)
