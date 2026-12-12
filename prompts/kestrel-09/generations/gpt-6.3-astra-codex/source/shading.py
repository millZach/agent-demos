from kit import *
class Nodes:
    def __init__(self,mat):
        self.t=mat.node_tree
        self.p=self.t.nodes.get('Principled BSDF')
    def set(self,n,slot,val):
        if isinstance(val,bpy.types.NodeSocket):self.t.links.new(val,n.inputs[slot])
        elif val is not None:n.inputs[slot].default_value=val
    def nn(self,kind,**kw):
        n=self.t.nodes.new("ShaderNode"+kind)
        for x,y in kw.items():setattr(n,x,y)
        return n
    def noise(self,v,scale,detail=4,rough=.6,dist=0,out=0):
        n=self.nn('TexNoise')
        for slot,val in [('Vector',v),('Scale',scale),('Detail',detail),('Roughness',rough),('Distortion',dist)]:self.set(n,slot,val)
        return n.outputs[out]
    def ramp(self,f,pairs):
        n=self.nn('ValToRGB');self.set(n,0,f);r=n.color_ramp
        for i,(x,v) in enumerate(pairs):
            e=r.elements[i] if i<2 else r.elements.new(x)
            e.position=x;e.color=color(v) if type(v)!=float else (v,v,v,1)
        return n.outputs[0]
    def mix(self,a,b,f,mode='MIX'):
        n=self.nn('MixRGB',blend_type=mode)
        self.set(n,0,f);self.set(n,1,a);self.set(n,2,b)
        return n.outputs[0]
    def vec(self,a,b,mode='MULTIPLY'):
        n=self.nn('VectorMath',operation=mode)
        self.set(n,0,a);self.set(n,1,b);return n.outputs[0]
    def math(self,a,b,mode='MULTIPLY'):
        n=self.nn('Math',operation=mode)
        self.set(n,0,a);self.set(n,1,b);return n.outputs[0]
    def bump(self,f,d,s):
        n=self.nn('Bump');self.set(n,'Height',f);self.set(n,'Distance',d);self.set(n,'Strength',s);self.set(self.p,'Normal',n.outputs[0])
    def emission(self,a,strength):
        q=self.nn('Emission')
        self.set(q,0,a);self.set(q,1,strength)
        self.set(self.t.nodes['Material Output'],0,q.outputs[0])
def surf(keys,scale=1):
    for key in keys:
        a=materials[key];g=Nodes(a)
        base=a.diffuse_color[:]
        geo=g.nn('NewGeometry')
        v=g.nn('TexCoord').outputs['Object']
        tint=geo.outputs['Random Per Island']
        textile=key in ('fabric','weave','web','quilt')
        foil=key=='foil'
        mott=g.noise(v,7*scale,6,.66,.18)
        streak=g.noise(g.vec(v,(1.,1.,.18)),43*scale,4,.6,.25)
        fleck=g.noise(v,120*scale,3,.64,.2)
        f=g.mix(mott,streak,.41)
        mult=g.ramp(f,[(.29,.62),(.5,.921),(.69,1.148)])
        col=g.mix(base,mult,1,'MULTIPLY')
        col=g.mix(col,g.ramp(tint,[(0,.72),(1,1.19)]),.64,'MULTIPLY')
        if textile:
            wave=g.nn('TexWave');g.set(wave,0,g.vec(v,(1,.2,1),'CROSS_PRODUCT'));g.set(wave,'Scale',211)
            g.set(g.p,'Sheen Weight',.29)
            # The sleeve grain breaks up in soft folds and the high spots are faded.
            fibre=g.noise(g.vec(v,(1.,1.,2.5)),79,5,.71,.16)
            worn=g.ramp(g.mix(fibre,streak,.24),[(.34,.48),(.438,.768),(.55,1.244),(.648,1.71)])
            col=g.mix(col,worn,.82,'MULTIPLY')
            g.bump(g.mix(wave.outputs[0],fibre,.74),.0021,.76)
            col=g.mix(col,g.ramp(wave.outputs[0],[(0,.38),(1,1.31)]),.37,'MULTIPLY')
        elif foil:
            crease=g.nn('TexVoronoi',feature='DISTANCE_TO_EDGE');g.set(crease,'Vector',g.vec(v,g.vec(g.noise(v,7,3,.56,.2,1),(.13,.13,.13)),'ADD'));g.set(crease,'Scale',5)
            crushed=g.noise(g.vec(v,(1.,.46,1.)),27,3,.68,.32)
            g.bump(g.mix(g.mix(crease.outputs[0],mott,.32),crushed,.312),.026,.69)
        else:
            scratch=g.noise(g.vec(v,(.25,1.,1.4)),250*scale,2,.55)
            edge=geo.outputs['Pointiness']
            pitting=g.mix(g.mix(mott,fleck,.46),scratch,.17)
            pitting=g.math(pitting,g.math(g.math(edge,.5,'SUBTRACT'),.32),'ADD')
            chips=g.ramp(pitting,[(.541 if key=='gold' else .611 if key in ('deck','ivory') else .632,.0),(.584 if key=='gold' else .643 if key in ('deck','ivory') else .66,1.)])
            bare='423A31' if sum(base[:3])>.55 else 'B39B7F'
            # Oil accumulation along butt joints. Lacquer rubs through in irregular arcs
            # near the exposed edge rather than all over the surface.
            tex=g.nn('UVMap',uv_map='Seam')
            xy=g.nn('SeparateXYZ');g.set(xy,0,tex.outputs[0])
            ax,ay=(g.math(xy.outputs[i],0,'ABSOLUTE') for i in (0,1))
            margin=g.math(ax,ay,'MAXIMUM')
            grime=g.ramp(margin,[(.766,.0),(.941,.37),(.986,.827)])
            groove=g.ramp(streak,[(.31,.91),(.66,.24)])
            rim=g.ramp(margin,[(.881,.0),(.969,.33),(.997,.94)])
            cut=g.ramp(g.mix(fleck,streak,.37),[(.492,.0),(.586,1.)])
            col=g.mix(col,(.007,.005,.004,1),g.math(grime,groove))
            chips=g.math(g.math(chips,.67),g.math(rim,cut),'MAXIMUM')
            col=g.mix(col,color(bare),g.math(chips,.43 if key in ('trim','gun','leather','titan','navy','metal') else .82))
            scuff=g.ramp(scratch,[(.641,.0),(.719,.35)])
            col=g.mix(col,(.421,.362,.308,1),g.math(scuff,grime))
            if key in ('deck','ivory','gold','leather','gasket'):
                # Fine handling marks, following long rubbed arcs near panel edges
                rub=g.noise(g.vec(v,(.14,.92,1.27)),96,4,.68,.256)
                wash=g.ramp(g.mix(fleck,rub,.47),[(.369,.61),(.511,.986),(.681,1.446)])
                col=g.mix(col,wash,.638,'MULTIPLY')
                abrasions=g.math(g.ramp(rub,[(.618,.0),(.683,.79)]),g.ramp(streak,[(.36,.69),(.587,.04)]))
                col=g.mix(col,color('372F26') if key in ('ivory','gold') else color('A39983'),abrasions)
            g.bump(g.mix(g.mix(fleck,scratch,.19),chips,.12,'SUBTRACT'),.00067/scale,.49)
        if scale<.12:
            # Scaled oxide and fine streaks follow the long plates and local UV seams
            rain=g.noise(g.vec(v,(4.3,4.3,.339)),.91,5,.64,.31)
            pits=g.ramp(g.mix(rain,fleck,.38),[(.596,.0),(.639,.32),(.706,.78)])
            col=g.mix(col,(.284,.221,.155,1) if key not in ('white','patina') else (.024,.023,.019,1),pits)
            col=g.mix(col,g.ramp(rain,[(.32,.625),(.533,1.),(.716,1.18)]),.53,'MULTIPLY')
        rough=g.p.inputs['Roughness'].default_value
        g.set(g.p,'Roughness',g.ramp(g.mix(mott,fleck,.36),[(.3,max(.16,rough-.147)),(.69,min(.83,rough+.148))]))
        g.set(g.p,'Base Color',col)
def globe_setup():
    a=mat('Hydrosphere','506C92',0,.8);a.cycles.emission_sampling='NONE'
    g=Nodes(a)
    v=g.nn('TexCoord').outputs['Object']
    # Meteorology in unit sphere coordinates. Rotate parcels on the sphere
    # about the local vertical with a smooth finite-radius falloff. Each
    # weather system has its own radius and angular displacement.
    jitter=g.vec(g.noise(v,199,3,.64,.284,1),(.5,.5,.5),'SUBTRACT')
    p=g.vec(v,g.vec(jitter,(.0038,.0037,.0034)),'ADD')
    for axis,radius,turn in [((-.47566,.49756,.72538),.0168,3.63),
                             ((-.43764,.4552,.77542),.0192,-2.11),
                             ((-.38977,.54892,.73958),.018,2.81),
                             ((-.4053,.505,.762),.0143,-1.87),
                             ((.0824,.707,.7025),.047,3.24),
                             ((.064,.744,.665),.032,-2.61)]:
        length=g.nn('VectorMath',operation='DISTANCE');g.set(length,0,p);g.set(length,1,axis)
        v0=g.math(length.outputs['Value'],1/radius)
        bell=g.math(g.math(1,g.math(v0,v0),'SUBTRACT'),0,'MAXIMUM')
        spin=g.nn('VectorRotate',rotation_type='AXIS_ANGLE')
        g.set(spin,'Vector',p);g.set(spin,'Axis',axis)
        g.set(spin,'Angle',g.math(g.math(bell,3.4,'POWER'),turn))
        p=spin.outputs[0]
    def warp(p,scale,weight):
        v0=g.noise(p,scale,4,.585,.19,1)
        return g.vec(p,g.vec(g.vec(v0,(.5,.5,.5),'SUBTRACT'),weight),'ADD')
    q=warp(p,28,(.011,.018,.012))
    u=warp(q,124,(.0031,.0052,.0043))
    wind=g.vec(u,(.71,1.71,1.47))
    sea=g.noise(q,18,3,.52,.137)
    fronts=g.noise(wind,38,5,.58,.238)
    cells=g.noise(u,219,5,.641,.397)
    cirrus=g.noise(g.vec(u,(.49,2.87,2.15)),444,4,.68,.172)
    high=g.noise(u,1122,4,.698,.243)
    air_mass=g.mix(g.mix(fronts,cells,.411),g.mix(cirrus,high,.566),.32)
    squall=g.ramp(air_mass,[(.445,.0),(.509,.023),(.547,.21),(.569,.749),(.621,1.)])
    thin=g.ramp(g.mix(cirrus,high,.44),[(.538,.0),(.583,.116),(.628,.577),(.738,.92)])
    ocean=g.ramp(sea,[(.231,'233F5C'),(.436,'33547A'),(.539,'42648C'),(.761,'5A7C9E')])
    bank=g.ramp(g.mix(fronts,cells,.33),[(.345,.04),(.47,.238),(.541,.796),(.626,1.)])
    skim=g.ramp(high,[(.37,.517),(.528,.983),(.639,1.25)])
    low=g.mix(ocean,(.491,.663,.84,1),g.math(squall,.811))
    deep=g.mix(low,(1.42,1.56,1.91,1),g.math(g.math(g.math(squall,skim),thin,'ADD'),bank))
    # A long subsiding zone on the cold side of the fronts thins the lower
    # cloud bank. Scatter a second layer of filamentary ice above it.
    north=g.nn('SeparateXYZ');g.set(north,0,v)
    span=g.math(north.outputs[0],1.,'ADD')
    latitude=g.ramp(span,[(.28,.388),(.52,.436),(.736,.323),(.966,.053)])
    gaps=g.ramp(g.mix(sea,fronts,.254),[(.321,1.435),(.543,.988),(.692,.577)])
    clear=g.math(latitude,gaps)
    deep=g.mix(deep,g.mix(ocean,(.22,.294,.428,1),.34),clear)
    ice=g.ramp(g.mix(high,cirrus,.343),[(.563,.0),(.614,.063),(.696,.152)])
    deep=g.mix(deep,(.881,1.,1.37,1),ice)
    face=g.nn('LayerWeight').outputs['Facing']
    air=g.ramp(face,[(0,.019),(.52,.038),(.71,.121),(.85,.243),(.949,.576),(.989,.811),(1,.98)])
    g.emission(g.mix(deep,(.448,.702,1.125,1),air),.91)

    a=mat('Stratosphere','BADCFB',0);a.cycles.emission_sampling='NONE'
    g=Nodes(a)
    face=g.nn('LayerWeight').outputs['Facing']
    intensity=g.ramp(face,[(0,1.),(.912,1.),(.921,.379),(.952,.071),(.993,.003),(1,.0)])
    tint=g.ramp(face,[(.911,(.914,1.491,2.579)),(.925,(.252,.501,1.01)),(.978,(.086,.192,.391))])
    g.emission(tint,intensity)
def planet(cam,alt=.006,tilt=.177,dist=27900,radius=1.13):
    rot=cam.rotation_quaternion
    d=rot@V((sin(tilt),-cos(tilt),0))
    f=rot@V((0,0,-1))
    loc=cam.location+dist*(sin(radius-alt)*d+cos(radius-alt)*f)
    r=dist*sin(radius)
    for name,w in [('Hydrosphere',1.),('Stratosphere',1.004)]:
        me=bpy.data.meshes.get(name)
        if me is None:
            me=bpy.data.meshes.new(name)
            N=320
            me.from_pydata([(cos(a)*cos(t),cos(a)*sin(t),sin(a)) for j in range(N//2+1) for a in [(2*j/N-.5)*pi] for i in range(N) for t in [tau*i/N]],[],[(j*N+i,j*N+(i+1)%N,j*N+(i+1)%N+N,j*N+i+N) for j in range(N//2) for i in range(N)])
            me.materials.append(materials[name])
            me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
        ob=link(name,me)
        ob.location=loc;ob.scale=(r*w,)*3;ob.visible_diffuse=False;ob.visible_shadow=False;ob.visible_glossy=False
        ob.rotation_euler=(.37,.09,.3)
        if name=='Stratosphere':
            # A grazing-only shell, using true surface incidence
            a=materials[name];g=Nodes(a)
            o=g.t.nodes['Material Output']
            e=o.inputs[0].links[0].from_node
            if e.type=='EMISSION':
                mix=g.nn('MixShader');tr=g.nn('BsdfTransparent')
                val=g.nn('LayerWeight').outputs['Facing']
                g.set(mix,0,g.ramp(val,[(.907,.0),(.915,1.)]))
                g.set(mix,1,tr.outputs[0]);g.set(mix,2,e.outputs[0]);g.set(o,0,mix.outputs[0])
