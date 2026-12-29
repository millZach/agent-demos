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
    area[:]=np.clip(c+(grain*1.75+clouds*1.55)[...,None]*noise,0,255).astype('uint8')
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
wob=clouds*.006
h=x+.035*np.sin(y*5)+.054*np.sin(y*10+.35)+wob
c=grad(x,(0,'46d696'),(.76,'29c498'),(1.25,'16ac95'),(1.94,'23b68b'),(2.2,'65d994'),(3,'a4e9a3'))
wash('116765',f(h,.56,1.47)*f(h,2.25,1.5)*.4)
# Irregular bands swept back at the flanks
r=y+.106*np.cos(x*3.6)+.057*np.cos(x*6.15)+.024*np.sin(15*x+2*y)+.009*clouds
for i,(ctr,rad) in enumerate([(1.03,.26),(1.87,.236),(2.72,.25),(3.52,.201),(4.206,.158),(4.95,.213),(5.72,.15)]):
    thick=rad*(.87+.225*np.cos(6*x+i*.83)+.142*np.sin(10*x-.4*i))
    offset=np.abs(r-ctr+.035*np.sin(8*x+i))
    edge=offset-thick
    alpha=f(edge,.03,-.024)*f(h,1.84+.13*np.cos(7*y)+i*.076,1.30+i*.10)
    wash(grad(x,(0,'128975'),(.91,'0a7068'),(1.63,'0a6367')),alpha*.93)
    wash('53e5ae',f(np.abs(r-ctr-thick-.055),.043,.007)*f(h,1.31,.58)*.73)
# paired trailing motif, chalk-gold broken stripes
edge=.674+.090*np.sin(6.742*y+1)+.061*np.sin(13.2*y-.45)+wob
wash('06646c',f(np.abs(h-edge),.223,.105)*.47*f(y,4.35,3.5))
wash(ler('ffe071','b2f58e',f(y,1.22,3.54)),f(np.abs(h-edge),.12,.056)*.83*f(y,3.87,2.95))
wash('ffe995',f(np.abs(h-edge),.064,.021)*.43*f(y,3.4,2.8))
# taper on last two tail rings
wash('89edab',f(y+wob+.042*np.cos(x*5),5.83,5.98))
wash(grad(y,(5.85,'fff1a0'),(6.21,'ffc748'),(6.58,'ff983f'),(6.72,'ff9762')),f(y+.027*np.cos(x*5)+wob,5.965,6.006))
wash('7af0aa',f(np.abs(h-1.923),.46,.17)*f(y,5.74,4.87)*.44)
wash(grad(x,(1.89,'f5cb66'),(2.23,'ffed97'),(2.52,'fff1c7'),(3.06,'ffdaa0')),f(h+.072*np.cos(8*y),1.968,2.03)*f(y,5.972,5.77))
# larger marks, little golden irregularly sized leopard ocelli
for i,(a0,b0,r0) in enumerate([
(.37,1.32,.099),(.27,1.63,.051),(.20,2.29,.127),(.349,2.397,.052),(.18,3.14,.071),
(1.08,.99,.121),(.89,1.54,.124),(1.16,1.29,.056),(1.25,1.77,.079),(1.12,2.13,.163),
(.9,2.355,.065),(1.42,2.288,.094),(.93,2.83,.108),(1.26,3.05,.143),(1.087,3.302,.076),
(.906,3.76,.176),(.565,3.866,.075),(.323,4.302,.147),(.735,4.383,.078),(.44,4.99,.099),
(1.20,4.847,.19),(.846,5.53,.151),(1.399,5.75,.127),(.42,5.61,.064)]):
    a0*=1.07 if b0>.4 else 1
    rx=r0*(1+.135*np.sin(i*1.74))*(1+.56*f(b0,3.35,4.06))
    if i%3!=1:
        stamp(x,y,a0,b0,rx*1.51,r0*1.53,'074f5b',.125,.33*i,.8)
    stamp(x,y,a0,b0,rx,r0,['ffce4c','b1ffc4','ffe16b','8df5b6'][i%4],.105,.33*i)
    if r0>.1:stamp(x,y,a0-.029,b0-.033,rx*.45,r0*.37,'fff3a7',.34,.4,.75)
for i in range(103):
    a0=rng.uniform(.095,1.975);b0=rng.uniform(.56,5.74)
    rr=rng.uniform(.013,.041)
    stamp(x,y,a0,b0,rr*(1+.91*f(b0,3.39,5)),rr,['025860','a4ffbe','b2ffc8','fff2a4'][i%4],.24,.24*i,.78)
wash('15665b',f(y,1.46,.78)*.43)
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
wash('ffe89a',f(y,edge+.012,edge-.011)*f(x,1.221,1.367))
wash('077267',f(y,.268,.46)*f(y,.777,.5)*f(x,1.46,1.88)*.52)
wash('1fb48b',f(y,.68,1)*.64)
# crown accents
for a0,b0,w0,h0,ch in [(0,.498,.198,.049,'158776'),(.262,.552,.102,.029,'1c9176'),(.528,.682,.22,.045,'14977a'),(.19,.738,.091,.023,'fff493'),(2.486,.516,.134,.053,'147461'),(2.86,.595,.178,.074,'138570'),(2.58,.673,.075,.024,'ffd767'),(2.115,.424,.131,.035,'ffe181'),(1.72,.354,.081,.032,'a6f7af'),(1.60,.311,.028,.015,'affaa2')]:
    spot(x,y,a0,b0,w0,h0,ch,.142)
# cheeks and warm blush 
spot(x,y,1.286,.196,.324,.103,'47cc82',.6)
spot(x,y,1.253,.18,.235,.067,'ffa348',.138,.008)
spot(x,y,1.235,.202,.197,.043,'ffc959',.79,.045)
for a0,b0,r0 in [(1.341,.214,.033),(1.202,.186,.036),(1.108,.169,.021),(1.546,.256,.042),(1.611,.19,.023),(.381,.192,.031),(.31,.215,.025),(.456,.173,.019),(.033,.26,.017),(.114,.292,.029),(.279,.337,.031),(.36,.368,.017)]:
    spot(x,y,a0,b0,r0,r0*.527,'fff5b2',.198)
# nostril shading, green dimples
spot(x,y,.168,.218,.087,.046,'168164',.62,0,.53)
spot(x,y,1.305,.043,.055,.027,'0f785d',.22,.03,.94)
put()
grid((506,5,185,301))
def legs_map(hind):
    global c
    x=np.abs(np.mod(u+.003,1)-.25)
    x=np.minimum(x,1-x)*2
    c=grad(x,(0,'23b58e'),(.27,'22b592'),(.58,'48cf95'),(.911,'9de69c'),(1,'b5e99a'))
    wash('239d85',(1-f(v,.05,.238))*.56)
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
c=grad(v,(0,'ab284d'),(.38,'df3f5e'),(.681,'ff697d'),(1,'ff8d89'))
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
for i,(a,b,r0) in enumerate([(.17,.396,.038),(.288,.469,.028),(.352,.325,.021),(.22,.294,.015),(.114,.47,.019),(.413,.531,.046),(.455,.411,.028),(.054,.567,.028),(.288,.247,.013)]):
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
wash('fff399',f(lines,.01,1.32)*f(r,.915,.74)*.41)
wash('bc401c',f(lines,0,-1.42)*f(r,.921,.81)*.26)
wash('ffac2d',f(np.abs(r-.843),.046,.005)*.84)
wash('76302a',f(r,.825,.893))
wash('2b182c',f(r,.875,.926))
wash('123635',f(r,.946,1.089))
p=((abs(x)/.492)**2.28+(abs(y-.038)/.716)**2.28)**(1/2.28)
wash('ffdb5d',f(p,1.101,1.031))
wash('a44321',f(p,1.052,1.015))
wash(grad(y,(-.656,'45203a'),(-.237,'200f25'),(.176,'100e22'),(.51,'25172a')),f(p,1.006,.978))
wash('514569',f(y-.135*x,.252,.469)*f(p,1.077,.899)*.56)
spot(x,y,.215,-.503,.213,.058,'934253',.76,.57,.56)
spot(x,y,-.238,.339,.16,.175,'ffffed',.05,-.2)
spot(x,y,-.045,.533,.056,.056,'fffde9',.088)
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
    put(.65)
Image.fromarray(atlas).save(base+'/work/Pip.png',compress_level=3)
