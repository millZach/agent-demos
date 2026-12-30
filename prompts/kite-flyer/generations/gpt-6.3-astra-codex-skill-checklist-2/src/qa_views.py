exec(open('audit.py').read())
rig.pose_position='REST';vl.update()
for a in (0,90,-90,180,35,-38,145):
 view('full'+str(a),(0,0,384),790,a,0,(860,1580))
for a in (0,90,-90,180,42):
 view('face'+str(a),(0,0,93),168,a,0,(900,900))
for s in (-1,1):
 for a in (0,180):
  view('palm%d_%d'%(s,a),(s*160,-11,319),170,a,0,(500,850))
for a in (0,90,180,-40):
 view('shoe'+str(a),(108,-18,688),153,a,0,(600,600))
for a in (0,80,180,-70):
 view('belt'+str(a),(0,0,360),246,a,0,(789,789))
for a in (0,180,60,-50):
 view('cloth'+str(a),(0,0,201),302,a,0,(905,604))
for f in (0,18,36,54):
 select('Hands',f)
 for y in (0,75,180):
  view('hands%d_%d'%(f,y),(165,-13,350),109,y,0,(512,512))
for f in (0,3,6,9,12,15,18,21):
 select('Walk',f)
 for a in (0,90):
  view('walk%d_%d'%(f,a),(0,0,390),780,a,0,(412,768))
 if f in [0,6]:
  view('game'+str(f),(0,0,380),847,160,12,(709,1040))
