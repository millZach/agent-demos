s=open('orig_head.py').read()
pos=s.index('   jawweight')
s=s[:pos]+'''   if j>=14:
    chin=[
     [(0,-32.1,91),(2,-32,91),(4,-31.5,91),(7.5,-29.7,91),(11,-26,91),(13.6,-22,91),(16,-17,90.6),(17.5,-10,89.5),(18.8,-3,88.7),(17.6,6,88.7),(14,14,88),(8,19,87.5),(0,21.5,87)],
     [(0,-30.6,94),(2,-30.5,94),(4,-30.2,94),(7.2,-28.9,94),(10,-26,94),(13.5,-22,93.6),(15.5,-17,93.2),(17.2,-10,91),(18,-3,90),(17.6,6,90),(14,14,90),(8,19,89.5),(0,22,89)],
     [(0,-30.2,98.5),(2,-30.1,98.5),(4,-29.5,98.5),(6.5,-28.5,98.4),(9,-26.2,98.4),(11.4,-22,97),(14.3,-16.7,95.2),(16.6,-10,93),(17.6,-2,92),(17.1,6,92),(14,15,92),(8,21,92),(0,22.7,92)],
     [(0,-29.75,103.5),(1.9,-29.6,103.5),(3.9,-28.9,103.3),(6.5,-26.4,101.5),(9,-23.4,99.7),(11,-20,98),(13.7,-15.8,96.2),(15.6,-10,94.2),(17,-2,93.5),(17,6,94),(14.5,15,94),(8.7,21.4,94),(0,23,94)],
     [(0,-28,105),(2.3,-27.9,104.8),(4.6,-26.8,104),(7.2,-24.1,102),(9.5,-21.6,100),(11.5,-18.5,98.4),(13.5,-14,97),(15,-9.2,95.7),(16,-2,95.2),(16.9,6,96),(14.6,15,96),(8.9,21.2,96),(0,23.2,96)]]
    x,v,d=chin[j-14][abs(k)];x=copysign(x,k)
    u=copysign(abs(x)*fac+max(0,abs(k)-6)*6.2,x) if abs(k)<9 else copysign(90+(abs(k)-8)*21.,k)
   jawweight=sm(d,90.5,100)*sm(v,-4,-23)*.9
''' +s[s.index('   R.append(h.v'):];s=s.replace(" rings=[]\n for j,(z,r,y,b) in enumerate([(83,15.6,3.8,17),(95,17,4,18.5),(102,17,4.8,19.6)"," rings=[rows[-1]]\n for j,(z,r,y,b) in enumerate([(101,17,4.8,19.4),(105,17,4.8,19.6)")
s=s.replace("t=2*pi*(i-8)/24;d=z+sm(z,116,130)*((cos(t)-1)*4)","t=2*pi*(i-8)/24;d=z+sm(z,116,130)*((cos(t)-1)*4)+sm(z,111,100)*sm(cos(t),.28,1)*3.3")
s=s.replace("h.join([r[20:]+r[:20] for r in rings],'throat'","h.join([r[20:]+r[:20] for r in rings],lambda j,i:'shade' if j==0 and 7<=i<17 else 'throat'")
s=s.replace(" h.face(rows[-1],'shade',flip=True)","")
s=s.replace("y=surface(x,z)-.185","y=surface(x,z)-.245").replace("  ex.join(rr,'eye',uu,False,s<0)","""  ex.join(rr,'eye',uu,False,s<0)
  # Fine fixed lower line also reads as a lash in a blink
  rows2=[]
  for j in [0,1]:
   line=[]
   for i,u in enumerate(xx[1:-1]):
    x=(u+11.6)*s/fac;z=ht(254.7-.3*(u-27)**2/100)+(j-.5)*(.05+.19*sin(pi*i/8))
    line.append(ex.v((x,surface(x,z)-.31,z),'Head'))
   rows2.append(line)
  ex.join(rows2,'umber',close=False,flip=s<0)""")
s=s.replace("r*sm(abs(u),39,19)","r*sm(abs(u),39,16)").replace("y=surface(x,z)-.27","y=surface(x,z)-.44")
s=s.replace("(.46 if abs(u)<37 else .34)","(.48 if abs(u)<37 else .34)")
s=s.replace("['smile','smile','smile','smile']","['smile','smile','smile','lip']")
open('head.py','w').write(s)
p='motion.py';s=open(p).read().replace("rx(-14 if i==5","rx(12 if i==5")
s=s.replace("P['Lid'+suf].scale[1]=.05 if i==5 else 1.","P['Lid'+suf].scale[1]=.001 if i==5 else 1.")
s=s.replace("  print('drop',i,round(drop,3))","""  # Even out vertical motion while keeping contact on both boots
  drop=[5.3,6.6,7.6,7.2,5.55,3.12,1.1,.7,1.6,3.93,5.66,5.5][i%12]""")
s=s.replace("rx(-1.3+1.35*cos(2*t-1.2))@ry(2.9*cos(t-.7))","rx(-1.15+.86*cos(2*t-1.2))@ry(1.6*cos(t-.7))")
open(p,'w').write(s)
