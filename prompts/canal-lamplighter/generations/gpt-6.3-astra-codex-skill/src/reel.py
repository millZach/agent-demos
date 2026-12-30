# Reimport the actual deliverable for the motion proof.
exec(open('import.py').read())
os.makedirs('check/reel',exist_ok=True)
def shot(n,*a):render('reel/'+n,*a)
turn=96
change(gestures,1)
for i in range(turn):
 # speed ramps for the first and last 12 frames, steady through the middle
 vel=lambda t: min(1,t/12,(turn-1-t)/12)
 a=360*sum(vel(t) for t in range(i))/sum(vel(t) for t in range(turn))
 shot('body%03d'%i,V(0,0,401),849,a,2,(650,1010))
 shot('face%03d'%i,V(0,17,124),267,a,0,(966,893))
for j in range(24):
 change(walk,j+1)
 for k,a in [('front',-9),('side',88),('back',190)]:
  shot(k+'%02d'%j,V(0,0,402),853,a,3,(590,1020))
for i in [1,*range(14,22),*range(34,42),*range(54,62)]:
 change(gestures,i)
 shot('model%02d'%i,V(0,0,401),849,0,2,(660,1010))
 for k,side,a in [('right',-1,-12),('left',1,12),('rightBack',-1,164),('leftBack',1,196)]:
  shot(k+'%02d'%i,V(173*side,-18,381),126,a,-8 if 'Back' not in k else 7,(524,524))
