exec(open('skim.py').read().split('for a,frames')[0])
for f in [0,7,9,20,24,33,41,47,50,52,56,62,68,76,84]:
 choose('Attack',f)
 view('row%d'%f,0,1,(0,651,285),1070,542,440)
 if f in (7,24,52):
  view('open%d'%f,32,6,pixel(arm.pose.bones['Mandible'].head),261,795,599)
 if f in (47,52):
  view('left%d'%f,-24,-14,pixel(arm.pose.bones['Long.01.L'].head),180,521,521)
 if f in (24,42,52):
  view('rear%d'%f,137,11,(0,664,208),1090,800,610)
 if f in (24,33,47,52,56):
  view('pose%d'%f,55,5,(0,650,270),1050,740,623)
for f in (0,8,13,18,25,29,34,39):
 choose('Walk',f)
 view('walk%d'%f,85,0,(0,735,341),751,421,484)
