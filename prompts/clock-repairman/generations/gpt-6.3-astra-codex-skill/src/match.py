exec(open('measure.py').read().split('delta=np.array')[0])
# Landmarks measured individually on the two images for details that moved.
paired=[('arm shade',146,280,f,186,390,2),('hand',65,346,f,78,494,3),('thumb pad',68,356,f,94,489,2),('ankle',192,631,f,223,868,2),('wrench',215,363,f,248,505,2),('rim',1778,136,bust,414,177,2),('hair',1721,53,bust,348,64,4)]
tests=[t for t in tests if t[0] not in [r[0] for r in paired]]+[(label,median(ref,x,y,r),median(tar,X,Y,r)) for label,x,y,tar,X,Y,r in paired]
delta=np.array([srgb_lab(v)-srgb_lab(c) for _,c,v in tests]);bias=np.median(delta,0)
for (label,c,v),d in zip(tests,np.linalg.norm(delta-bias,axis=1)):
 print(label,c.astype(int),v.astype(int),round(d,1))
