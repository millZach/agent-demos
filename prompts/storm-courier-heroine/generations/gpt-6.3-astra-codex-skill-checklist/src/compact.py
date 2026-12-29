from revise import revise
revise('hair.py',
 ('ed=.48,th=.41','ed=.48,th=.41'),('tex','tex')if False else ('n=8,ed=.57','n=6,ed=.57'),
 (' tube(rows,streak(kind),w,n=n,edge=lambda p,i:ed*min(1,.35+rows[i//n,3]*.28),side=side,edgecolor=hairink)', ''' if kind==8:
  rows=rows[[0,2,3,4,5,6,8]]
 if kind in (7,8) or max(rows[:,3])<4.75:n=5
 tube(rows,streak(kind),w,n=n,caps=False,edge=(lambda p,i:ed*min(1,.35+rows[i//n,3]*.28)) if kind!=7 else 0,side=side,edgecolor=hairink)'''),
 ('w,n=8,edge=.39','w,n=8,edge=.39')if False else ('braidwt,n=8,edge=.39','braidwt,n=6,edge=0'),
 ('sub=2,ed=.62','sub=2,ed=.59'))
revise('boots.py',
 ('n=7,edge=.49','n=6,edge=0'),('n=6,edge=.32','n=5,edge=0'),('n=6,edge=.44','n=5,edge=.4'),('n=8,power=.38,deform=lug,flip=s<0,edge=.58','n=8,power=.38,deform=lug,flip=s<0,edge=0'),('n=20,power=.72','n=16,power=.68'),('side=-Y-Z*.28','side=-Y-Z*.28'),('1.46,leatherlace()','1.47,leatherlace()'))
revise('clothes.py',
 ('n=24,edge=.71','n=20,edge=.66'),
 ('[0,.036,.096,.161,.225,.285,.35,.415,.48,.55,.62,.69,.756,.825,.89,.953,1]','[0,.075,.16,.244,.322,.4,.48,.563,.65,.739,.825,.91,1]'),
 ("edge=.38,flip=s<0,edgecolor=outline","edge=0,flip=s<0,edgecolor=outline"),
 ("edge=.33,flip=flip,edgecolor=outline","edge=0,flip=flip,edgecolor=outline"))
revise('hands.py',
 ('i//7','i//6'),('n=7,side=-Y','n=6,side=-Y'),('n=7,edge=.39','n=6,edge=0'))
revise('portrait.py',
 ('np.linspace(-pi,-pi/2,7)','np.linspace(-pi,-pi/2,5)'),('np.linspace(pi/2,pi,7)','np.linspace(pi/2,pi,5)'),('18:31','16:29'),
 ('n=20,edge=.41','n=14,edge=.41'))
revise('satchel.py',('n=5,edge=.41','n=5,edge=.34'),('n=8,edge=.6','n=6,edge=.6'))
revise('motion.py',('8.45+6.4','8.98+6.4'))
