def pouch(O,U,V,D,b,scale=1,bag=False):
 c,c2,c3,light,stitch,shadow=('ae905d','947648','74562f','d8b675','705630','4b371d') if bag else ('eedcc4','d3bea5','a18c76','fff0dc','a28565','624a35')
 w,h,r,d=(20,29,6,19) if bag else (27,39,6,12)
 def point(u,v,p):
  if bag:
   a=radians(70+u*1.29)
   return A([(67+.14*v+p)*sin(a),-5-(48+p)*cos(a),330+v-u*.07])
  k=np.sign(O[0]);a=radians(83+u*1.69)
  return A([k*(49.8+.221*v+(35+p)*sin(a)),-3.4-.021*v-(39+p)*cos(a),432+v-4.3*sin(a)])
 def slab(y,width,height,start,thick,k,flap=False):
  dx=width-k
  us=[-width,-width+.29*k,-dx,-dx*.5,0,dx*.5,dx,width-.29*k,width]
  def surface(u,size,p):
   a=abs(u)/width
   ofs=max(0,abs(u)-width+k);z=k-math.sqrt(max(0,k*k-ofs*ofs))
   peak=(4 if flap else 1)*max(0,1-abs(u)/dx)
   return [point(u*size,y+v*size,p) for v in [-height+z,height-z+peak]]
  n=len(us);P=[];F=[];colors=[]
  rim=list(range(0,2*n,2))+list(range(1,2*n,2))[::-1]
  for j,(size,off) in enumerate([(.955,start),(1,start+1.6),(1,start+thick-1.62),(.925,start+thick)]):
   P.extend([v for u in us for v in surface(u,size,off)])
   base=2*n*j
   if j>0:
    for i,(u,v) in enumerate(zip(rim,rim[1:]+rim[:1])):
     F.append([base-2*n+u,base-2*n+v,base+v,base+u])
     colors.append([c3,c2,light if i<n-1 else c if i in [n-1,2*n-1] else c3][j-1] if i<=n-1 or i==2*n-1 else [shadow,c3,c2][j-1])
   if j in [0,3]:
    for i in range(n-1):
     q=base+2*i;F.append([q,q+2,q+3,q+1][::1 if j else -1]);colors.append(c if j else c3)
  geo(P,F,colors,b,.78,flip=cross(U,V)@D<0,ic='321c13' if bag else '412c20')
  if flap:
   edge1=[v for u in us for v in surface(u,.813,start+thick+.29)]
   tube([edge1[i] for i in rim+[rim[0]]],.415,b,stitch,n=4)
   pp=[surface(u,.99,start+thick-1.17)[1] for u in us]
   tube(pp,.53,b,shadow,n=4)
  else:
   pp=[surface(u,.926,start+thick+.19)[1] for u in us]
   tube(pp,.39,b,stitch,n=4)
  return y+height
 slab(0,w,h,-5,d+6,r)
 y=slab(-h+11,w+1,12,d-.6,5.5,4,True)
 base=point(-8 if bag else -3,y-4,d+5)
 sweep([base,base+D,base+D*1.9],[3.45,3.55,2.65],b,lambda i,j:'533b27' if j==0 else '6d5035',.28,9,cap=('44301c','866746' if bag else 'bc9f79'))
 tube([base+2*D,base+2.36*D],1.37,b,'392923' if bag else '765639',n=7)
