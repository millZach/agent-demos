original=cv2.imread('reference.png')[:,:,::-1].astype(np.float32)
def sample(a,b):return remap(original,a,b)
rng=np.random.default_rng(922)
noise_img=rng.normal(0,1,(512,512)).astype(np.float32)
def noise(a,b):return remap(noise_img,a,b,cv2.BORDER_WRAP)
def triplanar(x0,y0,x1,y1,scale,rad=4):
    a=x*scale+qq*.61;b=y*scale+mm*.73;c=z*scale+qq*.74
    return (grit(x0,y0,x1,y1,a,c,rad)*ny**2+grit(x0,y0,x1,y1,b,c,rad)*nx**2+grit(x0,y0,x1,y1,a,b,rad)*nz**2)
def grain():
    a=x+.523*y+.11*z;b=z-.408*y+.087*x
    n=noise(a*.072,b*.072)*np.abs(ny)+noise(y*.08,z*.08)*np.abs(nx)+noise(x*.08,y*.08)*np.abs(nz)
    m=noise(x*.275+n*.25,z*.275+n*.26)*np.abs(ny)+noise(y*.27,z*.27)*np.abs(nx)+noise(x*.27,y*.27)*np.abs(nz)
    f=noise(x*.835+m*.3,z*.835+n*.3)*np.abs(ny)+noise(y*.83,z*.83)*np.abs(nx)+noise(x*.83,y*.83)*np.abs(nz)
    return f,m,n
def tile(x0,y0,x1,y1,a,b,strength=1):
    pic=original[y0:y1,x0:x1]
    return remap(pic,a,b)*strength
def grit(x0,y0,x1,y1,a,b,rad=4):
    pic=original[y0:y1,x0:x1].mean(2)
    return remap(pic-gaussian(pic,rad),a,b)
def tone(base,n):return base+n[...,None]
def safe(a,b,front=False):
    p=sample(a,b)
    r,t,l=p.transpose(2,0,1)
    s=smooth((r-l-9)*.072)*smooth((t-47)/21)*smooth((236-t)/32)
    if not front:s*=smooth((29-r+t)/10)
    return p,s
def shadeskin():
    global hf
    a=x+.5*y+.12*z;b=z-y*.48+.07*x
    alpha=smooth((z-323)/68)
    grain1=triplanar(1607,262,1664,359,2.14,6)*1.21+.67*triplanar(1284,108,1364,200,1.18,4)
    grain2=triplanar(1905,659,1991,676,1.76)*1.25
    col=tone(rgb(140,128,100),qq*6+mm*3+detail*3.6+1.29*grain1)
    chest=smooth((-y-18)/60)*smooth((z-90)/75)*smooth((370-z)/53)
    stomach=gaussian(g(x,1,116)+0*z,1.2)
    chest*=np.maximum(stomach,smooth((126-abs(x))/36))**.64
    base=tone(rgb(214,177,145),grain2+detail*4.7+mm*3+qq*5)
    col=mix(col,base,chest)
    if cat in ['trunk','arms','face']:
        # broad painted masses of the reverse sheet, removing gear and background
        ax=abs(x)
        xr=1249-x
        r,ok=safe(xr,z)
        sback=smooth((ny-.25)/.58)*smooth((y-40)/47)*smooth((345-z)/33)*smooth((nz+.6)/.54)
        if cat=='trunk':
            ok*=smooth((abs(x+.93*z-184)-21)/8)
            ok*=smooth((133-ax)/16)
            ok*=smooth((301-z)/14)
        if cat=='arms':
            # use the bare arm for the covered side
            r,ok=safe(1246+ax,z)
            ok*=smooth((271-z)/25)*smooth((z-96)/40)*smooth((ax-136)/28)*smooth((z-82-.69*(ax-143))/24)
        col=mix(col,r*.94+15,sback*ok*.95)
        if cat=='trunk':
            pp=g(z,165+.7*(ax-90),63)*g(ax,80,36)*smooth((y-53)/40)
            fold=g(z,202+.75*(ax-90),6)-.66*g(z,194+.75*(ax-90),8)
            col=tone(col,pp*(-26*fold)+(-16*g(x,0,8)+8*g(ax,13,8))*g(z,138,88)*smooth((y-46)/41))
            hf-=fold*pp*2.2
        if cat=='trunk' or cat=='face':
            # chest from portrait. Clip at diagonal strap before resampling.
            a=1840+2.29*x;b=530+(z-202)*2.31
            pr,mask=safe(a,b,True)
            h0=np.interp(z,[123,150,170,190,216,246],[87,65,49,29,3,-29])
            mask*=smooth((abs(x-h0)-30)/10)*smooth((ax-23)/17)
            mask*=1-smooth((x-58)/9)*smooth((208-z)/34)
            mask*=smooth((244-z)/20)*smooth((z-110)/28)*smooth((128-ax)/25)*smooth((-y-32)/29)
            mask*=1-.97*g(ax,79,11)*g(z,203,12)
            mask*=1-smooth((26-ax)/8)*smooth((175-z)/10)
            col=mix(col,pr*.9+23,mask*.8)
            # preserve the oblique chest scar
            scar=g(x,-60,22)*g(z,151,15)*smooth((-y-19)/30)
            col=mix(col,pr*.97+9,scar)
            pr,mask=safe(309+x,z,True)
            h0=np.interp(z,[208,249,284,316,355],[13,-35,-71,-99,-110])
            mask*=smooth((z-211)/15)*smooth((348-z)/24)*smooth((-y-29)/46)*smooth((abs(x-h0)-21)/9)
            mask*=smooth((125-ax)/22)*smooth((-.12-ny)/.54)
            col=mix(col,pr*.88+26,mask*.88)
            px=x-75+.65*(z-269)
            wound=g(px,0,8)*g(z,268,18)*smooth((-y-25)/32)
            col=mix(col,pr*.95+6,wound)
            hf-=.63*g(px,0,1.1)*wound
            # navel and folds
            n=g(x,1,11)*g(z,321,3.5)*smooth((-y-87)/17)
            col=tone(col,-43*n+12*g(x,1,9)*g(z,325,3)*smooth((-y-87)/17))
        if cat=='arms':
            pr,m=safe(311-ax,z)
            m*=smooth((272-z)/24)*smooth((-.21-ny)/.56)*smooth((ax-109)/32)*smooth((246-ax)/19)
            m*=smooth((z-105)/44)*smooth((z-109-.87*(ax-149))/30)
            col=mix(col,pr*.81+27,m*.68)
            # knotted elbows
            b1=g(ax,207,18)*g(z,239,20)*smooth((y-71)/20)
            roll=.73*z+.22*(ax-204)+.006*(ax-205)**2+.46*np.sin(x*.2)
            col=mix(col,tone(rgb(182,137,106),10*np.sin(roll)+grain1),b1)
            hf+=.34*b1*np.sin(roll)
            muscle=g(z,202,37)*g(ax,166,40)*smooth((-y+18)/41)
            groove=g(z,249-.31*(ax-181),8)
            col=tone(col,11*muscle-18*groove*g(ax,179,35)*smooth((-y+16)/39))
            hf-=.95*groove*g(ax,179,35)*smooth((-y+16)/39)
        if cat=='face':col=tone(col,-6*g(z,114,26))
    if cat in ['legs','feet']:
        ax=abs(x)
        r,m=safe(310+ax,z)
        q=smooth((z-524)/27)*smooth((-.25-ny)/.49)*smooth((660-z)/15)*smooth((ax-74)/18)*smooth((151-ax)/19)
        col=mix(col,r*.9+20,q*m*.67)
        r,m=safe(1248-ax,z)
        q=smooth((z-528)/18)*smooth((ny-.2)/.49)*smooth((692-z)/9)*smooth((ax-74)/18)*smooth((151-ax)/18)
        col=mix(col,r*.82+27,q*m*.83)
        # ankle crease, patella, pads and scales
        c=9*np.sin(.56*z+.055*x+.017*y+qq*.58)*g(z,620,17)
        col=tone(col,c+4*g(z,523,32))
        hf+=c*.051
        col=mix(col,tone(rgb(177,138,106),grain1*.65+mm*6+qq*3),smooth((z-637)/54)*.87)
        if kind.startswith('toe'):
            h2=6*np.cos(25*v)*g(v,.26,.29)
            col=tone(col,h2-9*g(v,0,.2))
    if cat=='hands':
        q=smooth((z-361)/52)
        palm=smooth((y+43)/42)
        col=mix(col,tone(rgb(174,140,108),grain1*.74+mm*3.4+detail*2.4+qq*5),q*(.84+.13*palm))
        col=tone(col,5*g(np.abs(x),251,41)*g(z,401,38))
        if kind.startswith('digit'):
            folds=(g(v,.29,.11)+g(v,.57,.096))*.93
            l=(12*np.cos(v*80+np.sin(u*6.28)*2.4)+6)*folds
            col=tone(col,l*smooth(v*7)+9*g(v,.81,.15))
            hf+=l*.023
        else:
            dorsum=g(u,.24,.236)
            pulse=7.7*np.sin((u-.035)*pi*18.2+v*.61)
            ridges=9*np.cos(v*55+np.sin(u*51)*1.43)
            thenar=g(u,.823,.12)*g(v,.56,.28)
            crease= g(v,.51+.24*np.sin(u*10.66+.8),.033)+.87*g(v,.68+.11*np.sin(u*21),.03)
            k=(pulse*g(v,.64,.24)+ridges*g(v,.78,.12))*dorsum+(14*thenar-23*crease*g(u,.739,.21))
            k*=smooth((1-v)*8)*smooth(v*6)*smooth(u*9)*smooth((1-u)*9)
            col=tone(col,k);hf+=.018*k
            r,m=safe(310+abs(x),z)
            col=mix(col,r*.86+22,m*smooth((-y-13)/38)*smooth((z-377)/21)*smooth((431-z)/26)*.26*smooth((284-abs(x))/22)*smooth(u*9)*smooth((1-u)*9))
    return col,.61+.054*qq-.052*mm,0
def facepaint():
    global hf
    xx=x-4;ax=abs(xx)
    # separate projections for each facial feature
    a=1840+xx*2.83;b=(z-17)*2.868+31
    base=rgb(143,128,100)
    fg=triplanar(1607,262,1664,359,2.61)*1.26
    col=tone(base,fg+detail*2.7+qq*3+mm*3.1)
    if mat=='eye':
        # blue iris around a dark ring
        dx=xx-18.55*meta['sd'];dz=z-57.81
        r=np.sqrt(dx*dx+dz*dz)
        ang=np.arctan2(dz,dx)
        iris=rgb(86,106,120)+((np.sin(18*ang+.77*r)+np.sin(35*ang+2.5*r))*9+4*mm+15*dz)[...,None]
        col=tone(rgb(128,91,75),-g(r,5,2)*42)
        col=mix(col,rgb(31,25,24),smooth((4.37-r)*4))
        col=mix(col,iris,smooth((3.5-r)*4))
        col=mix(col,rgb(14,13,17),smooth((1.96-r)*5))
        col=mix(col,rgb(243,246,253),smooth((.8-np.hypot(dx+.78,dz+.72))*4))
        return col,.26,0
    if mat=='ear':
        c=sample(a,b)
        ok=smooth((a-1674)/4)*smooth((1989-a)/4)*smooth((v-.28)/.18)
        col=mix(tone(rgb(157,107,81),fg+mm*4),c,ok*.85)
        col=tone(col,-60*smooth((v-.62)/.28))
        return col,.58,0
    if mat=='tusk':
        s=meta['sd'];t=s*xx
        c=sample(a,b-1)
        base=tone(rgb(241,211,169),3*detail+mm*4+np.sin(u*57)*4-60*v**3)
        m=smooth((c[:,:,1]-105)/60)*smooth((c[:,:,0]-c[:,:,2]-18)/14)
        col=mix(base,c,m*.75)
        col=tone(col,-27*g(z,91,3)+6*np.sin(u*37))
        return col,.39,0
    if mat=='lid':
        c=sample(a,b-.1)
        col=mix(c*.8+12,rgb(59,36,29),smooth((v-.54)*4)*.91)
        return col,.54,0
    if mat=='brow' or mat=='nose':
        c=sample(a,b)
        col=mix(col,c,smooth((-y-67)/11))
        if mat=='nose':col=mix(tone(rgb(173,114,87),fg+mm*4),c*.96+9,smooth((-y-95)/5)*.9)
        return col,.49,0
    # skin fades to three-dimensional pigment on side. Mask portrait overlaps at tusks, beard and ears.
    p=sample(a,b)
    q=smooth((-y-47)/34)
    edge=np.interp(z,[16,21,28,39,51,67,79,91,100,108,115,121,130],[1,15,24,32,37,39,43,46,49,49,46,36,12])
    q*=smooth((edge-ax)/6)
    tusk=g(ax,26,6.4)*smooth((z-69)/4)*smooth((93-z)/5)
    q*=1-smooth(tusk*2.35)
    top=smooth((z-97)/11)*smooth((24-ax)/9)
    q*=1-top
    q*=smooth((p[:,:,0]-p[:,:,2]-5)/11)
    col=mix(col,p*.93+16,q)
    col=tone(col,-top*28)
    # nasolabial folds, cheek furrows, mouth line
    col=tone(col,-g(ax,21+.67*(z-76),1.2)*g(z,76,10)*smooth((-y-60)/21)*17)
    lip=83.7+9*(ax/33)**2
    lipmask=g(z,lip+3,3.75)*smooth((35-ax)/8)*smooth((-y-74)/15)
    col=mix(col,tone(rgb(191,128,102),fg+mm*6),lipmask*.39)
    return col,.57+.04*qq,0
def grainmetal():
    return triplanar(2015,235,2122,332,2.4,6)
def shade():
    global hf
    if mat=='skin':return shadeskin()
    if mat in ['face','lid','nose','tusk','ear','brow','eye']:return facepaint()
    if mat in ['mouth','nostril']:return tone(rgb(49,23,20),mm*4+qq*3),.68,0
    if mat in ['wart','spot','chest']:
        c={'wart':rgb(175,130,81),'spot':rgb(199,149,108),'chest':rgb(165,111,91)}[mat]
        n=5*detail+4*mm+qq*6+10*np.sin(4*v)
        if mat=='chest':n+=9*np.sin(21*v)-20*g(v,.54,.063)+19*g(v,.74,.15)
        return tone(c,n),.48,0
    if mat=='nail':
        return tone(rgb(195,155,122),qq*3+mm*3+3*np.cos(u*33)-40*g(v,0,.13)+21*g(v,1,.15)-31*(g(u,0,.11)+g(u,1,.11))),.49,0
    if mat in ['hair','lock']:
        c=sample(1840+2.82*(x-4),31+2.86*(z-17))
        a=(x-4)+y*.4
        t=2.94*a+1.78*np.sin(.27*z+x*.084)+3.1*np.sin(.17*z-y*.065)
        stroke=(np.sin(t)*12+np.sin(t*1.61+1)*8+np.sin(t*.48)*12+mm*5)
        ok=smooth((-y-109)/7)*smooth((z-98)/6)*(1-g(z,146,4.6))
        col=mix(tone(rgb(158,145,127),stroke),tone(c,stroke*.54),ok*.82)
        if mat=='lock':col=tone(col,10*np.cos(u*24)+6)
        hf+=stroke*.007
        return col,.68,0
    if mat=='cloth':
        a=x*1.22+y*.86+qq*1.5
        b=z*1.04+qq*1.65
        fleur=grit(1230,369,1268,446,u*40+qq*.9+np.sin(v*12)*2,v*88+qq*.8+np.sin(u*7)*2,6)
        layer=meta['layer'];seed=meta['seed']
        hue=rgb(110,51,41)+rgb(16,7,5)*layer
        dye=15*np.sin(6.283*u-1.28)+12*np.cos(15.58*u+.6*np.sin(v*6+seed))+7*np.sin(4.5*v+seed*24.52)
        border=g(u,1,.03)+g(u,0,.025)+g(v,1,.04)
        dry=gaussian(fleur,.6)+np.cos(a*4.2+np.sin(b*.7)*.65)*2
        motif=np.cos(2*pi*(u*.9+v*.6+seed*.367))+.85*np.sin(v*18+1.3*np.sin(u*5+v*4))+.47*np.sin(v*8+u*9)
        hemprint=14*g(motif,.5,.12)-10*g(motif,.25,.13)+3*np.sin(v*110+u*7)
        col=tone(hue,detail*3.2+mm*2.6+qq*3+dye+dry*1.7+hemprint+border*13-9*g(v,0,.13))
        hf+=border*.31+dye*.044
        return col,.79+.041*mm,0
    if mat=='lining':return tone(rgb(67,43,32),qq*7+mm*4+detail*3.1),.75,0
    if mat in ['sash','keeper','leather','belt']:
        long=u;cross=v
        if mat=='sash':
            span=385;top=.4166;delta=.177
        elif mat=='keeper':span=122;top=.5;delta=.178
        else:
            span=round(Gcur[0]);top=4/9;delta=1.48/9 if mat=='leather' else 1.88/9
        a=long*span;b=cross*(104 if mat in ['keeper','belt','sash'] else 62)
        grit1=grit(1211,320,1264,334,a*1.6+qq,b*1.4+qq,3)
        if mat=='sash':grit1=grit(1211,320,1264,334,a*1.25+qq,b*1.48+qq,4)
        seam=abs(cross-top)-delta
        rand=1.6*qq+grit1*.17
        track=a/(11.35 if mat!='leather' else 10.5)+np.sign(seam)*.04+mm*.018
        needle=abs(np.mod(track+.5,1)-.5)
        wd=.017 if mat!='leather' else .028
        holes=g(seam,0,wd*1.77)*g(needle,.321,.08)
        stitch=g(seam,.002*qq,wd*.71)*smooth((.363-needle)/.102)
        highlight=g(seam,.071,.038)
        edge=g(seam,.066,.015)
        bump=g(seam,.101,.04)
        darkline=g(seam,.009,.025)
        col=tone(rgb(92,62,48) if mat!='leather' else rgb(82,60,48),mm*4+qq*5+detail*4+grit1*.73+highlight*31+edge*26-holes*45-darkline*19)
        if mat=='belt' or mat=='sash':
            stamp=np.sin(a*.18+1.1*np.cos(cross*21))*np.sin(cross*42+.8*np.sin(a*.22))
            col=tone(col,stamp*13*g(cross,top,.18))
            hf+=stamp*.14
            if mat=='belt' or mat=='sash':
                ht=(cross-top)/(delta+.01)*14
                pitch=(a+2)%31-15.5 if mat=='sash' else (a+6)%64-32
                hole=(ht*ht+pitch*pitch)**.5
                col=tone(col,-39*g(hole,0,2.5)+21*g(hole,3.0,.64))
                hf+=.24*g(hole,3.,.72)-.49*g(hole,0,2.4)
        col=mix(col,tone(rgb(215,166,111),mm*7+detail*13),stitch*.94)
        hf+=stitch*.72-holes*.45+edge*.19+bump*.38
        return col,.53+.062*qq-.072*highlight,0
    if mat=='cord':return tone(rgb(131,88,55),np.sin(21*u+v*24)*13+mm*5+qq*6),.62,0
    if mat=='glass':
        q=np.abs(np.sin(u*8*np.pi))
        col=tone(rgb(166,135,96),mm*7+qq*6+grainmetal()*.59+np.sin(u*26+v*12)*7-30*(1-q)**2+18*g(v,.5,.18))
        return col,.34,.16
    if mat=='plate':
        # view-dependent coordinates in metal casting from profile
        a=2*u-1
        X=818+80*np.sin(a*1.67)
        Y=42+69*(a*a)+v*(85-26*(a*a))
        pic=sample(X,Y)
        wear=grainmetal()
        seam=np.minimum(abs(v-.214)*1.3,abs(v-.786)*1.3)
        seam=np.minimum(seam,np.minimum(abs(u-.16),abs(u-.84)))
        rim=(u<.16)|(u>.84)|(v<.214)|(v>.786)
        col=mix(tone(rgb(102,96,95),wear*1.08),pic,.52)
        col=mix(col,tone(rgb(141,119,102),wear*.89+qq*7),rim*.84)
        col=tone(col,16*g(u,.071,.031)+24*(g(v,.07,.034)+g(v,.93,.032))+detail*3.8-48*g(seam,0,.013)+7*mm)
        hf+=wear*.006-g(seam,0,.012)*.36+.082*mm
        return col,.49+qq*.055-detail*.03,.62
    # hand peened iron and aged brass 
    base=rgb(153,137,120)
    if mat=='brass':base=rgb(171,131,96)
    if mat in ('boss','clasp'):
        a=u*tau if False else u*2*pi
        scale=np.interp(v,np.linspace(0,1,11),[0,.91,1,1,.97,.81,.787,.747,.59,.33,0])
        pic=sample(197+41*scale*np.sin(a),528-35*scale*np.cos(a))
        col=mix(tone(rgb(133,127,121),grainmetal()*.82),pic*.88+13,.61)
        col=tone(col,mm*4+detail*4+32*g(v,.45,.079)-29*g(v,.594,.031)+12*g(v,.853,.08))
        return col,.49+.069*qq,.55
    if mat=='hood':base=rgb(121,110,103)
    col=tone(base,grainmetal()*.67+mm*4+qq*6+detail*5+np.sin(v*16)*9)
    return col,.455+qq*.073,.71

