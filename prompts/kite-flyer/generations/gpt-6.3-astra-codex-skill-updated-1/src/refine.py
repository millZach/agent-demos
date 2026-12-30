p='outfit.py';s=open(p).read()
s=s.replace(" def point(u,v,p):return O+scale*(U*u+V*v+D*(p-(u/w)**2*(2.2 if bag else 6)))",""" def point(u,v,p):
  if bag:
   a=radians(74+u*1.49)
   return A([(67+.14*v+p)*sin(a),-4-(48+p)*cos(a),330+v+u*.11])
  k=np.sign(O[0]);a=radians(82+u*1.82)
  return A([k*(49.8+.221*v+(35+p)*sin(a)),-3.4-.021*v-(39+p)*cos(a),432+v-4.8*sin(a)])""")
s=s.replace('w,h,r,d=(20,29,7,20) if bag else (27,39,6,11)','w,h,r,d=(20,29,6,20) if bag else (27,39,6,12)')
s=s.replace("grid(arr,b,lambda i,j:([shadow,c2,c3][j] if i in [4,5,6,7,8,9] else [c3,c2,light if i in [0,1,2,11,12] else c][j]),.67,True,(c3,c),flip)","""# both broad faces bend round the leg
  grid(arr,b,lambda i,j:([shadow,c2,c3][j] if i in [4,5,6,7,8,9] else [c3,c2,light if i in [0,1,2,11,12] else c][j]),.81,True,(c3,False),flip)
  def cover(u):
   fr=u/width
   x=min(1,(abs(u)/width))
   ofs=max(0,abs(u)-width+k)
   z=.66*ofs**2/k
   peak=(4 if flap else 1)*(1-x)
   return [point(.93*u,y+.93*h0,start+thick) for h0 in [-height+z,0,height-z+peak]]
  # ring front has known corners. split top and lower edges into a shallow curve
  strip=[]
  for u in [-width,-width+.32*k,-width+k,-width*.48,0,width*.48,width-k,width-.32*k,width]:
   row=cover(u)
   if abs(u)==width:row[0]=point(.93*u,y-.93*(height-k),start+thick);row[-1]=point(.93*u,y+.93*(height-k),start+thick)
   if abs(abs(u)-width+.32*k)<.001:row[0]=point(.93*u,y-.93*(height-.32*k),start+thick);row[-1]=point(.93*u,y+.93*(height-.32*k),start+thick)
   strip.append(row)
  grid(strip,b,c,0,False,flip=not flip)
  # close the small arcs under the raised front and bottom edge
  for j,ids in [(0,[11,12,0,1,2,3]),(-1,[10,9,8,7,6,5,4])]:
   outer=[p[j] for p in strip]
   # short sections across main curve
   rings=[(2,4,6)] if j==0 else [(2,3,4),(4,5,6)]
   for x,m,r0 in rings:
    vs=outer[x:r0+1]
    geo(vs,[list(range(len(vs)))],c2,b,0,flip^(j==0))
   edgepath=outer
   tube(edgepath,.56 if flap else .49,b,shadow if flap else stitch,n=4)
  pp=[point(u*.94,y+v*.94,start+thick-.27) for u,v in ed]
  for part in (pp[1:7],pp[8:]+pp[:1]):tube(part,.51,b,shadow,n=4)""")
s=s.replace('base=point(0,y-3,d+5)','base=point(-10 if bag else -4,y-4,d+5)').replace('u*.88','u*.86')
s=s.replace('[(41,-29,297),(45,-33,296),(51,-41,303),(57,-43,318)],5.2,b','[(41,-29,297),(45,-33,294),(53,-37,303),(59,-37,318)],5.2,lambda x,y,v:weight(b,"Pouch",(v-292)/17)')
s=s.replace('[-74,-53,330]','[-84,-41,330]').replace('[.921,-.37,.148]','[.924,-.35,.148]').replace('17*sign+k','15*sign+k').replace('at(20*sign),at(21*sign),at(21.7*sign)','at(18*sign),at(19*sign),at(19.7*sign)').replace('at(20.32*sign','at(18.34*sign')
s=s.replace('(-56,-49,300),(-62,-55,325)],5.4,\'Pelvis\'','(-60,-44,300),(-74,-47,326)],6.3,lambda x,y,v:weight("Pelvis","Spool",(v-294)/16)').replace('q=at(-19,26,-1)','q=at(-15,26,-1)').replace('[-15,-14,-11,0,11,14,15]','[-13,-12,-10,0,10,12,13]')
s=s.replace('levels=[663,675,686,696,704,710.3,714]','levels=[661,673,685,696,705,713]').replace('shoept(714,-12,1),shoept(714,0,3.2),shoept(714,12,1)','shoept(713,-12,1),shoept(713,0,3.2),shoept(713,12,1)')
s=s.replace('(.978)','(.978)').replace('(0,-82),(14,-81),(22,-76),(26,-67)','(0,-82),(14,-80),(22,-75),(26,-66)')
s=s.replace('(.57 if j<=2 else 1.)','(.46 if j<=2 else 1.)')
s=s.replace('x*s-48','x*s-48')
s=s.replace('for v in [655]','for v in [655]')
# smooth satchel and cargo perimeter
s=s.replace('P(\'b09a81\',(54,148),(70,186),(60,210),(76,191),(122,199),(149,219),(137,149))',"P('b49b81',(62,143),(64,186),(68,198),(78,192),(119,198),(132,191),(128,149))")
s=s.replace("P('ac957e',(126,137),(155,191),(136,176),(129,182))","P('b29b81',(117,141),(142,184),(129,179),(126,182))")
s=s.replace("P('a9947e',(5,252),(32,275),(49,286),(38,303),(29,302),(20,290))","P('a9947e',(4,252),(24,273),(43,286),(32,301),(25,298),(20,289))")
s=s.replace("P('a28b72',(96,317),(111,302),(123,300),(130,306),(117,319),(110,322))","P('a28b72',(96,317),(111,302),(121,300),(128,306),(117,319),(110,322))")
s=s.replace("P('aa947c',(156,322),(160,309),(169,321),(185,330),(188,336),(152,335))","P('aa947c',(145,302),(149,304),(159,314),(178,328),(169,331),(147,318))")
s=s.replace("P('a5907a',(84,262),(81,286),(65,315),(56,318),(50,314),(59,297))","P('a5907a',(82,261),(81,289),(73,307),(63,315),(56,312),(63,294))")
open(p,'w').write(s)
