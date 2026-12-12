"""Local finishes for the landing bed and service gallery."""
from shading import *
import kit
def copy_surface(name,src):
    a=materials[name]=materials[src].copy();a.name=name
    return Nodes(a)
def input_of(g,name):
    return g.p.inputs[name].links[0].from_socket
def nonskid():
    # Raised pressings, directional swipes along the travel path, random
    # islands of oil and polish. Buffed high areas reflect the side lamps.
    for name,src in (('landing','deck'),('stepplate','tread')):
        g=copy_surface(name,src)
        v=g.nn('TexCoord').outputs['Object']
        rub=g.noise(g.vec(v,(1.81,.56,1)),4.94,6,.678,.347)
        swipe=g.noise(g.vec(v,(.16,1.43,1)),74,3,.672,.06)
        lines=g.noise(g.vec(v,(1.,.092,.568)),133,3,.623,.142)
        grain=g.noise(v,399,2,.601)
        n=g.mix(g.mix(rub,grain,.27),g.mix(swipe,lines,.519),.434)
        scour=g.ramp(n,[(.321,.01),(.47,.213),(.536,.434),(.627,.909)])
        old=input_of(g,'Base Color')
        buff=g.mix(old,color('504B47') if src=='tread' else color('948C7E'),scour)
        g.set(g.p,'Base Color',buff)
        rough=g.ramp(n,[(.336,.544),(.457,.409),(.536,.291),(.644,.213)])
        g.set(g.p,'Roughness',g.mix(input_of(g,'Roughness'),rough,.746))
        g.set(g.p,'Metallic',.656 if src=='deck' else .39)
        bump=g.nn('Bump')
        g.set(bump,'Normal',input_of(g,'Normal'));g.set(bump,'Height',g.mix(n,lines,.21))
        g.set(bump,'Distance',.00037);g.set(bump,'Strength',.437);g.set(g.p,'Normal',bump.outputs[0])
def spill(receivers):
    before=set(kit.col.objects)
    amber=(1,.604,.327);storm=(.471,.69,1)
    # Shielded deck lights along the side rails. Outward face lights the
    # wear strips. Inner reflector illuminates the compression linkages.
    for s in (-1,1):
        for y in (-3.767,-1.159,1.133,3.15):
            with space((s*2.034,y,0)):
                panel((0,0,.126),.274,.377,.142,.027,'trim',.012,'Z')
                panel((0,-.201,.139),.183,.056,.03,.021,'light',.008)
                for m in (-.091,.091):
                    bolt((m,.118,.203),.014,'Z','chrome',True)
            light((s*1.915,y,.225),(s*.832,y+.176,.391),2.34,.256,amber if y<0 else storm,width=.052).visible_glossy=False
        light((s*3.091,-3.624,.493),(s*.723,-1.741,.278),16.11,1.94,(1,.819,.681),width=.187)
        light((s*3.51,3.277,.913),(s*.893,1.758,.41),21.96,2.389,storm,width=.367).visible_glossy=False
    # Images of the gallery lamps fall in the exposed track in front of
    # the nose. Low height keeps the reflections clear of the windscreen.
    light((-1.972,-2.197,.88),(.926,-5.329,.044),9.89,1.234,amber,width=.317)
    light((-3.682,-1.22,1.12),(-1.26,-5.013,.057),12.8,1.732,(1,.729,.463),width=.32)
    light((2.766,1.81,1.52),(3.714,-4.232,.039),19.4,2.492,storm,width=1.133)
    light((3.68,7.09,3.27),(3.68,-2.264,.044),67.8,4.187,(.637,.791,1.),width=3.76)
    light((1.899,-3.007,.735),(1.51,-6.082,.023),7.05,.813,amber,width=.198)
    # Broad diffuse return from the surrounding bulkheads.
    for pos,target,power,width,height,col in [
        ((1.091,-5.782,3.451),(1.514,-5.494,0),52,4.39,2.,(1,.864,.729)),
        ((2.622,-8.889,3.08),(2.91,-8.19,.13),23,2.161,1.231,(.576,.716,1)),
        ((-2.954,1.427,3.077),(-6.169,3.507,2.21),139,2.291,3.691,(1,.767,.512)),
        ((-4.336,2.914,5.516),(-6.291,4.311,4.331),108,3.146,1.379,(1,.764,.527)),
        ((-.317,4.871,5.671),(1.614,8.88,4.37),265,7.177,2.519,(.511,.738,1.)),
        ((-1.1,-5.,4.053),(-.66,-3.733,7.618),136,3.21,2.767,(1,.843,.647))]:
        light(pos,target,power,width,col,width=height).visible_glossy=False


    for s in (-1,1):
        for y in (-2.28,2.04):
            # Narrow lamps catch the piston, retaining bolts and contact shoulder.
            o=light((s*2.242,y-.877,.549),(s*1.09,y,.328),5.04,.398,(.839,.864,1) if s==1 else (1,.774,.579),width=.138)
            o.data.spread=.923
    for o in set(kit.col.objects)-before:
        if o.type=='LIGHT':o.light_linking.receiver_collection=receivers
def gallery():
    # Limit the refinish to metalwork on this deck. Hardware in the
    # adjoining locker, helm and hangar keeps its own material.
    a=mat('lagging','837F7D',.704,.473)
    g=Nodes(a)
    v=g.nn('TexCoord').outputs['Object']
    curl=g.noise(g.vec(v,(.94,.73,1.)),32,3,.58,.234,1)
    crumple=g.vec(v,g.vec(curl,(.019,.032,.021)),'ADD')
    vor=g.nn('TexVoronoi',feature='DISTANCE_TO_EDGE')
    g.set(vor,'Vector',g.vec(crumple,(1.45,.861,1.13)));g.set(vor,'Scale',19.)
    crease=g.ramp(vor.outputs[0],[(.006,.16),(.093,.562),(.236,.652),(.399,.533)])
    wrink=g.noise(g.vec(crumple,(1.55,.713,1.33)),39,3,.611,.18)
    scratch=g.noise(g.vec(crumple,(1.4,.51,1.23)),131,2,.611,.117)
    # Slightly skewed tension lines run between the steel straps.
    spin=g.nn('VectorRotate',rotation_type='AXIS_ANGLE')
    g.set(spin,'Axis',(.74,0,-.673));g.set(spin,'Angle',.516)
    g.set(spin,'Vector',crumple)
    tension=g.noise(g.vec(spin.outputs[0],(.467,2.73,.54)),11.43,4,.561,.117)
    satin=g.ramp(tension,[(.244,.492),(.41,.611),(.465,.738),(.513,.233),(.56,.522),(.703,.634)])
    folded=g.mix(g.mix(wrink,crease,.482),scratch,.128)
    g.bump(g.mix(folded,satin,.818),.0093,.563)
    fb=g.mix(g.mix(wrink,scratch,.318),tension,.57)
    g.set(g.p,'Base Color',g.mix(g.ramp(fb,[(.303,'494849'),(.467,'61625F'),(.598,'787979'),(.732,'989894')]),g.ramp(crease,[(.166,.65),(.562,1.)]),.87,'MULTIPLY'))
    g.set(g.p,'Roughness',g.ramp(fb,[(.282,.543),(.527,.389),(.699,.317)]))
    for prop in g.p.inputs:
        if prop.name in ('Anisotropic','Anisotropic IOR Level','Anisotropy'):prop.default_value=.241
    for name,src in (('handwear','gold'),('return','copper')):
        rail=src=='gold'
        g=copy_surface(name,src)
        v=g.nn('TexCoord').outputs['Object']
        def difference(a,b):return g.math(a,b,'SUBTRACT')
        def delta(a,b):return g.math(difference(a,b),0,'ABSOLUTE')
        split=g.nn('SeparateXYZ');g.set(split,0,v)
        x,y,z=split.outputs
        oil=g.noise(v,6.2,4,.61,.343)
        chips=g.noise(g.vec(v,(1,.61,1.)),55,4,.626,.264)
        fine=g.noise(v,172,3,.572,.331)
        grain=g.mix(g.mix(oil,chips,.44),fine,.236)
        def near(value,w):
            return g.ramp(g.math(value,1/w),[(.17,1.),(.96,.0)])
        if rail:
            foot=near(delta(z,.079),.17)
            a=near(delta(z,.96),.116)
            upright=near(g.math(g.math(y,.72,'ADD'),1.0597,'PINGPONG'),.161)
            dirt=g.math(foot,upright,'MAXIMUM')
            tone=g.mix(input_of(g,'Base Color'),color('825222'),.25)
            tone=g.mix(tone,(.531,.61,.542,1),.92,'MULTIPLY')
            weather=g.math(grain,g.math(a,.073),'ADD')
            scuffed=g.ramp(weather,[(.545,.0),(.592,.783),(.656,1.)])
            c=g.mix(tone,g.mix(color('272620'),color('99958A'),chips),scuffed)
        else:
            # Condensate and heat stains occur beside the real clamps and elbows.
            yy=g.math(y,3.05,'FLOORED_MODULO')
            d=delta(yy,.58)
            for u in (1.47,2.267,2.513):
                d=g.math(d,delta(yy,u),'MINIMUM')
            dirt=near(d,.149)
            old=input_of(g,'Base Color')
            c=g.mix(old,color('6D5648'),.533)
            c=g.mix(c,g.ramp(grain,[(.31,.391),(.54,.89),(.691,1.19)]),.96,'MULTIPLY')
            patina=g.ramp(g.math(g.math(dirt,.172),grain,'ADD'),[(.542,.0),(.629,.423),(.737,.89)])
            c=g.mix(c,color('40544D'),patina)
        grime=g.math(dirt,g.ramp(grain,[(.33,.617),(.61,.102)]))
        g.set(g.p,'Base Color',g.mix(c,color('211D19'),grime))
        roughness=g.ramp(grain,[(.307,.627),(.512,.496),(.697,.344)])
        g.set(g.p,'Roughness',g.mix(input_of(g,'Roughness'),roughness,.818))
        g.set(g.p,'Metallic',.55 if rail else .693)
    g=copy_surface('meter','dial')
    g.set(g.p,'Emission Strength',.134)
    g.set(g.p,'Base Color',color('C28D4F'))
    remap={'dial':'meter','foil':'lagging','copper':'return','gold':'handwear'}
    for ob in kit.col.objects:
        if ob.type!='MESH':continue
        for ix,m in enumerate(ob.data.materials):
            if m.name in remap:ob.data.materials[ix]=materials[remap[m.name]]


def apron():
    # Curb, inboard service lugs and removable wear strip ahead of the
    # pressed tread. White alignment corners stop short of the guide rails.
    for sign in (-1,1):
        with space((2.14,-6.487,.017),scale=(sign,1,1)):
            panel((.931,0,0),1.926,.151,.079,.022,'titan',.009,'Z')
            for x in (.084,.612,1.291,1.773):
                bolt((x,0,.044),.021,'Z','gun',True)
                if x<1.5:box((x+.226,.009,.04),(.231,.067,.008),'brass',.003)
            panel((1.741,.113,.023),.266,.252,.046,.051,'trim',.006,'Z')
            bolt((1.756,.114,.051),.034,'Z','metal',True)
    for s in (-1,1):
        with space(scale=(s,1,1)):
            with space((1.796,-5.51,0)):
                for x,y,w,h in ((.142,.311,.104,.712),(-.087,-.009,.356,.09)):
                    panel((x,y,.008),w,h,.014,.011,'ivory',.002,'Z')
                for j in range(6):
                    box((.126+.012*sin(j),.112+j*.083,.016),(.041+.023*cos(j*7),.014,.005),'deck',.001)
            for y in (-5.932,-3.517):
                with space((4.709,y,0)):
                    slab((0,0,.061),[(-.232,.027),(-.09,.371),(.168,.378),(.194,.0)],.413,'trim',.018)
                    with space((-.168,-.033,.257),(.0,.353,.0)):
                        panel((0,-.183,0),.272,.287,.163,.023,'titan',.013)
                        panel((0,-.283,0),.199,.219,.061,.027,'gun',.007)
                        panel((0,-.32,0),.146,.17,.032,.017,'light',.004)
                        for i in (-1,1):
                            bolt((.104*i,-.272,-.097),.021,'Y','chrome')
                    panel((.0,.0,.042),.529,.627,.081,.045,'navy',.009,'Z')
                    for a in (-1,1):bolt((a*.204,-.224,.091),.027,'Z','metal',True)
    with space((.962,-5.896,0)):
        panel((0,0,.008),.314,.234,.016,.028,'trim',.004,'Z')
        panel((0,0,.018),.243,.152,.012,.018,'ink',.004,'Z')
        for a in (-1,1):bolt((.139*a,0,.016),.014,'Z','metal',True)
        pipe([(-.104,0,.019),(-.08,0,.076),(.081,0,.076),(.104,0,.019)],.017,'metal',.036)
