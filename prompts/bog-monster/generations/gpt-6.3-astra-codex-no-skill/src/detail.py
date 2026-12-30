# relax the tip toward the creature's right and tuck it down slightly
def bend(p):
 x,y,h=p
 r=sat((y-824)/194)
 t=sat((y-865)/153)
 return V(x-64*r**2.7,y-9*t**2,h+18*t*t)
for key,(p,q,par) in bones.copy().items():
 if key.startswith('Tail.'):bones[key]=(bend(p),bend(q),par)
for g in shapes:
 if g['mat']=='tail' or g['name'].startswith('Keel'):
  g['p']=np.array([[bend(p) for p in row] for row in g['p']])
 if g['mat']=='horn':
  p=g['p']
  r=np.linspace(0,1,len(p))[:,None]
  p[:,:,2]+=r**4*5.7
  p[:,:,0]*=1-.025*r
# Folded neck tendons and raised, striated lips around the shoulder
for s in [-1,1]:
 S=side(s)
 def trapezius(p):
  return weights(abs(p[0]),'Chest',(45,84,'Clavicle'+S),(85,126,'UpperArm'+S))
 def collar(rows,w,thick=1):
  return loft('Lichen'+S,'moss',[(s*x,y,h,r*thick) for x,y,h,r in rows],w,6,axis=Y,twist=1,focus=1.12)
 for i in range(3):
  collar([(60+i*2,623+i*7,111,3.4),(68+i*3,622+i*5,108,4.6),
    (74+i*5,615+i*5,111+i,5.7),(80+i*5,603+i*3,120+i,4.8),
    (84+i*6,596+i*2,130+i,6),(86+i*6,591+i,142+i,5.3),
    (88+i*6,588+i,150+i*2,2.9),(88+i*5,585+i,167+i,.49)],trapezius,1.08-i*.08)
 for j in range(2):
  collar([(75,668+j*10,111,4),(79,679+j*6,109,5.7),(89+j*6,692+j*6,121,6.6),
    (96+j*6,705+j*5,135,5.7),(98+j*5,713+j*4,154,4.2),(98+j*5,716+j*4,167,1)],trapezius)
