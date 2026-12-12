import kit
from kit import *
from hull import *
from hangar import *
from passage import *
from machinery import *
from bridge import *
from render_final import *
def blend(a,b,t):
    if type(a)==tuple:return V(a).lerp(V(b),t)
    return a+(b-a)*t
def smooth(t):
    t=max(0,min(1,t));return t*t*(3-2*t)
def dolly(f,keys):
    # Cubic Hermite dolly. Tangents are in metres per frame.
    for (a,p,v),(b,q,w) in zip(keys,keys[1:]):
        if f<=b:
            t=(f-a)/(b-a)
            return V(p).lerp(V(q),smooth(t))+(b-a)*t*(1-t)*((1-t)*V(v)-t*V(w))
    return V(keys[-1][1])
def travel(t):
    return t*.48+.52*smooth(t)
def key(ob,key,f,val=None):
    if val is not None:setattr(ob,key,val)
    ob.keyframe_insert(key,frame=f)
sections=[(1,120,'01 • Homebound'),(121,240,'02 • Registry'),(241,360,'03 • Dock'),(361,480,'04 • Lockers'),(481,600,'05 • Turbine hall'),(601,750,'06 • Conn'),(751,900,'07 • Departure')]
def animate_camera(idx,func):
    a,b,name=sections[idx]
    cam=camera(name)
    mark=scene.timeline_markers.new(name,frame=a)
    mark.camera=cam
    for f in range(a,b+1):
        t=(f-a)/(b-a)
        func(cam,travel(t),f)
        key(cam,'location',f);key(cam,'rotation_quaternion',f);key(cam.data,'lens',f);key(cam.data,'shift_x',f);key(cam.data,'shift_y',f)
        if cam.data.dof.use_dof:key(cam.data.dof,'focus_distance',f)
    return cam
def daylight(ob,fromf,to,angle=.17):
    v=ob.rotation_euler.copy()
    for f,i in ((fromf,0),(to,1)):
        ob.rotation_euler=(v.x+angle*i*.45,v.y,v.z+angle*i)
        key(ob,'rotation_euler',f)
def orbit(ref):
    sun=hull(True)
    matchcam(ref);planet(ref)
    # The outer sill, hangar, lighting, landing gear and animation are a single
    # linked collection. A pi yaw puts local +Y toward space, local -Y inboard.
    linked=empty('Port 09   •   shared pressure bay')
    linked.instance_type='COLLECTION'
    linked.instance_collection=bpy.data.collections['03   DOCK']
    linked.location=(-21,-16.6,-4.42);linked.rotation_euler.z=pi
    for ob in kit.col.objects:
        if ob.name.startswith(('Hydrosphere','Stratosphere')):
            key(ob,'location',120)
            key(ob,'location',751,ob.location+V((0,0,-1475)))
    def opening(cam,t,f):
        p=V(basis(14.3-6.7*t,21-2.7*t,0)[2])*(340-24*t)
        pose(cam,p,(0,0,-.18),62,45+4.8*t)
    def skim(cam,t,f):
        p=blend((56,-52,23),(-15.19,-54.9,-.74),t)
        focus=blend((35,-19,9.24),(-22.01,-29.61,-.97),t)
        p.z+=2.86*sin(pi*t);p.y+=7.4*sin(pi*t)
        focus.z+=4.27*sin(pi*t)
        pose(cam,p,focus,46-8*t,9-8*t,focus=(p-focus).length,stop=4.5)
    def close(cam,t,f):
        p=V(basis(-10.7-28.7*t,22-5.5*t,0)[2])*(314-45*t)
        pose(cam,p,(-4.1,0,.36),59,52+10.5*t,-.011-.09*t,.029+.097*t)
    animate_camera(0,opening)
    animate_camera(1,skim)
    animate_camera(6,close)
    daylight(sun,1,900,.063)
    # Timed ignition reflected by the inner collars
    socket=materials['drive'].node_tree.nodes.get('Principled BSDF').inputs['Emission Strength']
    for f,p in [(1,7.9),(750,3.9),(795,3.85),(840,7.91),(884,11.83),(900,12.5)]:key(socket,'default_value',f,p)
    # The side emitters and aft grille rise together, leaving the individual
    # cells legible even when the light is reflected up the side of each cowl.
    tint=materials['drive'].node_tree.nodes.get('Principled BSDF').inputs['Emission Color']
    base=tuple(tint.default_value)
    for f,q in [(1,base),(750,base),(751,(.032,.136,.311,1)),(805,(.052,.225,.643,1)),(865,(.087,.363,.957,1)),(900,(.09,.38,1.,1))]:
        key(tint,'default_value',f,q)
    for ob in kit.col.objects:
        if ob.type=='LIGHT' and ob.location.x < -90 and ob.data.type=='POINT':
            for f,n in ((1,782),(150,534),(750,112),(804,204),(883,1250),(900,1471)):key(ob.data,'energy',f,n)
def door(x,y,begin,end,initial=.36):
    for s in (-1,1):
        ob=empty('Pressure door   '+str(s))
        with node(ob):
            panel((0,0,1.151),.61,2.11,.093,.067,'trim',.009)
            plate((0,-.044,1.147),.556,1.906,'bone',.04,.059)
            box((-s*.279,-.062,1.145),(.047,.04,1.873),'gun',.005)
            for z in (.419,1.85):
                for k in (-1,1):box((-s*.157+.048*k,-.069,z),(.048,.006,.154),'ivory',.001,(0,.31,0))
            box((-s*.176,-.076,1.27),(.076,.019,.036),'led',.004)
            grill((0,-.071,.745),.321,.176,count=5)
        for f,i in ((begin,initial),(end,.655)):
            key(ob,'location',f,(x+s*(.304+i),y,0))
def dock(ref):
    car,bod=hangar()
    socket=materials['run'].node_tree.nodes.get('Principled BSDF').inputs['Emission Strength']
    for f,p in [(1,37),(89,21),(144,5),(188,.028)]:key(socket,'default_value',f,p)
    for f in range(1,363):
        if f<241:
            u=(f-1)/240
            x=13.6*(1-u)**2
            y=63.4-40.1*u-7.5*(u**4)
            z=3.49-2.125*smooth(u)
            yaw=radians(-35+35*smooth(u))
        else:
            t=min(1,max(0,(f-241)/82))
            x=yaw=0
            y=15.8*(1-(1.5*t-.5*t**3))
            u=min(1,max(0,(f-250)/87))
            z=1.365*(1-u*u*(2.57-1.57*u))
        key(car,'location',f,(x,y,z))
        key(car,'rotation_euler',f,(0,0,yaw))
        flex=0.066*(1-smooth((f-337)/7))+.008*exp(-max(f-344,0)*.246)*sin(max(f-344,0)*.602)
        key(bod,'location',f,(0,0,flex))
    group('03   Daylight')
    hangcam(ref);planet(ref,.169,.302)
    # Same world-space keys as the exterior, in the local frame of the dock.
    # Only the bay camera needs a second copy of daylight.
    with space((0,0,0),(0,0,pi)):
        light((36,111,55),(0,0,1),.887,.035,(1,.912,.79),'SUN')
        daylight(light((68,112,62),(0,0,0),3.49,.128,(1,.912,.829),'SUN'),1,900,.063)
        light((-77,-114,3),(0,0,0),.324,.276,(.772,.821,1),'SUN')
        light((-40,-70,120),(0,0,0),.826,.49,(.71,.79,1),'SUN')
    def track(cam,t,f):
        a=smooth((f-241)/119)
        pos=blend((2.573,-6.439,2.317),(5.51,-13.31,2.61),.22*t+.78*a)
        y=15.8*(1-(1.5*min(1,(f-241)/82)-.5*min(1,(f-241)/82)**3))
        tgt=V((-1.16*a,y,1.955+1.04*(1-smooth((f-252)/83))))
        pose(cam,pos,tgt,49-7*t,focus=max(5,(pos-tgt).length-1.42),stop=5.4)
    animate_camera(2,track)
def crew(ref):
    passage()
    if '05   PLANT' in bpy.data.collections:
        landing=empty('Engineering   |   common doorway')
        landing.instance_type='COLLECTION'
        landing.instance_collection=bpy.data.collections['05   PLANT']
        landing.rotation_euler.z=.391
        landing.location=V((0,8.14,0))-M.Rotation(.391,3,'Z')@V((-1.957,-3.012,0))
    else:
        hatch(8.14)
    passcam(ref)
    hatch(-.458)
    door(0,-.453,359,390,.204)
    flush()
    def track(cam,t,f):
        u=(f-361)/119
        y=-1.695+4.73*t+3.775*smooth((u-.535)/.471)
        end=smooth((u-.739)/.261)
        e=sin(pi*t)
        x=-.029+.154*e
        pos=V((x+.017*end,y,1.204+.07*t+.142*end))
        if f>=469:
            # The two cameras share position and velocity in passage coordinates.
            pos=dolly(f,[(469,(.010485,6.115223,1.37120),(-.002216,.09623,.00670)),
                         (481,(-.009157,6.942103,1.416),(.00028,.05636,0))])
            y=pos.y
        look=smooth((t-.079)/.386)*(1-smooth((t-.454)/.312))
        target=V((-.061-.858*look,y+3.05-1.561*look,1.198+.242*look))
        target=target.lerp(pos+V((.127,3.05,-.1474)),end)
        lens=36.9-4.49*sin(t*pi)+2.1*t
        lens=blend(lens,39.,smooth((f-473)/7))
        # Pull focus onto the hanging harness as the camera passes the jamb.
        chest=(V((-.612,2.067,1.48))-pos).dot((target-pos).normalized())
        rack=blend(2.71-1.62*look+.53*t+3.33*end,max(1.07,chest),look*look)
        pose(cam,pos,target,lens,focus=rack,stop=5.6)
    animate_camera(3,track)
def plant(ref):
    engineering()
    with space((-1.957,-3.012,0),(0,0,-.391)):
        hatch(0)
        for j in range(2):
            panel((0,-.509-.939*j,.003),1.191,.939,.031,.035,'tread',.005,'Z')
        for j in (-1,1):
            box((j*.98,0,1.267),(.454,.263,2.551),'navy',.044)
    engcam(ref)
    door(-.385,10.18,545,593,0)
    flush()
    group('05   Link')
    for groupname in ('06   CONN','06   Horizon'):
        inst=empty('To bridge • '+groupname)
        inst.instance_type='COLLECTION';inst.instance_collection=bpy.data.collections[groupname]
        inst.location=(-.385,13.78,.002)
    flush()
    def track(cam,t,f):
        a=smooth((t-.474)/.467)
        pos=dolly(f,[(481,(-2.422,-4.116,1.416),(.022,.052,.0)),
                     (501,(-1.923,-2.962,1.401),(.046,.057,-.001)),
                     (516,(-.616,-1.928,1.349),(.066,.109,.0)),
                     (529,(-.313,.014,1.367),(.004,.198,.001)),
                     (552,(-.268,4.733,1.368),(-.004,.199,-.001)),
                     (578,(-.468,9.12,1.321),(-.004,.129,-.001)),
                     (590,(-.501,10.158,1.316),(0,.033,.0)),
                     (600,(-.501,10.333,1.316),(0,.008,.0))])
        focus=dolly(f,[(481,(1.173,3.675,1.001),(-.048,-.102,.008)),
                       (501,(1.316,1.736,1.179),(-.043,-.072,.005)),
                       (517,(.982,.578,1.224),(-.023,.011,.003)),
                       (527,(.928,1.948,1.281),(.011,.217,.002)),
                       (550,(.842,7.492,1.382),(-.036,.239,.0)),
                       (570,(-.299,11.253,1.313),(-.026,.153,-.004)),
                       (600,(-.449,14.903,1.063),(0,.009,.0))])
        dist=6.57-4.084*smooth((f-481)/34)+1.533*smooth((f-518)/59)
        pose(cam,pos,focus,39-(5*sin(t*pi)+2*t)*smooth((f-481)/8),focus=dist,stop=5.1)
    animate_camera(4,track)
def gangway():
    with space((.385,-13.78,0)):
        for s in (-1,1):
            box((-.385+.823*s,11.51,1.15),(.146,1.99,2.6),'ivory')
            conduit((-.385+.684*s,10.663,.932),(-.385+.684*s,12.397,.932),.021,'gold')
        box((-.385,11.38,2.482),(1.74,2.321,.113),'trim')
        for y in (11.178,):lamp((-.385,y,2.238),.302,.514,10.5)
        for j in [-1,1]:
            box((-.385+.77*j,11.07,1.18),(.162,.19,2.499),'trim',.018)
            for y in (10.671,12.267):beam((-.385+.684*j,y,.932),(-.385+.76*j,y,.932),.064,.04,'brass',.004)
        for i in (-1,1):
            with space((-.385+i*.748,11.642,1.29),(0,0,-i*pi/2)):
                for x in (-.247,.23):
                    for z,h in [(-.537,.657),(.142,.675),(.842,.712)]:
                        plate((x,0,z),.469,h,'bone' if z==.142 else 'ivory',.041,.011)
                grill((-.103,-.029,-.679),.299,.177)
                if i>0:label((.09,-.026,.116),'BRIDGE    /    01',.058,'trim')
                for x in (-.444,.344):
                    box((x,-.052,-.361),(.035,.117,.089),'brass',.005)
                    bolt((x,-.124,-.361),.01)
        for h in (11.07,12.169):
            rim((-.385,h,1.213),1.624,2.634,.143,.195,.108,'trim',.011)
            for i in (-1,1):
                for j in range(5):bolt((-.385+.739*i,h-.076,.272+j*.438),.014,'Y','metal',True)
    flush()
def conn(ref):
    sun=bridge()
    gangway()
    bridgecam(ref);group('06   Horizon');planet(ref,.21,.193)
    daylight(sun,601,750,.21)
    def track(cam,t,f):
        pos=blend((-.116,-3.439,1.316),(.116,-.879,1.596),t)
        tgt=blend((-.064,1.131,1.063),(.016,1.58,1.661),t)
        pose(cam,pos,tgt,37-5*t,focus=4.019-1.834*t,stop=5.1)
    animate_camera(5,track)
def build(which):
    refs={}
    which=set(which) | ({3} if 1 in which else set()) | ({5,6} if {4,5} & set(which) else set())
    for k,func in [(3,dock),(1,orbit),(6,conn),(5,plant),(4,crew)]:
        if k not in which:continue
        print('BUILD',k,'available MiB',checkmem(),flush=True)
        ref=refs[k]=camera('Study '+str(k))
        func(ref)
        flush()
        # Stage the view layer after choosing a shot. See render_final.prepare.
    return refs
