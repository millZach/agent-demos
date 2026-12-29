rig.data.pose_position='REST'
for a,X,W in [(0,'cmp0',465),(90,'cmp90',225),(180,'cmp180',465),(-90,'cmpL',225),(30,'cmp34',467)]:
    still(X,a,(0,563,423),846,W,846,samples=9)
still('cmpHead',0,(0,563,122),208,540,842,samples=9)
still('over',26,(0,559,263),684,538,617,elevation=72,persp=True,samples=6)
rig.data.pose_position='POSE'
scene.frame_set(8)
still('game',166,(0,565,412),1030,825,906,elevation=16,persp=True,samples=8)
scene.frame_set(6)
still('gamer',-153,(0,565,406),1010,752,840,elevation=16,persp=True,samples=7)
