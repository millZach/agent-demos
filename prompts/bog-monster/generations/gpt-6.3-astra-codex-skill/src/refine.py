p='form.py';s=open('draft8/'+p).read()
s=s.replace('for a,b in mirrorid.items():\n if P[a][0]>0:', 'for a,b in mirrorid.items():\n if P[a][0]>0 and P[a][1]<825:')
s=s.replace('xx-=58*(max(0,(j-34)/16))**2.87','xx-=58*(max(0,(j-36)/14))**2.80')
s=s.replace('zz+=s*6.8*bell((j-45.2)/3.1)','zz-=s*4.5*bell((j-45.2)/3.1)')
s=s.replace('roundoff(sum(br[38:],[]),2,.29,.05)','''roundoff(sum(br[38:],[]),2,.29,.05)
# round the horizontal bend so the end flows continuously into the taper
for j,row in enumerate(br[38:],38):
 c0=cen(row)
 for i in row:
  P[i][0]=(P[i][0]-c0[0])*(1.04+.055*bell((j-44)/3))-58*(max(0,(j-37)/13))**2.75
  P[i][2]+=2.9*bell((j-43)/3)
''')
s=s.replace('  if j<=37:\n','  if j<=37:\n')
s=s.replace('  xx+=s*sm((j-35)/7)*(1-sm((j-44)/6))*5.9','  xx+=s*sm((j-35)/7)*(1-sm((j-44)/6))*4.1+1.8*s*bell((j-35)/3)')
s=s.replace('thick*=.91 if index!=1 else .842','thick*=.765 if index!=1 else .81').replace('width*=1.048','width*=1.08')
s=s.replace('1.56*absx**1.19-.21','(1.74 if index==1 else 1.97)*absx**1.23-.19').replace('offset-=scale*9.1','offset-=scale*7.4')
s=s.replace('  if c<0:offset-=scale*5.3','  if c<0:offset-=scale*4.1')
s=s.replace('if j<2:offset=mix(thick*g*(-c+.55*absx),offset,.33 if j==0 else .63)','if j<2:offset=mix(thick*g*(-c+.60*absx),offset,.25 if j==0 else .55)')
s=s.replace('   return A(x+w*breadth,y-d*c+(1.5*s+4*s*s)*sm(j/7),min(v,674))','''   v-=max(0.,c)*sm((j-3)/4)*(3.5+2.6*cos(s*3*pi))
   return A(x+w*breadth,y-d*c+(1.5*s+4*s*s)*sm(j/7),min(v,674))''')
s=s.replace('  roundoff(rows[7]+rows[8]+rows[9],2,.32,.0)','''  for k in [2,3,6,7,8,9]:
   c0=cen(rows[k])
   for i0 in rows[k]:P[i0]=mix(c0,P[i0],{2:1.015,3:1.045,6:1.055,7:1.03,8:1.06,9:.91}[k])
  roundoff(rows[7]+rows[8]+rows[9],2,.28,.0)''')
s=s.replace('end+V*14+inward*16.5','end+V*14+inward*15.6').replace('V*13+inward*12,3.4','V*13+inward*11.6,3.6')
s=s.replace('c0=cen(rows[k])','c0=cen(rows[k])')
s=s.replace('  v+=1.8*sm((c-.04)/.39)*sm((y-517)/18)*sm((566-y)/21)','''  v+=1.8*sm((c-.04)/.39)*sm((y-517)/18)*sm((566-y)/21)
  x+=np.sign(s)*1.55*bell((y-499)/14)*sm((r-.56)/.44)
  v-=2.5*bell((y-519)/18)*bell((r-.61)/.21)
  v-=1.6*bell((y-528)/24)*bell((r-.24)/.19)''')
s=s.replace('  x2=bx*(.997','  x2=bx*(1.014')
s=s.replace('((10,500,84),0),((15,506,81.3),4.7,4.4),((21,513,76.8),7.1,6.3)','((9,501,83),0),((14,506,81.3),5,4.8),((20,513,76.8),7.6,6.6)')
s=s.replace('axis*2.70,1.63','axis*3.45,1.89')
s=s.replace('((29,502,108),0),((34,513,107.5),5,5)','((28,499,108),0),((34,513,107.5),5.2,5.7)')
s=s.replace('  if rr is armrows and j>14:root+=','''  if rr is armrows and j>8:
   root-=normal*sm(f)*3.6
  if rr is legrows and j<14:root-=normal*sm(f)*2.1
  if rr is armrows and j>14:root+=''')
s=s.replace('1.9*sm(1-f)+4.2*sm(f)','-2.8*sm(1-f)+4.2*sm(f)')
s=s.replace('(130,612,142,15,-.02),(153,659,139,15,.15),(162,636,154,12.8,.12),(162,611,168,14.3,.08),(172,660,170,14.2,.19)','(116,606,144,15,-.11),(148,649,139,15,.09),(156,625,153,13,.13),(142,600,167,14,.08),(169,645,170,14.2,.17)')
s=s.replace('  p[0]*=1.-.041*bell((z-143)/39)*sm((ax-73)/54)','  p[0]*=1.-.041*bell((z-143)/39)*sm((ax-73)/54)')
s=s.replace('  p[1]+=4.2*bell((z-655)/15)','  p[1]+=5*bell((z-655)/15)')
s+="""
# Narrow anklebones, slope down the top of each toe, soften the side of the palm.
for i,p in enumerate(P):
 x,y,z=p;ax=abs(x)
 if z>524 and y<754 and ax>36:
  p[0]-=np.sign(x)*3.0*sm((z-524)/130)
  p[2]-=min(2.65,2.65*sm((z-600)/35))*sm((664-z)/16)*sm((y-581)/31)
 if z>419 and 128<ax and y<614:
  if any('Thumb.' in n for n in W[i]):
   p[1]-=11.1*sm((180-ax)/39)*sm((z-419)/30)
for n,(par,h,t) in B.items():
 if n.startswith(('Toe.','Foot.','Hock.')):
  for i,pt0 in enumerate((h,t),1):
   x,y,z=pt0
   B[n][i]=pt0-X*np.sign(x)*3*sm((z-524)/130)
 if n.startswith('Thumb.'):
  for i,pt0 in enumerate((h,t),1):
   x,y,z=pt0
   B[n][i]=pt0-Y*11.1*sm((180-abs(x))/39)*sm((z-419)/30)
# Moss at the raised shoulder collar and down the inner edge of the elbow.
def fronds():
 for sign in [-1,1]:
  upper='UpperArm.L';drape=('Moss.Chest' if sign<0 else 'Moss.Back')+'.L'
  for j in range(4):
   q=A(79+j*6,650+sign*(46+rand(-3,3)),126+rand(-4,4))
   root=mix(q,A(54,650+sign*24,167),.72)
   tip=A(102+j*5,650+sign*66,165+rand(2,39))
   pts=[root,q,mix(q,tip,.27)+A(2,sign*3,-4),mix(q,tip,.68)+Y*(sign*4.4),tip,tip+V*(14+rand(-1,19))]
   creeper(pts,rand(4.5,7.4),lambda f:ramp(f,[(0,chest),(.26,'Shoulder.L'),(.88,upper),(1,drape)]),rand(-2,2),True)
  for j in range(3):
   ang=(12+11*j) if sign<0 else (148+11*j)
   center=onlimb(armrows,10.1,ang)
   norm=limbn(armrows,10.1,ang)
   fp=mix(center,cen(armrows[10]),.37)
   q=center+norm*14
   bent=q+A(8+rand(-6,4),sign*14,22)
   pts=[fp,q,bent,mix(bent,q,.23)+A(4,0,31),bent+A(4,0,rand(42,77))]
   creeper(pts,rand(5.4,7.1),lambda f:blend(upper,'Forearm.L',sm(f*2)*.23+.77),rand(-2,1),True)
mirrored(fronds)
"""
s=s.replace('A(-26,-(y-650)*.40,2.3)','A(-22,-(y-650)*.34,2.3)')
open(p,'w').write(s)
