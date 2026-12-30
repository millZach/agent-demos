import ast
contacts=ast.literal_eval(open('work/contacts').read())
def walk():
 newact('Walk')
 for frame in range(1,28):
  k=frame-1
  t=k*2*pi/26
  M={}
  sway=8.7*sin(t-.064)
  hip=[sway,-1.62*cos(2*t+.74),contacts[k][4]]
  M['Pelvis']=az(-6.45*cos(t-.05))@ay(2.71*sin(t-.12))@ax(-1.1+1.21*sin(t*2-.9))
  M['Spine']=az(-2.7*cos(t-.26))@ay(.51*sin(t+.32))@ax(-2.5+1.24*sin(t*2-.48))
  M['Ribs']=az(2.64*cos(t-.16))@ay(-1.04*sin(t-.29))@ax(-3.22+.9*sin(t*2-.72))
  M['Chest']=az(5.58*cos(t-.24))@ay(-1.87*sin(t-.31))@ax(-3.21+1.02*sin(t*2-.9))
  M['Neck']=az(2.91*cos(t-.18))@ay(-.89*sin(t-.42))@ax(-2.16+1.1*sin(t*2-1.04))
  M['Head']=az(1.38*cos(t-.46))@ay(-.53*sin(t-.51))@ax(-1.4+.76*sin(t*2-1.23))
  for j in range(3):
   M['Braid.0'+str(1+j)]=ay((3.45+2*j)*sin(t-.82-.51*j))@ax(-6-j*1.62+3.12*sin(t*2-1.7-.44*j))@az(cos(t-.45)*3)
  for s in [1,-1]:
   phase=(k+(0 if s==1 else 13))%26
   p=phase/26
   u=p*2*pi
   S=sn(s)
   th='Thigh'+S;sh='Shin'+S;ft='Foot'+S;toe='Toe'+S
   y,d,pitch,toeAngle,_=contacts[phase]
   footX=s*(35.6+6.4*max(0,-sin(u-.24))**2)
   d+=[-1.66,-.81,-.21,0,0,0,0,0,0,0,0,0,0,.05,.59,-1.43,-1.85,-.54,0,0,0,0,0,0,0,0][phase]
   ankle=Vector((footX,y,d))
   origin=Vector(B['Pelvis'][0]);h=origin+Vector(hip)+M['Pelvis']@(Vector(B[th][0])-origin)
   L1=dr(th).length;L2=dr(sh).length
   vec=ankle-h
   along=vec.normalized()
   pole=Vector((s*.14,-1,0))
   pole=(pole-along*along.dot(pole)).normalized()
   j=(L1**2+vec.length**2-L2**2)/(2*vec.length)
   knee=h+j*along+sqrt(max(0,L1**2-j**2))*pole
   M[th]=turn(knee-h,-s*2.1)@align(dr(th),knee-h)
   M[sh]=turn(ankle-knee,-s*2.8)@align(dr(sh),ankle-knee)
   M[ft]=az(-s*4.43)@ax(pitch)
   M[toe]=az(-s*4.43)@ax(pitch+toeAngle)
   # Follow the advancing knee and carry the canvas in the return phase
   ang=math.degrees(math.atan2(h.y-knee.y,knee.z-h.z))
   M['ApronFront'+S]=az(-3.2*cos(t))@ax(max(-1,ang*.83+2.41)+1.9*sin(u-.5))@ay(s*1.4)
   M['ApronBack'+S]=az(-3.2*cos(t))@ax(min(.6,ang*.77-2.8)+1.34*sin(u-.86))@ay(s*.5)
   n='Clavicle'+S
   M[n]=az(6.35*cos(t-.25))@ay(-1.73*sin(t-.18))@ax(-3.4)
   swing=cos(u-.18)
   A='UpperArm'+S;F='Forearm'+S;W='Twist'+S;H='Hand'+S
   # arc around the belt tools during passing
   passby=abs(sin(u-.15))**2
   malletside=(s==-1)*(1.0-.56*max(0,cos(u-.08)))
   out=33.3+3.4*max(0,-cos(u-.18))**2*(s==-1)+1.35*sin(u-.91)+2.1*passby+2.8*malletside
   f=9+34.9*swing
   armDir=Vector((s*out,f,sqrt(dr(A).length_squared-out*out-f*f)))
   M[A]=turn(armDir,-s*22.45)@align(dr(A),armDir)
   out=22.53+2.15*cos(u-.58)+6.38*passby+4.4*malletside
   f=-20.5+34.7*cos(u-.38)-6*max(0,-swing)
   lowerDir=Vector((s*out,f,sqrt(dr(F).length_squared-out*out-f*f)))
   R=align(dr(F),lowerDir)
   M[F]=turn(lowerDir,-s*32.8)@R
   M[W]=turn(lowerDir,-s*77.4)@R
   handDir=Vector((s*(.101-.021*cos(u)+.075*passby),f/119-.086+.072*sin(u-.31),1)).normalized()
   M[H]=turn(handDir,-s*(82+4.5*sin(u-.65)))@align(dr(H),handDir)
   for n,r in digital(s,'walk').items():M[n]=M[H]@r
   n='Mallet' if s==-1 else 'Pouch'
   M[n]=M['Pelvis']@ax((.64 if s==1 else .74)*max(0,ang)+1.12*sin(u-.84))@ay(s*1.28)
  pose(frame,M,hip)
 sc.frame_start=1;sc.frame_end=27
 for i,n in [(1,'Left heel'),(8,'Passing R'),(14,'Right heel'),(21,'Passing L'),(27,'Loop')]:act.pose_markers.new(n).frame=i
 sc.frame_set(1);bpy.context.view_layer.update()
walk()

