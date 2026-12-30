p='skein.py';s=open(p).read()
s=s.replace('from model import *','from model import *\nfrom scipy.ndimage import gaussian_filter1d')
s=s.replace('t=np.linspace(0,1,n)\n        C[:,0]*=sg','''t=np.linspace(0,1,n)
        C[:,0]*=sg
        if width>2 and guide is None:
            C=gaussian_filter1d(C,.74,axis=0,mode='nearest')
            C[:,0]+=sg*1.12*sin(.72+offset*.36)*np.sin(pi*t)*np.sin(10*t+sg)
            C[:,1]+=.88*np.sin(t*9+sg+offset)*np.sin(t*pi)
            C[:,2]+=1.23*np.cos(11*t+sg*1.34+offset*.6)*np.sin(t*pi)
            if sg<0:
                C[:,2]-=1.75*np.exp(-((C[:,1]-586)/13)**2)*np.exp(-((C[:,2]-28)/11)**2)
        if width<1.9:
            C=gaussian_filter1d(C,.75,axis=0,mode="nearest")
            C[:,0]+=sg*.77*np.sin(t*11+sg*1.7)*np.sin(pi*t)
            C[:,1]+=1.32*np.sin(t*19+sg*.68)*np.sin(pi*t)''')
s=s.replace('n=n+6 if width>5 else n+3','n=n+6 if width>5 else n+4')
s=s.replace('C[:,1]+=2.2','C[:,1]+=2.8')
s=s.replace('if width<1.8:rad','if width<1.8:rad').replace('rad=width*np.interp(t,[0,.17','rad=.68*width*np.interp(t,[0,.17')
s=s.replace('wisps=2 if j<4 else 1','wisps=1 if j<3 else 0')
s=s.replace('0,570,35','0,571,34').replace('0,571,36','0,572,33')
s=s.replace("        for i in range(7):","""        # Soft overlapping wisps grow from the forehead and temples, changing direction at the part.
        for j,(start,r) in enumerate([
        ([(.22,570,35.8),(5,569,32.4),(12,570,31.7),(17,573,34),(22,577,42),(28,586,46),(32,597,44)],2.46),
        ([(10,571,33),(16,573,34.2),(20,575,39),(22,577,44),(26,580,49.7),(29,586,58),(29.4,593,68.5)],1.98),
        ([(24,579,46),(28,583,51),(30,589,58),(32,594,61),(34,600,65),(35,604,63)],1.74)]):
            lock(start,r,13,5,.61,sg=sg,offset=j*2.56,wisps=1)
        # Fine strands sit close enough to catch glints, without outlining the head
        for i in range(5):""")
s=s.replace('r*.6+1+R.uniform(.65,3.3)','r*.55+.68+R.uniform(.55,2.)')
s=s.replace('R.uniform(.05,.15)','R.uniform(.031,.091)').replace('wid=R.uniform(.09,.32)','wid=R.uniform(.052,.179)')
s=s.replace('cos(t*11+offset)*1.3','cos(t*11+offset)*1.02')
s=s.replace('1.18,1.,.76,.54,.29','1.22,1.09,.87,.62,.33').replace('641+14*t+7*ramp(.045,.39,t)','642+12*t+7.2*ramp(.045,.35,t)+.9*np.sin(12*t)').replace('np.sin(ph)*7.1*scale','np.sin(ph)*7.14*scale+1.45*np.sin(8.7*t)')
s=s.replace('6.25*scale','6.38*scale').replace('662.3,h','661.4,h')
s=s.replace("    obj('Hair | plait and tie')","""        for k in range(6):
            q=np.linspace(0,1,19)
            c=np.stack((sg*(28.+3*sin(k*1.7)+3.7*np.sin(q*4+k*1.04)+2.12*np.sin(15*q+k)+2.96*q),596+3.6*np.sin(q*13+sg*.98*k)+k*2.3,48.+q*(49+8*cos(k*2.88))),1)
            B=unit(np.cross(np.gradient(c,axis=0),np.tile([.72*sg,-.72,0],(len(c),1))))
            ribbon(c,B,.06+.058*R.random(),'Head')
    obj('Hair | plait and tie')""")
s=s.replace('if width>2 and guide is None:','if width>2 and guide is None:')
open(p,'w').write(s)
p='portrait.py';s=open(p).read().replace('1500,193','1500,193.5').replace('1592,191.5','1592,192').replace('1500,205.5','1500,205.3').replace('1592,204.5','1592,204.1')
s=s.replace('1518,253','1517,253').replace('1577,252','1578,252').replace('v[:,1]-=k*1.35','v[:,1]-=k*1.55')
s=s.replace('    return H','''    # Give the alae a fuller rim under the soft nose tip.
    v[:,0]*=1.+.058*np.exp(-((h-243)/20)**2)*head.ss(38,21,w)*head.ss(.001,-.014,y)
    v[:,2]-=k*1.12*np.exp(-((h-249)/17)**2)*head.ss(38,21,w)*head.ss(.001,-.014,y)
    return H''')
s=s.replace('1.055,1.038,.995','1.036,1.004,.978')
s=s.replace('head._save(c,\'tex/Gaze.png\')','''c*=(1.-.12*head.ss(29,21,q))[...,None]
        c+=head.ss(28,20,q)[...,None]*head.ss(9,13,q)[...,None]*[.055,.007,-.011]
        head._save(c,'tex/Gaze.png')''')
s=s.replace("        head._save(c,'tex/Face.png')","""        # Ear folds seen at the side and below the escaping locks
        e=K==1
        base=np.array([.695,.451,.341])
        up=(head._to_side(H,P[e]))
        uu=up[:,0];vv=up[:,1]
        tone=-.13*np.exp(-((uu-605)/3.6)**2-((vv-70.)/4.5)**2)+.067*np.exp(-((uu-612.)/2.1)**2-((vv-70.)/4.)**2)
        c[e]=.59*c[e]+.41*base+tone[:,None]
        head._save(c,'tex/Face.png')""")
open(p,'w').write(s)
p='paint.py';s=open(p).read()
s=s.replace('3.1*streak+2.3*noise(1.8)+mx(0,noise(1.4)-1.67)*36.0','2.9*streak+1.8*noise(1.8)+mx(0,noise(1.6)-1.81)*19.0')
s=s.replace("    out('Arms',c*[1.014,1.015,1.005])","""    # Narrow oblique elbow folds and the line over the brachioradialis.
    inner=exp(-((u-.263)/.13)**2)
    elb=(t-.92+.082*sin(u*11))
    fold=(exp(-(elb/.009)**2)*.84+exp(-((elb+.026)/.008)**2)*.43)*inner
    hollow=exp(-((u-.24)/.065)**2-((t-.885)/.147)**2)
    long=exp(-((u-.39-.089*t+.017*sin(9*t))/.016)**2)*sin(t*pi)**2
    c-=(fold*18+hollow*14+long*8)[...,None]*[.81,1.,.98]/255
    c+=((.012*noise(1.9)+.009*noise(7.0))*(1.-q))[...,None]
    out('Arms',c*[1.,.98,.955])""")
s=s.replace('val*.47+noise(32,8)*.22','val*.71+noise(32,8)*.19+long*1.44-hollow*.61-fold*1.08')
s=s.replace('1.014,1.015,1.005','1.,.98,.955')
s=s.replace("c+=((.038*mask[:,:,2]+.029)*fade)[...,None]*[-.13,.79,1.12]","""c-=((.047*mask[:,:,2]+.018)*fade)[...,None]*[.61,1.04,.90]
    c+=((noise(2.)*.014+noise(5)*.009)*(1.-fade))[...,None]
    # Wrinkle colour, slight ruddiness at distal joints and a pale, worn free edge
    c-=(.29*mx(0,m)*fade)[...,None]*[.42,.66,.6]
    c+=((mask[:,:,1]**2)*.009)[...,None]""")
open(p,'w').write(s)
p='motion.py';s=open(p).read().replace('sg*(10 if not point else -3)','sg*(14 if not point else -3)').replace("hands.pose(arm,s,'relaxed',.78","hands.pose(arm,s,'relaxed',.63")
open(p,'w').write(s)
