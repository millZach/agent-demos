from gear import *
from metal import *
M.s=1;M.grp='14   /   Notions';M.bone=torso
def ziptex(u,v,p,n):
 x,y,z=np.moveaxis(p,-1,0)
 rgb=tint('211e26','9f9792',smooth(1.52,1.1,abs(x)))
 return paste(rgb,col('423d41'),.83*smooth(.3,.66,sn((z+.36*np.sign(x))*2.33)))
pathzip=[(0,-15.3,156),(0,-17.2,172),(0,-21.7,179),(0,-29.8,189),(0,-38,204),(0,-46.6,224),(0,-49.5,241),(0,-38.4,262),(0,-31.4,280),(0,-33.4,304)]
tube('Zipper',[(*p,2,.93) for p in pathzip],ziptex,6,24,(25,286),axis=(1,0,0),power=.41)
def slider(x,y,z,size=1):
 def P(a,b,c):return (x+a*size,y+b*size,z+c*size)
 blob('Slider',P(0,0,1),(2.1*size,1.5*size,3.1*size),silver,8,4,(23,34),power=.61)
 tube('Pull',[(*P(0,-1,0),1.3*size,.65*size),(*P(0,-2.6,5),1.7*size,.7*size),(*P(0,-3.9,10),2.1*size,.78*size)],silver,6,3,(26,43),axis=(1,0,0),power=.46)
 blob('Hole',P(0,-4.6,8),(.97*size,.32*size,.72*size),'201923',6,3,power=.52)
slider(0,-15.6,158,1.05)
slider(0,-39.3,206,.97)
for s in [1,-1]:
 M.s=s
 button('Collar stud',(24.4,-34.6,170),2.9,.51,silver)
 pipe('Drawcord',[(29,-33,183),(28,-39,189),(27,-42,197),(25.5,-44,201)],1.18,simple('292529'),7,5,tex=(26,51))
 tube('Aglet',[(25.7,-43.7,199,2.0,1.9),(25.4,-44.4,201,2.46,2.04),(24.4,-46.1,207,2.3,2.01),(24.3,-46.3,208,1.91,1.7)],simple('393639',ends=.14),7,4,(35,40),axis=(1,0,0),power=.63)
 M.bone=legwt(s)
 for x in [-22,22]:
  k=pocket(arr(x,-16,476),0,0,0)
  button('Pocket snap',k,3.87,ang+np.sign(x)*.15)
 M.bone=torso
M.s=1
M.bone=armwt(1)
tube('Sleeve zip',[(83.2,-25.9,236,3,1.3),(86,-27.4,246,3.3,1.51),(93,-26.9,261,3.3,1.4),(99,-25.4,275,3.1,1.42)],simple('292a34',.54),8,6,(37,83),axis=(1,0,0),power=.37)
pipe('Teeth',[(83,-27.2,236),(86,-29.0,246),(93,-28.5,261),(99,-27,274)],.58,'857568',5,5)
button('Stud',(84.6,-28.9,241),2.55,.2,bronze)
pipe('Tab',[(85,-29.8,241),(87,-30.6,247),(88.5,-30.7,250)],1.85,simple('333239'),6,3,tex=(19,33))
M.bone='Braid.04'
button('Braid snap',(45,-63,251),2.4,.0,bronze)
# leather tabs, brass buckles and keeper rings
M.grp='08   /   Crossbody'
M.bone='Bag'
def C(x,y,z):return bag(arr(x,y,z),0,0,0)
def ring(o,across,down,thick,clr=bronze):
 # rounded rectangle in a local basis
 pts=[]
 for a,b in [(-1,.61),(-1,-.61),(-.92,-.94),(-.68,-1),(.7,-1),(.94,-.91),(1,-.65),(1,.66),(.92,.92),(.65,1),(-.65,1),(-.94,.93),(-1,.61)]:
  pts.append(V(o)+V(across)*a+V(down)*b)
 pipe('Buckle',pts,thick,clr,5,13,tex=(20,83),axis=np.cross(across,down),caps=False)
tube('Closure',[(*C(0,-28,384),5.7,2),(*C(0,-31,396),6,2.5),(*C(0,-29,405),5.3,2),(*C(0,-28,418),5.4,1.9),(*C(0,-27,422),3,1.55)],simple('623a24'),8,7,(55,84),axis=(cos(alpha),sin(alpha),0),power=.63)
ring(C(0,-34,399),(cos(alpha)*5.15,sin(alpha)*5.15,0),(-1.85,0,7.5),1.6,metal)
button('Closure stud',C(0,-34.6,390),2.84,alpha,metal)
pipe('Tongue',[C(0,-35.2,396),C(0,-35.9,402)],1.26,metal,6,2,tex=(21,17))
for s in [-1,1]:
 x=-61;y=s*33-2
 tube('Strap tab',[(x,y,358,6.8,2.2),(x-1.8,y+s*3,367,7.3,2.4),(x-4,y+s*4,381,7.4,2.7),(x-5,y+s*4,386,5.5,2)],simple('774933',ends=.11),8,5,(46,57),axis=(1,0,0),power=.49)
 button('Rivet',(x-4,y+s*6.3,378),2.55,pi if s==1 else 0,metal)
 ring((x+3,y,357),(8.4,0,2.9),(-2.0,s*3.2,6),1.26)
M.bone=torso
ring((-31,-39.4,301),(7.44,0,3.73),(-2.21,1.8,4.5),1.19)
ring((10,-58.4,236),(7.7,0,4.1),(-1.3,0,2.41),.69)
ring((-28,45.7,300),(7.2,0,4.12),(-2,-2.2,4.4),1.12)
