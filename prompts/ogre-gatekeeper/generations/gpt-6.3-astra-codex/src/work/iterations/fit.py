def edit(f,*changes):
 t=open(f+'.py').read()
 for a,b in changes:
  assert a in t,a
  t=t.replace(a,b)
 open(f+'.py','w').write(t)
edit('anatomy',(' return stack(xx*s,depth,h2)',''' if s==1:
  # Cut back concealed flesh under the hammered plates
  m=sm((213-h)/64)*sm((xx-90)/68)
  xx-=23*m
  depth-=m*(depth-13)*.21
  h2+=m*11
 return stack(xx*s,depth,h2)'''),
 ('x=s*(74 if s>0 else 69)','x=s*(82 if s>0 else 69)'))
edit('kit',('123+6*c+lift','120+7*c+lift+6*sm(c)**3'),('1.1*offset*sm(c)*.47','offset*sm(c)*.31'),('7,-138,365','7,-140,365'),('(raised+2+8*sm((144-h)/60))','(raised+3+6*sm((144-h)/60)-17*sm((106-h)/41)-8*sm((h-312)/30))'),
 ('y-=2*G((h-214)/12)+3*G((h-177)/23)','y-=2*G((h-214)/12)+1*G((h-177)/23)'),
 ('np.linspace(64,347 if front else 335,38)','np.linspace(69,343 if front else 326,49)'),
 ('(303,21),(321,26),(341,20),(358,23)','(303,27),(321,31),(341,28),(358,24)'),
 ('t=sample(2*pi,16)[None,:]-pi','''t=sample(2*pi,16)[None,:]-pi
  add('Bracer lining',armpos(t,np.linspace(278,364,8)[:,None],s,2.9),'hide',b,rev=s<0)'''),
 ('path=np.vstack','path=np.vstack'),
 ('return stack(*out)','''p=stack(*out)
  p[...,0]+=sm(s)*15*sm((1-t)*4)*sm(t*5)
  p[...,1]+=9*(t-.38)*2
  p[...,2]-=8*sin(pi*t)*sin(pi*s)
  return p'''),
 ('out[...,2]+=(v-lo)*86','out[...,2]+=(v-lo)*59'),('out[...,0]-=(v-lo)*7','out[...,0]-=(v-lo)*14'))
