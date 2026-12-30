from review import *
W=pose('Walk')
sheet('stance',[view(p,(0,0,623),395,260,359,90) for p in W[:12]],4)
sheet('carriage',[view(p,(-100,-26,326),172,270,233,-55) for p in W[::3]],4)
sheet('wrap',[view(p,(0,0,317),285,331,508,0) for p in W[1:24:6]],2)
sheet('sidewalk',[view(p,(0,0,381),403,455,236,90) for p in W[::5]],5)
