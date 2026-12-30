# compare medians over the same features after local registration
s=open('colors.py').read()
s=s.replace("'palm':(79,334,6)","'palm':(91,331,3),'thenar':(77,330,2)").replace("'line':(172,322,5)","'line':(171,320,5)").replace("'rim':(185,350,3)","'rim':(190,337,3)").replace("'sole':(120,745,4)","'sole':(120,743,3)")
s=s.replace(" test=np.median"," dx,dy={'line':(-14,0),'rim':(-13,0),'palm':(4,-1),'thenar':(7,-1),'boot':(4,0),'laces':(4,2),'sole':(8,0)}.get(k,(0,0));x+=dx;y+=dy\n test=np.median")
open('feature_colors.py','w').write(s)
