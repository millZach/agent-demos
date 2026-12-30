from compare import *
grid(['A%d'%f for f in [9,22,41,49,53,57,66]],512,400,3,'movement')
grid(['F%d'%f for f in [49,53,57]],480,430,3,'fist')
grid([s+str(f) for s in ('W','S') for f in [0,10,17,28]],368,436,4,'gait')
