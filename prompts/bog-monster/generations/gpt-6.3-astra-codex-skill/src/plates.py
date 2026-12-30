p='form.py';s=open(p).read()
s=s.replace('  if abs(k)==10 and j>0:v=','  if abs(k)==10 and j>0:v=').replace('if j==0:v2=99.35+1.85*r','if j==0:v2=99.35+1.8*r').replace('  v2-=.9*bell','  if j==1:v2+=r*.92\n  v2-=.9*bell')
s=s.replace(' roundoff(rootloop+rr[0]+rr[1],4,.47,.19)',''' roundoff(rootloop+rr[0]+rr[1],4,.47,.19)
 for i in rootloop:
  x,y,z=P[i];q=sm((z-390)/27)
  P[i]+=q*A(-8,0,-4)
 for j,row in enumerate(rr[:6]):
  for k,i in enumerate(row):
   t=k*2*pi/len(row);s=max(0,-sin(t))
   P[i]+=A([1.6,2.5,2.5,1.4,.6,0][j],0,[5,11,13,11,6,0][j])*(s**1.4)
 roundoff(rootloop+sum(rr[:3],[]),2,.46,.12)''')
s=s.replace('roundoff(sum([br[j] for j in range(28,33)],[]),3,.49,.12)','''roundoff(sum([br[j] for j in range(27,33)],[]),4,.53,.12)''')
s=s.replace('  xx-=53*sm((j-41)/9)**2','''  xx-=53*sm((j-39)/11)**1.56
  xx+=s*2.8*bell((j-46)/2.35)
  yy-=sin(ca)*3.7*c*bell((j-46)/2.35)
  zz+=cos(ca)*3.7*c*bell((j-46)/2.35)''')
a=s.index('for index,(start,end,width,tipy,tipv)')
b=s.index('def onlimb',a)
s=s[:a]+'''for index,(start,end,width,tipy,tipv,thick) in enumerate([(4.3,6.8,42,714,51,18),(6.9,10.55,56,782,85,24.4),(10.4,14.0,37,817,156,21),(14.45,18.3,32.5,808,240,19),(18.4,22.28,30.5,801,300,17.9),(22.7,27.2,28,821,350,17.7),(27.6,32.2,25,854,398,15.2),(33.65,36.7,19.4,893,445,11.5),(37.55,40.24,14,925,488,9.2)]):
 def ridge(j):
  k=int(j);l=j-k;return mix(P[br[k][len(br[k])//2]],P[br[k+1][len(br[k+1])//2]],l)
 p=ridge(start);q=ridge(end);crest=A(0,tipy,tipv)
 middle=mix(p,q,.46)
 axis=unit(crest-middle)
 across=unit(np.cross(X,axis))
 scale=width/40
 rows=[]
 stations=[(-.37,.71),(-.04,.99),(.27,1.),(.54,.76),(.76,.50),(.91,.31),(.975,.125)]
 for j,(f,g) in enumerate(stations):
  rr=[]
  center=mix(middle,crest,f)
  for k in range(16):
   t=k*pi/8;s=sin(t);c=cos(t);absx=abs(s)
   # trailing lobes share one plane perpendicular to extrusion
   cx=width*g*s*(.91-.167*c)
   offset=thick*g*(-c+1.1*absx**1.34-.20)
   offset+=scale*g*(1.31*cos(t*6+.31*j)+.61*sin(t*3-.34*j))
   offset-=scale*10.4*sin(pi*max(f,0))**1.3
   if c<0:offset-=scale*3.9*max(0,-c)**5*g
   pos=center+across*offset+X*cx
   w=bodyw(mix(start,end,.50-.175*c+max(f,0)*.085),pi)
   rr.append(pt(pos,w))
  rows.append(rr)
 rows.append([pt(crest,bodyw(mix(start,end,.60),pi))]*16)
 grid([[pt(cen(rows[0]),bodyw(mix(start,end,.4),pi))]*16]+rows,'spike',vs=[0,.09,.25,.43,.59,.74,.855,.95,1],quality=1.03)
''' +s[b:]
# hock and shin shields
s=s.replace(' (20.3,23.94,16,89,4,12,7.2)',' (20.3,23.94,16,89,4,12,7.2)').replace('(20.3,23.94,16,89,4,12,7.2),(17.15,21.5,14,109,5,12,8.8)','(20.66,23.83,15,105,5,10.6,9.5),(17.15,21.5,1,107,6,11,10.2)').replace('(-normal*5+V*(5+slant*3.1))','(-normal*5+V*(6+slant*3.8))').replace(' if rr is legrows and j<6:root+=(-Y*5+X*1)*sm(f)',' if rr is legrows and j<6:root+=(-Y*5+X*1)*sm(f)')
s=s.replace('leaf(lr,6.7,0,9.6,-2,17.8,6,tag=\'knee\')','''leaf(lr,6.7,0,9.6,-2,17.8,6,tag='knee')
 for a in (53,78,103):leaf(lr,12.7,a,16.7,a-20,10.7,5.3)''')
open(p,'w').write(s)
