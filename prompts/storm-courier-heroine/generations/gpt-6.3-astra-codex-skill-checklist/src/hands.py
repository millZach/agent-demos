from studio import *
knuckle=[(137,425,-16),(145.5,426,-16),(154.5,424,-16),(162.3,421,-15)]
tips=[(138,460,-20),(155,464,-21),(174,461,-20),(188,451,-18)]
def fingerpath(j,s):
 if j==-1:return A([[s*x,y,z]for x,y,z in [(149,-16,403),(159,-17,409),(169,-20,413),(180,-21,417),(189,-21,418)]])
 x,z,y=knuckle[j];u,v,d=tips[j]
 return A([[s*(x+(u-x)*a),mix(y,d,a)+2.6*sin(a*pi),mix(z,v,a)]for a in [0,.43,.73,1]])
@lru_cache(None)
def glove():
 t=Paint(239,180,'302e35')
 t.gradient([(0,'28252b'),(.09,'403c42'),(.16,'38353d'),(.205,'19171c'),(.24,'39353d'),(.46,'36333a'),(.53,'37363c'),(.86,'312f36'),(.9,'26232a'),(.94,'36333b'),(1,'1d1e26')])
 t.poly('211f24',(.53,.48),(.49,.54),(.45,.61),(.37,.66),(.51,.64),(.57,.58),(.66,.51),(.64,.7),(.66,.88),(.69,.63),(.72,.46),(.58,.35))
 t.poly('28252b',(.34,.36),(.385,.54),(.345,.78),(.36,.88),(.29,.803),(.247,.673),(.21,.59))
 t.line('1e1d23',1.4,(.86,.66),(.871,.36),(.92,.32),(1,.33))
 t.line('1e1d23',1.4,(0,.33),(.09,.32),(.13,.35),(.14,.64),(.09,.69),(0,.68))
 t.line('211f25',1.5,(.245,.84),(.5,.86),(.72,.81))
 return t
@lru_cache(None)
def fleshtone():
 t=Paint(90,100,'ffd1b3');t.gradient([(0,'a66049'),(.065,'f7b491'),(.1,'ffcdaf'),(.55,'ffd5b9'),(.91,'ffcbad'),(1,'eead8c')])
 t.poly('eeac8d',(.0,.0),(.26,.0),(.31,.5),(.28,.85),(.35,1),(0,1))
 t.poly('f9bd9c',(.82,0),(1,0),(1,1),(.68,1),(.737,.69))
 return t
def hands(s,h):
 setgroup('10   Gauntlets & hands')
 hand='Hand'+h;arm='Forearm'+h
 def palmwt(p,i):return wm(arm,hand,ramp(378,398,p[2]))
 tube([(s*x,y,z,r,r*.86)for x,y,z,r in [(130,-13,374,10.8),(133,-14,384,10.4),(135,-14,390,10.3),(138,-15,398,10.4)]],fleshtone(),palmwt,n=10,edge=.55,axis=X*s)
 # palm and cut-off glove
 p=[(134.2,-14,388,11.4,10.3),(134.8,-14,389,12.2,10.8),(137,-14,395,12.8,11.5),(137.5,-14,396,11.65,10),(139,-14,400,12,10),(145,-14,409,15.7,10),(149,-14,418.6,16.9,9.3),(150,-14,424,17.6,8.6),(150,-14,426,16.9,7.8)]
 rows=[]
 for j,(x,y,z,r,d)in enumerate(p):
  row=[]
  for a in np.linspace(-pi,pi,13)[:-1]:
   row.append([s*(x+r*sp(sin(a),.8)),y-d*sp(cos(a),.76),z-(4.6 if j<=4 else 3.4)*sp(sin(a),.8)])
  rows.append(row)
 grid(rows,glove(),palmwt,[[[i/12,v]for i in range(13)]for v in [0,.05,.18,.215,.33,.58,.8,.94,.99]],edge=.83,flip=s<0)
 for j,name in [(-1,'Thumb'),(0,'Pinky'),(1,'Ring'),(2,'Middle'),(3,'Index')]:
  p=fingerpath(j,s)
  if j<0:p=p[1:]
  ff=name+'.01'+h;gg=name+'.02'+h;hh=name+'.03'+h
  root=p[0];t0=norm(p[1]-p[0])
  r=[3.37,3.69,3.8,3.7,4.3][j]
  def at(d):
   a=min(2,max(0,int(d)))
   return mix(p[a],p[a+1],d-a)
  # knuckles and taper, rounded fingertips
  L=[(-.24,1.05),(.28,1),(.83,.97),(1.15,.943),(1.86,.91),(2.22,.873),(2.76,.78),(2.948,.485),(3,.20)]
  def fw(q,i):return wf(L[i//6][0],(-.3,hand),(.23,ff),(.75,ff),(1.27,gg),(1.74,gg),(2.3,hh))
  tube([(*at(d),r*scale)for d,scale in L],fleshtone(),fw,n=6,side=-Y,edge=.66,edgecolor='4a2b25',capcolor='f8bd9e')
  # glove opens over finger base
  collar=[(root-6*t0,r*1.04),(root,r*1.18),(root+t0*(4 if j!=-1 else 5),r*1.18)]
  if j==-1:collar=[(A([s*147,-15,404]),8),(root,6),(root+4*t0,5.2)]
  tube([(*q,v)for q,v in collar],'2a272e',lambda q,i:wm(hand,ff,[.05,.32,.8][i//6]),n=6,edge=0,side=-Y)
