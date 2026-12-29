exec(open('tune.py').read().split("change('head'")[0])
change('paint',('base=rgbmix(side,p,f)','''# fine, dry cheek colour gathers near the ear and the jaw
    grainmap=sample(1529+13*cos(t*.13+x*.094),204+11*sin(.21*x-.046*t))
    grainmap-=soften(grainmap,3)
    side+=.75*grainmap+ch(noise(u,218,211)*4.)
    f*=1-smooth((abs(x)-69)/21)*smooth((t-173)/41)
    base=rgbmix(side,p,f)'''),('side+=ch(-15*G','side+=ch(-12*G'),('-19*G((t-325)/23)','-8*G((t-325)/23)'),('1486+x*.63','1486+x*.57'),('ch((145-grey(soften(p,24)))*.16)','ch((145-grey(soften(p,24)))*.14)'),('151,121','154,123'))
change('head',('sat((z-25)/408)','sat((min(z,388)+max(0,z-388)*.365-25)/408)'),('turn=wrap**1.24*39+(1-rad/96)*40*(x/rad)**4','turn=wrap**1.24*39+(1-rad/96)*60*(x/rad)**3'))
change('hair',('for j,points in enumerate((', 'for j,points in enumerate(('),('p=spline(points,25','if j==3:continue\n        p=spline(points,25'),('(.2,-20','(.2,-20')) if False else None
change('hair',('p=spline(points,25','if j==3:continue\n        p=spline(points,25'),('t=seq(23)','t=seq(23)'),('[(0,-46,33.6),(.7,-46,31),(4,-42,26),(6,-34,23),(8,-24,22),(9,-13,23),(7,5,27)]','[(0,-46,34.6),(.7,-46,31),(4,-41,26),(6,-34,23),(8,-24,22),(9,-13,23),(7,5,27)]'))
change('arms',("tile('palm',(136,152),palmtex,.69,0,.32)","""tile('palm',(136,152),palmtex,.69,0,.39)
def handback(u,v):
    x=(u-.5)*31;z=4+37*v
    p=sample(1060+.37*z+.929*x,349+.929*z-.37*x)
    vein=G((x-6*sin(z*.09)+4)/.72)*G((z-16)/13)
    return grade(p,[174,117,84],1.03)+ch(grain(u,3)-12*vein+5*sin(38*u+sin(v*5)))
tile('dorsum',(145,172),handback,.69,0,.52)"""),("np.r_[seq(9),seq(9)[::-1],0]","np.r_[.02+.96*seq(9),.96*seq(9)[::-1],.02]"),("if j<8 else 'skin'","if j<8 else 'dorsum'"),("finger.append(path(t)+r*arc if i else base)","""if thumb and i<=2:
                r*=1.18 if i==1 else 1.07
            finger.append(path(t)+r*arc if i else base)"""),('[-15.2+10.05*k,0,43','[-15.2+10.05*k,0,43'),('[43,-9,23]','[43,-9,24]'),('13,-2,12','14,-2,12'))
change('clothes',('391','391')) if False else None
change('clothes',('S[:,:,1]-=5','S[:,:,0]*=1-ch(.2*smooth((180-a(rows)[:,0])/39))\nS[:,:,1]-=5'),('124,22,-23,27,-5,21','124,22,-24,28,-5,24'),('133,25,-29,36,-3,28','133,25,-30,39,-3,31'),('144,29,-39,55,-2,35','144,29,-39,58,-2,36'),('z=124+d*8','z=125+d*8'),('33,41,33','32,40,32'),('x=1429+29*q','x=1429+29*q'),('z+cos(t)*9.5','z+cos(t)*10.5'),('return base+ch(seam','return base-[7,6,3]+ch(seam'),('lapels,.61,0,.55','lapels,.7,0,.39'),('3.3*sin(pi*q)','2.75*sin(pi*q)'),('C=a(C);patch','C=a(C);C[:,:,2]+=1.6*smooth((C[:,:,1]+18)/18);patch'))
change('legs',('return p+ch(1.3*noise(u,35,64)','''fold=sin(81*v+3.4*sin(10*u+4*v)+2.2*cos(23*u+14*v))*G((v-.80)/.14)
    return p+ch(6.8*fold+4.4*fold**3+1.3*noise(u,35,64)'''),('1.2*sin(183*u+311*v)','1.7*sin(183*u+311*v)+1.47*sin(412*u-284*v)'),('55,49,44','52,47,43'),('return p+ch(4*grain(u)','return p+ch(6*grain(u)'),('noise(u,126,64)-1.8,0)*40','noise(u,126,64)-1.76,0)*59'),('18.8,16.7,16.85','15.7,17.7,15.32'),('yy,zz-6.65','yy,zz-7.54'),('Q1=Q0+[0,0,6.65]','Q1=Q0+[0,0,7.54]'),('[(5,15),(5,16),(6,17),(8,18),(10,18),(11,18),(12,19),(13,0),(14,1),(16,2)]','[(5,15),(5,16),(6,17),(7,17),(8,17),(9,17),(10,17),(11,18),(12,19),(13,0),(14,1),(16,2)]'),('tab.append(p)','p+=unit(p-[s*70,4,p[2]])*.49\n            tab.append(p)'),('tube(spline(tab,15),.74','tube(spline(tab,17),.83'),('tube(spline(toepts,15),.83','tube(spline(toepts,18),.9'))
change('build',('tex=pack()','''# Merge coincident corners of the palpebral fissures, remove hidden thumb-patch vertices.
for group,M in meshes.items():
    reindex={};shared={};clean=[];cleanUV=[];used=set()
    for face in M['faces']:used.update(face)
    keep=[]
    for i,j in enumerate(M['pts']):
        if i not in used:continue
        key=tuple(j)
        if group=='Portrait' and 59<j[2]<61 and i<3000 and key in shared:
            reindex[i]=shared[key]
        else:
            reindex[i]=len(keep);shared[key]=len(keep);keep.append(i)
    M['pts']=[M['pts'][i] for i in keep]
    M['w']=[M['w'][i] for i in keep]
    for morph,d in M['morph'].items():M['morph'][morph]={reindex[k]:v for k,v in d.items() if k in reindex}
    for f,(mat,uv) in zip(M['faces'],M['uv']):
        pairs=dict(zip([reindex[k] for k in f],uv))
        if len(pairs)<3:continue
        clean.append(tuple(pairs));cleanUV.append((mat,list(pairs.values())))
    M['faces']=clean;M['uv']=cleanUV
tex=pack()'''))
