"""Illustrated enamel colours and gradients, painted directly in the parameter space of each mesh patch."""
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter
S=2
atlas=np.full((1024*S,1024*S,3),[35,158,126],np.uint8)
rng=np.random.default_rng(73)
def col(h):
    if type(h)!=str:return h
    return np.array([int(h[k:k+2],16) for k in [0,2,4]],np.float32)
def f(x,a=0,b=1):
    r=np.clip((x-a)/(b-a),0,1)
    return r*r*(3-2*r)
def ler(a,b,t):
    return col(a)+(col(b)-col(a))*np.asarray(t)[...,None]
def grad(t,*keys):
    z=col(keys[0][1])
    for (x,a),(y,b) in zip(keys,keys[1:]):z=ler(z,b,f(t,x,y))
    return z
def grid(box):
    global u,v,c,area,grain,clouds
    x,y,w,h=[k*S for k in box]
    g=S*4
    area=atlas[y-g:y+h+g,x-g:x+w+g]
    v,u=np.mgrid[-g:h+g,-g:w+g].astype(np.float32)
    u=np.clip((u+.5)/w,0,1);v=np.clip((v+.5)/h,0,1)
    grain=rng.standard_normal(u.shape).astype(np.float32)
    clouds=gaussian_filter(grain,3)*10+gaussian_filter(grain,12)*32
    c=np.zeros(u.shape+(3,),np.float32)
def put(noise=1):
    area[:]=np.clip(c+(grain*1.55+clouds*.88)[...,None]*noise,0,255).astype('uint8')
def wash(color,alpha):
    global c
    c=ler(c,color,np.clip(alpha,0,1))
def spot(x,y,x0,y0,w,h,ink,blur=.11,rot=0,blend=1,oval=2):
    xx,yy=x-x0,y-y0
    d=(np.abs((xx*np.cos(rot)+yy*np.sin(rot))/w)**oval+np.abs((yy*np.cos(rot)-xx*np.sin(rot))/h)**oval)**(1/oval)
    wash(ink,f(d,1+blur,1-blur)*blend)
def stamp(x,y,x0,y0,w,h,ink,blur=.13,rot=0,blend=1):
    # evaluate spot locally for larger maps
    global c
    m=(np.abs(x-x0)<=1.6*max(w,h))&(np.abs(y-y0)<=1.6*max(w,h))
    xx=x[m]-x0;yy=y[m]-y0
    d=np.hypot((xx*np.cos(rot)+yy*np.sin(rot))/w,(yy*np.cos(rot)-xx*np.sin(rot))/h)
    c[m]=ler(c[m],ink,f(d,1+blur,1-blur)*blend)
tau=np.pi*2
# Pond green with a sunlit line down the back and three broken saddles
grid((5,5,489,619))
x=np.abs(u-.5)*6.12
y=v*6.72
wob=clouds*.002
h=x+.035*np.sin(y*5)+.054*np.sin(y*10+.35)+wob
c=grad(x,(0,'46d696'),(.76,'29c498'),(1.25,'16ac95'),(1.94,'23b68b'),(2.2,'65d994'),(3,'a4e9a3'))
wash('116765',f(h,.56,1.47)*f(h,2.25,1.5)*.4)
# Irregular bands swept back at the flanks
r=y+.102*np.cos(x*3.6)+.042*np.cos(x*6.15)+.009*np.sin(15*x+2*y)+.003*clouds
for i,(ctr,rad) in enumerate([(1.03,.26),(1.87,.217),(2.72,.222),(3.52,.209),(4.234,.206),(4.97,.201),(5.602,.196)]):
    thick=rad*(.87+.225*np.cos(6*x+i*.83)+.142*np.sin(10*x-.4*i))
    offset=np.abs(r-ctr+.035*np.sin(8*x+i))
    edge=offset-thick
    alpha=f(edge,.016,-.016)*f(h,1.54+.11*np.cos(7*y)+i*.154,1.09+i*.151)
    wash(ler(grad(x,(0,'118977'),(.91,'0b7866'),(1.63,'0a6367')),'075962',f(y,2.95,3.74)),alpha*.98)
    wash('a2f8a1',f(np.abs(r-ctr-thick-.045),.041,.016)*f(h,1.54,.58)*.77)
# paired trailing motif, chalk-gold broken stripes
edge=.667+.113*np.sin(6.742*y+1)+.058*np.sin(13.2*y-.45)+wob
wash('06646c',f(np.abs(h-edge),.223,.105)*.47*f(y,4.35,3.5))
wash(ler('ffe071','b2f58e',f(y,1.22,3.54)),f(np.abs(h-edge),.102,.071)*.94*f(y,3.87,2.95))
wash('ffe995',f(np.abs(h-edge),.064,.021)*.43*f(y,3.4,2.8))
# taper on last two tail rings
wash('a7ef9a',f(y+wob+.039*np.cos(x*3.16),5.648,5.713))
wash(grad(y,(5.68,'ffe24e'),(5.94,'ffbf29'),(6.25,'ff8128'),(6.72,'ff7449')),f(y+.038*np.cos(x*3.16)+wob,5.737,5.758))
wash('7af0aa',f(np.abs(h-1.923),.46,.17)*f(y,5.52,4.62)*.44)
wash(grad(x,(1.89,'f5cb66'),(2.23,'ffed97'),(2.52,'fff1c7'),(3.06,'ffdaa0')),f(h+.072*np.cos(8*y),1.968,2.03)*f(y,5.679,5.39))
# larger marks, little golden irregularly sized leopard ocelli
for i,(a0,b0,r0) in enumerate([
(.382,1.32,.096),(.235,1.62,.047),(.297,2.288,.071),(.131,2.42,.035),(.251,3.06,.064),
(1.08,.99,.121),(.938,1.745,.11),(1.26,1.526,.038),(1.345,1.878,.077),(1.06,2.058,.052),
(.762,2.355,.051),(1.645,1.743,.067),(.73,2.824,.067),(1.238,3.256,.079),(1.137,3.403,.049),
(.906,3.76,.176),(.565,3.866,.075),(.445,4.19,.102),(.735,4.251,.052),(.29,4.96,.06),
(1.15,4.907,.131),(.846,5.486,.089),(1.379,5.482,.045),(.492,5.32,.042)]):
    a0*=1.07 if b0>.4 else 1
    rx=r0*(1+.135*np.sin(i*1.74))*(1+.56*f(b0,3.35,4.06))
    if i%3!=1:
        stamp(x,y,a0,b0,rx*1.51,r0*1.53,'074f5b',.125,.33*i,.8)
    stamp(x,y,a0,b0,rx,r0,['ffce4c','b1ffc4','ffe16b','8df5b6'][i%4],.105,.33*i)
    if r0>.1:stamp(x,y,a0-.029,b0-.033,rx*.45,r0*.37,'fff3a7',.34,.4,.75)
for i in range(71):
    a0=rng.uniform(.095,1.975);b0=rng.uniform(.56,5.74)
    rr=rng.uniform(.013,.041)
    stamp(x,y,a0,b0,rr*(1+.91*f(b0,3.39,5)),rr,['025860','a4ffbe','b2ffc8','fff2a4'][i%4],.24,.24*i,.78)
wash('15665b',f(y,1.12,.59)*.29)
# cool green fade through the roots of the limbs
for cy in [5,12]:
    hdist=np.maximum(abs(x-1.53)/.576,abs(y-cy*.21)/.42)
    hue=grad(x,(.673,'1a9a77'),(1.347,'0d907f'),(1.835,'25ae91'),(2.17,'84d58a'),(2.28,'ffe49a'))
    wash(hue,f(hdist,1.284,.986)*.99)
body=c.copy()
put()
# head: muzzle, cheek patches and crown
grid((5,636,489,383))
x=np.abs(u-.5)*6.283;y=v
c=grad(y,(0,'4cbf87'),(.064,'81dc95'),(.197,'4cd4a0'),(.366,'25c49a'),(.619,'27bb90'),(.93,'59db98'))
wash('0f8578',f(x,.585,1.21)*f(y,.123,.379)*.66)
wash('45d697',f(y,.54,.934))
wash('ffee9b',f(y,.074,.011)*f(x,1.594,1.228)*.95)
# shaded back of cheeks transitioning to body
edge=.072+.08*f(x,1.31,2.11)+.019*np.cos(x*9)
wash('24a88a',f(x,1.415,1.81)*f(y,.151,.035))
wash('ffe89a',f(y,edge+.012,edge-.011)*f(x,1.193,1.33))
wash('077267',f(y,.268,.46)*f(y,.777,.5)*f(x,1.46,1.88)*.52)
wash('1fb48b',f(y,.68,1)*.64)
# crown accents
for a0,b0,w0,h0,ch in [(.102,.476,.056,.027,'179b73'),(.227,.521,.036,.018,'149873'),(.528,.682,.22,.045,'14977a'),(.19,.738,.091,.023,'fff493'),(2.486,.516,.134,.053,'147461'),(2.86,.595,.178,.074,'138570'),(2.58,.673,.075,.024,'ffd767'),(2.115,.424,.131,.035,'ffe181'),(1.72,.354,.081,.032,'a6f7af'),(1.60,.311,.028,.015,'affaa2')]:
    spot(x,y,a0,b0,w0,h0,ch,.142)
# cheeks and warm blush 
spot(x,y,1.286,.196,.324,.103,'47cc82',.6)
spot(x,y,1.253,.184,.221,.065,'ff8539',.138,.008)
spot(x,y,1.235,.203,.188,.037,'ffbc44',.79,.045)
for a0,b0,r0 in [(1.341,.214,.033),(1.202,.186,.036),(1.108,.169,.021),(1.546,.256,.042),(1.611,.19,.023),(.381,.192,.031),(.31,.215,.025),(.456,.173,.019),(.082,.282,.017),(.164,.314,.026),(.279,.297,.018)]:
    spot(x,y,a0,b0,r0,r0*.527,'fff5b2',.198)
# nostril shading, green dimples
spot(x,y,.168,.218,.087,.046,'168164',.62,0,.53)
spot(x,y,1.317,.032,.041,.019,'eab05d',.28,.03,.614)
put()
grid((506,5,185,301))
def legs_map(hind):
    global c
    x=np.abs(np.mod(u+.003,1)-.25)
    x=np.minimum(x,1-x)*2
    c=grad(x,(0,'23b58e'),(.27,'22b592'),(.58,'48cf95'),(.911,'9de69c'),(1,'b5e99a'))
    wash('139779',(1-f(v,.05,.236))*.56)
    wash('22b49b',f(v,.39,.66)*.85)
    for i,ctr in enumerate([.25,.404,.653]):
        z=v-.048*np.cos(2*tau*u)-ctr+.012*np.sin(6*tau*u)+clouds*.003
        wash('116f68',f(abs(z),.068,.045)*f(x,.75,.171)*.75)
    wash('0b7369',f(x,.72,.187)*f(v,.73,.59)*f(v,.133,.23)*.17)
    for a,b,sz,ink in [(.17,.288,.048,'ffce55'),(.267,.237,.025,'ffde83'),(.317,.32,.033,'b7ffa3'),(.135,.362,.018,'fff9b1'),(.184,.432,.028,'98ffc9'),(.108,.562,.027,'ffde76'),(.24,.60,.041,'ffd363'),(.36,.521,.021,'afffc4'),(.316,.678,.017,'fffeba'),(.19,.668,.015,'fff3b7'),(.947,.459,.027,'a5fba8')]:
        if sz>.03:spot(u,v,a,b,sz*1.44,sz*1.17,'0f6866',.14)
        spot(u,v,a,b,sz,sz*.816,ink,.154)
    wash('69df95',f(v,.669,.929))
    wash('ffda62',f(v+.011*np.sin(u*tau*3),.832,.939))
    wash('ffae49',f(v,.947,1))
    # Pick up the body colour along the exact UV boundary of each limb.
    from scipy.ndimage import map_coordinates
    starts=10 if hind else 3
    outer=np.array([(4,8),(4,9),(4,10),(4,11),(3,11),(2,11),(1,11),(0,11),(0,10),(0,9),(0,8),(0,7),(0,6),(0,5),(1,5),(2,5),(3,5),(4,5),(4,6),(4,7),(4,8)])
    off=u*20.
    k1=np.interp(off,np.arange(21),outer[:,0])
    k2=np.interp(off,np.arange(21),outer[:,1])
    py=(k1+starts+(.94*v*np.cos(u*tau)))*619*S/32+4*S-.5
    px=(k2+(v*np.sin(u*tau)))*489*S/32+4*S-.5
    carry=np.stack([map_coordinates(body[:,:,ch],[py,px],order=1) for ch in range(3)],axis=-1)
    wash(carry,f(v,.135,0.0))
    if hind:
        for a,b,rx,ry,t in [(.149,.121,.027,.028,.39),(.089,.163,.015,.015,.28),(.19,.168,.011,.011,.42),(.388,.134,.033,.029,.54),(.321,.119,.013,.012,.18),(.43,.192,.015,.014,-.28),(.542,.152,.019,.017,.31),(.3,.186,.014,.014,.27)]:
            if rx>.02:spot(u,v,a,b,rx*1.54,ry*1.63,'0b6d67',.121,t)
            spot(u,v,a,b,rx,ry,'ffdc64' if rx>.018 else 'a3f5b2',.144,t)
    else:
        for a,b,r in [(.335,.146,.024),(.283,.104,.012),(.4,.212,.015),(.075,.255,.016)]:
            spot(u,v,a,b,r,r*.721,'ffdd65' if r>.017 else '99e9ac',.16)

    put()
legs_map(False)
grid((702,5,185,301))
legs_map(True)
grid((900,127,119,148))
c=grad(v,(0,'ffd961'),(.26,'ffc95a'),(.59,'ff9636'),(.83,'ffb534'),(1,'ffdc5b'))
wash('fc7329',f(abs(v-.571),.133,.03)*.42)
wash('ffe689',f(-np.sin(u*tau),.01,.79)*.95)
wash('ffe088',f(np.sin(u*tau),.43,1)*f(abs(v-.859),.168,.01)*.78)
put(.56)
grid((804,538,214,58))
c=grad(v,(0,'e8b273'),(.53,'ffde95'),(.86,'fff1b2'),(1,'ffdb84'))
x=np.abs(u-.5)*tau
wash('ffedab',f(x,1.85,1.1)*.6)
wash('ffd480',f(v,.946,1)*.73)
put(.58)
grid((802,475,215,50))
c=grad(v,(0,'aa363f'),(.18,'741e39'),(.47,'451433'),(.74,'52122d'),(1,'631533'))
put(.26)
grid((801,350,217,115))
c=grad(v,(0,'ab284d'),(.38,'df3f5e'),(.681,'ff7a8f'),(1,'ff8d89'))
wash('ca2a55',f(abs(u-.75),.029,0)*f(v,.604,.956)*.68)
spot(u,v,.697,.726,.021,.041,'ffb3a8',.43)
spot(u,v,.713,.717,.007,.022,'ffdfc4',.47)
put(.32)
grid((900,608,118,66))
c=grad(v,(0,'155c56'),(.27,'07443f'),(.55,'0a3739'),(1,'231629'))
put(.4)
grid((505,765,100,64))
c=grad(v,(0,'0c6a4c'),(.42,'124f42'),(.7,'163a37'),(1,'1c2031'))
put(.27)
grid((505,612,382,140))
x=np.sin(u*tau)
c=grad(v,(0,'33c49b'),(.36,'23b997'),(.588,'1dbb8d'),(.786,'55db90'),(.874,'96eb95'),(1,'179781'))
wash('11766d',f(x,.345,-.41)*.637)
wash('11897c',f(np.abs(x-.02),.36,.116)*f(v,.65,.418)*.79)
for i,(a,b,r0) in enumerate([(.17,.396,.028),(.288,.469,.022),(.352,.325,.021),(.22,.294,.014),(.114,.47,.012),(.413,.531,.031),(.455,.411,.019),(.054,.567,.023),(.288,.247,.013)]):
    spot(u,v,a,b,r0,2.17*r0,['a1f493','fff68d','0e9677'][i%3],.134)
put()
# radial irises and baked catchlights, with an independent glossy lobe
grid((506,319,281,281))
x=(u-.5)*3.151;y=(.5-v)*3.151
r=np.hypot(x,y);phi=np.arctan2(y,x)
lines=np.sin(63*phi+1.7*np.sin(9*phi+1.7)-2*r)+.5*np.cos(122*phi+5*r)+.5*np.cos(27*phi-3*r)+.24*grain
c=grad(y,(-.911,'ffe562'),(-.52,'ffb423'),(-.117,'f88116'),(.399,'cb4c16'),(.806,'80301f'))
wash('fff97f',f(-y,.1,.819)*f(r,.95,.76)*.56)
wash('ffc341',f(abs(r-.744),.24,.001)*f(y,.22,-.57)*.45)
wash('fff399',f(lines,.01,1.32)*f(r,.915,.74)*.29)
wash('bc401c',f(lines,0,-1.42)*f(r,.921,.81)*.184)
wash('ffac2d',f(np.abs(r-.843),.046,.005)*.84)
wash('76302a',f(r,.825,.893))
wash('2b182c',f(r,.875,.926))
wash('123635',f(r,.946,1.089))
p=((abs(x)/.521)**2.28+(abs(y-.034)/.719)**2.28)**(1/2.28)
wash('ffdb5d',f(p,1.101,1.031))
wash('a44321',f(p,1.052,1.015))
wash(grad(y,(-.656,'45203a'),(-.237,'200f25'),(.176,'100e22'),(.51,'25172a')),f(p,1.006,.978))
wash('514569',f(y-.135*x,.252,.469)*f(p,1.077,.899)*.56)
spot(x,y,.215,-.503,.213,.058,'934253',.76,.57,.56)
spot(x,y,-.219,.319,.149,.163,'ffffed',.05,-.2)
spot(x,y,-.024,.512,.054,.054,'fffde9',.088)
spot(x,y,.319,-.301,.051,.056,'fff2bc',.127)
put(.21)
for box,lo,mid,hi in [
((901,688,118,62),'eb9749','ffe25a','fff287'),
((614,765,115,65),'22aa76','91e88a','f6f689'),
((739,766,124,63),'179176','50cd89','9bec89'),
((505,842,226,176),'117263','4bc157','c2ed50'),
((742,844,155,175),'f5a32c','ff547a','ffb0a1'),
((907,843,112,80),'ed783a','ffae24','ffeb48'),
((907,938,112,78),'22ae57','6cd95d','c5ec6c'),
((879,765,140,64),'187e7b','3ee3c9','bdfddc')]:
    grid(box)
    c=grad(v,(0,lo),(.51,mid),(1,hi))
    if box[0]==505:
        rad=1-f(v,.503,.985)
        wash('208944',f(v,.546,.9)*.4)
        wash('b0ed52',f(abs(v-.479),.081,.023))
        veins=abs(np.mod(8*u+.036*np.sin(19*u+4*v),1)-.5)
        wash('c4f363',f(veins,.052,.015)*f(v,.51,.72)*.82)
        wash('def969',f(v,.896,1)*.8)
        wash('116150',f(v,.36,0)*.89)
    if box[0]==742:
        c=grad(v,(0,'ff9346'),(.261,'ff4675'),(.68,'ff5382'),(1,'ffa093'))
        wash('ffedab',f(np.sin(u*tau),.11,.92)*f(v,.75,.21)*.72)
        wash('b52b64',f(-np.sin(u*tau),.12,1)*f(v,.95,.208)*.55)
    put(.65)
Image.fromarray(atlas).save(base+'/work/Pip.png',compress_level=3)
Image.fromarray(atlas).resize((1024,1024),Image.Resampling.LANCZOS).save(base+'/work/Pip1k.png',compress_level=7)
