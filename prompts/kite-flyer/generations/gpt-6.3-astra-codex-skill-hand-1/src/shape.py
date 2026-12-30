f='head.py';s=open(f).read()
s=s.replace("jaw=bone('Jaw',(0,-8,84),(0,-30,102)","jaw=bone('Jaw',(0,-12,89),(0,-30,102)")
s=s.replace("jawweight=sm(d,90.5,100)*sm(v,-4,-23)*.9","""if j==13:d-=sm(v,-15,1)*1.9
   if j>=14:
    if abs(k)>=6:
     v1=sm(j,14,18)
     x*=1.-.035*v1
    if abs(k)>8:d+=sm(j,14,18)*1.2
   jawweight=sm(d,89.65,95)*sm(v,-6,-26)*.96""")
s=s.replace("t=2*pi*(i-8)/24;d=z+sm(z,116,130)*((cos(t)-1)*4)+sm(z,111,100)*sm(cos(t),.28,1)*3.3","""t=2*pi*(i-8)/24;d=z+sm(z,116,130)*((cos(t)-1)*4)
   if j==0:d=98.4+1.2*cos(t);t-=.145*sin(t)""")
s=s.replace("w=wmix('Neck','Chest',sm(z,115,134))","w=wmix('Neck','Chest',sm(z,115,134))")
s=s.replace("if z<104:w=wmix(w,'Head',.9*sm(z,105,86))","if z<112:w=wmix(w,'Head',.72*sm(z,112,99))")
s=s.replace("R.append(h.v((r*sin(t),y-b*cos(t),d),w,.27))","R.append(h.v(((r-(1.25 if j==0 else 0))*sin(t),y-b*cos(t),d),w,.27))")
s=s.replace("h.join(rows,'portrait',coords,caps=('hair',None))","""h.join(rows,'portrait',coords,caps=('hair',None))
 # thin jaw accent that follows the turn under the jaw
 path=[rows[18][8],rows[18][9],rows[18][10],rows[18][11],rows[18][12],rows[18][13],rows[17][14],rows[16][15],rows[15][16]]
 for s,side in sides:
  seam=[[],[]]
  for i,v0 in enumerate(path):
   x,y,z=h.V[v0]
   e=sm(i,8,4)
   for j in range(2):
    p=(s*(x+.235*(1-e*.8)),y-.19,z+.15-.45*j*sm(i,8,6))
    seam[j].append(h.v(p,h.W[v0],0))
  h.join(seam,'umber',close=False,flip=s>0)
""")
s=s.replace("(.05+.19*sin(pi*i/8))","(.08+.31*sin(pi*i/8))")
s=s.replace('(-26,338.45)','(-29,338.45)').replace('(31,338.1)','(29,338.1)').replace("y=surface(x,z)-.44","y=surface(x,z)-.56").replace("r*sm(abs(u),39,16)","r*max(0,1-(abs(u)/39)**2)")
s=s.replace("['smile','smile','smile','lip']","['smile','smile','smile','lip']")
open(f,'w').write(s)
