from review import *
W=pose('Walk')
q=r['p'];b=np.where(q[:,2]>720)[0]
for i,p in enumerate(W[:14]):
 print(i,*[(str(np.round(p[bb][p[bb,2].argmax()],1)),np.round(q[bb][p[bb,2].argmax()],2)) for bb in [b[q[b,0]>0],b[q[b,0]<0]]])
sheet('reelwalk',[view(W[i],(-75,-22,329),165,333,338,y) for y in (0,-90,-140) for i in (0,6,12,18)],4)
H=pose('Hands')
sheet('fist',[view(H[i],(171,-18,334),98,330,346,y,e) for i in (18,36) for y,e in [(65,-25),(-70,-45),(40,-60)]],3)
