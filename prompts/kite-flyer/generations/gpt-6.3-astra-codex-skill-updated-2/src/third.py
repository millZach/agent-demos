# fill outsole interiors
p='boots.py';s=open(p).read().replace("  r=G[-1]","""  r=G[0]
  for i in range(len(half)-1):
   f0=[r[i],r[i+1],r[-(i+1)],r[-i]]
   m.f(list(dict.fromkeys(f0)),'151b20',flip=s>0)
  r=G[-1]""")
s=s.replace('736,23,-87.5,23,.68','737,23,-87.5,23,.68')
open(p,'w').write(s)
p='build.py';s=open(p).read().replace("hands.pose(arm,l,'relaxed',.99)","hands.pose(arm,l,'relaxed',.78)").replace("phal.rotation_quaternion=phal.rotation_quaternion@X(6.8-1.1*i+1.9*sin(a*s))","""phal.rotation_quaternion=phal.rotation_quaternion@X((-4,-5.5,-4.7,-2.7)[i]+1.6*sin(a*s))
   base=pb[fing+'1.'+l]
   base.rotation_quaternion=base.rotation_quaternion@Z(s*(6.5,1.8,-.8,-4.55)[i])@X((-5,-1.7,-2,-1)[i])""")
s=s.replace('(.455 if s<0 else .34)-.1*swing**2','(.492 if s<0 else .34)-.094*swing**2+(.06*max(0,-swing) if s<0 else 0)')
s=s.replace('Y(19*s)','Y(23*s)').replace("  if name=='open':","""  if name in ('point','fist'):
   for i,fing in enumerate(('Little','Ring','Middle','Index')):
    if name=='point' and fing=='Index':continue
    pb[fing+'1.'+l].rotation_quaternion.rotate(X((-4,-3.4,-3.7,-4)[i]))
    pb[fing+'2.'+l].rotation_quaternion.rotate(X((-5,-4,-5,-3.4)[i]))
   pb['Thumb2.'+l].rotation_quaternion.rotate(X(-5.5))
   pb['Thumb3.'+l].rotation_quaternion.rotate(X(-4.8))
  if name=='relaxed':
   for i,fing in enumerate(('Little','Ring','Middle','Index')):
    b=pb[fing+'1.'+l];b.rotation_quaternion=b.rotation_quaternion@Z(s*(4,1.8,-.7,-3)[i])@X((-5,-3,-2,-2)[i])
    pb[fing+'2.'+l].rotation_quaternion.rotate(X((-3,-3.5,-2,-2)[i]))
  if name=='open':""")
s=s.replace("choose(Walk)","""for f,n in [(1,'Spread'),(19,'Fist'),(37,'Point'),(55,'Relax')]:
 mk=Hands.pose_markers.new(n);mk.frame=f
for f,n in [(1,'Left contact'),(7,'Pass'),(13,'Right contact'),(19,'Pass'),(25,'Loop')]:
 mk=Walk.pose_markers.new(n);mk.frame=f
choose(Walk)
scene.frame_end=24""")
s=s.replace("  if f==2:","  if f==2:").replace("Y(-side*12)@X(-39)","Y(-side*18)@X(-54)")
open(p,'w').write(s)
# New pocket welt and seat, reduce seam darkness
p='lower.py';s=open(p).read().replace("t.poly(fold,'119 352 91 364 104 370 120 368')","""t.poly('b19d87','120 352 106 359 93 365 100 367 120 367' if s==1 else '120 352 104 360 94 365 105 366 120 367')""").replace("t.poly(fold,'120 367 108 383 101 391 120 372')","t.poly('aa9682','120 367 109 381 101 388 120 371' if s==1 else '120 367 104 382 120 370')").replace("t.poly('aa947d','120 377 112 428 119 404 145 380 160 411 160 376')","t.poly('b7a38f','120 377 113 423 119 404 145 380 160 411 160 376' if s==1 else '120 377 112 409 119 391 145 380 160 398 160 376')").replace("t.line('927960',.62,'120 304 119 364 120 382')","t.line('9c836c',.37,'120 304 120 364 120 382')")
s=s.replace("t.poly(fold,'23 463 46 475 39 481 33 485 29 481 24 475')","t.poly(fold,'28 463 45 475 38 480 29 480 25 476')")
open(p,'w').write(s)
p='gear.py';s=open(p).read().replace('b2915c','ac8d5d').replace('57,-31,301','58,-27,301').replace('radians(54),43,59,21,.197','radians(59),44,59,25,.18').replace('73*s,-16,393','74*s,-12,393').replace('radians(68),53,83,17.5,.20','radians(70),54,83,18.2,.2')
# Side of the rolled lid extends across the gusset, ending at a small rivet
s=s.replace('def pockets():',''' # returns around the rear edge of a single bag
 a1=w*.5
 G=[]
 for j,(z,off0) in enumerate([(.3,.992),(2,1.047),(18,1.06),(21,1.047),(21.4,.997)]):
  row=[]
  for u in [-.87,-.67,-.14,.56,.82]:
   zz=z+(3.2*(1-abs(u)) if j>1 else 0)
   row.append(m.v(p(a1*off0,zz,d*.51*u)))
  G.append(row)
 m.grid(G,lambda i,j:[spec,base,trim,rim][j],.42,flip=s>0)
 for i in (0,-1):m.f([r[i] for r in G],trim,flip=(i==0)^(s>0))
 tube(m,[p(a1*1.059,19.2+3*(1-abs(u)),d*.51*u) for u in [-.84,-.67,-.14,.56,.81]],.42,spec,4,ref=X)
 star=p(a1*1.056,18.4,-d*.08)
 tube(m,[star-X*.32,star+X*.8],[2.7,2.46],rim,8,ref=Z,cap=(None,'5c462c' if small else '836742'))
 tube(m,[star+X*.79,star+X*.96],1.47,'97794b' if small else 'c1ac82',7,ref=Z)
def pockets():''')
s=s.replace("23.7*U+X*12","23.7*U+X*9").replace('h-19*U,h-21*U','h-15.6*U,h-18.4*U')
open(p,'w').write(s)
p='outfit.py';s=open(p).read().replace('rx-1.5*smooth','rx-2.55*smooth').replace('ry-1.6*smooth','ry-2.36*smooth').replace('r-.66','r-1').replace('x-.8*smooth','x-1.3*smooth')
s=s.replace("t.slash('823113',p('97 24 86 35 74 41'),[.1,3.8,0])","t.slash('823113',p('96 24 86 35 76 41'),[.1,3.6,0]) if s==1 else None").replace("t.poly('853416',p('100 52 62 50 84 48 96 46'))","t.poly('853416',p('98 48 69 51 84 48 96 46')) if s==1 else None").replace("t.slash('703013',p('53 56 76 51 97 55'),[0,2.8,4.2])","t.slash('703013',p('59 54 76 50 95 49'),[0,2.4,0])")
s=s.replace("t.slash('7e2c11'",'''t.poly(OR,'50 112 101 112 101 129 93 137 75 140 54 134')
 t.slash('a84721','57 119 75 124 90 117',[0,1.1,0])
 t.slash('7e2c11\'''')
open(p,'w').write(s)
p='hair.py';s=open(p).read().replace('for k in range(-5,6):','for k in [-5,-4,-2,-1,0,2,3,5]:').replace('352,378,373,388,372,394,375,384,370,380,352','347,370,371,374,359,383,370,367,374,377,342').replace('(x*.945,322,y-2,18)','(x*.945,322,y-2,22)').replace('(x*.94,lerp(322,h,.67),y-4,8)','(x*.94,lerp(322,h,.67),y-4,11)').replace('x*1.05 if abs(k)>3 else x+7','x*1.05 if abs(k)>3 else x+(6 if k%2 else -5)').replace('if j==8:zz-=2+2*abs(x)','if j==8:zz-=3.4+3*abs(x)')
# a graceful flick on the profile, starting at the part
s=s.replace(' # curved temple locks',''' lock([(-43,148,-27,6),(-61,127,-33,11),(-83,142,-39,13),(-107,162,-44,10),(-118,172,-47,5),(-126,179,-47,.22)],1,(-.9,-.7,-.17),.77,11,R,.3)
 lock([(59,116,20,13),(86,138,34,18),(110,164,42,14),(135,165,48,7),(145,152,49,.2)],2,(1,-.2,-.4),.86,9,L,.27)
 # curved temple locks''')
s=s.replace("(-42,103,-37,11),(-12,144,-39,15)","(-42,109,-37,9),(-12,144,-39,15)").replace('(-49,153,-31,4)','(-49,140,-30,3)')
open(p,'w').write(s)
