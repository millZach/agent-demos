group='Tool belt'
P='Pelvis'
def hide(c,u):
 t=grain(u)*3.22+noise(u,12)*4.35+noise(u,4)*2.71+ss(1.37,2.42,noise(u,1.52))*13
 return add(c,t)
def belttex(x,y,d,u,v,i,j):
 c=photo(944+41*np.sin(u*23),287+v*14)
 c=lay(c,vec([109,75,54]),.37)
 c=bindings(hide(c,u),np.minimum(v,1-v)*21-1,u*411,.84)
 c=add(c,-12*ga((abs(x)-43),0,5))
 return add(tone(c,.922),-32*ss(.27,.14,np.minimum(v,1-v)))
def beltpt(t,d,dr=0):
 z=298.7+4.0*cos(t)-1.09*sin(t*2.0)+d
 return vec([(68.3+dr+.23*d)*spow(sin(t),.904),-16-(54.8+dr+.214*d)*spow(cos(t),.913),z])
g=vec([[beltpt(t,d,r) for t in np.linspace(-pi,pi,40,endpoint=False)] for d,r in [(-8.4,-5.5),(-9.25,-.7),(-8.52,.25),(-6.9,.52),(5.9,.61),(8.13,.26),(9.13,-.55),(9,-6.1)]])
grid(g,P,None,paint=belttex,size=(627,67),mat='hide')

# returning end of the belt, buckle frame, keeper
def beltpatch(ts,dd,rr,tex):
 rows=vec([[beltpt(t,d,r) for t in ts] for d,r in zip(dd,rr)])
 grid(rows,P,tex,False)
 return rows
flap=beltpatch(np.linspace(-.58,.26,9),[-8.19,-7.65,6.54,8],[1,2.2,2.5,1.75],'leather')
for j in [0,-1]:line(flap[j],.55,P,'welt',4,cap=False)
for t in [.219,.373,.529,.674,-.2,-.34]:
 q=beltpt(t,0,2.57 if t<.26 else .84)
 line([q,q+[.07,-.4,0]],[1.54,1.22],P,'dark',7,cap='base')
for t in [-.66,.836,-2.43,2.47]:
 r=1 if abs(t)>.7 else .72
 keeper=beltpatch(t+np.linspace(-.087,.087,4)*r,[-11.4,-10.2,-8,7.5,10,11.7],[-3.51,1.86,3.42,3.27,1.66,-2.56],'leather')
 for i in [0,-1]:line(keeper[:,i],.6,P,'welt',4,cap=False)
# forged hardware
def buckle():
 c=a(1.53,-76.1,302.7)
 frame=[(-8,-8.8),(-7.36,-10),(-6,-10.56),(6.5,-10.56),(8.1,-9.7),(8.61,-8.2),(8.61,8.3),(7.7,10),(6.1,10.71),(-6.2,10.71),(-7.6,9.91),(-8.15,8.7),(-8,-8.8)]
 line([c+[x,0,d] for x,d in frame],1.42,P,'gold',6,up=(0,1,0),cap=False)
 line([c+[7,0,-.56],c+[5,-1,-.4],c+[0,-1.29,.13],c+[-4,.11,0],c+[-6,2,.01]],[1.45,1.32,1.08,.91,.54],P,'gold',6)
 line([c+[-8,0,-3],c+[-8,0,3]],1.96,P,'antique',7)
buckle()
def tabtex(x,y,d,u,v,i,j):
 c=vec([90,59,43])+np.zeros(x.shape+(3,))
 c=hide(c,u)
 return bindings(c,np.minimum(u,1-u)*24-.99,v*77,.83)
for s in [-1,1]:
 # reinforced ends carrying holsters
 G=[]
 for x,y,d,r in [(44,-55,288,5),(45,-58,289,6),(46,-61,295,6.4),(47,-62,304,6.35),(48,-59,314,6.4),(50,-56,323,7.42),(55,-55,335,9.53),(63,-56,346,12.5),(68,-57,357,14),(71,-56.5,366,11.3)]:
  G.append([(s*(x+h*r),y+h*r*.67-.75*ga(h,0,.82),d-h*1.73) for h in [-1,-.8,0,.8,1]])
 G=vec(G)
 grid(G,P,None,False,flip=s<0,paint=tabtex,size=(63,175),mat='hide')
 for i in [0,-1]:line(G[:,i],.89,P,'leather',4,cap=False)
 rivet(G[5,2],1.91,P)
# hanging caulking mallet
group='Mallet'
M=bone('Mallet',(-73,-60,356),(-92,-51,436),'Pelvis')
def maulpoint(d):
 return a(-71.8-(d-322)*.179,-62+(d-323)*.045,d)
def timber(x,y,d,u,v,i,j):
 c=photo(177+np.sin(u*6.28)*14,310+v*21)
 c=lay(c,vec([161,118,77]),.48)
 c=add(c,grain(u)*4.19+noise(u,8)*4.8+np.sin(135*v+4*np.sin(12*u+5*v))*4.8)
 c=add(c,ga(v,.18,.11)*7+ga(v,.8,.081)*6-11*ga(v,.98,.13))
 c=add(c,-16*ss(.8,.99,v)-8*ss(.15,0,v))
 c=add(c,noise(u,6)*5.77+np.cos(49*v+np.sin(u*24)*3)*2.93)
 return tone(c,.966)
rotm=axisrot([0,1,0],-.148)@axisrot([0,0,1],-.154)
box(maulpoint(322),[24.45,13.15,15.01],M,None,3.1,rotm,paint=timber,size=(265,82),mat='wood')
line([maulpoint(d) for d in [328,336,346,357,374,404,425,434,436]],[9.7,9.5,8.52,7.42,7.01,7.67,8.92,9.16,7.64],M,'ash',9,ratio=.88)
line([maulpoint(304.91),maulpoint(308.99)],[6.5,7.95],M,'wood',9,ratio=.8)
for i in [0,1]:line([maulpoint(435-i*3),maulpoint(435.93-i*3)],[8.61 if i==0 else 9.24,7.91 if i==0 else 9.27],M,'wood',10,ratio=.88,cap=False)
# stout leather loop cradling the handle
loop=[]
for d,w,r in [(349,14,11.8),(350,15.7,13.4),(352,15.9,13.5),(364,16,13.58),(366,15.2,12.75),(366.4,14.1,11.85)]:
 loop.append([maulpoint(d)+a(1.2+w*sin(t),1-r*cos(t),2.5*sin(t)) for t in np.arange(16)*pi/8])
grid(loop,P,None,paint=tabtex,size=(169,63),mat='hide')
for row in [loop[1],loop[-2]]:line([*row,row[0]],.7,P,'welt',4,cap=False)
rivet(loop[3][2],1.62,P)
# leather chisel pouch
group='Chisels and pouch'
U=bone('Pouch',(71,-59,343),(76,-54,397),'Pelvis')
def pouchpoint(x,y,d):
 return a(73+.095*(d-351)+x*.935-y*.354,-60+.354*x+.935*y,d-.061*x)
def pouchtex(x,y,d,u,v,i,j):
 xx=x-74
 col=photo(329+np.clip(xx,-14,12),np.clip(d,352,396))
 col=lay(col,vec([80,51,37]),.37)
 col=bindings(col,np.minimum(v,1-v)*52-2.41,u*106,1.01)
 col=bindings(col,(v-.185)*54,u*104,.94)
 col=add(col,15*ga(np.minimum(v,1-v),.1,.019)*ss(-.5,.1,np.cos(u*285)))
 return tone(hide(col,u),.89)
def pouchloop(w,l,zc):
 return [pouchpoint(x*w,y*l,zc) for x,y in [(-.89,1),(-1,.73),(-1,-.69),(-.91,-.93),(-.71,-1),(-.08,-1.06),(.42,-1.05),(.86,-1),(.99,-.75),(1,.64),(.89,.91),(.49,1)]]
A=vec([pouchloop(w,r,d) for d,w,r in [(350,21.6,11.28),(351,22.7,11.9),(354,22.14,11.2),(359,22.29,11.86),(376,22.97,12.03),(393,22.63,11.23),(398,21.1,10.72),(400,18.75,9.35)]])
grid(A,U,None,cap='base',paint=pouchtex,size=(219,104),mat='hide')
for j in [0,3,6]:line(np.vstack([A[j],A[j,0]]),.84,U,'welt' if j!=3 else 'leather',4,cap=False)
for i in [3,7]:line(A[:,i],1.1,U,'welt',4,cap=False)
grid(np.stack([A[0],vec(pouchloop(20.6,10,355)),vec(pouchloop(20.14,9.8,367))]),U,'dark',cap='base',flip=True)
for k in [0,1]:
 def toolpt(d):return pouchpoint([-8.8,6.8][k]+(d-350)*(.141 if k==0 else .094),1.6-.071*(d-333),d)
 h=315-4*k
 line([toolpt(d) for d in [h+24,351,371]],[3.6,3.44,3.5],U,'iron',8)
 line([toolpt(d) for d in [h+24,h+26,h+30,h+31]],[5,5.3,5.26,4.85],U,'steel',9)
 line([toolpt(d) for d in [h,h+1,h+3,h+7,h+17,h+22,h+25]],[4.99,6.33,7.07,7.12,5.61,5.21,5.27],U,'ash' if k==1 else 'wood',10)
 line([toolpt(h+.11),toolpt(h+2.25)],[6.15,6.89],U,'antique',10)
 line([toolpt(h-1.12),toolpt(h+.55)],[4.52,5.2],U,'steel',9)
for i in [-1,1]:rivet(pouchpoint(i*17,-12.4,354.6),1.41,U,n=7)

