p='build.py';s=open(p).read().replace('Z(-19.5*s)','Z(-16*s)').replace('pivot=22 if roll<=0 else -66','pivot=25 if roll<=0 else -76')
s=s.replace("  ank=W(s*(32+9*sin(pi*max(0,(ph-.58)/.42))),travel-d.y,685.1+d.z-clearance)","""  # Place the lowest actual sole vertex on the floor. Maintain a fixed pivot as the toes leave the ground.
  shoe=mesh['13  •  Trail boot '+l][0]
  sref=(shoe[shoe[:,2]>728]-[95*s,12,685])*[1,1,-1]
  support=min(sref@np.asarray(footrot.to_matrix())[2])
  ank=W(s*(32+9*sin(pi*max(0,(ph-.58)/.42)))+d.y*sin(radians(yaw)),travel-d.y*cos(radians(yaw)),floor+support-clearance)""")
s=s.replace("aim('UpperArm.'+l,Vector((s*.45,.44*swing+.1,-1)),s*15)","aim('UpperArm.'+l,Vector((s*(.39+.045*(1-swing**2)),.415*swing+.092,-1)),s*13)").replace("aim('Forearm.'+l,Vector((s*.427,.495*swing-.19,-1)),s*24)","aim('Forearm.'+l,Vector((s*((.455 if s<0 else .34)-.1*swing**2),.452*swing-.15,-1)),s*22)")
s=s.replace('rot(axis,s*56)','rot(axis,s*61)').replace('rot(axis,s*58)@q@Y(s*11)','rot(axis,s*63)@q@Y(s*15)')
s=s.replace("hands.pose(arm,l,'relaxed',.94)","""hands.pose(arm,l,'relaxed',.99)
  # light stagger in fingers on the return phase
  for i,fing in enumerate(('Little','Ring','Middle','Index')):
   phal=pb[fing+'2.'+l]
   phal.rotation_quaternion=phal.rotation_quaternion@X(6.8-1.1*i+1.9*sin(a*s))
  # With a raised thigh the hip attachments rotate out a little, in character space.
  lifted=max(0,-(knee-head).y/(u*1.0))
  if s==1:
   poseworld('Pouch',worldq['Hips']@Y(-4.9*lifted)@X(-15*lifted+1.5*sin(a-.53)))
  else:
   poseworld('Reel',worldq['Hips']@Y(7.2*lifted)@X(-14*lifted+1.2*sin(a-.58)))""").replace("  if s==1:pb['Pouch'].rotation_quaternion=X(4*sin(a-.7))@Y(2.8*cos(2*a))\n  else:pb['Reel'].rotation_quaternion=Z(3.3*sin(a-.5))@Y(2*sin(2*a))","")
s=s.replace(" for s,l in sides:hands.pose(arm,l,name)",""" for s,l in sides:
  hands.pose(arm,l,name)
  if name=='open':
   n='Thumb1.'+l
   pb[n].rotation_quaternion=basis[n].inverted()@Y(19*s)@basis[n]@pb[n].rotation_quaternion
   # keep the broad fan, with the centre finger extending the forearm
   for dig,angle in [('Index',2.5),('Middle',-2.25),('Ring',-3),('Little',-5)]:
    n=dig+'1.'+l
    pb[n].rotation_quaternion=basis[n].inverted()@Y(angle*s)@basis[n]@pb[n].rotation_quaternion""")
s=s.replace(" pb['Spine.01'].rotation_quaternion=X(18)"," pb['Spine.01'].rotation_quaternion=X(18)\n   for b,side in [('Reel',-1),('Pouch',1)]:pb[b].rotation_quaternion=basis[b].inverted()@Y(-side*12)@X(-39)@basis[b]").replace("pb['Forearm.'+l].rotation_quaternion=X(s*44)","pb['Forearm.'+l].rotation_quaternion=basis['Forearm.'+l].inverted()@X(-47)@basis['Forearm.'+l]")
open(p,'w').write(s)
