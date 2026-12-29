exec(open('fit.py').read().split("edit('anatomy'")[0])
edit('kit',("shield(A([-110,-65,530])","shield(A([-110,-66,531])"),
 ('x,dx=sashpath(h,front)','x,dx=sashpath(h,front)'),
 ('if front:y-=2*','if not front:y+=4.5*G((h-181)/35)+3*G((h-90)/19)\n if front:y-=2*'),
 ('return stack(s*width,-c*depth','return stack(s*width,-c*depth'),
 ('h=mix(beltpos(t)[...,2]-7,end,f)','h=mix(beltpos(t)[...,2]-7,end,f)-41*G((t+.755)/.29)*f**2'),
 ('end[0,4]-=25;end[0,-3]-=22','''end[0,4]-=25;end[0,-3]-=22
  if i==14:end-=21
  if i==15:end-=25'''),
 ('c=A([-114,-126,0])','''c=A([-114,-126,0])
 tube('Lamp hanger',[[-108,-88,341],[-110,-97,342],[-112,-110,349],[-112,-114,358],[-111,-110,364],[-110,-102,365],[-109,-94,359],[-108,-88,348]],np.tile([5,8],(8,1)),'hide','Pelvis',8,axis=(0,1,.21),loop=True)'''),
 ("ring('Jailer ring'","""tube('Key hanger',[[116,-82,338],[116,-97,339],[117,-110,344],[117,-114,353],[116,-110,360],[116,-98,360],[116,-91,354],[116,-84,349]],np.tile([6,9],(8,1)),'hide','Pelvis',8,axis=(0,1,.21),loop=True)
 ring('Jailer ring'"""),
 ('p[...,0]+=sm(s)*15','p[...,0]+=sm(s)*10'),('p[...,2]-=8*sin(pi*t)*sin(pi*s)','p[...,2]-=3*sin(pi*t)*sin(pi*s)'),
 ('139+lift','139+lift'),('n=7):','n=6):'),('n,4 if r>4 else 3','n,3 if r>3 else 2'),
 ('(0,1,0),loop=True,tilt','(0,1,0),loop=True,tilt'))
