"""An optional, fully procedural portrait set. Independent of the character asset."""
from atelier import *
from random import Random
NIGHT='91   /   Observatory'
def heavens():
    sky=bpy.data.worlds.new('Aurora • the Mirrormere')
    sky.use_nodes=True
    tree=sky.node_tree;tree.nodes.clear()
    def node(typ,x,y,name=''):
        n=tree.nodes.new('ShaderNode'+typ);n.location=x,y;n.label=name
        return n
    def feed(socket,v):
        if hasattr(v,'node'): tree.links.new(v,socket)
        else: socket.default_value=v
    def math(op,a,b,x,y):
        n=node('Math',x,y);n.operation=op;feed(n.inputs[0],a);feed(n.inputs[1],b);return n.outputs[0]
    def mixrgb(op,a,b,f,x,y):
        n=node('MixRGB',x,y);n.blend_type=op
        for sock,v in zip(n.inputs,(f,a,b)): feed(sock,v)
        return n.outputs[0]
    def grad(t,stops,x,y,name):
        n=node('ValToRGB',x,y,name);r=n.color_ramp;r.interpolation='EASE';r.elements.remove(r.elements[1])
        for i,(p,c) in enumerate(stops):
            e=r.elements[0] if not i else r.elements.new(p)
            e.position=p;e.color=(*rgb(c),1)
        feed(n.inputs[0],t);return n.outputs[0]
    def clouds(vec,s,detail,x,y):
        sc=node('VectorMath',x,y);sc.operation='MULTIPLY'
        feed(sc.inputs[0],vec);feed(sc.inputs[1],s)
        n=node('TexNoise',x+200,y)
        feed(n.inputs[0],sc.outputs[0]);feed(n.inputs['Scale'],1.0)
        feed(n.inputs['Detail'],detail);feed(n.inputs['Roughness'],.62)
        n.inputs['Distortion'].default_value=.31
        return n.outputs['Fac']
    coord=node('TexCoord',-1360,0)
    uv=coord.outputs['Window']
    separate=node('SeparateXYZ',-1170,30);feed(separate.inputs[0],uv)
    wide,height=separate.outputs['X'],separate.outputs['Y']
    dusk=grad(height,[(0,'181134'),(.11,'312158'),(.206,'674684'),(.266,'bc8ccd'),(.34,'805098'),(.50,'492873'),(.69,'312151'),(.85,'211641'),(1,'100f29')],-815,430,'Lavender horizon')
    storm=clouds(uv,(2.9,6.1,2.),8.,-1164,-245)
    neb=grad(storm,[(.12,'020516'),(.36,'171339'),(.49,'442863'),(.60,'9658a7'),(.65,'ea99db'),(.72,'ffebdb'),(.9,'fffaff')],-672,-110,'Stardust')
    col=mixrgb('MULTIPLY',dusk,neb,.39,-235,390)
    col=mixrgb('ADD',col,neb,.4,18,330)
    silk=clouds(uv,(63.,3.4,2.),4.,-1160,-620)
    stream=grad(silk,[(.32,'010119'),(.43,'0c3476'),(.51,'298d9a'),(.59,'5cf4d9'),(.72,'a68cef')],-672,-482,'Silk curtains')
    skew=math('MULTIPLY',wide,.066,-860,-910)
    lifted=math('ADD',height,skew,-602,-928)
    mask=grad(lifted,[(.88,'000000'),(.948,'f1f1f1'),(.982,'adadad'),(1,'67566f')],-382,-823,'North')
    hush=grad(wide,[(0,'000000'),(.42,'060606'),(.65,'ffffff'),(.90,'282334'),(1,'000000')],-402,-1118,'East')
    veil=mixrgb('MULTIPLY',mask,hush,1.,-99,-802)
    aurora=mixrgb('MULTIPLY',stream,veil,1.,145,-412)
    col=mixrgb('ADD',col,aurora,1.,380,220)
    # Stretched ridges form the shallow, broken reflection below the horizon.
    coarse=clouds(uv,(3.9,118.,2.),4.3,-1030,-1505)
    fine=clouds(uv,(16.,332.,2.),3.,-1030,-1845)
    lake=grad(coarse,[(.26,'120f31'),(.42,'2c2461'),(.56,'513580'),(.638,'aa69b1'),(.69,'e0a2b1'),(.73,'fff3d5')],-564,-1510,'Mirrormere')
    ripples=grad(fine,[(.49,'000000'),(.58,'110b32'),(.65,'965292'),(.7,'f3a2eb'),(.74,'ffe7d4')],-505,-1910,'Water glints')
    reflection=grad(wide,[(0,'261245'),(.135,'6bc7cb'),(.28,'553597'),(.56,'432369'),(.768,'258e9a'),(.83,'d885c1'),(1,'3c2664')],-91,-1590,'Scattered light')
    wave=mixrgb('ADD',lake,ripples,.78,194,-1618)
    wave=mixrgb('MULTIPLY',wave,reflection,.64,409,-1517)
    wave=mixrgb('ADD',wave,mixrgb('MULTIPLY',stream,reflection,1.,128,-2079),.64,635,-1531)
    level=grad(height,[(0,'3a1844'),(.046,'aaaaaa'),(.125,'ffffff'),(.181,'ffffff'),(.2,'000000')],631,-1830,'Shore')
    col=mixrgb('MIX',col,wave,level,839,-92)
    bg=node('Background',586,330);feed(bg.inputs[0],col);feed(bg.inputs[1],.94)
    out=node('OutputWorld',819,308);feed(out.inputs[0],bg.outputs[0])
    return sky
def star(m,q,h,c,elongate=1.):
    p=V(q)
    ring=[]
    for j in range(8):
        a=j*pi/4
        rr=(1 if j%2==0 else .21)*h
        ring.append(m.add(p+V((rr*cos(a),0,rr*elongate*sin(a))),c))
    hub=m.add(p-Y*.25,'fff8eb')
    for j,i in enumerate(ring): m.face((hub,i,ring[(j+1)%8]),'Spark',False)
def crystal(m,p,h):
    p=V(p);r=h*.168
    low=m.add(p-Z*h*.55,'d778ec');high=m.add(p+Z*h*.55,'fff3ff')
    ring=[]
    colors=['d690fd','7345b1','ab67dc','ffcef4','8642be','6f38a2','e9b6fc','b275ef']
    for j in range(8):
        t=TAU*j/8
        ring.append(m.add(p+V((cos(t)*r,sin(t)*r,sin(t+.6)*h*.025)),colors[j]))
    for j,i in enumerate(ring):
        nxt=ring[(j+1)%8]
        m.face((i,nxt,high),'Gem',False)
        m.face((nxt,i,low),'Gem',False)
    for index in (0,4,6):
        a=m.points[ring[index]]
        tube(m,[m.points[low],a,m.points[high]],.41,'ffd8f7',m='Spark',sides=3)
    star(m,p-Y*(r+.8),2.7,'ffdbff',1.8)
def observatory():
    m=Mesh('Sidereal garden   /   set only',NIGHT,'Spark','Set')
    rnd=Random(6231)
    for i in range(736):
        x=rnd.uniform(-603.,603.);z=rnd.uniform(176.,2110.)
        h=rnd.uniform(.22,1.16)*(2.7 if i%19==0 else 1)
        color=rnd.choice(['ebdfff','fff0c3','f3c6e7','9d89dd','afcafb'])
        star(m,(x,1000+rnd.uniform(-120,110),z),h,color,rnd.uniform(1,1.85))
    for x,z,h in [(-262,1789,48),(211,1711,63),(271,1840,27),(190,1174,31),(-303,755,44),
                  (302,830,32),(-249,1035,38),(269,646,53),(-283,564,22),(-146,1861,31),(353,971,57),(-88,1904,12)]:
        crystal(m,(x,792,z),h)
    for i,(cx,cz,rx,rz,slope) in enumerate([(31,1763,318,72,.25),(-24,1791,393,108,-.18),(38,628,527,61,-.05),(42,578,461,49,.075)]):
        trail=[]
        for t in sample(154,True):
            a=t*TAU
            x=rx*cos(a);z=rz*sin(a)+slope*x
            trail.append(V((cx+x,1001+170*sin(a),cz+z)))
        tube(m,trail,lambda t:.69+.51*(.5+.5*cos(7*t+2.1)),lambda t:tint('8f5381','ffe2a2',.51+.5*sin(9*t+i)),'Set','Gold',4,loop=True)
        for j in range(8):
            p=trail[(j*19+i*11)%len(trail)]
            star(m,p-Y*1.5,rnd.uniform(1.5,4.8),'fff4d4',1.47)
    obj=m.create();obj.hide_select=True
    return obj
def prepare(scene):
    if bpy.data.worlds.get('Aurora • the Mirrormere') is None: heavens()
    if bpy.data.collections.get(NIGHT) is None: observatory()
    scene.world.use_fake_user=True
    bpy.data.worlds['Aurora • the Mirrormere'].use_fake_user=True
    show(scene,False)
def show(scene,enable=True,reverse=False):
    scene.world=bpy.data.worlds['Aurora • the Mirrormere' if enable else 'Dusk']
    for ob in bpy.data.collections[NIGHT].objects:
        ob.hide_render=not enable
        ob.hide_viewport=not enable
        ob.rotation_euler.z=pi if reverse else 0.
