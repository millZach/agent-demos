exec(open('stills.py').read())
for f in [0,5,10,15,20,25,30,35]:
 choose('Walk',f)
 view('stride%d'%f,0,1,(0,649,348),792,415,496)
for f in [9,24,41,47,49,51,53,57,66,75]:
 choose('Attack',f)
 view('player%d'%f,-24,-4,(0,620,279),1132,641,503,persp=6.9)
