"""Procedural vector artwork for Vela 27. Run with Python, Pillow and numpy."""
import math, os, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
base = Path(__file__).resolve().parent / 'plates'
base.mkdir(exist_ok=True)
rng = random.Random(407)
def font(px, style='mono'):
    fonts={'mono':'Mono-Regular','bold':'Sans-Bold','italic':'Sans-BoldItalic','reg':'Sans-Regular'}
    for p in ('/usr/share/fonts/liberation/', '/usr/share/fonts/truetype/liberation2/', '/usr/share/fonts/truetype/liberation/'):
        path=Path(p+'Liberation'+fonts[style]+'.ttf')
        if path.exists(): return ImageFont.truetype(str(path),int(px))
    return ImageFont.truetype({'mono':'consola','bold':'arialbd','reg':'arial','italic':'arialbi'}[style]+'.ttf',int(px))
def word(d,xy,size,s,c=255,sty='mono',anchor='mm'):
    d.text(xy,s,fill=c,font=font(size,sty),anchor=anchor)
def logo(d,x,y,r,c):
    for q in (0,0.36):
        d.polygon([(x+r*a,y+r*b) for a,b in [(q,0),(.30+q,0),(.71+q,.64),(.57+q,.90)]],fill=c)
    d.polygon([(x+r*a,y+r*b) for a,b in [(1.14,0),(1.70,0),(.96,.94),(.80,.70)]],fill=c)
S=800
im=Image.new('L',(int(6.5*S),4*S))
d=ImageDraw.Draw(im)
def xy(x,y):return (int((x+3.25)*S),int((2-y)*S))
def ln(pts,w=2,c=205):d.line([xy(*p) for p in pts],fill=c,width=w,joint='curve')
def line(a,b,y,z,w=2,c=205): ln([(a,y),(b,z)],w,c)
def box(a,b,c,e,width=2,ink=215): ln([(a,c),(b,c),(b,e),(a,e),(a,c)],width,ink)
def ring(x,y,r,ink=208,w=2):
    d.ellipse((xy(x-r,y+r),xy(x+r,y-r)),outline=ink,width=w)
def dashed(a,b,y,z,g=.064,c=169):
    n=int(math.dist((a,y),(b,z))/g)+1
    for i in range(n):
        t=i/n;u=(i+.63)/n
        line(a+t*(b-a),a+u*(b-a),y+t*(z-y),y+u*(z-y),2,c)
def note(x,y,s,size=.037,c=230,style='mono'):word(d,xy(x,y),int(size*S),s,c,style)
def dim(a,b,h,txt,floor):
    for x,e in [(a,1),(b,-1)]:
        line(x,x,floor,h+(.036 if h>0 else -.036),2,158)
        d.polygon((xy(x,h),xy(x+e*.066,h+.009),xy(x+e*.066,h-.009)),fill=239)
    line(a,b,h,h,2,217);note((a+b)/2,h+.039,txt,.046)
for i in range(-32,33):
    line(.1*i,.1*i,-1.95,1.95,1 if i%5 else 2,33 if i%5 else 62)
for i in range(-19,20):
    line(-3.2,3.2,.1*i,.1*i,1 if i%5 else 2,33 if i%5 else 62)
box(-3.15,3.15,-1.9,1.9,5)
box(-3.11,3.11,-1.86,1.86,2)
for i in range(12):
    x=-3.1+i*.522
    for si in [-1,1]:
        line(x,x,si*1.86,si*1.9)
        note(x+.261,si*1.878,'%02d'%(i+1),.026)
for x in [-3.04,3.04]:
    for y in [-1.78,1.78]:
        ring(x,y,.036);line(x-.057,x+.057,y,y);line(x,x,y-.057,y+.057)
for x in [-1.64,1.87,-2.66,2.47,-.23,.49]:
    dashed(x,x,-1.54,1.55)
for y in [0,-.82,.82,-1.02,1.02,-.31,.31]:
    dashed(-3.04,3.04,y,y,.08)
for s in [-1,1]:
    def path(a,w=4,c=235):ln([(x,y*s) for x,y in a],w,c)
    for x,w in [(-1.64,.155),(1.87,.204)]:
        y=(1-w)*s
        box(x-.36,x+.36,y-w,y+w,5)
        box(x-.336,x+.336,y-w+.017,y+w-.017)
        for i in range(10):
            line(x-.355,x+.355,y-w+i*2*w/10,y-w+i*2*w/10,1,148)
        for j in [-1,1]:
            for k in range(2):
                path([(x+j*.38,.165+.02*k),(x+j*.04,.78+.02*k)],3)
        for r in [.03,.06,.1,.255,.36]:ring(x,y,r,148)
        for k in (-1,1):
            p=x+k*.116
            line(p,p,.408*s,y-.059*s,3,212)
            line(p-.018,p+.018,y-.074*s,y-.044*s,2,184)
            ring(p,.431*s,.017,222)
        note(x,.509*s,'DATUM' if x<0 else 'REAR',.041,219,'bold')
    path([(-2.65,.04),(-2.58,.10),(-1.71,.155),(-1,.25),(-.49,.36),(.32,.35),(1.12,.24),(1.86,.14),(2.45,.15)])
    path([(-2.63,0),(-2.56,.37),(-2.5,.70),(-2.52,1.01),(-2.08,1.01),(-2.08,.82),(-2.12,.50),(-2.21,.08)])
    for k in range(4):
        path([(-2.57+.083*k,.03),(-2.54+.086*k,.28),(-2.43+.077*k,.76),(-2.45+.082*k,1.01)],3)
    path([(-1.18,.23),(-1.13,.66),(-.86,.81),(.64,.78),(1.29,.73),(1.39,.55),(1.92,.45),(2.2,.48),(2.26,0)])
    path([(-.56,.28),(-.51,.60),(-.39,.75),(.27,.74),(.79,.62),(1.36,.38),(1.92,.19)])
    path([(-.46,.3),(-.43,.58),(-.33,.68),(.19,.65),(.9,.44),(1.32,.29),(1.77,.22)],3)
    for i in range(10):path([(.33+i*.067,.32),(.41+i*.067,.54-i*.012)],2,168)
    path([(-.59,0),(-.37,.213),(-.19,.26),(.23,.25),(.34,.16),(.34,0)])
    path([(2.05,.14),(2.05,.52),(2.49,.52),(2.49,0)])
    for i in range(6):path([(2.07+i*.073,.15),(2.07+i*.073,.50)],2)
    for x,y,n in [(-2.42,.49,'A'),(-1.04,.41,'B'),(-.26,.62,'C'),(.76,.53,'D'),(2.37,.37,'E')]:
        path([(x,y),(x+.25,1.12),(x+.54,1.12)],2)
        ring(x,s*y,.013)
        ring(x+.307,s*1.12,.037,238,3);note(x+.307,s*1.12,n,.04,245,'bold')
        note(x+.45,s*1.16,'SEC. '+n,.033)
for rad in [.19,.16,.147,.035]: ring(.08,0,rad)
dim(-1.64,1.87,-1.39,'3510   WHEELBASE',-.22)
dim(-2.66,2.49,1.46,'5150   OVERALL',.6)
dim(-2.66,-1.64,-1.39,'1020',-.6);dim(1.87,2.49,-1.39,'620',-.4)
for x in [-2.8,-2.105,-1.23,.61,2.65]:
    for y in [-1.22,1.28]:
        ring(x,y,.049);ring(x,y,.014);line(x-.08,x+.08,y,y);line(x,x,y-.08,y+.08)
for x in [-2.05,-1.03,.01,1.12,2.05]:
    for a in range(0,44):
        h=.08 if a%5==0 else .035
        line(x+a*.011,x+a*.011,1.61,1.61+h,2,180)
    note(x+.23,1.76,'R   /   %03d.0    ±0.2'%abs(int(500*x)),.04)
box(-2.9,-.32,-1.8,-1.51,3)
logo(d,*xy(-2.83,-1.57),146,247)
note(-2.2,-1.66,'VELA',.183,255,'italic')
line(-1.89,-1.89,-1.51,-1.80);note(-1.115,-1.605,'VX–27   /   GENERAL ARRANGEMENT',.066,245,'bold')
note(-1.12,-1.711,'PLAN    •    1 : 10    /    SHEET  01    /    REV. C',.044)
box(-.32,2.93,-1.8,-1.51,3)
for i,text in enumerate(['AERO  /  027','MONOCOQUE','A-01    PLAN','CFRP  /  Ti','SCALE 1:10']):
    x=-.32+i*.65
    line(x,x,-1.51,-1.8);line(x,x+.65,-1.65,-1.65)
    note(x+.326,-1.585,text,.056,230,'bold')
    note(x+.326,-1.723,'E.'+str(i+1)+'  –  %05d.0'%rng.randint(10,3000),.043)
for x in (-2.85,2.88):
    for j in range(5):
        y=-.97+j*.47
        for r in [.018,.073,.104,.127,.152]:ring(x,y,r)
        for a in range(8):
            t=a*math.pi/4;ring(x+.086*math.cos(t),y+.086*math.sin(t),.009,235)
        line(x-.21,x+.21,y,y,1);line(x,x,y-.191,y+.19,1)
        note(x,y-.195,'Ø %03d    /  %s'%(124+j*28,chr(65+j)),.032)
# Pressure stamps set into the drawing, travelling with the sheet.
for sign in [-1,1]:
    def at(pts,w=2,c=204):ln([(x,sign*y) for x,y in pts],w,c)
    for off in [0,.016]:
        at([(-2.429,.148+off),(-1.59,.184+off),(-1.246,.231+off),(-.703,.24+off)],2,203)
    for i in range(8):
        x=-2.584+i*.212
        at([(x,.132),(x+.021,.149)],2,174)
    at([(-.563,.962),(-.199,.87),(.433,.86),(.873,.923),(1.177,1.013)],4,244)
    at([(-.454,1.174),(.331,1.183),(.791,1.076),(1.101,.973)],3,211)
    at([(-.472,1.148),(.328,1.158),(.934,1.002)],2,188)
    for x in [-.446,.405,.776]:
        ring(x,.927*sign,.036,199,2)
        at([(x-.057,.927),(x+.057,.927)],1)
        at([(x,.867),(x,.988)],1)
    for i in range(12):at([(.07+i*.02,.885),(.096+i*.02,.928)],2,115)
    at([(.393,.083),(.741,.079),(1.353,.096),(1.679,.159)],3,205)
    note(.925,.056*sign,'VX-27     /     AERO',.041,239,'bold')
    note(.527,1.049*sign,'R.162',.052,225)
    # Dimension witness and return paths on the two long folded flaps.
    for u0,v0,r0 in [(-.276,1.211,.037),(.24,1.207,.037),(.898,1.197,.029)]:
        ring(u0,v0*sign,r0,202,3)
        ring(u0,v0*sign,r0*.385,169,2)
        at([(u0-r0*1.4,v0),(u0+r0*1.4,v0)],2,151)
    at([(-1.137,1.341),(-.911,1.27),(.611,1.27),(1.267,1.341)],3,227)
    at([(-1.142,1.318),(-.917,1.247),(.604,1.247),(1.272,1.318)],2,166)
    for u0 in [-1.64,1.866]:
        dashed(u0-.722,u0,1.513*sign,1.067*sign,.041,223)
        dashed(u0,u0+.722,1.067*sign,1.513*sign,.041,223)
        ring(u0,1.068*sign,.065,237,3)
        ring(u0,1.068*sign,.047,169,2)
    for u0 in [-2.48,-.837,.833,2.45]:
        for k in range(6):
            at([(u0+k*.017,1.432),(u0+k*.017+.053,1.491)],2,191)
    note(-1.96,.156*sign,'27',.094,254,'italic')
    note(-1.311,.156*sign,'812.0',.035,219)
    note(-.91,.152*sign,'C1  /  04',.033,213)
    at([(-1.636,.262),(-1.51,.369),(-1.278,.369)],3,203)
    note(-1.391,.406*sign,'SECTION   B',.031,221)
    note(.171,.988*sign,'C   /   01',.049,201,'bold')
    # Cut section through the undercut of the intake. The shoe and the
    # return have separate line weights. Both are registered to the
    # reverse fold at 107 mm on the one-tenth drawing.
    for coords,wt,density in [
        ([(-.867,.784),(-.571,1.070),(.345,1.070),(1.285,.784)],6,250),
        ([(-.838,.784),(-.555,1.049),(.344,1.049),(1.251,.784)],2,195),
        ([(-.568,1.342),(.345,1.342),(1.285,1.070)],4,221),
        ([(-.558,.523),(.345,.523),(1.589,.346)],5,217),
        ([(-.381,.346),(-.052,.346),(.345,.523)],2,182)]:
        at(coords,wt,density)
    # Parallel 45 degree section lines, cropped to each side of a
    # right triangle. The narrow line below the break is a cut edge.
    def section(x0,x1,y0,y1):
        pts=[(x0,y0),(x1,y0),(x0,y1),(x0,y0)]
        d.polygon([xy(u,v*sign) for u,v in pts],fill=34)
        slope=(y1-y0)/(x1-x0)
        ink=x0-(y1-y0)
        while ink<x1:
            a=max(ink,x0)
            b=min(x1,(y1-y0+slope*x0+ink)/(1+slope))
            if b>a:
                at([(a,y0+a-ink),(b,y0+b-ink)],6,224)
            ink+=.019
        at(pts,4,242)
    section(-.548,.897,1.099,1.313)
    at([(-.551,1.085),(.907,1.085)],7,231)
    at([(-.547,1.324),(.876,1.117)],2,245)
    for u in [-.506,.383,.905]:
        at([(u,1.084),(u,1.055)],4,229)
    for u in [-1.64,1.866]:
        at([(u-.388,1.641),(u+.377,1.641)],4,249)
        for k in (-1,1):
            at([(u+k*.393,1.656),(u,1.968)],3,218)
            for j in range(3):
                w=u+k*(.315+j*.025)
                at([(w,1.618),(w+k*.014,1.64),(w,1.662)],3,238)
        dashed(u-.177,u-.177,1.424*sign,1.626*sign,.033,228)
        dashed(u+.177,u+.177,1.424*sign,1.626*sign,.033,228)
# The section marks sit on the axle datums in the margins. They are
# printed once and travel around the rim as the long strips turn over.
for s in (-1,1):
    for u0 in (-1.64,1.866):
        y=1.339*s
        def radial(a,r):
            return (u0+math.cos(a)*r,y+math.sin(a)*r)
        d.ellipse((xy(u0-.161,y+.161),xy(u0+.161,y-.161)),fill=0)
        for r,width,c in [(.157,4,237),(.144,2,206),(.118,3,217),(.102,2,177),(.054,3,251),(.022,3,241)]:
            ring(u0,y,r,c,width)
        for k in range(10):
            b=math.tau*(k+.32)/10
            ln([radial(b-.08,.055),radial(b+.142,.114),radial(b+.242,.114),radial(b+.024,.055)],4,234)
        for k in range(48):
            a=math.tau*k/48
            ln([radial(a,.143),radial(a,.121 if k%4==0 else .135)],2 if k%4 else 3,206)
        for f in (-1,1):
            x=u0+f*.161
            ln([(x,y),(x+.081*f,y+.067*s),(x+.316*f,y+.067*s)],2,222)
            dashed(x+.013*f,x+.639*f,y-.006*s,y-.112*s,.052,213)
            dashed(x+.017*f,x+.534*f,y+.017*s,y+.167*s,.048,201)
            for t in range(5):
                c=x+f*(.536+t*.022)
                line(c,c+.039*f,y+.061*s,y+.096*s,3,206)
        note(u0-.349,y+.106*s,'\u00d8720',.053,250,'bold')
        note(u0+.354,y+.107*s,'F / 01' if u0<0 else 'R / 02',.042,233,'bold')
        # Lines of a pair of diagonal reverse folds terminate in registration
        # ticks. Solid and broken strokes distinguish the mountain and valley.
        for i in [-1,1]:
            dashed(u0+.717*i,u0+.279*i,y-.352*s,y-.071*s,.042,208)
            line(u0+.694*i,u0+.268*i,y-.373*s,y-.085*s,2,185)
            ring(u0+.717*i,y-.352*s,.021,231,2)
# The upper air intake is one folded cross-section. A dense hatch
# identifies the face that goes inside. The two hairlines continue
# across the lip onto the top of the pod.
for sign in (-1,1):
    def sectionline(row,w=3,c=238):
        ln([(x,sign*y) for x,y in row],w,c)
    face=[(-.854,.812),(-.814,1.017),(-.602,1.052),(-.590,.831)]
    d.polygon([xy(x,sign*y) for x,y in face],fill=113)
    for i in range(21):
        f=(i+.5)/21
        x0=-.854+f*.264
        x1=-.814+f*.212
        sectionline([(x0,.812+.019*f),(x1,1.017+.035*f)],6,233)
    sectionline(face+[face[0]],9,247)
    sectionline([(-.881,.791),(-.831,1.044),(-.616,1.071),(-.566,1.071),(.233,1.071)],6)
    sectionline([(-.867,.784),(-.569,.789),(-.046,.789),(.313,.789)],9)
    sectionline([(-.867,.753),(-.634,.758),(-.062,.758),(.262,.758)],3)
    sectionline([(-1.371,.587),(-.867,.784),(-.571,1.069),(.217,1.067)],5,226)
    sectionline([(-1.383,.647),(-.918,.854)],3,204)
    for u,v in [(-1.371,.587),(-.873,.789),(-.578,1.066),(.257,1.069)]:
        ring(u,v*sign,.026,246,4)
        ring(u,v*sign,.044,214,2)
    sectionline([(-1.215,1.88),(-.861,1.645),(-.573,1.342)],7)
    sectionline([(-1.165,1.88),(-.837,1.662),(-.557,1.367)],3)
    sectionline([(-.566,1.361),(-.367,1.616),(-.025,1.878)],4)
    sectionline([(-.572,1.362),(.334,1.362),(1.286,1.092)],9)
    sectionline([(-.572,1.386),(.348,1.386),(1.291,1.113)],3)
    dashed(-.85,.93,sign*1.092,sign*1.576,.037,210)
    for j in range(7):
        x0=-.174+.029*j
        sectionline([(x0,.851),(x0+.025,.921)],8,234)
# Orthographic rear elevation on the last transverse fold. The projected
# wing is upright when that fold turns through ninety degrees.
d.rectangle([xy(2.507,1.147),xy(3.083,-1.147)],fill=0)
for x0 in np.linspace(2.52,3.08,13):
    line(x0,x0,-1.14,1.14,1,47)
for y0 in np.linspace(-1.136,1.136,39):
    line(2.517,3.08,y0,y0,1,46)
def tail(coords,width=3,c=230):
    ln([(2.51+y,-x) for x,y in coords],width,c)
for sgn in [-1,1]:
    def cheek(points,w=3,c=232):
        tail([(sgn*x,y) for x,y in points],w,c)
    cheek([(.944,.01),(.929,.279),(.816,.485),(.775,.475),(.728,.237),(.614,.085),(.582,.01)],10)
    cheek([(.866,.062),(.832,.285),(.795,.401),(.769,.247),(.661,.086),(.649,.049)],3)
    cheek([(.819,.477),(.911,.509),(1.02,.501),(1.077,.392),(1.143,.361)],4)
    cheek([(.0,.471),(.42,.46),(.779,.405),(.799,.318),(.62,.344),(.364,.36),(0,.361)],6)
    cheek([(.0,.45),(.42,.442),(.763,.384)],3)
    cheek([(.0,.312),(.44,.309),(.749,.269),(.744,.18),(.437,.212),(.0,.224)],6)
    cheek([(.0,.279),(.422,.279),(.732,.231)],3)
    cheek([(.146,.066),(.224,.143),(.221,.214),(.263,.215),(.268,.124),(.23,.021)],4)
    for x0 in [.697,.877]:
        for r in [.032,.017]:ring(2.556,-x0*sgn,r,210,3)
    for i in range(8):
        x0=.426+i*.024
        cheek([(x0,.389-i*.003),(x0+.052,.433-i*.003)],3)
    cheek([(.832,.528),(.832,.566)],2,198)
    cheek([(.0,.541),(.835,.541)],2,211)
    cheek([(.791,.553),(.835,.541),(.791,.529)],4,225)
    cheek([(.943,.019),(1.107,.019),(1.107,.318)],2)
    cheek([(.917,.117),(1.135,.335)],4)
    for i in range(6):
        cheek([(.976+i*.016,.058),(1.01+i*.016,.094)],4)
dashed(2.507,3.079,0,0,.032,232)
for r in [.082,.073,.046]:ring(2.612,0,r,242,4)
for i in range(10):
    a=math.tau*i/10
    ring(2.612+.061*math.cos(a),.061*math.sin(a),.004,237)
# Run one section witness right across the moving half of the drawing.
# The arrows at both ends survive the change of angle on the returns.
for side in [-1,1]:
    def rule(coords,w=4,k=241):
        ln([(x,side*y) for x,y in coords],w,k)
    def solid(coords,value=232):
        d.polygon([xy(x,side*y) for x,y in coords],fill=value)
    rule([(-2.46,.057),(-1.713,.091),(-1.257,.129),(-.767,.159)],6)
    rule([(-2.46,.068),(-1.713,.104),(-1.257,.141),(-.767,.171)],2)
    rule([(-1.214,.401),(-.864,.773),(-.571,1.07),(-.367,1.343),(-.053,1.641),(.348,1.944)],12,248)
    rule([(-1.208,.355),(-.831,.754),(-.536,1.052),(-.332,1.318),(-.031,1.607),(.382,1.923)],3,247)
    for x0,y0 in [(-.866,.774),(-.571,1.07),(-.367,1.343),(-.053,1.641)]:
        ring(x0,y0*side,.038,247,5)
        ring(x0,y0*side,.031,0,7)
        ring(x0,y0*side,.014,236,8)
    solid([(-1.262,.35),(-1.127,.462),(-1.167,.491)])
    solid([(.348,1.944),(.177,1.836),(.211,1.792)])
    # Twin registration bars identify the outside margin.
    solid([(-.674,1.471),(-.519,1.472),(-.138,1.849),(-.287,1.849)],236)
    solid([(-.764,1.471),(-.719,1.471),(-.329,1.849),(-.376,1.849)],237)
    rule([(-.822,1.482),(-.438,1.844)],5,242)
    rule([(.385,1.871),(1.387,1.871),(1.609,1.656)],8,244)
    rule([(.39,1.896),(1.397,1.896),(1.616,1.681)],2,239)
    for j in range(25):
        x=.403+.039*j
        rule([(x,1.875),(x,1.822 if j%5==0 else 1.849)],4)
    for j in range(2):
        rule([(.338,1.34-.026*j),(.826,1.036-.026*j),(1.231,.722-.026*j)],7-4*j)
    # Two triangular register marks frame the short leading edge.
    solid([(-2.745,1.036),(-2.456,1.124),(-2.456,1.189)])
    rule([(-2.487,1.155),(-2.154,1.252),(-1.939,1.252)],5)
im.save(base/'drawing.png',optimize=True)
# Monochrome graphic masks. Colour and reflectivity come from the shaders.
for name,txt,sz,style in [('number','27',440,'italic'),('name','VELA',379,'italic'),('team','V E L A     /     R A C I N G',155,'bold'),('tyre','V E C T O R',175,'italic'),('compound','S    /    0 1',150,'bold'),('spec','VX – 27',218,'italic')]:
    im=Image.new('L',(3300,600)); d=ImageDraw.Draw(im)
    word(d,(1630,300),sz,txt,255,style)
    im.crop(im.getbbox()).save(base/(name+'.png'))
im=Image.new('L',(600,360));d=ImageDraw.Draw(im)
logo(d,4,4,348,255);im.save(base/'mark.png')
# Small-format artwork for the workshop tools and the model.
def plate(w,h):
    graphic=Image.new('L',(w,h))
    return graphic,ImageDraw.Draw(graphic)
def decal(im,name):
    im.save(base/(name+'.png'),optimize=True)
im,d=plate(2400,128)
word(d,(124,65),84,'2H',255,'bold')
d.rounded_rectangle([15,12,231,121],52,outline=244,width=7)
d.line([271,0,271,127],217,7)
word(d,(736,65),92,'D R A U G H T I N G',249,'italic')
d.polygon([(1266,105),(1318,23),(1344,23),(1292,105)],fill=235)
d.polygon([(1314,105),(1366,23),(1392,23),(1340,105)],fill=235)
word(d,(1860,65),71,'G R A P H I T E   0 2',223,'mono')
logo(d,2234,19,93,247)
decal(im,'lead')
im,d=plate(1088,240)
for i in range(3):
    x=29+70*i
    d.polygon([(x,217),(x+64,25),(x+122,25),(x+59,217)],fill=255)
word(d,(675,115),224,'HYBRID',247,'italic')
decal(im,'hybrid')
im,d=plate(728,728)
d.ellipse((33,33,694,694),outline=251,width=27)
d.polygon([(378,118),(159,434),(329,434),(289,612),(572,274),(400,274),(476,118)],fill=253)
decal(im,'live')
im,d=plate(1224,204)
for j in range(12):
    x=20+37*j
    d.polygon([(x,180),(x+51,24),(x+73,24),(x+22,180)],fill=255)
word(d,(857,100),145,'F1 / 027',235,'bold')
decal(im,'series')
im,d=plate(1024,220)
word(d,(516,97),187,'V E L A',248,'bold')
d.line((43,185,981,185),236,7)
decal(im,'visor')
im,d=plate(1656,176)
word(d,(826,91),146,'CARBON   /   2 x 2',227,'bold')
decal(im,'tow')
im,d=plate(1792,212)
word(d,(354,99),152,'VX-27',237,'bold')
for j in range(46):
    xx=737+j*21
    d.rectangle((xx,29,xx+int(3+11*math.sin(3.84*j)**2),183),fill=246)
decal(im,'scrutineer')
# Woven carbon. Four interlaced over-two / under-two diagonal repeats.
j,i=np.mgrid[0:512,0:512].astype(np.float64)/64
warp=(np.floor(i)-np.floor(j))%4<2
axis=np.where(warp,i,j)
across=np.where(warp,j,i)
r=axis%1
tow=np.sin(np.pi*r)**.42
w=(np.sin(axis*math.tau*11)*.086+np.sin(axis*math.tau*16.5)*.046)
overlap=.80+.20*np.cos(math.pi*(across-np.floor(axis)+np.where(warp,.03,0)))
shade=tow*(np.where(warp,.79,.35)+w)*overlap
Image.fromarray((np.clip(shade,0,1)*255).astype(np.uint8)).save(base/'twill.png')
# Etched metric rule
im=Image.new('L',(6400,380));d=ImageDraw.Draw(im)
for i in range(601):
    x=80+i*10.4
    d.line((x,0,x,148 if i%10==0 else 100 if i%5==0 else 52),255,6 if i%5==0 else 4)
    d.line((x,380,x,252 if i%10==0 else 299 if i%5==0 else 324),255,7 if i%5==0 else 4)
    if i%10==0:word(d,(x,194),76,str(i//10),255,'bold')
word(d,(900,275),38,'TEMPERED STEEL     /     600 mm     •     20 °C',229,'bold')
im.save(base/'ruler.png')
print('Generated',base)

# Thread and pore density for a 60 mm tile of cotton stock.
rand=np.random.default_rng(93)
grain=Image.new('L',(2048,2048),124)
d=ImageDraw.Draw(grain)
for i in range(186000):
    x,y=rng.random()*2048,rng.random()*2048
    a=rng.gauss(.35,1.14);l=rng.uniform(2.2,32)
    dy,dx=l*math.sin(a),l*math.cos(a)
    col=rng.randrange(28,218) if i%7 else rng.randrange(82,146)
    d.line([(x,y),(x+dx*.42-dy*.063,y+dy*.48+dx*.048),(x+dx,y+dy)],fill=col,width=1+(i%4==0))
a=np.clip(rand.normal(0,18,(2048,2048))+np.asarray(grain),0,255)
Image.fromarray(a.astype('uint8')).save(base/'tooth.png')

# An optical falloff plate in stops for the physical camera gate.
h,w=540,960
y,x=np.mgrid[-1:1:h*1j,-1:1:w*1j]
v=(x*x*.84+y*y*.63)**1.21
Image.fromarray(np.uint8(255*np.clip(.945*v,0,1))).save(base/'falloff.png')
# A continuous industrial skyline through all twenty-one panes. Distant
# workshops, soft trees and glints retain parallax against the mullions.
from PIL import ImageFilter
horizon=random.Random(498)
W,H=8160,864
lights=Image.new('RGB',(W,H))
d=ImageDraw.Draw(lights)
for row in range(H):
    q=math.sin(row/H*math.pi/2)**1.29
    d.line((0,row,W,row),fill=tuple(round(a+(b-a)*q) for a,b in zip((53,93,131),(249,226,170))))
for level in range(3):
    x=-16
    while x<W:
        span=horizon.randint(43,391)
        top=horizon.randint(319,642)+65*level+int(33*math.sin((x+level*43)/1111))
        depth=horizon.uniform(.764,1.227)
        tone=tuple(int(z*depth) for z in [(149,176,175),(117,144,148),(67,91,97)][level])
        d.rectangle((x,top,x+span,H),fill=tone)
        d.rectangle((x,top-3,x+span,top+5),fill=(176,165,131))
        if horizon.random()<.67:
            r=horizon.randint(x,x+span//2)
            d.rectangle((r,top-horizon.randint(14,67),r+span//3,top),fill=tone)
        step=horizon.randint(23,48)
        for j in range(top+17,H,36):
            for i in range(x+9,x+span-21,step):
                c=horizon.choice([(76,101,109),(121,137,137),(95,121,133),(235,199,117)])
                if horizon.random()<.83:
                    d.rectangle((i,j,i+step*.51,j+18),fill=tuple(int(.53*a+.47*b) for a,b in zip(c,tone)))
        x+=span+horizon.randint(4,21)
for xx,yy,size in [(519,689,322),(1179,935,299),(2003,633,193),(3350,764,316),(4106,761,368),(4970,839,257),(5420,643,249),(7105,813,334),(7810,781,256)]:
    for j in range(1028):
        theta=horizon.uniform(0,2*math.pi)
        k=size*math.sqrt(horizon.random())
        x=xx+math.cos(theta)*k*1.148;y=yy+math.sin(theta)*k
        r=horizon.uniform(3,36)
        tint=horizon.choice([(77,95,81),(74,99,98),(64,97,94),(126,134,87),(128,128,85),(198,181,125),(198,201,171)])
        d.ellipse((x-r,y-r,x+r,y+r),fill=tint)
lights=lights.filter(ImageFilter.GaussianBlur(13.6))
bb=np.asarray(lights,dtype=np.float32)
xx,yy=np.arange(W)[None,:],np.arange(H)[:,None]
q=.618*np.exp(-((xx-3747)/839)**2-((yy-315)/663)**2)
q+=.387*np.exp(-((xx-6326)/714)**2-((yy-487)/361)**2)
bb=bb+(np.array([268,229,172])[None,None,:]-bb)*q[:,:,None]
Image.fromarray(np.uint8(np.clip(bb,0,255))).save(base/'outlook.png')

# Developed skins on the folded sections carry a detail elevation, registration
# marks and scale lettering on the reverse of the blueprint.
im=Image.new('L',(3000,1000));d=ImageDraw.Draw(im)
for i in range(0,3000,75):d.line((i,0,i,1000),48 if i%300 else 81,1 if i%300 else 2)
for i in range(0,1000,75):d.line((0,i,3000,i),48 if i%300 else 81,1 if i%300 else 2)
for x in [142,870,1530,2438,2862]:
    for y in [123,799]:
        d.ellipse((x-41,y-41,x+41,y+41),outline=239,width=5)
        d.ellipse((x-10,y-10,x+10,y+10),outline=202,width=3)
        d.line((x-67,y,x+67,y),213,3)
        d.line((x,y-67,x,y+67),213,3)
    for y in range(0,1000,48):d.line((x,y,x,y+30),175,3)
for y in [206,712]:
    d.line((16,y,2988,y),218,4)
    for x in [142,870,1530,2438,2862]:
        d.polygon(((x,y),(x+62,y-9),(x+62,y+9)),fill=245)
        d.polygon(((x,y),(x-62,y-9),(x-62,y+9)),fill=245)
for x,y,string in [(506,162,'610.0'),(1181,162,'552.5'),(1984,162,'R.  762'),(2624,162,'354.8'),(508,665,'A  –  A'),(1176,665,'128.0'),(1971,665,'760.0')]:
    word(d,(x,y),55,string,224)
for q in range(0,9):
    d.line((1355+q*89,273,1279+q*89,453,1104+q*89,524),138,4)
d.line((0,640,321,554,1044,512,1674,245,2744,351,3000,398),239,7)
d.line((0,664,338,572,1052,533,1685,269,2740,364,3000,414),234,3)
for x in range(0,3000,50):d.line((x,587,x+30,587),191,3)
for x in range(877,2440,23):d.line((x,843,x,843+(55 if (x-877)%115==0 else 22)),187,3)
word(d,(564,378),226,'27',239,'italic')
word(d,(2143,506),58,'VX  /  27',249,'bold')
word(d,(1749,953),45,'S E C T I O N     C    –    C       /       0 2 7',219)
word(d,(462,805),48,'VELA    /    1 : 10',233,'bold')
im.save(base/'fold.png')


# Rubber viewed edge-on to the rolling direction. Red stores deposited
# rubber, green the difference between scrubbed and glazed regions, and
# blue the height of torn grain. The first coordinate closes round the rim.
def tread_scan():
    w,h=3072,704
    rng=np.random.default_rng(2128)
    xx=np.arange(w)[None,:]
    yy=np.arange(h)[:,None]
    def relief(width,height):
        # Interpolate a padded row of periodic Gaussian samples. Cropping
        # out the two padding cells makes the 12 o'clock seam invisible.
        b=rng.normal(0,1,(height,width)).astype(np.float32)
        b=np.pad(b,((0,0),(2,2)),mode='wrap')
        im=Image.fromarray(b)
        xlo=w*2/width
        Z=im.resize((w+round(xlo*2),h),Image.Resampling.BICUBIC)
        return np.asarray(Z)[:,round(xlo):round(xlo)+w]
    long=relief(24,216)
    bands=relief(7,97)
    tears=relief(174,141)
    grain=relief(687,343)
    drag=relief(49,381)
    scrub=relief(23,16)
    # A shear across the width makes the rolled residue lean back into
    # the trough of the adjacent heat band. The warping is also periodic.
    strain=np.mod(xx+np.rint(12*relief(16,41)+3*scrub).astype(int),w)
    arc=np.clip(yy+np.rint(1.86*relief(27,7)+.81*relief(66,24)).astype(int),0,h-1)
    edge=np.abs(2*yy/h-1)
    dry=.429*long+.326*scrub+.261*bands
    rind=.721*tears+.351*grain+.484*dry+.146*drag
    shoulder=np.clip((edge-.36)*2,0,1)
    marbles=np.zeros((h,w),np.float32)
    for _ in range(285):
        x=rng.integers(w);y=rng.integers(h)
        length=rng.integers(3,33);r=rng.uniform(.51,4.867)
        k=np.arange(-length,length+1)
        cross=y+np.rint(.062*k+.7*np.sin(k*.241)).astype(int)
        for m in range(-round(r),round(r)+1):
            y0=np.clip(cross+m,0,h-1)
            u=np.maximum(0,1-(k/length)**2-(m/r)**2)
            marbles[y0,(x+k)%w]+=u*(.23+.77*shoulder[y,0])
    pebble=np.clip((rind-.689)*1.373,0,1)*(.419+.581*shoulder)+marbles
    c=np.clip(.417+.072*drag+.185*dry+.013*grain+.078*long-.197*pebble,0,1)
    ht=.441+.047*grain-.042*drag+.046*tears+.423*pebble
    rgb=np.stack((pebble,c,ht),axis=-1)[arc,strain]
    rgb[:,:,2]+=rng.normal(0,.041,(h,w))
    Image.fromarray((np.clip(rgb,0,1)*255).astype('uint8')).save(base/'vulcan.png')
tread_scan()
