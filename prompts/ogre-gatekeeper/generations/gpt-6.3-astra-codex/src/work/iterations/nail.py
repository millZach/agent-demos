exec(open('fit.py').read().split("edit('anatomy'")[0])
edit('anatomy',("""  ball('Toenail',[(x+.54)*s,dd+2.21,697.4-rz*1.49],[r*.64,3.3,rz*.456],'nail','Toes'+ids(s),9,4,orient=[[1,0,0],[0,.82,.572],[0,-.572,.82]],ex=.78)""","""  # Nail follows the bent surface of the toe rather than a floating disc.
  u=A([-1,-.9,-.62,0,.62,.9,1])[None,:]
  vv=A([.0,.06,.27,.59,.9,1])[:,None]
  xx=.68*u*(1-.18*(2*vv-1)**4)
  yy=.24+.68*vv-.091*u*u
  norm=sqrt(abs(xx)**(2/.84)+abs(yy)**(2/.78))
  dep=np.interp(norm,[0,.32,.69,.92,1,1.15],[0,0,.052,.16,.3,.38])
  b=sm((1-abs(u))/.15)*sm(vv/.071)*sm((1-vv)/.13)
  lift=b*1.67-.45
  p=stack(s*(x+xx*r+.14*(129-x)*dep),dd+dep*46-lift,697.45-rz*(1+yy)-1.4*dep-lift*.53)
  add('Toenail',p,'claw','Toes'+ids(s),wrap=False,rev=s>0,density=2.1)"""))
edit('paint',(""" elif m in ('areola','nipple','wart','nail','cord','dark'):""",""" elif m=='claw':
  border=np.minimum(np.minimum(u,1-u),np.minimum(v,1-v))
  al=grain([194,154,120])+broad(3.3*sin(u*51+1.5*big)-50*G(border/.056)-21*G((v-.916)/.05)+21*G((v-.14)/.085))
  height=al.mean(-1)*.54
  rough-=.13
 elif m in ('areola','nipple','wart','nail','cord','dark'):"""))
edit('kit',("""  add('Keeper',p,'keeper',b,wrap=False,loop=True,cap=False,density=1.2)""","""  add('Keeper',p,'keeper',b,wrap=False,loop=True,cap=False,density=1.2)
  for edge in [0,-1]:
   # flash the cut ends so there is no daylight through a keeper
   q=p[:,edge]
   k=q.mean(0)
   add('Keeper edge',np.stack([q,k+.02*(q-k)]),'hide',b,cap=[-1],rev=edge==0,density=.96)"""),
 ('rr=A([(.05,1),(.38,.93),(.65,.64),(.76,.41),(.79,.06),(.84,.32),(.94,.34),(.99,.12),(1,-.45),(.86,-.85)])','rr=A([(.05,1),(.38,.93),(.65,.64),(.76,.41),(.79,.06),(.84,.32),(.94,.34),(.99,.12),(1,-.45),(.86,-.85)])'),
 ('  stud(c+[x*cos(angle)-d*sin(angle),d*cos(angle)+x*sin(angle),-.89*z*cos(a)],r*.091,b)','  stud(c+[x*cos(angle)-d*sin(angle),d*cos(angle)+x*sin(angle),-.89*z*cos(a)],r*.109,b)'),
 ('n=88','n=82'),
 ('t=sample(2*pi,20)[None,:]-pi','t=sample(2*pi,20)[None,:]-pi'))
