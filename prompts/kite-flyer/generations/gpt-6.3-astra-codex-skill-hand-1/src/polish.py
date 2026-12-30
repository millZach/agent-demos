p='lower.py';s=open(p).read().replace("g=Geo('10   Cargo pockets','Pelvis',.57)","g=Geo('10   Cargo pockets','Pelvis',.71)")
s=s.replace("s*85.2,-14.8,435","s*84.6,-9.7,435").replace("s*.936,-.3,-.199","s*.976,-.131,-.20").replace("s*.305,.952,0","s*.133,.99,0").replace("52,15,82","51,15,82").replace(".0095",".0102")
s=s.replace('61.4,-29.,332.','63.3,-23.,332.').replace('.617,-.762,-.20','.679,-.699,-.218').replace('.778,.63,0','.715,.699,0')
s=s.replace(" g.join([rim,side],k,flip=s>0,caps=(None,k))",""" # stitched gusset
 q='canvas' if fabric=='twill' else 'suede'
 xs=[0.]
 for a,b in zip(rim,rim[1:]+rim[:1]):xs.append(xs[-1]+norm(g.V[a]-g.V[b]))
 g.join([rim,side],q,lambda j,i:(j*24,xs[i]/xs[-1]*180),flip=s>0,caps=(None,k))
 # outer return on rear face with the flap end seam
 if not flap:
  tex=[]
  for v in side:
   d=g.V[v]-center
   tex.append((np.dot(d,x)*58/width,np.dot(d,down)*88/height))
  g.face(side,fabric+'back',tex,flip=s<0)
""").replace('flip=s>0,caps=(None,k)','flip=s>0,caps=(None,k if flap else None)')
# normal of rim order: L (front grid) rim vector x+, then down => world up negative y? need rear opposite
s=s.replace("g.face(side,fabric+'back',tex,flip=s<0)","g.face(side,fabric+'back',tex,flip=s<0)")
s=s.replace("l=Geo('15   Tangerine laces','Pelvis',.21)","l=Geo('15   Tangerine laces','Pelvis',0)")
s=s.replace("if pad:z1=z+1.5*sin(t)*s","if z<660:x-=s*sm(z,661,637)*3.3\n     if pad:z1=z+1.5*sin(t)*s")
s=s.replace("5.*sm(y,-55,-8)*sm(y,4,-13)","(4.+6.*sm(z,738,750))*sm(y,-39,-15)*sm(y,0,-11)")
s=s.replace("rings([(635,-18,16,15,.9),(655,-17,17,16,.9)],12,'belt','bark'","rings([(635,-15,14,13,.9),(655,-15,14,14,.9)],12,'hide','bark'")
s=s.replace("  g.block(place(0,13,745),(F,B,dz(1)),(40,37,12.7),4.6,'tread','rubber',steps=1,w='Foot'+suf)","")
s=s.replace("[(641,-20,16,14.5,.85)","[(642,-20,16,14.5,.85)")
s=s.replace("lift=2.4","lift=2.15").replace("(x*v,y,z)","(x*v-s*sm(z,661,637)*3.3,y+2,z)").replace("(-x1*v,y1+1,z1)","(-x1*v,y1+2,z1)")
s=s.replace("g.block(A([-58,-18,306]),(back(1),right(1),dz(1)),(17,20,32),3,'hide','bark')","""g.block(A([-56,-17,305]),(right(1),back(1),dz(1)),(15,17,31),3,'hide','bark',uvfn=None)
 g.tube([(-56,-25.3,295),(-56,-26.2,295)],2.1,'brass',7)
 g.block(A([-62,-12,323]),(right(1),back(1),dz(1)),(10,11,33),2,'belt','bark')""")
s=s.replace("(56*sin(t)","(56*sin(t)")
s=s.replace("(0,286,24,3.2)","(0,286,24,3.2)")
s=s.replace(" g.build()\ndef spool", """ g.tube([(-1,-45.5,296),(-1,-46.3,296)],1.5,'iron',7)
 g.build()
def spool""")
open(p,'w').write(s)
p='head.py'
s=open(p).read().replace('z-(max(0,z-91))*a**5*.105','z-(max(0,z-91))*a**4*.112-max(0,z-89)*sm(v,-27,0)*.45')
s=s.replace('104.6,3.4','104.6,3.4').replace('a*a\n    d=z','a*a\n    d=z')
s=s.replace('22-abs(i)*1.3,99-abs(i)*2+(i%2)*2','22-abs(i)*1.3,99-abs(i)*2-(i%3)*2').replace('(x+.3,22-','(x+1.2*sin(i*4),22-')
s=s.replace('x*.92,27-','x*.95,27-')
open(p,'w').write(s)
p='top.py';s=open(p).read().replace("g=Geo('08   Forearms & hands','Head',.4)","g=Geo('08   Forearms & hands','Head',.45)").replace("},.32)","},.42)")
s=s.replace('26,30,.6,46','27,30,.6,46').replace('29.5,31.5,.54','29.2,31.5,.54').replace('28,29,.54','28.7,29,.54').replace('94,85','94,85')
s=s.replace('26,26,.44,85','27,26,.44,85')
open(p,'w').write(s)
