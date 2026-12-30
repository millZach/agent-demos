if 'chest' in args:
 for i,az in enumerate([0,90,180,-36,137][:3]):
  shot('body'+str(i),(0,-12,185),360,az,[0,0,0,7,17][i],860,830,i>=3)
if 'legs' in args:
 for i,az in enumerate([0,90,180,-36]):
  shot('leg'+str(i),(0,-12,515),492,az,[0,0,0,10][i],610,1000,i==3)
if 'kit' in args:
 for i,az in enumerate([0,90,180,225,-70]):
  shot('waist'+str(i),(0,-14,349),242,az,[0,0,0,12,8][i],730,488,i>=3)
if 'hand' in args:
 for i,az in enumerate([0,180]):
  shot('hand'+str(i),(191,-32,358),168,az,[0,0,0,-14,14][i],620,780,i>=3)
if 'poses' in args:
 rig.animation_data.action=hands
 for i,az in enumerate([0,54,177]):
  for j,t in enumerate([7,27,48,67]):
   if i==1 and j not in (1,2):continue
   if i==2 and j==3:continue
   shot('p%d%d'%(j,i),(193,-37,370),121,az,[-1,-16,1][i],535,535,False,t,samples=7)
if os.path.exists('audit.py'):run('audit')
if 'walk' in args:
 rig.animation_data.action=walk
 for i,az in enumerate([90,0,180,-40]):
  for j,t in enumerate([[1,4,7,10,13,16,19,22],[1,7,13,19],[1,7,13],[2,9,15]][i]):
   shot(f'walk{i}_{t}',(0,-4,378),770,az,0,390,610,False,t,samples=4)
run('motion')
if 'compare' in args:
 rig.animation_data.action=hands
 for i,az in enumerate([0,90,180]):
  shot('cmp'+str(i),(0,-11,380.5),761,az,0,[500,243,500][i],761,False,65,samples=12)
 shot('cmp3',(0,-15,100),205,0,0,670,710,False,64,samples=14)
 rig.animation_data.action=walk
 for i,az in enumerate([-28,180,67]):
  shot('run'+str(i),(0,-15,378),803,az,6 if i!=1 else 15,675,1080,True,[10,8,2][i],samples=10)
if 'hands2' in args:
 rig.animation_data.action=hands
 for i,az in enumerate([0,70,150,-93]):
  for j,t in enumerate([4,21,41,61]):
   if i>0 and j not in [1,2]:continue
   shot(f'hh{i}{j}',(192,-40,368),125,az,[-2,-12,0,-30][i],520,530,False,t,samples=7)
if 'finecheck' in args:run('handcheck')
if 'pad' in args:
 rig.animation_data.action=walk
 for i,az in enumerate([0,80,130,-34]):
  shot('pad'+str(i),(0,-12,507),320,az,[0,0,14,-16][i],710,510,False,[3,20,19,14][i],samples=8)
