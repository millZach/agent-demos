group='01 • Face and neck'
# Heights & front depths across the face at the bridge, nose wings, mid cheek, cheekbone, temple and side
# portrait is registered at 4 image elements per body unit
depths=[
#v   0    10   20   30   44   60   76   88   edge width  rear
(22,541,541,542,543,545,548,550,555,558,85,582),
(48,531,531,532,534,535,538,543,548,558,99,589),
(68,528,528,528,529,530,532,535,541,556,104,592),
(91,525,525,525,525,526,528,532,539,554,105,594),
(112,523,523,523,523,524,526,530,536,552,105,595),
(128,521,521,521,521,522,523,527,535,551,104,595),
(141,519.5,520,520,520,520.5,522.5,527,534,551,102,595),
(150,520,521,522,523,523,525,529,535,550,102,594),
(155,520.5,522,524,525.7,526.5,528,531,536,550,102,594),
(168,520,522,526.6,528,527,529,531,536,550,103,593),
(178,517,519,524,527,527.5,528,530,535,551,105,592),
(186,515,517,523,526,526,526,528,533,551,106,591),
(198,513.4,515.5,522,524,524.7,524,526,531,551,107,590),
(210,512,513.5,518,523.5,524,524.5,526.5,532,552,105,589),
(220,510,511.2,515,522.3,524,525.5,528,534,553,103,588),
(226,509.6,510.4,513.8,522,524.5,526.7,530,535.5,554,101,587),
(232,509.8,511.2,515,521,523.7,527,531,537,554,100,586),
(236,510.1,512.8,519.5,520,523,527,532,538,554,99,585),
(241,511.2,516.5,519,519.7,522.5,527,533,539,554,98,584),
(246,514,517.7,518.2,519.6,522.4,527.5,534,540,554,97,583),
(252,517.7,517.3,518,519.5,522.2,528,535,541,554,96,582),
(262,517.3,516.8,517.7,519.6,522.7,528.6,535,541,554,94,579),
(269,516.3,516,517,519,523,528.8,535,541,554,93,578),
(274,517.5,517.4,518,519.7,523,528.6,535,541,554,92,577),
(279,516.9,516.9,517.5,519.9,522.5,528.5,535,541,554,92,576),
(284,517.5,517.5,518,520.4,522,528.4,535,541,554,91,575),
(294,519.5,519.6,520,520.8,522.6,528,535,541,554,89,574),
(305,518.5,518.6,519,520.2,522.4,528,535,541,554,87,573),
(318,516.9,517.2,518,520,523,529,536,542,554,85,572),
(328,517.2,517.5,518.6,521,524.5,530,537,543,554,82,571),
(338,519.4,520,521,523,527,532,539,544,554,80,570),
(344,522.7,523,524,526,529,534,540,545,554,79,570),
(349,527,527,528,530,533,537,543,547,554,77,570),
(352,534,534,535,536,539,542,546,548,554,76,570)]
cols=[0,4,8,12,16,20,23,26,30,35,40,46,52,58,63,67,70,74,79,84,89,94,98,101,103]
vs=[22,48,63,75,92,107,120,129,137,143,149,153,156,159,162,165,172,175,178,182,187,194,201,208,214,219,224,228,232,236,240,244,247,252,257,262,266,270,273,275,278,282,286,291,296,303,311,319,326,332,338,344,349,352]
eyelo=cols.index(23);eyehi=cols.index(70)
def eyepos(s):return np.array([s*11.625,531.55,17.5+(167-1*s)/4])
def eyefront(x,h,s):
    ox,oy,oz=eyepos(s)
    return oy-sqrt(max(.03,6.65**2-(x-abs(ox))**2-(h-oz)**2))
for s in (1,-1):
    side=LR(s)
    bone('Eye'+side,eyepos(s),eyepos(s)+[0,-6.65,0],'Head')
    ff=[];ww=[];blink=[];uv=[];skip=set()
    for j,v in enumerate(vs):
        D=row(v,depths)
        rr=[];weights=[];delta=[];urow=[]
        for k,c in enumerate(cols):
            t=c/103
            x=c-(103-D[9])*t**3
            h=v
            m=sm(v,242,352)
            h-=m*(5*(c/40)**2+21*(c/90)**5)
            y=np.interp(c,[0,10,20,30,44,60,76,88,103],D[:9])
            y-=1.35*ga(c-95,5.2)*ga(v-210,135)
            # concave fold beside the wing and under the cheek
            y+=1.05*ga(c-31-(v-223)*.48,3.9)*ga(v-248,29)
            y+=.84*ga(c-65,4.3)*ga(v-277,34)
            y+=.95*ga(c-21,5)*ga(v-234,2.5)
            y-=.62*ga(c-26,4)*ga(v-229,4.8)
            y-=.60*ga(c-4,6)*ga(v-228,7)
            y+=.58*ga(c-8,2)*ga(v-145,11)
            y-=.59*ga(c-3,6)*ga(v-143,12)
            h+=ga(v-238,8)*(4*ga(c,12)-2.5*ga(c-19,6))
            h+=ga(v-273,14)*(-2*ga(c-39,22)+1.0*ga(c,8)-1*ga(c-10,4))
            if v in [273,275] and c<=46:
                h+=(1 if v==273 else -1)*(.5+.5*sm(c,36,46))
                if c<46 and v==273:skip.add((j,k))
            h-=1.2*s*sm(c,0,18)*ga(c-48,35)*ga(v-168,43)
            # lids conform to the eye, with an opening cut between upper and lower margins
            active=23<=c<=70
            if active:
                x=lerp(x,c,ga(v-168,25))
                u=(c-23)/47
                arc=sin(pi*u)**.92
                mid=172-2.5*u-s*1.2
                upper=mid-8.7*arc
                lower=mid+4.24*arc
                if v<=165:h=lerp(h,upper+(v-165)*.79,sm(v,145,165))
                else:h=lerp(h,lower+(v-172),sm(v,194,172))
                if v==165 and c<70:skip.add((j,k))
            if v in [165,172] and not active:
                h+= (5 if v==165 else -1.7)*ga(min(abs(c-23),abs(c-70)),5)
            x/=4;h=17.5+h/4
            ey=eyefront(x,h,s)
            d2=hypot(x-11.625,h-eyepos(s)[2])
            if d2<6.6:
                y=min(y,ey-.38)
            if active and 159<=v<=178:
                if v in (165,172):y=ey-.235
                elif v in (162,175):y=min(y,ey-.60)
                else:y=min(y,ey-.36)
            if active and v==156:y+=.46*arc
            if active and v==182:y+=.34*arc
            motion=V([0.,0.,0.])
            if active and 149<=v<=187:
                mov=(2.52*sm(v,149,165) if v<=165 else -.76*sm(v,187,172))*arc
                by=min(y,eyefront(x,h+mov,s)-.34) if v not in (165,172) else eyefront(x,h+mov,s)-.38
                motion=V([0.,by-y,mov])
            p=V([s*x,y,h]);rr.append(p);delta.append(motion)
            jaw=sm(v,260,300)*.65
            jaw=lerp(jaw,float(v>274),sm(c,49,26)*sm(v,252,272))
            jaw=max(jaw,sm(v,294,331)*.97)
            weights.append(mix('Head','Jaw',jaw))
            urow.append((1485+s*4*x,(h-17.5)*4))
        # transition from temple to posterior cranium
        for i in range(1,10):
            a=pi*.5*i/9
            p=V([s*D[9]/4*cos(a),D[8]+(D[10]-D[8])*sin(a),lerp(h,17.5+v/4-22*sm(v,214,352),sin(a))])
            rr.append(p);weights.append(mix('Head','Jaw',jaw*(1-sin(a))));delta.append(V([0,0,0]))
            urow.append((1485+s*94,min(323,v)))
        if v<75:
            m=sm(v,75,20)
            rr=[(p-[0,559,0])*[1-.58*m,1-.41*m,1]+[0,559,7*m] for p in rr]
        for p in rr:p[1]-=sm(p[1],566,590)*4.5
        ff.append(rr);ww.append(weights);blink.append(delta);uv.append(urow)
    # blend into the tendons in her neck
    for i,(h,cy,rx,ry) in enumerate([(103,556,17.6,19.4),(106,557,17.8,19.8),(110,558,18.3,20.2),(115,559,19,21),(123,562,20,22),(134,565,23,24),(146,567,27,27)]):
        rr=[];weights=[];delta=[];urow=[]
        for k in range(len(ff[0])):
            a=pi*.5*(cols[k]/103 if k<len(cols) else 1+(k-len(cols)+1)/9)
            rad=1+.06*ga(a-.85,.14)+.032*ga(a-.2,.10)
            p=V([s*rx*sin(a)*rad,cy-ry*cos(a)*rad,h-14*sin(a*.5)*sm(h,135,101)])
            if i==0:p=.45*ff[-1][k]+.55*p
            rr.append(p);weights.append(mix('Neck',mix('Head','Jaw',.28*(1-sin(a*.5))),sm(h,117,100)))
            delta.append(V([0,0,0]));urow.append((1485+s*70*sin(a),350+i*11))
        ff.append(rr);ww.append(weights);blink.append(delta);uv.append(urow)
    grid('Weathered skin',ff,'face',ww,flip=s<0,den=5.4,extra=V(uv),keys={'Blink'+side:V(blink)},skip=skip)
    # mouth pocket
    f=V(ff)
    up=f[vs.index(273),:12];low=f[vs.index(275),:12];mid=(up+low)*.5
    mouth=[up,up+[0,1,-.4],mid+[0,4,-1],mid+[0,11,0],mid+[0,5,1.6],low+[0,1,.35],low]
    grid('Mouth lining',mouth,'mouth',[ww[vs.index(273)][:12]]+[[mix('Head','Jaw',ip(i,2,4))]*len(up) for i in range(1,6)]+[ww[vs.index(275)][:12]],flip=s<0,den=3)
    # sculpted lid margins
    for upper in (True,False):
        j=vs.index(165 if upper else 172)
        edge=f[j,eyelo:eyehi+1]; dd=V(blink)[j,eyelo:eyehi+1]
        r=[edge,edge+[0,.34,.06 if upper else -.06],edge+[0,.86,.20 if upper else -.20]]
        grid('Lid rim',r,'lash' if upper else 'tear','Head',flip=(s<0)==upper,den=4,keys={'Blink'+side:V([dd]*3)})
    # Eye with a complete sphere and separately controlled gaze
    centre=eyepos(s)
    r=[]
    for a in [0,.16,.245,.30,.335,.43,.68,.91,1.2,1.56,2.12,2.66,pi]:
        r.append([centre+V([s*6.65*sin(a)*sin(t),-6.65*cos(a),6.65*sin(a)*cos(t)]) for t in angles(20)])
    grid('Eye'+side,r,'eye','Eye'+side,flip=s<0,den=8,meta=(centre,s))
    # outer helix folds into bowl of ear
    ear=[]
    for sc,y in [(0,-.5),(.27,-1),(.42,-2.8),(.57,-1.4),(.73,-3),(.90,-4.8),(1,-3.8),(.99,-1.2),(.8,2.8),(0,4.2)]:
        er=[]
        for a in angles(14):
            r=sc*(1+.12*cos(a));d=5.55*r*sin(a)
            er.append([s*(25.2+d*.86-y*.45),560+y*.86+d*.45+2.2*r*cos(a),73-11*r*cos(a)])
        ear.append(er)
    grid('Ear'+side,ear,'ear','Head',flip=s>0,den=4)

# A shallow curved row behind the lips. The lower teeth follow the mandible.
for lower in (False,True):
    teeth=[]
    for depth,dz in [(1.6,-1.3),(.4,-1.15),(0,0),(.27,1.23),(.6,1.49),(1.43,1.39)]:
        teeth.append([[x,519.1+depth+.041*x*x+(.63 if lower else 0),86.23+dz-.004*x*x+(2.63 if lower else 0)] for x in np.linspace(-9,9,17)])
    grid('Teeth',teeth,'ivory','Jaw' if lower else 'Head',den=3.75)
oval('Tongue',[0,523.8,89.5],[8.34,3.18,1.57],12,6,'tongue','Jaw',den=2)

