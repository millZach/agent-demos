"""The copper cameo and the shot list. Positions here are editorial poses."""
copper=mat('Spun copper',rough=.25,metal=.914)
m=copper
v=coords(m)
p=vec(m,'MULTIPLY',v,(3.1,1,1))
scratches=noisy(m,p,173.,4,.589,.19)
oxidation=noisy(m,v,29.,4,.53,.38)
hue=color(m,oxidation,[(.25,(.169,.033,.011)),(.419,(.525,.159,.048)),(.551,(.862,.369,.129)),(.698,(.925,.428,.174))])
setbs(m,'Base Color',blend(m,.24,hue,scratches,'MULTIPLY'))
setbs(m,'Roughness',color(m,scratches,[(.3,(.127,.127,.127)),(.71,(.321,.321,.321))]))
bump(m,scratches,.000037,.19)
copperline=mat('Burnished highlights',(.662,.291,.093),.182,.98)
fleck=mat('Dark inclusions',(.171,.052,.019),.39,.809)
cameo=obj('Copper cameo',None)
profile=[(-.078,.0002),(-.078,.022),(-.077,.025),(-.072,.0295),(-.063,.031),(-.042,.0317),(-.016,.0315),(.002,.0304),(.018,.0277),(.032,.0243),(.045,.0203),(.055,.01625),(.065,.0114),(.073,.00624),(.076,.003),(.0765,.00015)]
body=turn('Copper apparition','x',profile,copper,(0,0,0),cameo,112)
def radius_at(x):
    return float(np.interp(x,*zip(*profile)))
paths=[];darkpaths=[]
for i in range(108):
    a=rnd(0,tau);x=rnd(-.069,.056)
    length=min(.069-x,rnd(.002,.039));rate=rnd(1.8,7.5);rad=rnd(.25,1.7)
    path=[]
    for j in range(8):
        u=j/7
        xx=x+length*u
        theta=a+u*length*rate+.0017*sin(u*21+i)
        rr=radius_at(xx)+.000017
        path.append((xx,rr*cos(theta),rr*sin(theta),rad*(.076+sin(pi*u))))
    (paths if i%4 else darkpaths).append(path)
lines('Fine hand-worn streaks',paths,copperline,cameo,.000134)
lines('Patina marks',darkpaths,fleck,cameo,.000181)
strip=light('High strip reflected in the spinning copper','AREA',(-14,.04,2.48),(-14,0,1),(1,.794,.595),16,.95,.12)
strip2=light('Cool lower glint','AREA',(-14,-.62,.755),(-14,0,1),(.65,.824,1),4.4,.49,.073)
burstlight=light('Momentary glare','POINT',(-34.02,-.107,.44),(-35,0,0),(1.,.459,.108),0,.19)
# Specks between lens and subject. Irregular, pale and much dimmer than the sun.
motes=luminous('Backlit suspended sand',(1.0,.712,.393),2.15)
def drift_layer(x):
    vs=[];fs=[]
    for i in range(509):
        a=rnd(-2.8,3.5);b=rnd(-1.9,2.3);z=.012+rng.random()**2*2.85
        d=rnd(.00041,.00165)
        j=len(vs)
        vs.extend([(a+d,b,z),(a-d,b-d,z-d),(a,b+d,z-d),(a,b,z+d)])
        fs.extend([(j,j+1,j+2),(j,j+3,j+1),(j+2,j+1,j+3),(j,j+2,j+3)])
    return mesh('Sunlit motes',vs,fs,motes,(x,0,0))
dust1=drift_layer(-35.2);dust2=drift_layer(0)
poses=[(166,-34.016,-.107,.428),(171,-33.958,-.098,.445),(178,-33.838,-.091,.465),(181,-33.68,-.063,.481),(205,-27.,.012,.789),(246,-18.,.109,1.201),(278,-10.,-.09,1.434),(310,-3.35,-.022,1.508),(333,-1.18,.016,1.54),(345,-.618,.0,1.549),(350,-.513,0,1.549),(362,-.423,0,1.549),(382,-.1,0,1.549),(398,.259,0,1.549),(409,.469,0,1.549),(420,.826,0,1.549),(427,1.35,0,1.549),(440,4.7,0,1.56),(476,16.3,0,1.58)]
# Every key lists a camera position, center of attention, lens, aperture and roll.
opening=[
 (1,-37.44,-.742,1.097, -15,1.43,2.740,32,8.1,-.024),
 (21,-37.09,-.361,1.034, -12,.981,1.83,44,7.,-.011),
 (36,-36.30,-.093,.943, 0,.137,1.67,61,6.7,0),
 (47,-28.1,-.037,1.219, 0,0,1.55,84,5,0),
 (61,-12.1,-.006,1.44, 0,0,1.52,98,4.2,0),
 (76,-6.53,-.024,1.532, 0,0,1.485,109,3.2,.004),
 (90,-5.58,-.04,1.51, 0,0,1.502,111,3.1,.001)]
portrait=[
 (91,-34.641,-.103,.592, -34.942,-.103,.592,57,6.,0),
 (97,-34.543,-.154,.606, -34.964,-.103,.592,57,4.5,.01),
 (111,-34.376,-.473,.699, -35.134,-.032,.567,53,3.1,.044),
 (129,-34.703,-.984,.637, -35.323,.017,.519,51,3.14,.026),
 (145,-35.039,-1.238,.422, -35.118,-.011,.448,42,3.8,-.018),
 (157,-34.853,-1.49,.341, -34.833,-.074,.448,35,4.7,-.021),
 (165,-34.638,-1.49,.319, -34.695,-.085,.428,33,5.1,-.014),
 (174,-34.316,-.931,.397, -34.206,-.105,.438,39,4.7,.019),
 (180,-34.111,-.431,.482, -33.941,-.086,.481,42,4.5,.032)]
# Camera offsets for the macro travel. No velocity or other shooting data.
macro=[
 (181,-.229,-.597,.102, -.03,.0,-.029,46,6.5,.028),
 (193,-.151,-.425,.061, .007,0,0,51,6.4,.048),
 (215,-.042,-.352,.01,  .009,0,.004,55,6.3,.082),
 (239,.105,-.282,-.056, .01,0,.003,52,5.5,.139),
 (260,.144,-.336,.037, .011,0,-.002,52,6.1,.083),
 (282,-.013,-.402,.105, .012,0,-.013,56,6.6,-.004),
 (305,-.233,-.385,.127, .016,.0,-.019,53,7.4,-.101),
 (319,-.417,-.388,.108, .038,.02,-.015,48,7.9,-.105),
 (330,-.559,-.417,.089, .104,.031,-.003,42,7.9,-.081),
 (337,-.603,-.65,.09, .181,.025,-.01,43,7.4,-.067),
 (349,-.488,-1.002,.139, .278,.014,-.023,46,6.1,-.046)]
impact=[
 (349,-1.018,-1.002,1.688, -.251,.014,1.526,46,6.1,-.046),
 (360,-.668,-1.313,1.702, -.134,.012,1.519,51,5.1,-.029),
 (378,-.033,-1.55,1.661, .001,.017,1.518,48,4.6,.005),
 (398,.59,-1.57,1.572, .118,.003,1.537,48,4.75,.024),
 (410,.778,-1.639,1.52, .169,0,1.554,47,4.66,.045),
 (420,.818,-1.854,1.549, .178,0,1.567,44,4.59,.044),
 (428,.74,-2.248,1.603, .156,.0,1.563,42,4.79,.024),
 (438,.627,-3.036,1.794, .166,.0,1.365,39,5.1,-.02),
 (455,.559,-3.828,2.071, .209,.0,1.018,38,5.6,-.027),
 (476,.369,-3.916,2.386, .221,.0,.862,39,5.8,-.019),
 (507,-.106,-3.662,2.371, .114,.0,.787,40,5.3,-.01),
 (554,-.745,-2.824,1.91, .023,.0,.869,44,4.66,.002),
 (600,-.81,-2.414,1.809, .002,.0,.916,45,4.4,.003)]
def action(f):
    p=key(f,poses)
    cameo.location=p
    cameo.rotation_euler[0]=(f-178)*.181+.29*sin(.083*f)
    for o in cameo.children:o.hide_render=not 166<=f<=439
    strip.hide_render=strip2.hide_render=not 165<=f<=446
    strip.data.energy=8.*(1.-.59*ss(322,363,f))
    strip2.data.energy=2.17*(1.-.8*ss(331,358,f))
    strip.location=p+np.array([.024,.044,.689]);strip2.location=p+np.array([.031,-.51,-.218])
    burstlight.data.energy=0 if f<164 else 127*exp(-(f-166)**2/4.7)
    dust1.location.x=-35.26+.00181*f;dust2.location.x=-1.119+.0025*f
    dust1.location.z=dust2.location.z=.057*sin(.034*f)
    if f<=90:q=key(f,opening)
    elif f<=171:q=key(f,portrait)
    elif f<349:
        q=key(f,macro);q[:3]+=p;q[3:6]+=p
        if f<187:q=mix(key(f,portrait),q,ss(171,187,f))
    else:q=key(f,impact)
    eye,look=V(q[:3]),V(q[3:6]);lens,ap,roll=q[6:]
    j=.0008 if f<=90 else .00031 if f<=180 else .000068 if f<350 else .00086
    amount=.006*exp(-(f-168)**2/16)+.004*exp(-(f-431)**2/41)
    look+=V((sin(f*.25),sin(f*.31),cos(f*.23)))*j
    look+=V((sin(f*2.1),sin(f*1.76),cos(f*2.36)))*amount
    cam.location=eye
    cam.rotation_mode='QUATERNION'
    cam.rotation_quaternion=(look-eye).to_track_quat('-Z','Y')@Quaternion((0,0,1),float(roll))
    cam.data.lens=lens
    cam.data.dof.aperture_fstop=ap*(.234 if f>=349 else mix(1.,.234,ss(323,349,f)))
    focus=(look-eye).length
    if f<35: focus=mix(5.7,focus,ss(1,35,f))
    if 91<=f<132:focus=mix((V((-34.938,-.103,.592))-eye).length,focus,ss(104,132,f))
    if 171<=f<349:focus=mix(focus,(V(p)-eye).length,ss(171,184,f)*(1-ss(316,349,f)))
    if 349<=f<373:focus=mix((V((-.438,0,1.543))-eye).length,focus,ss(349,373,f))
    cam.data.dof.focus_distance=focus
    return p

