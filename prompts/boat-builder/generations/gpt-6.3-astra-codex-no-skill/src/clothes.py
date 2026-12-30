group='Shirt'
def spow(x,p):return np.sign(x)*np.abs(x)**p
def pad(T,x):return np.maximum(T,x)
def cloth(c,u,amp=1):
 n=noise(u,1)
 twill=(np.cos(np.arange(u.shape[1])[None,:]*2.33+np.arange(u.shape[0])[:,None]*1.72+n*.35))
 return add(c,amp*(2.87*n+2.5*noise(u,2.45)+1.68*noise(u,6)+2.5*noise(u,11.3)+2.19*twill))
def bindings(c,p,q,w=2,fade=1):
 # hand-stitched hems in unrolled cloth, with shadow along each rolled edge
 dist=abs(p)
 stitch=ss(-.64,-.31,np.sin(q*2.4))*.85+.15
 return add(c,fade*(-16*ga(dist,0,.59*w)+12*ga(dist,.74*w,.39*w)+29*ga(dist,1.3*w,.32*w)*stitch))
def redsample(x,d,s):
 return photo(np.clip(1548+s*(188+((x+21)*1.3+13*np.sin(d*.22))%45),1260,1809),np.clip(509+((d-146)*2.74+6*np.cos(x*.22))%139,500,654))
def shirttex(x,y,d,u,v,i,j):
 A=abs(x);sgn=np.sign(x)
 U=np.clip(1548+x/F,1308,1786);V=np.clip(closeup(d),456,770)
 c=photo(U,V)
 rep=redsample(A,d,sgn)
 a0=ss(36,32,abs(A-38))*ss(125,151,d)
 mask=((c[:,:,0]<c[:,:,1]*1.33)|(c[:,:,2]>c[:,:,1]+8)|(c[:,:,1]>132)).astype(float)
 mask=np.maximum(mask,ss(5,8,10-abs(A-39))*ss(123,143,d))
 c=lay(c,rep,mask)
 c=lay(c,rep,ss(171,180,d)*ss(51,44,A))
 X=944-x
 back=photo(np.clip(X,886,1003),np.clip(d,135,271))
 r=ss(1.22,1.52,back[:,:,0]/np.maximum(1,back[:,:,1]))
 alt=photo(914+.34*x,np.clip(d,170,263))
 base=vec([132,67,54])+np.zeros_like(c)
 back=lay(lay(base,rep,.42),back,r)
 back=bindings(back,d-161-.0018*x*x,x,1.06)
 c=lay(c,back,ss(-19,15,y))
 c=lay(c,rep,ss(57,69,A)*ss(156,184,d))
 c=lay(c,vec([126,62,50]),ss(137,118,d)*.8)
 return cloth(tone(c,.91-.1*ss(258,292,d)),u,1.18)
def shirtshape(X,Y,D,t,d):
 # tailored waist and draped creases radiating from sleeve joins
 dr=(1.6*np.cos(t*12+.051*D)+.72*np.sin(21*t+.078*D))*ss(136,172,d)
 dr+=ss(219,271,d)*(1.25*np.sin(.45*D+np.sin(6*t)*2+t)+1.63*np.sin(.324*D+np.sin(3*t)*2.9)+.75*np.cos(10*t+.51*D))
 dr-=2.65*ga(abs(X),55,5)*ss(153,228,D)
 D=D+ss(237,264,d)*1.69*np.sin(t*5-d*.05)
 D+=ss(151,131,d)*(.0022*X*X-2)
 D+=ga(X,0,24)*ss(-7,-19,Y)*ss(137,121,d)*7.2
 Y+=ss(-9,-18,Y)*ss(130,121,d)*4.7
 return X+np.sin(t)*dr,Y-np.cos(t)*dr,D
shirtrows=[(122.7,0,4,22,25.1),(126,0,4,36,26),(130,0,4,48,26),(135,0,4,63,29),(141,0,4,72,33),(151,0,4,80,39),(162,0,2,80,44),(174,0,-1,75,48),(186,0,-4,74,51),(201,0,-9,71,54),(217,0,-10,68,54),(231,0,-11,65,51),(239,0,-11,64,50),(245,0,-10,62,49),(250,0,-10,61,47),(255,0,-10,62,47),(260,0,-12,62,46),(264,0,-12,61,45),(267,0,-13,61,44),(271,0,-14,61,42),(276,0,-14,58,41),(280,0,-14,59,42),(286,0,-15,58,42),(293,0,-15,57,42),(302,0,-14,56,40)]
shirt=loft(shirtrows,32,trunk,fn=shirtshape,expo=.91,paint=shirttex,size=(616,273))
def surface(g,x,d,back=False):
 # horizontal section, locally interpolate neighbouring meridians
 X=[];Y=[]
 for i in range(g.shape[1]):
  m=g[:,i,:]
  X.append(np.interp(d,m[:,2],m[:,0]));Y.append(np.interp(d,m[:,2],m[:,1]))
 hits=[]
 for i in range(len(X)):
  x0,x1=X[i-1],X[i]
  if min(x0,x1)<=x<=max(x0,x1) and x0!=x1:hits.append(mix(Y[i-1],Y[i],(x-x0)/(x1-x0)))
 if not hits:return Y[np.argmin(abs(vec(X)-x))]
 return (max if back else min)(hits)
def rivet(p,r,b,dir=(0,-1,0),tex='gold',socket='dark',n=8):
 v=unit(vec(dir));p=vec(p)
 line([p-v*.12,p+v*.28,p+v*.39],[r*1.22,r*1.21,r*.98],b,socket,n,cap='base')
 line([p+v*.32,p+v*.48,p+v*.73],[r,r*.96,r*.66],b,tex,n,cap='base')
def plaque(points,b,tex,offset,**kw):
 G=vec(points)
 H=G+vec(offset)
 ids=grid(G,b,tex,False,**kw)
 js=grid(H,b,tex,False,flip=True,**kw)
 for i,j in [(ids[0],js[0]),(ids[-1,::-1],js[-1,::-1]),(ids[::-1,0],js[::-1,0]),(ids[:,-1],js[:,-1])]:
  for k in range(1,len(i)):face([i[k-1],i[k],j[k],j[k-1]],[(0,0),(1,0),(1,1),(0,1)],tex)
 return G
# centre button placket
swatch('placket',[136,64,52],'canvas','sew',(50,99))
g=vec([[(x,surface(shirt,x,d)-.78,d) for x in [-5.7,0,5.7]] for d in [128,135,143,153,164,175,183]])
grid(g,'Chest','placket',False)
for s in [-1,1]:line(g[:,2 if s==1 else 0],[.16,.29,.39,.33,.32,.34,.21],'Chest','redwelt',4,cap=False)
rivet([0,surface(shirt,0,134)-2.6,134],2.08,'Chest')
rivet([0,surface(shirt,0,134)-3.4,134],.88,'Chest',tex='antique',socket='glint',n=7)
# High collar stand, turned down wings
def collarform(X,Y,D,t,d):
 return X,Y-1.21*np.cos(t),D+5.65*np.cos(t)+6.65*ga(t,0,.725)-1.7-4.53*ga(t,0,.85)*ss(117,127,d)
def standcolour(x,y,d,u,v,i,j):
 base=redsample(abs(x),d+27,np.sign(x))
 c=lay(base,vec([114,52,43]),.56)
 c=bindings(c,v*14-2.12,u*169,.86)
 return cloth(add(c,-19*ss(.46,0,v)+6*ga(v,.72,.23)),u)
loft([(116,0,3,20.5,20.4),(115.6,0,3,23.4,24.1),(116.5,0,3,24.9,25.85),(121,0,3,28.3,27.65),(126,0,3,31.8,29.6),(127.5,0,3,32.3,30),(129,0,3,31,29.5)],28,'Chest',fn=collarform,cap=False,paint=standcolour,size=(294,57))
def flaptex(x,y,d,u,v,i,j):
 col=photo(1548+x/F,closeup(d))
 clean=lay(vec([128,57,46])+np.zeros_like(col),col,ss(1.22,1.44,col[:,:,0]/np.maximum(col[:,:,1],1)))
 clean=lay(clean,vec([127,62,51]),ss(.54,.88,u)*.89)
 return bindings(bindings(cloth(clean,u),np.minimum(u,1-u)*22,v*17,.71),np.minimum(v,1-v)*18,u*20,.77)
for s in [-1,1]:
 flap=vec([[(3,-26.6,128),(12,-24.45,125.8),(21,-17.5,120.5),(24,-7,117),(23.9,1,116.2)],[(6,-28,132),(16,-26.5,129),(24,-21.7,124),(27,-13,120.2),(27.3,-1,118)],[(12.5,-32.5,143),(18,-31,139),(28,-24.5,130.7),(31.5,-15,125),(31.5,-1,122.5)],[(14,-32.8,144.9),(21,-31.5,141),(29,-25,132),(32,-17,126.8),(32.1,-2,124.5)]])*[s,1,1]
 flap[:,-1,0]*=.922;flap[:,-1,2]+=1.9
 flap[:,-2,0]*=1.023
 grid(flap,'Chest',None,False,flip=s<0,paint=flaptex,size=(114,98))
 line(flap[0],.64,'Chest','red',5,cap=False)
 line(np.concatenate([flap[:,0],flap[-1,1:]]),[.52,.63,.67,.63,.63,.69,.46,.38],'Chest','red',5,cap=False)
# Lower apron and waistband. Bias split at the front, weight sweeps to individual skirt controls.
group='Waxed apron'
for s in (-1,1):
 for prefix,Y in [('ApronFront',-59),('ApronBack',41)]:
  bone(prefix+side(s),(s*42,Y,338),(s*47,Y,521),'Pelvis')
def aprw(x,y,d):
 front=ss(17,-28,y);left=ss(-22,22,x)
 w=ss(324,396,d)
 return weights(('Pelvis',1-w),*[(prefix+side(s),factor*val*w) for s,factor in [(1,left),(-1,1-left)] for prefix,val in [('ApronFront',front),('ApronBack',1-front)]])
def skirt_col(x,y,d,u,v,i,j):
 # Combine front and rear wax patterns. Keep belt and tool silhouettes off the apron.
 a=abs(x);shift=np.sign(x)
 A=np.clip(x,-103,103)
 X=254+A
 X=np.where((d<407)&(a>45),254+shift*(46-.58*(a-45)),X)
 X=np.where(d<312,254+np.clip(x,-42,42),X)
 D=np.clip(d,315,521)
 X=np.where((d>428)&(a<18),254+shift*(18+.56*a),X)
 c=photo(X,D)
 fill=photo(944+np.sin(x*.017+y*.014)*36,np.clip(d*.75+126,358,504))
 c=lay(c,fill,ss(357,318,d)*ss(24,42,a)+ss(415,403,d)*ss(415,430,d)*0)
 c=lay(c,fill,ss(427,402,d)*ss(32,62,a))
 c=lay(c,fill,ss(338,308,d))
 rear=photo(944-np.clip(x,-92,92),np.clip(d,308,520))
 alt=photo(944-.51*x,np.clip(d,309,512))
 rear=lay(rear,alt,ss(53,68,a)*ss(413,393,d))
 c=lay(c,rear,ss(-36,10,y))
 sidec=photo(945+y*1.11+6*np.sin(x*.13),np.clip(353+.62*(d-272),319,515))
 c=lay(c,sidec,ss(59,84,a)*ss(-65,-38,y)*ss(51,26,y))
 c=lay(c,fill,ss(372,319,d)*ss(35,58,a))
 c=lay(c,fill,ss(341,309,d))
 c=lay(c,sidec,ss(438,403,d)*ss(64,84,a))
 c=lay(c,photo(944+np.sin(x*.021+y*.011)*33,417+np.sin(d*.022)*59),ss(370,324,d))
 c=lay(c,photo(944+41*np.sin(x*.022+y*.02),437+35*np.cos(d*.027)),ss(417,380,d)*ss(58,77,a))
 # avoid spill on curved outer contours
 c=lay(c,alt,ss(107,147,c[:,:,0])*.89)
 c=cloth(c,u,1.1)
 c=add(c,noise(u,21)*1.9+noise(u,5)*1.6)
 c=bindings(c,np.minimum(i,1-i)*507-4,d,1.61)
 c=bindings(c,(1-v)*253-8.15,u*557,1.56)
 c=add(c,-9*ss(.967,.997,v)+7*ga(v,.974,.015))
 c=tone(c,1-.18*ga(d,310,10))
 # wax abrasion, high-frequency scratch fibres and mustard thread
 c=add(c,12*ss(1.2,2.5,noise(u,1.28))*ss(.005,.26,v))
 c=add(c,ga(np.minimum(i,1-i)*511,3.1,1.04)*(34*ss(-.43,-.15,np.sin(d*2.1))))
 c=add(c,ga((1-v)*253,7.61,.76)*(30*ss(-.37,-.13,np.sin(u*957))))
 return tone(c,.849)
skirtrows=[(277,62.1,-11,45.8),(278,62.7,-12,45.1),(284,62.4,-13,46),(291,61,-17,45.6),(298,63,-16,48),(305,67,-15,52),(315,71,-13,54.6),(331,76,-9,58.6),(349,81,-8.8,61.7),(371,86,-8.2,62),(395,90.5,-8.6,63),(416,94.2,-9,64.3),(431,96.4,-9.4,64.6),(452,99.5,-9.2,65.4),(483,102,-8.8,66),(510,105,-8,66.5),(520,106,-8,67),(528,106.6,-8,67),(529.2,106.3,-8,66.7)]
skirt=[]
for d,w,h,r in skirtrows:
 gap=max(0,(d-429)*.00089)
 t=np.linspace(gap,pi*2-gap,39)
 k=ss(297,345,d)
 T=np.cos(t);q=np.sin(t)
 dr=(1.17*np.sin(7*t+.019*d)+.86*np.sin(14*t+.009*d)+1.8*np.cos(t*5-.018*d))*k+.93*np.cos(t*7+.21*d)*(1-k)
 dr+=.6*np.cos(t*4+.29*d)*ga(d,314,19)
 X=(w+dr)*spow(q,.91)+.046*(d-290)*ga(np.minimum(t,2*pi-t),0,.28)*ss(345,414,d)*.36
 Y=h-(r+dr)*spow(T,.91)
 D=d+ss(375,530,d)*(5*T-1.68*np.cos(2*t)+1.32*np.sin(4*t+.89)+4*ga(np.minimum(t,pi*2-t),0,.51))
 D-=ss(316,288,d)*2.5*ss(-.92,.76,-T)
 D+=ss(308,272,d)*ss(.55,.9,T)*17
 Y+=ss(309,272,d)*ss(-.6,.3,T)*6
 skirt.append(np.stack([X,Y,D],1))
skirt=vec(skirt)
# Weld the front up to the vent, while retaining the two atlas boundaries.
shared=np.full((len(skirt),39),-1)
for j in range(12):
 shared[j,0]=shared[j,-1]=newv(skirt[j,0],aprw)
ids=grid(skirt,aprw,None,False,paint=skirt_col,size=(814,425),ids=shared)
line(skirt[1:12,0],.69,aprw,'edge',4,cap=False)
for i in [0,-1]:
 line(skirt[11:,i],.71,aprw,'edge',4,cap=False)
hem=skirt[-1]
grid(np.stack([hem,hem*[.983,.98,1]+[0,0,-.33],hem*[.981,.975,1]-[0,0,5.8]]),aprw,'edge',False)
# bib, tapered around the ribs
def bibtex(x,y,d,u,v,i,j):
 X=abs(x);A=254+x
 sample=photo(A,np.clip(d,175,277))
 close=photo(np.clip(1548+x/F,1386,1710),np.clip(closeup(d),599,781))
 c=lay(sample,close,ss(216,202,d)*ss(51,42,X))
 alt=photo(254+x*.63,np.clip(d+24,228,276))
 c=lay(c,alt,ss(93,123,c[:,:,0])+0*X)
 c=lay(c,alt,ss(38,46,X)*.92)
 c=bindings(c,np.minimum(i,1-i)*137-3.5,d,1.33)
 c=bindings(c,d-178,x,1.26)
 return tone(cloth(c,u),.852)
bibrows=[(172,42.7,-53,.75),(174,43.6,-54,.76),(178,45,-57,.79),(188,49,-62,.85),(200,53,-66,.91),(211,55,-68.6,.96),(222,57.5,-68.7,1.04),(233,60,-67.4,1.18),(241,61,-67.1,1.27),(251,61,-66.4,1.4),(258,62.2,-66.4,1.56),(264,62.7,-66.1,1.71),(269,63.4,-64,1.84),(274,63.6,-63,1.94),(281,62,-62,2.12),(293,61,-62,2.23),(301,61,-62,2.31)]
bib=[]
for d,w,front,limit in bibrows:
 t=np.linspace(-limit,limit,25);T=np.cos(t)
 x=w*np.sin(t)/max(.001,sin(min(pi/2,limit)))
 # contoured bib lies outside the shirt
 y=front+(-12-front)*(1-spow(T,.97))
 y-=np.sin(t*5+d*.08)*.66+np.cos(t*7-d*.09)*.72
 if d<274:
  for k in range(len(y)):
   if abs(x[k])<=max(58,w-1.6) and abs(t[k])<1.57:y[k]=min(y[k],surface(shirt,x[k],d)-1.93)
 y-=ga(abs(x),23,16)*ga(d,213,29)*2.01
 x=x+np.sign(x)*ss(53,63,abs(x))*ss(217,248,d)*1.82
 z=d+.87*np.sin(t*5+.3*d)*ss(178,241,d)+1.81*abs(t)*ss(222,173,d)
 bib.append(np.stack([x,y,z],1))
bib=vec(bib)
grid(bib,trunk,None,False,paint=bibtex,size=(366,228))
for i in [0,-1]:line(bib[:,i],.76,trunk,'edge',4,cap=False)
line(bib[0],.71,'Chest','edge',4,cap=False)
def pockettex(x,y,d,u,v,i,j):
 c=photo(254+x,np.clip(d,199,264))
 close=photo(np.clip(1548+x/F,1417,1684),np.clip(closeup(d),694,786))
 c=lay(c,close,ss(219,207,d))
 c=bindings(c,np.minimum(u,1-u)*74-1.8,d,1.08)
 c=bindings(c,d-207,x,1)
 c=bindings(c,d-261,x,1)
 c=bindings(tone(cloth(c,u,.92),.874),x,d,.9)
 c=add(c,ga(abs(x),35,1.17)*25*ss(-.61,-.21,np.sin(d*2.39)))
 c=add(c,ga(d,206,1.08)*22*ss(-.51,-.13,np.sin(x*2.11)))
 return c
pocket=[]
for d in [199,201,206,208,216,226,237,247,256,261,263]:
 w=interp(d,[(199,39),(208,38),(260,36.1),(263,33)])
 rowp=[]
 for x in np.linspace(-w,w,15):
  y=surface(bib,x,d)-1.56-(abs(sin(pi*x/w))*.86+.98*ga(d,201,3))
  rowp.append((x,y,d+.71*sin(.072*x)))
 pocket.append(rowp)
pocket=vec(pocket)
grid(pocket,trunk,None,False,paint=pockettex,size=(186,144))
line(pocket[0],.67,trunk,'edge',4,cap=False)
for i in [0,-1]:line(pocket[:,i],.54,trunk,'edge',4,cap=False)
line(pocket[-1],.54,trunk,'edge',4,cap=False)
# Suspender straps follow the shoulder and cross at the spine.
group='Harness'
def straptex(x,y,d,u,v,i,j):
 sample=photo(1412+(u-.5)*22,478+v*93)
 clean=vec([104,72,55])+np.zeros_like(sample)
 c=lay(clean,sample,ss(1.52,1.17,sample[:,:,0]/np.maximum(1,sample[:,:,1]))*.51)
 c=bindings(c,np.minimum(u,1-u)*14-.85,v*376,.61)
 c=add(c,(ga(np.minimum(u,1-u),.116,.028))*(36*ss(-.51,-.21,np.sin(v*848))))
 return add(tone(c,.826),grain(u)*3.4-19*ga(d,192,6)*ss(-13,-49,y))
for s in [-1,1]:
 path=[]
 for d,x in [(193,41),(190,40.6),(177,40),(173,40),(167,39.9),(159,40),(151,40.7),(143,41.5),(137,42),(133,42.2)]:
  rowp=[]
  for h in [-6.8,-5.5,0,5.5,6.8]:
   X=x*s+h;Y=surface(shirt,X,d)
   if d>=173:Y=min(Y,surface(bib,X,d))
   rowp.append((X,Y-2.59+.47*(abs(h)>5.6),d))
  path.append(rowp)
 for y,d in [(-17,131.8),(-11,130),(-4,128.4),(4,128.1),(13,128.9),(19,130.3),(24,132.5)]:
  path.append([(41*s+h,y,d+h*s*.26+.25*(abs(h)>5.6)) for h in [-6.8,-5.5,0,5.5,6.8]])
 for d in [136,141,149,159,168,177,184,192,202,216,230,242,254,266,274,278,282]:
  x=interp(d,[(136,39),(148,31),(202,1),(267,-34),(282,-42)])*s
  rowp=[]
  for h in [-7.7,-6.3,0,6.3,7.7]:
   X=x+h;D=d
   Y=surface(shirt,X,D,True)
   if d>=274:Y=max(Y,surface(skirt,X,D,True))
   rowp.append((X,Y+3.02-.5*(abs(h)>6.4)+2.18*ga(d,201,18)*(s==1),D))
  path.append(rowp)
 g=vec(path)
 for k in [15,16,17]:
  g[k]=(g[k-1]+g[k]*2+g[k+1])*.25
 for idx,(Y,Z,dy,dz) in enumerate([(-21.8,137,3.2,1.47),(-18,133.74,2.3,1.8),(-14,131.2,1.53,2.3),(-9,129.35,.9,2.62),(-3,128.18,.3,2.75),(4,127.8,0,2.71),(12,128.59,-.71,2.64),(18.4,130.2,-1.34,2.47),(24,132.7,-2.1,1.97)]):
  h=np.array([-1,-.81,0,.81,1])*s
  g[8+idx,:,1]=Y+dy*h
  g[8+idx,:,2]=Z+dz*h+.21*h*h
 grid(g,trunk,None,False,flip=True,paint=straptex,size=(56,758),mat='hide')
 # slim burnished strap edges
 for i in [0,-1]:
  p=g[:,i]
  q=p.copy()
  q[:,1]-=1.45*np.tanh((q[:,1]-4)/15)
  q[:,2]+=1.74*ss(145,128,p[:,2])
  grid(np.stack([p,q],1),trunk,'leather',False,flip=i==0)
 for i in [1,2]:
  p=g[i,2];rivet(p+[0,-.32,0],2.17,trunk)
 rivet(g[-2,2]+[0,.36,0],2.43,trunk,(0,1,0))

