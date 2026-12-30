J=Part('03   Flight jacket')
T=Part('04   Jersey')
def spine(z):return seq(z,[(172,'chest'),(242,'spine'),(255,'spine'),(301,'pelvis')])
def torso(p,i,j):return spine(p[2])
org='db6d35';org2='9a421d';org3='7a3016';seam='7d3419'
shirt=Art('jersey',540,520,'423c42',[-180,125,180,300]).bg('363039','4a4347','433d43','393239')
shirt.path('M-38 125 L40 125 20 139 0 145 -23 139Z','2c252d')
shirt.path('M-12 173 C8 201 4 206 22 225 L5 200Z M41 208 C36 244 -19 262 -27 270 C15 253 32 239 41 208Z M-63 250 L-16 265 3 274 -10 273Z','2e272e')
shirt.path('M-81 261 L-25 254 -23 270 -41 275 -66 268 -77 273 -107 269 -154 258Z M15 263 L29 265 62 255 124 268 64 273 55 270 17 276Z','28212a')
shirt.path('M-116 281 L-60 278 -75 287 -38 279 -20 283 -2 277 36 283 59 277 85 281 94 274 130 280 180 271 180 300 -180 300 -180 273Z','231d25')
shirt.path('M-42 277 L-25 282 -54 280 -70 286Z M56 278 L38 286 52 284 74 284Z M-5 284 L15 280 27 284Z','574d53')
shirt.path('M-180 157 L-174 184 -174 217 -178 194Z M174 220 L158 204 169 226Z','332e36')
jerseyrows=[(124,24,26,0,-5),(125,25,27,0,-5),(131,31,33,0,-5),(135,37,39,0,-6),(148,48,43,0,-6),(165,54.5,45,0,-7),(190,54.5,45,0,-7),(218,49,42,0,-6),(249,48,38,0,-5),(268,49,35,0,-4),(273,48,35,0,-4),(278,51,37,0,-4),(282,52,37,0,-4),(286,47,34,0,-4),(299,46,32,0,-4)]
def shtransform(p,a,j):
 if j<4:p.z+=max(0,cos(a))**1.8*[12.3,12.9,11.8,10][j]
 return p
shirt.path('M-55 125 L55 125 60 130 C36 137 12 138 0 138 C-32 138 -45 135 -55 130Z','2b242d')
shirt.path('M-66 125 C-27 129 33 129 66 125 L62 129 C27 134 -27 134 -64 129Z','51494f')
shirt.line('M-57 131 C-31 135 30 135 57 131','211921',1.0)
shirt.path('M-24 137 L-15 163 -11 188 -24 166Z M24 137 L20 162 14 171 24 157Z','2a202a')
loft(T,jerseyrows,20,torso,shirt.name,lambda p,i,j: .5 if (j>7 or j<2) else 0,caps=(False,False),transform=shtransform,uv=lambda i,j:shirt.uv(i/20*360-180,[125,126,134,139][j] if j<4 else jerseyrows[j][0]))
collaredge=Art('collaredge',100,92,'3a343b').bg('292229',(.18,'2b242c'),(.21,'4c454b'),(.88,'3c363d'),(.9,'221b21'))
##loft(T,[(122,21.2,24,0,-5),(124,23,26,0,-5),(130,29,30,0,-5),(132,29,29,0,-5)],24,'chest',collaredge.name,.34,caps=(False,False),transform=lambda p,a,j:p+V((0,0,6.5*max(0,cos(a))**2)))
# Jacket panel. First and last columns are the opening and the centre back.
jtex=Art('twill',790,718,org,[0,110,200,270]).bg('cb5925',(.32,'df6f35'),(.76,'dc6d33'),'cf5f2b')
jtex.path('M-3 119 L20 114 23 128 27 136 20 128 11 154 11 139Z',org2)
jtex.path('M24 123 L18 133 15 153 13 138Z M23 120 L23 129 30 136 28 130Z M151 113 L154 126 162 142 159 126Z M186 132 L199 138 200 144 198 138Z',org3)
jtex.path('M89 134 L77 168 79 187 93 203 106 201 116 162 113 143 101 150Z',org2)
jtex.path('M93 191 L104 181 113 208 123 222 106 214 102 232 116 258 110 257 100 238 94 220 89 245 92 211Z','8d381a')
jtex.path('M77 231 L87 246 85 220 77 207 62 178 66 200Z M70 171 L74 160 76 147 69 162Z M127 181 L119 199 116 229 126 247 120 213Z M114 189 L129 205 139 193 127 225Z',org3)
jtex.path('M174 224 L185 245 193 253 200 253 194 244 170 212Z',org2)
jtex.path('M140 115 L153 122 188 126 200 130 200 123 165 119Z','a54820')
jtex.path('M35 171 L32 170 29 207Z M54 244 L55 175 58 161 56 195Z','b64d20')
jtex.line('M154 160 C151 185 153 235 155 258','b35128',2).line('M155 160 C152 185 154 235 156 258',seam,.48)
jtex.line([199.9,125,199.9,219],seam,.56)
jtex.path('M200 179 L198.8 154 200 139Z',seam)
jtex.line('M21 117 C35 119 73 133 100 137 L173 114',seam,1.15)
jtex.line('M22 118 C35 120 73 134 100 138 L173 115','ff994e',.7)
for x1,x2 in [(0,100),(100,203)]:
 y1,y2=(160,166) if x1==0 else (166,160)
 jtex.path(f'M{x1} {y1} C{x1+61} {y1} {x2-44} {y2} {x2} {y2} L{x2} {y2+2.8} C{x2-44} {y2+2.8} {x1+61} {y1+2.8} {x1} {y1+2.8}Z','e5793b','7a2b13',.59)
jtex.path('M0 253 C47 252 64 251 100 253 L200 253 200 267 0 267Z','cf6029','#'.replace('#','8a3315'),.48)
jtex.line([0,255.7,200,255.7],'b6481e',.43)
jtex.line([0,265,200,265],'f17f44',.62)
jtex.line([0,266,200,266],'612411',1.2)
jtex.path('M-1 114 L3 114 13 145 11 155 11 270 -1 270Z','da672b','6c2611',.62)
jtex.line('M6 124 L10 145 8 155 8 262 0 262','a73d17',.52)
jtex.line('M0 112 L.8 149 .8 269','632313',1.55)
jtex.line('M2 126 L2 264','f3914b',.63)
# Offset the main fold at the waist
jplain=Art('twill back',jtex.w,jtex.h,org,[0,110,200,270])
jplain.c.save();jplain.c.identity_matrix();jplain.c.set_source_surface(jtex.im);jplain.c.paint();jplain.c.restore()
jplain.path('M165 204 L198 204 200 252 165 252Z',jtex.grad('cb5925',(.32,'df6f35'),(.76,'dc6d33'),'cf5f2b'))
jplain.path('M167 211 C179 230 187 239 200 245 L200 252 186 252 174 231Z','8f3919')
jtex.path('M166 204 L198 204 200 252 166 252Z',jtex.grad('cb5925',(.32,'df6f35'),(.76,'dc6d33'),'cf5f2b'))
jtex.path('M200 245 L194 247 180 252 200 252Z','8f3919')
# z, radius and depth, centre, opening, seam position (outer x, fore/aft)
jp=[(117,30,34,-3,18.5,30,0),(128,54,41,-4,20,54,0),
(136,79,45,-4,20,79,0),(143,78,48,-5,20,77,17),(153,76,51,-7,19,74,26),(167,72,52,-7,19,70,30),(183,69,51,-7,19,66,26.8),(190,65,50,-7,19.5,63,16),(195,63,49,-6,20,62,0),
(218,60,46,-5,20,60,0),(236,58.4,44,-5,20,58.4,0),(252,61,44,-5,20,61,0),(256,61.8,44.8,-5,20.2,61.8,0),(266,62.3,45.6,-5,20.5,62.3,0)]
seams={};centres={};edges={};hems={};tops={}
for s,sf in [(1,'.L'),(-1,'.R')]:
 bone('clavicle'+sf,(s*12,-2,146),(s*73,0,157),'chest')
 bone('upper_arm'+sf,(s*73,0,157),(s*114,1,231),'clavicle'+sf)
 bone('forearm'+sf,(s*114,1,231),(s*151,-5,311),'upper_arm'+sf)
 bone('jacket'+sf,(s*43,-24,230),(s*45,-28,267),'spine')
 def jacketw(p):
  if p.z<203 and abs(p.x)>36:
   cuff=smooth((abs(p.x)-36)/37)*(.82-.34*smooth((p.z-160)/43))
   return blend(spine(p.z),blend('clavicle'+sf,'upper_arm'+sf,.42),cuff)
  if p.z>236 and p.y<4:return blend(spine(p.z),'jacket'+sf,.68*smooth((p.z-236)/31))
  return spine(p.z)
 grids=[];sides=[]
 for isback in [False,True]:
  rows=[]
  for j,(z,rx,ry,cy,x0,xs,dy) in enumerate(jp):
   ids=[];start=0 if isback else math.asin(x0/rx);end=acos(clamp(dy/ry))
   for i,u in enumerate([0,.074,.17,.34,.53,.71,.87,1]):
    a=lerp(start,end,u)
    x=rx*sin(a)+(xs-rx*sin(end))*u**2
    y=cy+(1 if isback else -1)*ry*cos(a)
    zz=z
    if j<3:zz+=max(0,1-u)**2*[15,9,3][j]*(0 if isback else 1)
    if j>9:zz+=.7+u*1.5
    if j==0:zz-=1.2*u
    if j==len(jp)-1:zz-=.9*(1-u)
    p=V((x*s,y,zz))
    if isback and i==0 and j in centres:idx=centres[j]
    elif isback and i==7 and not dy:idx=sides[j]
    else:
     idx=J.v(p,jacketw(p),.52)
     if isback and i==0:centres[j]=idx
    ids.append(idx)
   if not isback:sides.append(ids[-1])
   rows.append(ids)
  def uv(i,j):
   u=[0,.074,.17,.34,.53,.71,.87,1][i]
   x=u*(100-jp[j][6]*.74)
   return jtex.uv(200-x if isback else x,jp[j][0])
  J.patch(rows,jtex.name if s>0 or not isback else jplain.name,uv,flip=(s<0)^isback)
  grids.append(rows)
 ff,bb=grids
 seams[s]=[bb[j][-1] for j in range(2,9)]+[ff[j][-1] for j in range(7,2,-1)]
 edges[s]=[r[0] for r in ff];hems[s]=ff[-1]+bb[-1][-2::-1];tops[s]=ff[0]+bb[0][-2::-1]
 for ids,direction,off in [(edges[s],s<0,(2*s,3,0)),(hems[s],s<0,(0,0,-1.1))]:
  inside=[]
  for i in ids:
   p=J.pts[i];target=p+V(off)
   if not off[0]:target.x*=.94;target.y*=.92
   inside.append(J.v(target,J.W[i],.32))
  J.patch([ids,inside],'6f2f18',flip=direction)
 # shoulder topstitch
 coords=[J.pts[g][0:3] for g in [ff[0][-1],ff[1][-1],ff[2][-1]]]
 tube(J,coords,[.55,1,.9],lambda p,i,j:jacketw(p),'ea7e3e',n=5,ol=.25)
# collar standing proud, lined inside
collar=Art('collar',520,140,org).bg('ea7936',(.06,'ec7b37'),(.083,'8e3717'),(.10,'e27132'),'cb5c29')
collar.line([.019,0,.019,1],'923711',.007)
collar.path('M0 .88 L.098 1 .08 .79 .165 1 1 .918 1 1 0 1Z','b54619')
for s in [1,-1]:
 rows=[]
 for j in range(4):
  row=[]
  for i in range(15):
   u=i/14;a=lerp(.513,pi,u)
   x=[31.3,32.4,31.8,30][j]*sin(a);y=[34,35,33,31][j]*-cos(a)-2.7
   z=[104,106,116,123][j]+[19.6,19.6,15,13][j]*max(0,cos(a))**1.38+max(0,-cos(a))*-2.35
   if j==3:idx=tops[s][i]
   else:idx=J.v((s*x,y,z),'chest',.41)
   row.append(idx)
  rows.append(row)
 J.patch(rows,collar.name,lambda i,j:(i/14,[0,.11,.68,1][j]),flip=s<0)
 inner=[]
 for j,row in enumerate(rows):
  inner.append([J.v((.94*J.pts[i].x,.94*J.pts[i].y,J.pts[i].z+(.7 if not j else 0)),J.W[i]) for i in row])
 J.patch(inner,'823214',flip=s>0,out=False)
 J.patch([rows[0],inner[0]],'d66a30',flip=s>0)
 J.patch([[r[0] for r in rows],[r[0] for r in inner]],'ed813e',flip=s<0)
read('sleeve')
read('pants')
