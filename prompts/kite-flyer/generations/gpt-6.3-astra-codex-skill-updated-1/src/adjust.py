p='face.py';s=open(p).read().replace('np.arange(1,9)*pi/16','np.arange(1,6)*pi/10').replace('13<=i<29','13<=i<23').replace('12<=i<=29','12<=i<=23').replace('11<=i<=30','11<=i<=24')
s=s.replace(" grid(rows,'Head',shade,.54", " grid(rows,'Head',shade,.56")
s=s.replace(' # eye graphics',' # eye graphics')
s=s.replace(" def patch(seq,c,d=.22,bone='Head'):", """ # fine edge of sideburn shadow on cheek
 for sign in (1,-1):
  P=[]
  for x,v in [(18.8,70),(18.35,75),(17.8,79.4),(16.3,82.4)]:
   P.append([(sign*x,at(x,v)-.07,v),(sign*(x+.25),at(x+.25,v)-.07,v)])
  grid(P,'Head','d88965',loop=False,flip=sign>0)
 def patch(seq,c,d=.22,bone='Head'):""")
open(p,'w').write(s)
p='hair.py';s=open(p).read().replace("52.1-(7-i)*.28","48-(7-i)*.28").replace("35.45*a","34*a")
s=s.replace(' # nape points fold under ears',""" # small valley at the part, turning into the hairline
 front=[]
 for i in range(3):
  pts=[]
  for x in [-19,-16,-13,-10,-7,-4,-2,0,2,5,9,14,19]:
   v=[37,44,51.45-.055*abs(x+9)+.6*cos(x*1.66)][i]
   y=[-25,-30.9,-32.3][i]+.035*x*x
   pts.append((x,y,v))
  front.append(pts)
 grid(front,'Head',lambda i,j:'2d1824' if i%3==2 else '21151d',0,False)
 # nape points fold under ears""")
s=s.replace('t=1-(1-np.linspace(0,1,n))**1.28','t=1-(1-np.linspace(0,1,n))**1.19')
s=s.replace('s*108,48,136,.1','s*111,47,145,.1').replace('s*134,49,211,.1','s*129,50,210,.1')
s=s.replace('(-15,-43,275','(-15,-41,275').replace('(22,-43,278','(22,-41,278').replace("(-31,-29,116,11)","(-31,-29,116,11)")
s=s.replace('(-10,-39,157,13),(-5,-37,209,6),(-18,-35,250','(-9,-39,157,15),(-5,-37,209,6),(-18,-34,247')
s=s.replace("14),(7,-40,205,15)","14),(7,-39,205,16)").replace("(-1,-39,153,13),(9,-41,214,10)","(-1,-38,153,13),(9,-40,214,10)")
s=s.replace("(-40,-22,123,24),(-7,-16,100,41),(56,-13,121,43),(99,-8,146,28),(139,2,166,.16)],(.22,-1,-.62),0,.87,n=10)","(-40,-22,123,24),(-7,-16,100,41),(56,-13,121,43),(99,-8,146,28),(139,2,166,.16)],(.22,-1,-.62),0,.87,n=8,detail=6)")
s=s.replace('s*75,-4,150,17','s*75,-4,150,17')
s=s.replace('2,.78,8)','2,.78,7)').replace('arch,[(0,0,-1),(0,1,-.6),(0,1,0)],1,1,n=10','arch,[(0,0,-1),(0,1,-.6),(0,1,0)],1,1,n=8,detail=6')
s=s.replace("s*91,","s*91,")
open(p,'w').write(s)
p='body.py';s=open(p).read().replace('N=24;P=[]','N=20;P=[]')
s=s.replace('n=4)\ndef collarpt','n=3)\ndef collarpt').replace("tube(col[1],.21,'Chest','913b18',n=4)","tube(col[1],.2,'Chest','913b18',n=3)").replace("tube(col[-1],.45,'Chest','5f240e',n=4)","tube(col[-1],.46,'Chest','5f240e',n=3)").replace("tube(trim,.61,torso,'341b13',n=5)","tube(trim,.63,torso,'341b13',n=4)")
s=s.replace("n=4)\n  # rolled","n=3)\n  # rolled")
s=s.replace(' # rolled hem',' # rolled hem')
s=s.replace('for j in (1,-2):tube(pc[j]+[pc[j][0]],.6,arm,\'56200e\',n=4)','for j in (1,-2):tube(pc[j]+[pc[j][0]],.6,arm,\'56200e\',n=3)')
# subtle shoulder crease sweep
s=s.replace("pose", "pose")
s=s.replace("draw('a2411c',(17,6),(35,45),(27,21),(26,17))","draw('a2411c',(19,2),(33,38),(26,16))")
s=s.replace("draw('903815',(13,10),(17,36),(17,24))","draw('903815',(12,6),(18,42),(17,18))")
s=s.replace("t.fill(t.grad([(0,'3d373d'),(.4,'464045')","t.fill(t.grad([(0,'40393e'),(.4,'484247')")
open(p,'w').write(s)
p='outfit.py';s=open(p).read().replace("P('89725d',(200,74)","P('947c64',(194,74),(225,75),(241,89),(191,94))\n P('89725d',(200,74)").replace("P('c4ae95',(0,4),(200,2),(211,30),(147,22),(94,31),(60,24),(0,21))","P('c4ae95',(0,4),(200,2),(211,22),(147,19),(94,25),(60,19),(0,20))")
s=s.replace("P('b49b81',(62,143),(64,186),(68,198),(78,192),(119,198),(132,191),(128,149))","P('b49b81',(65,162),(69,184),(74,196),(85,190),(118,193),(130,184),(128,155))")
s=s.replace("P('b29b81',(117,141),(142,184),(129,179),(126,182))","P('b29b81',(117,141),(138,184),(129,179),(126,182))")
s=s.replace("P('baa48e',(56,179),(69,192),(95,194),(125,191),(127,169))","P('baa48e',(63,180),(72,191),(95,194),(122,191),(124,165))")
s=s.replace('[(40','[(40').replace('n=7)\n    if index','n=6)\n    if index')
s=s.replace("(.7,'b79b81')","(.7,'b79b81')")
s=s.replace("O=A([s*95,7,0])","O=A([s*95,7,0])")
s=s.replace("4.3*sin(a)","4.3*sin(a)").replace('k*(49.8+.221*v+(35+p)','k*(49.8+.221*v+(35.7+p)')
open(p,'w').write(s)
