# Diagnostic poses, exported to the inspection build only.
test=action('Test')
for f,name in enumerate(['sprint','squat','overhead','twist','look','fist','blink','vowels','half'],1):
    deep=name=='squat';run=name=='sprint';high=name=='overhead'
    d=Vector((0,55 if deep else 0,-152 if deep else -55 if run else 0))*S
    plant=turn(14 if deep else 8 if run else 0)
    follow('Pelvis',plant,I,f,d)
    body=turn(25 if deep else 16 if run else -4 if high else 0,0,35 if name=='twist' else 0)
    follow('Spine',plant.slerp(body,.55),plant,f);follow('Chest',body,plant.slerp(body,.55),f)
    at=turn(4 if deep else -16 if high else 0,0,-50 if name=='look' else 44 if name=='twist' else 0)
    follow('Neck',body.slerp(at,.39),body,f);follow('Head',at,body.slerp(at,.39),f)
    for i in range(1,5):
        q=turn(19 if deep else 12 if high else 16 if name=="look" else 8,0,0)
        follow('Braid.%02d'%i,q,at if i==1 else q,f)
    for s,z in [('L',1),('R',-1)]:
        c=body@turn(0,-z*28 if high else 0,0)
        follow('Clavicle.'+s,c,body,f)
        u=body@turn(0,-z*142 if high else 0,0)
        if high:
            follow('UpperArm.'+s,u,c,f);follow('Forearm.'+s,u,u,f);follow('Hand.'+s,u,u,f)
        elif run:arms(s,(z*.46,z*.82,-.68),(z*.32,-1.,-.1-z*.68),c,f)
        elif deep:arms(s,(z*.46,-1.,-.34),(z*.17,-.98,.18),c,f)
        else:
            for n,parent in [('UpperArm',c),('Forearm',body),('Hand',body)]:follow(n+'.'+s,body,parent,f)
        if deep or run:
            hip=joint('Pelvis')+d+plant@(joint('Thigh.'+s)-joint('Pelvis'))
            ankle=pt((z*83,615,730) if deep else (z*33,621-z*165,668 if z==1 else 576))
            qt,ql=ik(s,hip,ankle,turn(0 if deep else 6 if z>0 else 52),plant,f)
            ang=math.degrees(qt.to_euler().x)
            follow('Apron.'+s,turn(min(0,ang)-4),qt,f)
            follow('Hem.'+s,turn(max(0,ang)+2),plant,f)
            follow('Mallet' if z<0 else 'Chisels',turn(min(0,ang)*.76,-z*10),plant,f)
        else:
            for n in ['Thigh','Shin','Foot','Apron','Hem']:follow(n+'.'+s,I,I,f)
            follow('Mallet' if z<0 else 'Chisels',I,I,f)
        hands.pose(arm,s,'fist' if name=='fist' else 'relaxed',frame=f)
    head.blink(arm,1 if name=='blink' else .5 if name=='half' else 0,frame=f)
    head.jaw(arm,.85 if name=='vowels' else 0,frame=f)
bind(walk)
