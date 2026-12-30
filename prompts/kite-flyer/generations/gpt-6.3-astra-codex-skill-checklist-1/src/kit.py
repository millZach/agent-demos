G=Part('07   Cargo • belt')
R=Part('08   Kite reel')
# Sewn pockets: a bevelled box follows the thigh. The separate flap has a turned hem and press stud.
def pocket_maps(prefix,main,lit,mid,shade,edge):
 a=Art(prefix,302,416,main,[0,0,100,100]).bg(shade,(.22,mid),(.40,main),(.84,main),mid)
 a.path('M0 0 L100 0 100 32 90 36 48 42 3 37 0 35Z',shade)
 a.path('M0 12 L8 22 8 85 13 92 32 92 41 94 93 91 98 81 100 23 102 99 0 100Z',mid)
 a.path('M0 0 L6 17 6 76 5 89 11 99 0 96Z M8 95 L23 93 91 92 100 78 100 99 4 100Z',shade)
 a.line('M8 38 L9 83 13 91 M14 90 L84 89 94 85 95 36',lit,.97)
 a.line('M4 35 L4 81 8 93 M2 98 L92 98 98 92 99 30',edge,1.36)
 f=Art(prefix+' flap',312,148,main,[0,0,100,40]).bg(mid,(.16,lit),(.21,main),(.78,main),shade)
 f.line('M5 6 L95 6 M5 9 L6 32 49 35 93 32 95 7',lit,1.48)
 f.line('M1 6 L3 36 49 39 98 36 99 3',edge,1.41)
pocket_maps('cargo','efddc5','fff1d6','dbc3a6','af957b','725846')
pocket_maps('ochre','af905b','dcb478','947445','6d522e','3f2b1f')
def pocket(name,position,w,height,depth,s):
 # wall loops run across full width of the curved pouch
 for flap in [False,True]:
  rows=[]
  if not flap:profile=[(.035,.82,.1),(.067,.976,.79),(.17,1,1),(.39,1,1),(.829,1,1),(.936,.942,.938),(.99,.802,.55)]
  else:profile=[(-.013,.89,.0),(-.014,.959,.42),(.02,1,.95),(.1,1.01,1.14),(.272,1.027,1.29),(.313,.96,1.26),(.327,.89,1.11)]
  for j,(t,r,d) in enumerate(profile):
   row=[]
   for u,h in [(-1,.22),(-.97,.84),(-.85,1),(-.45,1),(0,1),(.45,1),(.85,1),(.97,.84),(1,.22),(.94,-.18),(.39,-.23),(-.39,-.23),(-.94,-.18)]:
    z=t+(.069*(1-abs(u)) if flap and t>.25 else 0)
    if flap:offset=depth*(d+.37*(h-1))
    else:offset=depth*d*h
    q=position(u*r,z*height,offset)
    row.append(G.v(q,w(q) if callable(w) else w,.49))
   rows.append(row)
  # position u increases towards back, cross product with inward depth is +vertical in model coordinates
  for j in range(len(rows)-1):
   for i in range(13):
    n=(i+1)%13
    uv=[]
    for k,l in [(i,j),(i,j+1),(i+1,j+1),(i+1,j)]:
     uv.append(([0,.04,.08,.275,.5,.725,.92,.96,1,.96,.65,.35,.04,0][k],[0,.09,.19,.41,.85,.94,1][l]))
    tex=name+(' flap' if flap else '') if i<8 else ('bda284' if name=='cargo' else ('aa8651' if i<11 else '8f6a3b'))
    G.face([rows[j][i],rows[j+1][i],rows[j+1][n],rows[j][n]],tex,uv,s<0)
  for j in [0,-1]:G.face(rows[j],('ae957b' if name=='cargo' else '705132'),flip=(j<0)^(s<0))
 p=position(0,.294*height,depth*1.32)
 q=p-position(0,.294*height,depth*.9);q.normalize()
 wt=w(p) if callable(w) else w
 tube(G,[p-q*1.05,p+q*.42,p+q*1.24],[3.32,3.22,2.08],wt,'574538' if name=='cargo' else '422e1a',n=9,ol=.31,caps=(False,'c2955b' if name=='ochre' else 'd2b992'))
@both
def legbag(s,sf):
 def pos(u,h,dep):
  z=393+h-2.9*abs(u)
  x=40.3+(z-393)*.20
  y=-5.8-(z-393)*.041
  rx=36.1-(z-393)*.022;ry=41.1-(z-393)*.021
  # rounded pocket with side gusset
  a=radians(67+u*39)
  return V((s*(x+(rx+dep-.4)*sin(a)),y-(ry+dep)*cos(a),z))
 pocket('cargo',pos,lambda p:seq(p.z,[(476,'thigh'+sf),(511,blend('thigh'+sf,'shin'+sf,.48))]),84,11.6,s)
# Belt with an overlapping tongue and keeper loops
belt=Art('saddle',964,128,'684132',[-180,283,180,308]).bg('241518',(.13,'49291f'),(.24,'835038'),(.32,'633e2d'),(.81,'623825'),'41221e')
belt.line([-180,288,180,288],'40221b',.72);belt.line([-180,304,180,304],'341b14',.86)
belt.line([-180,302,180,302],'88553c',.42)
for a in range(-173,180,16):belt.ell(a,295.5,1.56,1.13,'351d17','875337',.42)
belt.line([-120,286,-120,306],'2f1b18',1.25)
loft(G,[(285,49,36,0,-4),(286.2,53,40,0,-4),(289,54,41,0,-4),(303,56.5,42.5,0,-4),(306.7,55.5,41,0,-4)],32,'pelvis',belt.name,.71,p=.88,caps=(False,False))
def beltpt(a,z,d=0):
 return V(((53.7+.145*(z-286)+d)*sp(sin(a),.88),-4-(40+.156*(z-285)+d)*sp(cos(a),.88),z))
def keeper(deg,width,col,mat='pelvis',h=308):
 pts=[]
 a=radians(deg)
 for z,d in [(284,-1),(284.4,1.3),(288,2.4),(304,2.3),(h,.7),(h,-1.8)]:
  row=[]
  for t,u in [(-1,-2),(-.84,1),(.84,1),(1,-2)]:
   row.append(G.v(beltpt(a+t*width/107,z,d+u),mat,.52))
  pts.append(row)
 G.patch(pts,col,loop=True)
 G.face(pts[0],col);G.face(pts[-1],col,flip=True)
for d in [-144,-88,-56,-31,31,57,100,145]:
 keeper(d,6 if abs(d)<40 else 7,'ccac78' if abs(d)<40 else '936440')
# square nickel frame
nickel=Art('steel',80,96,'b2a79b').bg('635655',(.22,'ded2ba'),(.4,'b5a89d'),(.76,'aca397'),'584744')
bpts=[(x,-48,296+z) for x,z in [(-10,-9),(10,-9),(11.5,-7.6),(11.5,8),(10,9),(-10,9),(-11.5,8),(-11.5,-7.6)]]
tube(G,bpts,1.95,'pelvis','a99f98',6,.53,axis=(0,-1,0),loop=True)
tube(G,[(-12,-49,296),(-3,-49,296),(-1,-48.2,296)],[1.5,1.48,.92],'pelvis','b1a7a0',6,.34)
tube(G,[(-10,-49,287),(9,-49,287)],.84,'pelvis','e7daca',5)
# Left satchel and reed strap, separate for animation.
sat=bone('pouch.L',(47,-34,292),(62,-35,358),'pelvis')
def kitpos(u,h,d):
 a=radians(57+19*u)
 t=clamp(h/61)
 return V(((58+14*t+.49*d)*sin(a)+.829*d-2.75*u*u,-5-(42+8*t)*cos(a)-.62*d-2.1*u*u,301+h-2.3*u))
pocket('ochre',kitpos,sat,60,14.1,1)
keeper(53,12,'967041','pelvis',316)
# Reel and wooden winder. A layered endgrain texture and the parallel turns of waxed line.
cord=Art('cord',816,478,'e2d2b8',[0,0,360,100]).bg('987e67',(.12,'dbc5ac'),(.24,'e8d9c5'),(.65,'efdfc6'),(.92,'d6bfa8'),'927963')
for i in range(48):
 t=i*2.16;k=sin(i*123.65)
 cord.line(f'M0 {t} C92 {t+4*k} 230 {t-6*k} 360 {t+.8}','b79c80' if i%3==1 else 'd2b99f',.46)
 cord.line(f'M0 {t+.64} C92 {t+4*k+.64} 230 {t-6*k+.64} 360 {t+1.4}','fff6e7',.48)
wood=Art('spool',374,256,'784329',[0,0,360,100]).bg('462318',(.14,'a36137'),(.28,'a2623d'),(.52,'77412b'),(.86,'8f4d2c'),'462319')
for i in [14,51,68,109,197,260,301]:
 wood.path([i,0,i+4,21,i-2,66,i+2,92,i-1,100,i-3,77,i+1,19],'64311f')
facewood=Art('cherry',432,432,'84462b',[-1,-1,1,1]).bg('81482d','7b442d','683723')
for i in range(11):
 x=.19*i-.94
 facewood.line(f'M{x} -1 C{x+.24} -.3 {x-.25} .36 {x+.04} 1','82432a',.012)
facewood.ell(.04,.02,.89,.904,None,'63301c',.014)
facewood.ell(0,0,.99,.99,None,'4f291c',.06)
facewood.ell(.0,.0,.18,.18,'63321d','432016',.023)
facewood.ell(.0,.0,.123,.133,'94532f')
facewood.ell(.19,-.56,.05,.036,'5d2d1e');facewood.ell(-.16,.57,.029,.034,'613121')
ax=V((-.961,.255,-.114)).normalized()
hub=V((-78.65,-40.8,331))
dr=V((0,0,1));dr=(dr-ax*ax.dot(dr)).normalized();tan=ax.cross(dr)
reel=bone('reel.R',(-46,-37,293),hub,'pelvis')
wheel=bone('spindle.R',hub-ax*20,hub+ax*20,reel)
def wheelpart(stations,tex,ed=False,n=24):
 rs=[]
 for h,r in stations:
  row=[]
  for i in range(n):
   a=pi*2*i/n;p=hub+ax*h+(dr*cos(a)+tan*sin(a))*r
   row.append(R.v(p,wheel,.54 if ed else .27))
  rs.append(row)
 R.patch(rs,tex,loop=True)
 if ed:
  for j in [0,-1]:
   R.face(rs[j],facewood.name,[(.5+.499*cos(i*pi*2/n),.5+.499*sin(i*pi*2/n)) for i in range(n)],j<0)
wheelpart([(-14,26),(-13,27),(2,27.6),(13,27.1),(14,26)],'cord',False)
for s in [-1,1]:
 d=16.45*s;wheelpart([(d-3.0,31.6),(d-2,34),(d+2,34),(d+3.3,31.6)],'spool',True)
pin=hub+ax*8-tan*31.3
tube(R,[pin+ax*d for d in [-3,0,2,18,20,21]],[3.5,4,5.8,5.7,5,3.5],wheel,'spool',10,.41,caps=(True,'663521'))
tube(R,[hub+ax*20,hub+ax*22],[4.8,3.4],wheel,'69351f',9,.37,caps=(False,'aa714b'))
# bent hanger fitted to the belt
tube(R,[(-41,-31,290),(-44,-36,287),(-46,-39,288),(-49,-40,290),(-52,-41,293),(-54,-42,298),(-57,-44,305),(-62,-46,311)],[4.0,4.2,4.3,4.3,4.2,4.15,4,4],reel,'spool',8,.48,axis=(1,0,0),ratio=1.22)
keeper(-51,12,'755032','pelvis',312)
# Fold the canvas under the inner rim, tucked directly against the hanging spool.
for pt in P.pts:
 if pt.x<-40:
  v=pt-hub;depth=v.dot(ax)
  dist=(v-ax*depth).length
  pt.x+=max(0,depth+20.74)*smooth((56-dist)/19)
read('boots')
