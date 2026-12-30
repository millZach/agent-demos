from comp import sheet
for n in ['wf','ws','wb']:sheet([n+str(f) for f in range(1,25,3)],n+'strip',(302,574),4)
sheet([k+str(f) for k in ['p','d','s'] for f in [1,21,41,61]],'poses',(390,390),4)
