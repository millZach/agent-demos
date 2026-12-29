from math import pi
def ping(t,k):return k-abs(t%(2*k)-k)
def oil(X,Y):
    c=sample(X,Y);c=fixcolor(c,[140,94,48],sm(c[:,:,0]-c[:,:,2],34,60))
    return c
def flecks(amt):
    # drawn salt lines, crossed pin scratches, threadbare speckles
    ht,wd=x.shape
    n=rng.normal(size=(ht,wd))
    def cloudy(ax,ay):
        no=gaussian_filter(n,(ay,ax));return no/(no.std()+.005)
    haze=cloudy(1,1.5)
    clouds=cloudy(5,7)
    scrapes=ga(np.sin(.23*x-.14*y+.24*h+.43*clouds),.168)*sm(haze,.57,2.3)
    rub=ga(np.cos(.45*x+.11*y-.4*h+clouds*.4),.33)*sm(haze,1,2.7)
    return (scrapes*36+rub*19+sm(haze,1.8,2.65)*18+sm(n,2.04,3.03)*29+haze*2.3+clouds*2.1)*amt
def cloth():
    rough=.735;metal=0;rel=.93
    if tex=='vent':
        c=oil(925+u*16,450+v*150)*.62
    elif tex in ['coat','lining']:
        # continuous back seam, with separate samples of the pale scrapes around the vent and pockets
        b=137+np.clip((h-137)*1.012,0,476)
        bw=ramp(h,(123,34),(153,67),(209,59),(271,62),(320,72),(399,94),(460,106),(590,130),(615,132))
        sw=ramp(h,(122,31),(153,73),(205,75),(250,73),(300,81),(365,99),(445,113),(550,130),(610,140))
        back=oil(910-meta*np.minimum(bw-1,X*bw/sw),b)
        # swatch from same panel for interior and obscured sleeve area
        src=oil(911+meta*(7+ping(X*.7+y*.81+h*.07,47)),180+ping(h+12,390))
        back=mix(back,src,sm(X/bw,.87,1.18)*.95)
        sy=np.maximum(h,144)
        f=ramp(sy,(144,34),(165,35),(205,38),(252,42),(300,50),(366,62),(400,68),(448,74),(550,86),(610,92))
        w=sw-f
        side=oil(517+ping((y-510)*.77+3*np.sin(sy*.017),94),np.clip(sy,457,593))
        side=mix(src,side,sm(h,454,480))
        front=oil(231+meta*(f+np.minimum(np.maximum(X-f,3),w-4)),np.minimum(sy,596))
        front=mix(src,front,sm(h,397,423))
        c=mix(mix(front,side,sm(y,514,561)),back,sm(y,563,605))
        c=gain(c,.98+.055*np.cos(6*u+1.9)+.044*np.sin(h*.032+31*u))
        # double rows of topstitch and pale worn edges
        d=np.minimum(u*(175+sm(h,270,610)*132),(1-u)*280)
        dh=(1-v)*509
        c=gain(c,1+.25*ga(d-.7,1.4)-.22*ga(d-4.2,.75)+.24*ga(d-5.35,.67)*sm(np.sin(h*3),-.74,.12)+.21*ga(dh-5,1.35)-.25*ga(dh-7,.76))
        if tex=='lining':c=mix(c,[88,58,34],.52)*.77
        if tex=='coat':
            # weathering is heaviest along the fold and hem
            edge=sm(d,24,3);hem=sm(h,391,603)
            scuff=flecks(.67+.36*hem+.55*edge)
            thread=ga(np.sin(.26*(.68*x+.74*y+h)+.68*np.cos(.083*h-.046*y)),.158)
            thread+=ga(np.sin(.20*(h-.64*x-y)+.4*np.cos(.088*y)),.134)
            worn=sm(np.sin(.12*h+.21*x+.07*y)*np.cos(.047*x-.067*y-.17*h),.42,.8)
            scuff+=thread*worn*(21+33*hem+24*edge)
            scuff-=sm(y,560,624)*4.15
            c=c*[1.029,1.003,.9]*(1+.04*sm(y,572,516)[...,None]) + scuff[...,None]
            c=gain(c,1+.162*ga(d-1.9,1.06)-.21*ga(d-6,.86)-.29*ga(dh-6,1.32))
        c=grain(c,2.5);rel=1.23
    elif tex in ['lapel','collar','collarBack']:
        if tex=='lapel':
            a=1619+u*(104-92*v);b=545+201*v+(1-v)*u*64
            c=oil(a,b)
            c=mix(c,oil(1661+u*34,637+v*43),sm(v,.44,.9))
        else:
            c=oil(915+u*64+v*12,298+v*69+19*u)
            if tex=='collarBack':c*=.63
        if tex=='collar':c=gain(c,1-.29*ga(v-.91,.018)+.29*ga(v-.94,.018))
        else:c=gain(c,1-.32*ga(u-.91,.014)+.26*ga(u-.94,.017)-.21*ga(v-.865,.018)+.19*ga(v-.905,.021))
    elif tex=='edging':
        c=grain(solid([168,120,67]),8)
    elif tex in ['button','gold','brass','leather','belt','brown','seam','eyelet','matte']:
        if tex=='button':
            c=sample(1667+14.5*np.sin(u*6.283)*np.sin(v*3.14),757-14.5*np.cos(u*6.283)*np.sin(v*3.14))
            c=c*[1.07,1.032,.9]
            c=gain(c,1.05-.54*ga(v-.66,.035)+.25*ga(v-.51,.065)+.21*ga(v-.93,.08))
            metal=.67;rough=.365
        elif tex in ['brass','gold','eyelet']:
            c=solid([182,134,78] if tex=='brass' else [220,169,86] if tex=='gold' else [106,66,31])
            c=gain(c,1+.083*np.cos(u*6.28)+.092*np.cos(v*13))
            metal=.68;rough=.31
        elif tex=='matte':c=solid([31,21,14])
        elif tex=='seam':c=solid([133,87,52])
        elif tex=='belt':
            c=sample(246+ping(x,7),np.clip(h,283,305))
            c=gain(c,1.15-.23*ga(h-303,.66)+.4*ga(h-304,.53)+.23*ga(h-284,.54))
        else:
            c=sample(287-4*np.cos(6.28*u)+v*2,349+v*30)
            c=gain(c,1.13-.18*np.sin(u*6.28))
            if tex=='brown':c*=.76
            rough=.51
        c=grain(c,3.4)
    elif tex=='knit':
        a=1456+ping(x*2.85+38,46)
        b=733+ping((h-155)*2.7,77)
        c=sample(1512+ping(x*2.97+8,30),645+ping((h-155)*2.63,150))
        # embroidered rope cables with alternating overlapping yarn
        p0=(x+10.5)%21-10.5
        wave=np.sin(h*.155+.38*np.sin(h*.076))*5.08
        for k in (1,-1):
            offset=p0-k*wave
            on=sm(abs(offset),4.93,3.26)
            shade=(ga(offset+1.32,2)*.144-ga(offset-3,1.22)*.153+.06*np.cos(offset*4.7+.21*h))
            over=sm(k*np.cos(h*.155),-.12,.12)
            c=gain(c,1+on*(shade*1.64+.04)*(.48+.55*over)-.18*ga(offset-4.5,.68))
        c=mix(c,sample(225+ping(x,17),345+ping(h-345,19)),sm(h,339,343))
        c=fixcolor(c,[190,167,139],sm(c[:,:,0],72,132))
        c=gain(c,1.18-.15*ga(h-279,5)-.22*ga(h-309,5)-.18*ga(h-363,3))
        rel=1.47
    elif tex=='roll':
        c=sample(1453+ping(5*(u-.5)*164,67),416+v*54-6*abs(np.cos(u*31)))
        c=mix(c,[186,163,147],.19)
        c=gain(c,1.095-.17*np.cos(u*6.283*38)-.11*ga(v-.63,.087))
        rel=1.2
    elif tex in ['sleeve','cuff','liner','sleeveWelt']:return sleeve()
    elif tex in ['hand','finger','nail']:return hand()
    elif tex in ['pants','foot','sole','boot','tread','welt','bootcuff']:return footwear()
    elif tex in ['scarf','fringe','hemp','braid']:return textiles()
    else:raise KeyError(tex)
    return c,rough,metal,rel

def sleeve():
    if tex=='liner':return grain(solid([65,41,20]),4),.87,0,.8
    if tex=='sleeveWelt':return grain(solid([108,71,35]),4),.8,0,.8
    if tex=='cuff':
        c=oil(566+42*ping(u*2,1),318+v*15+10*(2*ping(u*2,1)-1)**2)
        c=mix(c,oil(922+62*u,250+v*33),.41)
        c=gain(c,1.114+.28*ga(v-.1,.036)+.27*ga(v-.84,.04)-.27*ga(v-.21,.03)-.23*ga(v-.74,.014)-.21*sm(v,.91,.98))
    else:
        mid=ramp(h,(143,64),(172,71),(218,89),(263,109),(311,133),(340,145))
        a=mid+np.clip(X-mid,-17,17)
        sh=np.clip(h,161,308)
        src=oil(925+ping(y*.87+X,42),sh+38)
        f=oil(231+meta*a,sh)
        b=oil(910-meta*a,sh)
        sid=oil(585+np.clip(y-584,-22,23),np.minimum(sh,303))
        c=mix(mix(f,sid,sm(y,564,581)),b,sm(y,592,609))
        c=mix(c,src,.18+.65*sm(h,308,322))
        c=gain(c,1.03+.15*ga(v-.15,.012)-.28*ga(v-.158,.008)-.27*ga(u-.987,.006)+.24*ga(u-.971,.007))
    c=c*[1.018,1.004,.926]+flecks(.716)[...,None]
    if tex=='sleeve':c=gain(c,1+.179*np.sin(h*.32+3.46*np.cos(17*u+.054*h))*ga(h-264,40))
    return grain(c,2),.69,0,1.23

def hand():
    if tex=='nail':
        return gain(solid([214,163,131]),1-.31*ga(v,.13)-.18*ga(u-.05,.15)-.19*ga(u-.95,.14)+.17*ga(v-.92,.09)),.49,0,.4
    if tex=='hand':
        f=sample(232+X,np.maximum(354,h))
        b=sample(909-X,np.maximum(354,h))
        palm=mix(f,b,sm(u,.467,.534))
        # avoid sampling the neighbouring coat at the wrist
        sw=sample(382+ping(x,15),361+ping(h,19))
        c=fixcolor(palm,sw,sm(palm[:,:,0]-palm[:,:,2],49,79)*sm(palm[:,:,2],57,93)*sm(h,344,357)*sm(h,397,391))
        c=gain(c, .977+.023*np.sin(48*u+v*1.74))
    else:
        s,k=meta
        c=sample(382+ping(17*u,16),363+ping(37*v,17))
        back=sample(748+ping(25*u,7),369+ping(42*v,14))
        c=mix(c,back,sm(-np.cos(6.283*u+.39-1.571),-.36,.23)*.7)
        org=ga(v-.265,.022)+ga(v-.628,.022)+.46*ga(v-.31,.018)
        c=gain(c,.97-.13*org*(.6+.4*np.sin(6.283*u+.39))+.122*ga(v-.686,.04)+.086*ga(v-.353,.031)+.075*ga(v-.86,.048))
        # localised dorsal knuckle creases and highlights
        q,z=ex.transpose(2,0,1)
        d=q/6.28
        c=gain(c,1+.141*ga(d,.081)*(ga(v-.32,.023)+ga(v-.634,.026))-.09*ga(d,.14)*(ga(v-.27,.056)+ga(v-.66,.055)))
        # pearl and lunula on the actual nail bed
        nail=((abs(q)/.764)**3.8+(abs(z-2.565)/.314)**3.35)**.29
        mask=sm(nail,1.10,.91)
        plate=solid([207,156,123])+(ga(z-2.8,.064)*21+ga(q+.25,.18)*11-26*ga(z-2.27,.049))[...,None]
        c=mix(c,plate,mask)
        c=gain(c,1-.24*ga(nail-1.048,.103)+.11*ga(nail-1.244,.084))
    c=c*[1.046,1.012,.968]
    c=(c-138)*1.16+136
    return grain(c,1.8),.63,0,1.16

def footwear():
    if tex=='pants':
        cx=ramp(h,(320,35),(370,38),(414,39),(510,50),(577,56),(622,61),(664,65))
        dx=np.clip(X-cx,-23,23)
        c=sample(231+meta*(cx+dx),np.clip(h,370,650))
        src=sample(266+ping(40*u+h*.138,26),420+ping(h,119))
        c=fixcolor(c,src,sm(c[:,:,0],69,45)*sm(c[:,:,2]-c[:,:,0],-3,6))
        c=mix(c,src,.26)
        c=gain(c,.91-.18*ga(u-.014,.009)+.13*ga(u-.026,.006))
        # press lines concentrated where canvas pools at the knee
        f=(h-552+.38*(X-cx)*np.cos(u*7)+6*np.sin(u*8+h*.04))*.246
        c=gain(c,1+ga(h-619,51)*(.37*np.sin(f)-.30*ga(np.cos(.5*f),.42)))
        c+=flecks(.173)[...,None]
        c=c*[.901,.93,1.046]
        return grain(c,1.47),.81,0,1.38
    if tex=='bootcuff':
        c=sample(277+ping(u*178,39),653+v*31)
        c=gain(c,.95+.22*ga(v-.11,.045)+.33*ga(v-.9,.035)-.24*ga(v-.85,.023))
    elif tex=='welt':c=solid([78,65,52])
    elif tex=='tread':c=solid([39,32,28])
    elif tex=='sole':
        c=sample(498+ping(y-498,110),805+v*11)
        c=gain(c,.94+.41*ga(v-.27,.10)-.33*ga(v-.46,.055))
    elif tex=='boot':
        c=sample(566+ping(x+y+40,29),np.clip(h,699,793))
        c=gain(c,.91+.21*ga(u-.5,.011))
    else:
        c=sample(np.clip(y,505,606),np.clip(h,754,801))
        c=gain(c,.96+.25*ga(y-531,1.14)-.32*ga(y-533,.94))
    c=mix(c,[48,42,37],sm(c.mean(2),74,102))
    if tex in ['bootcuff','boot','foot','sole']:
        # oiled pull-up leather, salt scuffs and seam wear
        scuff=flecks(.54)
        c=gain(c,1+.135*np.sin(6.28*u*2)+.17*np.cos(6.28*u*4+v*2))
        c=c*[.92,.904,.888]+scuff[...,None]
        if tex=='bootcuff':c=gain(c,1+.54*ga(v-.18,.022)+.27*ga(v-.84,.044)-.27*ga(v-.774,.037))
        if tex=='foot':
            c=gain(c,1+.26*ga(y-528+.014*(X-78)**2,1.34)-.22*ga(y-530+.014*(X-78)**2,1.53)+.24*ga(y-516,9)+.55*ga(h-802,1.14))
        if tex=='sole':c=gain(c,1+.62*ga(v-.147,.045)-.31*ga(v-.28,.034))
    return grain(c,1.75),.37 if tex not in ['sole','tread'] else .74,0,1.14

def textiles():
    if tex=='scarf':
        if meta==0:
            a=1414+u*148;b=493+v*56+12*np.cos(2*pi*(u-.5))
        else:a=1371+ping(u*98,43);b=556+v*164
        c=sample(a,b)
        c=mix(c,[33,39,32],sm(c.mean(2),49,65))
        c=gain(c,.92+.145*np.sin(18*u*6.28+4*v)+.14*np.cos(130*v+2*np.sin(100*u))+.084*np.sin(186*u+2*np.sin(v*120)))
        return grain(c,1.37),.91,0,1.4
    if tex=='fringe':
        return gain(solid([31,35,29]),.96+.28*np.cos(29*u+4*v)),.87,0,.73
    if tex in ['hemp','braid']:
        a=2*pi*(u*3+v*round(p['t'][-1]/8.8))
        b=2*pi*(u*14+v*round(p['t'][-1]/1.88))
        c=solid([144,107,67])
        c=gain(c,1-.42*ga(np.sin(a*.5),.35)+.115*np.cos(a+1.71)+.065*np.cos(b+np.sin(a))+.07*np.sin(u*6.28))
        return grain(c,4.1),.82,0,1.25

