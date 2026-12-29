flat('bronze',[142,93,45],.42,.52)
flat('gold',[222,169,86],.34,.73)
flat('edgegold',[251,213,134],.32,.53)
flat('patina',[85,55,28],.57,.5)
flat('hole',[28,16,12])
flat('iron',[56,48,39],.56,.4)
flat('lipint',[88,39,34])
flat('cavity',[42,16,16])
flat('teeth',[197,162,130])
flat('brow',[77,56,40])
flat('lashes',[64,34,20])
flat('silver',[209,195,180])
flat('silverm',[155,140,127])
flat('silverd',[105,91,80])
flat('skinshade',[139,87,59])
flat('skinrim',[193,135,95])
flat('nail',[209,154,125])
def skinpaint(u,v):
    # The exposed plane of the face uses the portrait at its native landmarks.
    x=u*380-190;t=v*408+25
    lim=interp(t,[(0,0),(57,25),(73,44),(91,61),(119,73),(160,83),(195,89),(222,94),(256,89),(286,82),(310,78),(323,71),(335,51),(344,32),(349,14),(360,0)])
    f=smooth((lim-abs(x))/9)*smooth((t-66)/8)
    p=sample(1485.4+x,t)
    q=sample(1485.4+np.sign(x)*(63+7*sin(t*.11+x*.14)),194+11*sin(x*.21+t*.078))
    j=sample(1485+np.sign(x)*(60+14*sin(.041*x+.024*t)),250+40*sin(.031*t+.007*x))
    side=grade(rgbmix(q,j,smooth((t-196)/57)),[161,105,70],.52)+ch(noise(u,122,126)*3+grain(u,2))
    side+=ch(-12*G((abs(x)-112)/17)*G((t-230)/31)-8*G((t-325)/23)+7*sin(x*.26+t*.085)*G((t-349)/40))
    p=p+ch((145-grey(soften(p,24)))*.14)
    p+=.28*(p-soften(p,1.74))
    p+=ch(-9*G((t-140)/26)*G((abs(x)-41)/26))
    # fine, dry cheek colour gathers near the ear and the jaw
    grainmap=sample(1529+13*cos(t*.13+x*.094),204+11*sin(.21*x-.046*t))
    grainmap-=soften(grainmap,3)
    side+=.75*grainmap+ch(noise(u,218,211)*4.)
    f*=1-smooth((abs(x)-69)/21)*smooth((t-173)/41)
    base=rgbmix(side,p,f)
    collar=sample(1486+x*.57,np.minimum(398,350+(t-350)*.72))
    return rgbmix(base,collar,smooth((t-346)/13)*smooth((94-abs(x))/30))+[2,1,0]
tile('portrait',(716,790),skinpaint,.73,0,.41)
def leatherskin(u,v):
    return a([172,114,80])+ch(noise(u,34,26)*4+noise(u,70,93)*3+grain(u,3)+7*cos(2*pi*u))
tile('skin',(164,156),leatherskin,.72,0,.32)
def eartex(u,v):
    return grade(sample(1580+30*u,209+59*v),[163,105,72],.7)
tile('ear',(64,100),eartex,.68,0,.33)
def eyepaint(u,v):
    x=(u-.5)*57;y=(v-.5)*57
    r=np.hypot(x,y);ang=arctan2(x,y)
    iris=70+8*sin(26*ang+sin(46*ang)*1.4)+noise(u,150)*4+20*cos(ang)
    rgb=a([186,154,123])+ch(grain(u,2)-56*(r/23)**1.5)
    rgb=rgbmix(rgb,a([14,9,3])+ch(iris-34*smooth((r-7.7)/2.1)),smooth((10.1-r)*2))
    rgb=rgbmix(rgb,[21,16,14],smooth((4.9-r)*2))
    rgb=rgbmix(rgb,[252,244,216],G(np.hypot(x+2.2,y+2.5)/1.91))
    return rgb
tile('iris',(144,144),eyepaint,.38,0,.05)
def streaks(u,v,c,scale=1,phase=0):
    p=u*2*pi+(.14*sin(v*7+u*13+phase)+.08*cos(v*11+u*8))*scale
    f=7*cos(p*6)+12*cos(p*11+phase)+11*sin(23*p+.6)+5*cos(p*37)+5*sin(66*p+.2)+4*sin(p*90)+6*noise(u,134,7)+grain(u,2)
    return a(c)+ch(f+11*cos(p*3-2*v)+13*sin(pi*v))
for i,c in enumerate([[137,124,111],[157,145,133],[111,99,89],[178,164,149],[76,62,52]]):
    tile('locks'+str(i),(248 if i<3 else 148,236 if i<3 else 116),lambda u,v:streaks(u,v,c,1,i*1.5),.59,0,.45)
