p='motion.py';s=open(p).read()
s=s.replace('bob=6.5+','bob=6.5+1.82*max(0,cos(2*a+2.01))**3+')
s=s.replace('arms(s,(sign*.268,elbow,-.925),(sign*(.246-.025*ext),fore,-.92),qc1,f)','''# Elbow clearance around the tool rack in the forward half of the swing
        sweep=.5-.5*cos(r+.16)
        spread=.280+(.125 if sign<0 else .063)*sweep
        arms(s,(sign*spread,elbow,-.925),(sign*(.223+.018*sweep),fore,-.92),qc1,f)''')
s=s.replace("turn(.4+min(0,apron)*.50+1.6*cos(r-1.18),-sign*(2.7+.78*sin(r-.96)),-4.7*cos(a-.48))","turn(-1.4+min(0,apron)*.39+1.2*cos(r-1.18),-sign*(1.4+.74*sin(r-.96)),-5.1*cos(a-.36))")
a=s.index("    for n in ('Pelvis'");b=s.index("        point=pose",a)
s=s[:a]+'''    # Shift the centre of gravity with the effort, keeping the soles where they are.
    phase={'open':0.,'fist':1.,'point':-.72,'relaxed':.2}[pose]
    d=Vector((3.3*phase,1.1*phase,-2.65-.87*phase))*S
    base=follow('Pelvis',turn(.4+.52*phase,-phase*.72,.8*phase),I,f,d)
    ribs=follow('Spine',turn(.3+.75*phase,-phase*.26,.57*phase),base,f)
    chest=follow('Chest',turn(.21+.83*phase,.67*phase,-1.08*phase),ribs,f)
    neck=follow('Neck',turn(.54*phase,.29*phase,-1.35*phase),chest,f)
    hd=follow('Head',turn(1.3*phase,-.71*phase,-1.6*phase),neck,f)
    for j in range(1,5):
        hd=follow('Braid.%02d'%j,turn(1.25+.86*j+.81*phase,j*.36*phase,0),hd,f)
    for s,sg in [('L',1),('R',-1)]:
        hip=joint('Pelvis')+d+base@(joint('Thigh.'+s)-joint('Pelvis'))
        targetfoot=pt((sg*76,615,730))
        qt,sh=ik(s,hip,targetfoot,I,base,f)
        follow('Apron.'+s,turn(-1.6-.74*phase,.44*phase),qt,f)
        follow('Hem.'+s,turn(.3+.33*phase,.41*phase),base,f)
        follow('Mallet' if sg<0 else 'Chisels',turn(.57*phase,0,0),base,f)
        clav=follow('Clavicle.'+s,turn(.75*phase,0,-sg*1.7*phase),chest,f)
''' +s[b:]
s=s.replace("sg*1,0),I,f)","sg*1,0),clav,f)")
s=s.replace("        hands.pose(arm,s,pose,frame=f)","""        hands.pose(arm,s,pose,frame=f)
        if point:
            for i in [1,2,3]:
                n='Thumb%d.'%i+s
                pb[n].rotation_quaternion @= turn(-4 if i==1 else 7 if i==3 else 0,0,-6*sg if i==1 else -2*sg)
                pb[n].keyframe_insert('rotation_quaternion',frame=f)
        if pose=='relaxed':
            hands.pose(arm,s,'relaxed',.78,frame=f)""")
open(p,'w').write(s)
p='toolbelt.py';s=open(p).read().replace('[-77.25,555.,322]','[-77.25,550.,322]').replace('[77.2,557.,374.]','[78.4,550.,374.]')
s=s.replace('    from apron import surface','    from apron import surface,skirt_w')
s=s.replace('W.append([blend(\'Pelvis\',name,ramp(305,329,h))]*len(row));G.append(row)','''W.append([blend(skirt_w(e),name,ramp(1.72,1.10,theta)) for e in row]);G.append(row)''')
s=s.replace('(2.85+b*.76)','(3.12+b*1.3)').replace('13.1 if sg>0 else 10.7','14.4 if sg>0 else 11.1')
s=s.replace('(1.15,355,0,10.),(.97,357,0,10.)','(1.15,355,0,10.),(1.,357,0,10.),(.904,357,0,9.8)')
s=s.replace('p[0]+=sg*ramp(1.54','p[1]-=ramp(1.54,.945,theta)*7.7\n                    p[0]+=sg*ramp(1.54')
open(p,'w').write(s)
p='stress.py';s=open(p).read().replace('z*.28,z*.82','z*.46,z*.82').replace('z*.13,-1.','z*.32,-1.').replace('turn(11 if deep else 4 if high else 0,0,0)','turn(19 if deep else 12 if high else 16 if name=="look" else 8,0,0)').replace('(.85 if name==', '(.65 if name==')
open(p,'w').write(s)
p='inspect_glb.py';s=open(p).read().replace("if o.type=='MESH']","if o.type=='MESH' and 'Icosphere' not in o.name]");open(p,'w').write(s)
