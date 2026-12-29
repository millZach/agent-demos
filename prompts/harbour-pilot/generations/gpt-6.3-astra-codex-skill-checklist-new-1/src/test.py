if 'review' in args:
    obj.data.pose_position='REST';bpy.context.view_layer.update()
    for name,deg in [('Front',0),('Left',90),('Right',-90),('Back',180),('Angle',-34)]:shot(name,deg,(0,574,423),846,472 if deg%180==0 else 410,846,0,30)
    for name,deg in [('Portrait',0),('Profile',90),('Cheek',38),('Nape',159)]:shot(name,deg,(0,559,72),113,476 if deg%180==0 else 544,460,0,42)
    shot('Collar',0,(0,540,183),186,550,465,0,34)
    shot('Belt',-22,(0,525,321),241,572,572,0,30)
    shot('Hem',36,(0,566,546),205,620,405,0,30)
    for s in (1,-1):
        for a in (0,180):
            shot('Palm%d_%d'%(s,a),a,(166*s,586,383),116,335,351,0,35)
    for a in (0,90,180):
        shot('Boot%d'%a,a,(70,552,731),210,364,460,0,30)
    shot('Top',0,(0,570,56),280,540,341,89,12)
    obj.data.pose_position='POSE'
    at(4);shot('Game',151,(0,570,415),910,500,910,12,24)
    for j in range(0,32,4):
        at(j)
        for a in (0,90):shot('wk%02d_%d'%(j,a),a,(0,573,422),850,258,497,0,10)
elif 'stress' in args:
    f0=anim('Stress')
    for i in range(7):
        at(i)
        if i==6:
            o=next(me for me in meshes if me.data.shape_keys)
            for sk in list(o.data.shape_keys.key_blocks)[1:]:sk.value=1
        if i<4:
            for a in (0,70,145):shot('stress%d_%d'%(i,a),a,(0,574,403 if i!=2 else 342),860 if i!=2 else 1000,342,700,0,12)
        elif i==5:
            for a in (0,80,160):shot('fist%d'%a,a,(163,572,378),99,435,431,0,32)
        else:
            for a in (0,45 if i==6 else -75):shot('expression%d_%d'%(i,a),a,(0,560,83),137,475,500,0,32)
else:
    for j in (0,4,8,12,16,20,24,28):
        at(j)
        for a in (0,90):shot('walk_%02d_%d'%(j+1,a),a,(0,560,422),850,345,670,0,5)
        if j in (0,8,16):
            shot('walk_%02d_40'%(j+1),40,(0,566,422),850,531,985,0,14)
            shot('walk_%02d_180'%(j+1),180,(0,566,422),850,531,985,0,14)

