# Forearms and hands share a continuous skin. U is radial, V points into the back of the hand.
A=Part('05   Arms • hands')
armart=Art('arms',712,1024,skin,[0,-103,20,50]).bg('b6684f',(.16,'ef9f74'),(.20,'fec093'),(.5,'fec699'),(.82,'fcbf93'),'f5b78c')
armart.path('M0 -103 L20 -103 20 -73 18 -76 16 -77 11 -75 9 -78 4 -75 0 -73Z','a95339')
armart.path('M12 -72 L11 -60 10 -30 10 -11 11 0 10 6 9 4 8 -32 8 -54 9 -75Z M0 -75 L1 -75 1 -48 0 -36Z M20 -75 L19 -75 19 -55 20 -37Z','e99870')
armart.path('M17 -75 L16.6 -76 16.3 -64 15.7 -44 16.6 -64Z M18 -11 L18.27 -7 18.4 0 17.88 3Z M12 -19 L13 -9 13.3 0 13.8 3Z M6 -67 L5.3 -55 5.7 -37Z','d88765')
armart.path('M14 -64 L13.2 -37 13.3 -25 14 -44Z M17 -46 L17.4 -29 16.7 -9Z M3 -38 L3.5 -15 4 -5Z','ffcfaa')
armart.line('M12 1 C13 0 15 2 17 1','ce805d',.2)
armart.line('M13 3 C15 2 16 4 18 3','e2936b',.15)
armart.path('M10 4 C11 15 10 30 11.6 36 L12 29 12.88 20 12 24 12 10Z M15.8 37 L15.3 40 15.1 36 15.2 34Z','efa879')
armart.path('M17.7 9 C14.76 17 15.08 24 16.5 32 C16.9 28 17.5 24 18.5 22 L19.5 13Z','c77c55')
armart.path('M17.4 6 C15.81 16 15.8 21 17.68 25 L19 20 19 11Z','ffbd91')
armart.line('M17.1 8 C14.3 23 15.9 27 18.7 30','aa5939',.31)
armart.line('M11.8 31 C13.4 24 16.1 31 17.6 34','bf7054',.245)
armart.path('M12.1 32 L12.9 26 14.6 27 13.1 27Z M17.9 34 L16.1 32 14.7 29 16.8 31Z','de8f68')
armart.line('M12.5 17 C13.5 20 13.6 22 16.6 29','c87553',.22)
armart.line('M13.1 14 L13.6 19','db8868',.15)
armart.line('M12 30 L12.5 28.4','fbd3ae',.22)
armart.path('M10.22 6 C11.23 17 10.35 30 12.73 35 L11.65 29 11.77 20Z M11.85 33 C13.24 32 15.44 37 18.3 33 C17.2 37 15.2 39 12.1 35Z','dd9268')
armart.path('M15.01 9 L15.9 7 15.77 14 14.46 17Z','ffcca4')
armart.line('M11.32 16 C12.07 26 13.65 31 14.94 33','e5996e',.16)
for j,x in enumerate([2,4,6,8]):
 z=[37,40,39,34][j]
 armart.path([4+(x-4)*.55,13,x+.18,z-9,x+.13,z-4],'e29a73')
 armart.path([4+(x-4)*.55,2,x-.21,z-8,x-.48,z-7],'ffd1aa')
 armart.path([x-.35,z-2,x+.24,z-6,x+.55,z,x+.32,z+2,x-.28,z+1],'f7b488')
 armart.ell(x-.06,z-1,.22,1.12,'ffc49b')
 armart.line([x-.3,z+2,x,z+1.6,x+.29,z+2],'d38060',.105)
 armart.line([20-x-.35,z-2,20-x,z-3,20-x+.39,z-2],'d48865',.18)
 if j<3:armart.path([x+.9,z+6,x+1.07,z-2,x+1.17,z+6],'d17b56')
def fingermat(name,nailpos=2,thumb=False):
 art=Art(name,384,470,skin,[0,0,8,100])
 art.bg('f1ae80',(.26,'ffc399'),(.58,'fbc095'),(.84,'ffbf94'),'f4b18a')
 art.path('M0 0 L.27 0 .55 21 .35 40 .52 60 .11 87 0 98Z M7.76 0 L8 0 8 96 7.66 78 7.67 58 7.52 40Z M3.63 0 L4.44 0 4.34 31 4.33 49 4.26 64 4 92 3.8 75 3.7 50Z','cf835d')
 art.path('M0 1 C.87 4 .43 68 .86 86 L.27 93 0 95Z M3.82 2 C3.14 19 3.46 34 3.53 64 L3.97 86 4 1Z','e39770')
 art.path('M5.2 1 L5.6 19 5.7 28 5.9 17Z M6.4 36 L6.2 49 6.5 53Z M5.6 66 L5.1 77 5.4 89Z','ffd2ac')
 for z in ([57] if thumb else [35,65]):
  art.path([4.8,z,5.6,z-2,6.25,z-.7,7.2,z-2,6.7,z+.7,5.52,z+2],'eda47e')
  art.line(f'M5 {z+1} C5.65 {z-1} 6.1 {z+.9} 6.96 {z-.2}','c97d5e',.18)
  art.line([5.6,z+3,6.23,z+3.7,6.5,z+2.7],'e39b76',.13)
  art.path([1,z-4,1.68,z-7,2.28,z-6,2.69,z-3,2.6,z+3,1.75,z+5,1.38,z+4],'f7b58a')
  art.line([1.39,z-.67,2.14,z-1.48,2.52,z],'de9673',.15)
  art.line([1.55,z+2,2.07,z+1,2.41,z+1.67],'e19a70',.115)
  art.ell(1.88,z-3.98,.38,1.7,'ffcda5')
 art.c.save();art.c.translate(nailpos-2,-4 if thumb else 0)
 art.path('M1.1 90 L1.24 77 C1.44 71 2.43 71 2.74 77 L2.9 90 C2.3 96 1.6 95 1.1 90Z',art.grad('f49e80','ffdbbc',line=(0,72,0,93)),'b96850',.145)
 art.path('M1.16 89 C1.75 92 2.3 92 2.83 89 L2.84 92 C2.56 95 1.31 95 1.18 91Z','ffe3c6')
 art.ell(1.54,82,.119,3.7,'ffe0c4')
 art.c.restore()
fingermat('fingers')
fingermat('thumb',.97,True)
fingers=['little','ring','middle','index']
# anatomical centreline, knuckle level, MCP width, three phalanx lengths, natural spread
digits=[(-12.56,33,3.61,[15,11,10],-8),(-4.6,37,4.03,[18.9,13.5,10.6],-2.6),(4,38.5,4.23,[20.5,14.5,11.8],2.1),(12.7,36.35,4.12,[19,13.1,10.6],7)]
def axes(s):
 x=V((s*.888,0,-.46)).normalized();y=V((0,1,0));d=V((s*.46,0,.888)).normalized()
 a=radians(17)
 x,y=x*cos(a)-y*sin(a),y*cos(a)+x*sin(a)
 return x,y,d
def handp(q,s):
 x,y,d=axes(s)
 return V((151*s,-5,311))+q[0]*x+q[1]*y+q[2]*d
def orient(ang,bend):
 return Matrix.Rotation(radians(ang),3,'Y')@Matrix.Rotation(radians(bend),3,'X')
fingerbase={}
handprops={}
@both
def hands(s,sf):
 arm='forearm'+sf;hand='hand'+sf;twist=bone('wrist_twist'+sf,(s*128,-1,261),(151*s,-5,311),arm)
 def hp(u,v,h):return handp((u,v,h),s)
 bone(hand,hp(0,0,0),hp(0,0,38),twist)
 # palm forms a cupped wedge, fingers arise from the distal row of metacarpals
 n=20;ring=[];palm=[]
 def ph(i):
  if i>10:i=20-i
  return [32,34,36.35,37.5,38.5,38,37,35,33,31.4,30][i]
 def vline(u):
  return -1.72*(u/13)**2-.49*(u/13)
 def metaw(i,h):
  ii=20-i if i>10 else i
  w=seq(ii,[(2,'index.01'+sf),(4,'middle.01'+sf),(6,'ring.01'+sf),(8,'little.01'+sf)])
  return blend(hand,w,smooth((h-ph(i)+9)/14))
 # per row h, radius, half-depth, square-off
 outline=[(-99,14,15,1),(-85,15.5,16,1),(-77,16.3,16.5,1),(-68,16.5,15.8,1),(-55,15.6,14.6,1),(-36,12.5,12,1),(-18,10.7,10.35,1),(-8,10.2,9.35,1),(-4,10.6,9.04,1),(0,10.3,8.7,.99),(4,10.9,8.7,.87),(12,13.9,9.1,.73),(21,15.75,8.6,.64),(28,16.65,7.29,.58),(34,17,6.13,.54),(40,17.04,5.27,.56),(45,17.04,4.52,.55)]
 for j,(baseh,rx,ry,powr) in enumerate(outline):
  row=[]
  for i in range(20):
   a=i*pi/10;ix=i if i<=10 else 20-i
   u=rx*sp(cos(a),powr);v=ry*sp(sin(a),powr)
   t=smooth((baseh-2)/28)
   u=lerp(u,rx*[1.04,.97,.741,.487,.231,-.016,-.27,-.513,-.737,-.95,-1][ix],t)
   if j<=12:
    h=baseh;v+=min(6,-baseh*.067) if baseh<0 else 0
    if baseh<-25:u+=1.45*sin((baseh+25)/70*pi)
    if 5<=baseh<=22:v-=max(0,u-5)*.23
    if j==11 and ix<=2:u+=2.4
   else:
    h=lerp(baseh,ph(i)+[-6,-2,2.5,6.5][j-13],smooth((baseh-25)/12))
    if j==16 and ix%2:h+=1.1
   # bulging knuckles, hollows over webbing and tapered heel pads
   if j>10:
    v+=t*vline(u)
    if ix not in [0,10]:
     if i<=10:v+=t*((1 if ix%2==0 else -.2) if j in [14,15] else .32)
     else:v-=t*(.05*abs(u)-.9+(.64 if ix%2==0 else 0))
    if j==16:
     depth=[0,3,4.46,3.22,4.51,3.26,4.3,3.09,3.9,2.61,0][ix]
     v=vline(u)+sgn(10-i)*depth
     if ix in [0,10]:h+=.65
   w=blend(blend(arm,twist,smooth((baseh+70)/65)),hand,smooth((baseh+9)/19)) if j<13 else metaw(i,h)
   if j in [10,11,12,13] and ix<=3:w=blend(w,'thumb.01'+sf,smooth((3.2-ix)/3.2)*[.4,.87,.76,.29][j-10])
   if baseh<0:
    unroll=radians(17)*smooth(-baseh/65)
    u,v=u*cos(unroll)-v*sin(unroll),u*sin(unroll)+v*cos(unroll)
   idx=A.v(hp(u,v,h),w,.48 if j<10 else .354)
   row.append(idx)
  palm.append(row)
 def auv(i,j):
  h=outline[j][0]
  if j>12:h=ph(i%20)+[-6,-2,2.5,6.5][j-13]
  return armart.uv(i,h)
 for j in range(len(palm)-1):
  for i in range(20):
   if j in [10,11] and (i in [18,19,0,1]):continue
   corners=[(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
   A.face([palm[b][a%20] for a,b in corners],armart.name,[auv(a,b) for a,b in corners],s<0)
 A.face(palm[0],'9e533b',flip=s<0)
 # Vertices in each finger root share their side with the neighbouring finger.
 last=palm[-1];mid=[last[0]]
 for i in [3,5,7]:
  pos=A.pts[last[i]].lerp(A.pts[last[20-i]],.5)+axes(s)[2]*2.05
  mid.append(A.v(pos,A.W[last[i]],.30))
 mid.append(last[10])
 def fingergeo(name,r0,start,matrices,lengths,rad,thumb=False):
  nn=len(r0);original=start;center=start.copy();p=hand;names=[];joints=[start.copy()]
  for k in range(3):
   point=center+matrices[k].col[2]*lengths[k]
   b=bone(name+'.0'+str(k+1)+sf,hp(*center),hp(*point),p)
   names.append(b);p=b;center=point;joints.append(point.copy())
  fingerbase[name+sf]=(matrices,joints,names)
  # rings at each joint, on both sides of the bend and at the rounded tips
  if thumb:
   prof=[(0,.86,.99,.10),(1,.084,1,.62),(1,.32,.968,1),(1,.72,.84,1),(1,.96,.91,1),(2,.18,.89,.86),(2,.44,.838,1),(2,.74,.78,1),(2,.90,.66,1),(2,.98,.39,1),(2,1.012,.16,1)]
  else:
   prof=[(0,.527,.93,1),(0,.718,.896,1),(0,.991,.97,1),(1,.345,.917,.85),(1,.545,.829,1),(1,.766,.837,1),(1,.988,.9,1),(2,.263,.841,.95),(2,.54,.79,1),(2,.777,.735,1),(2,.925,.57,1),(2,1,.26,1)]
  rings=[r0];ys=[0]
  for j,(k,t,scale,amt) in enumerate(prof):
   center=joints[k].lerp(joints[k+1],t)
   temp=matrices[k]
   if k==0 and thumb:w=blend(names[0],names[1],.04)
   elif k>0 and t<.35:w=blend(names[k-1],names[k],.52+t*1.96)
   elif k<2 and t>.75:w=blend(names[k],names[k+1],.48-(1-t)*1.91)
   else:w=names[k]
   radius=rad*scale
   row=[]
   for i in range(nn):
    a=2*pi*i/nn;cx=sp(cos(a),.91);cy=sp(sin(a),.92)
    if k==2 and t>.3 and cy>0:cy=sp(cy,.58)
    ry=radius*(1.075 if k<2 else 1.05)
    if k==2 and t>.79:ry*=.956
    if thumb and k==0:ry*=1.17
    new=center+temp.col[0]*(radius*cx)+temp.col[1]*(ry*cy)
    row.append(A.v(hp(*new),w,.299 if thumb else .274))
   rings.append(row)
   ys.append(([0,22,58,100] if thumb else [-15,35,65,100])[k]+t*([22,36,42] if thumb else [50,30,35])[k])
  A.patch(rings,'thumb' if thumb else 'fingers',lambda i,j:(i/nn,ys[j]/100),True,flip=s<0)
  A.face(rings[-1],'f5b78c',flip=s>0)
 for k,(u,h,rad,ls,spread) in enumerate(digits):
  ix=8-k*2;ic=3-k
  base=[mid[ic],last[ix-1],last[ix],last[ix+1],mid[ic+1],last[20-ix-1],last[20-ix],last[20-ix+1]]
  fingergeo(fingers[k],base,V((u,vline(u),h)),[orient(spread,ang+.7*(3-k)) for ang in [1.7,7.1,13.2]],ls,rad)
 base=[palm[10][i] for i in [0,1,2]]+[palm[11][2]]+[palm[12][i] for i in [2,1,0,19,18]]+[palm[11][18]]+[palm[10][i] for i in [18,19]]
 thumbdirs=[orient(48,39),orient(29,19),orient(22,10)]
 fingergeo('thumb',base,V((7.2,-1.3,7.4)),thumbdirs,[18.5,13.4,12.5],5.18,True)
