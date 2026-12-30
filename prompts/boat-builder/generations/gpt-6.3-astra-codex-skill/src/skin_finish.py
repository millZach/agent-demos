p='skein.py'
s=open(p).read().replace('C[:,1]+=3.69','C[:,1]+=4.08').replace('C[:,2]-=.7*np.exp','C[:,2]+=.27*np.exp')
s=s.replace("rad=width*np.interp(t,[0,.10,.32,.54,.75,.92,1],[.24,.68,.96,.98,.85,.54,.05])","""rad=width*np.interp(t,[0,.10,.32,.54,.75,.92,1],[.24,.68,.96,.98,.85,.54,.05])
        if width>5:rad*=1.+.082*np.sin(t*15+offset*2+sg*.64)+.042*np.sin(t*30+offset)""")
s=s.replace("width>6.95","width>7.25").replace("C2=C+d*rad[:,None]*.97","C2=C+d*rad[:,None]*.96").replace("rr.uniform(.18,.44)","rr.uniform(.14,.32)")
s=s.replace('R.uniform(.55,2.)','R.uniform(.27,1.08)').replace('R.uniform(.031,.091)','R.uniform(.031,.055)').replace('R.uniform(.15,1.25)','R.uniform(.07,.86)')
s=s.replace('C[:,2]-=2.25','C[:,2]-=1.25').replace('C[:,0]+=1.68','C[:,0]+=2.49')
s=s.replace('(.22,570,35.8),(5,569,32.4),(12,570,31.7),(17,573,34)','(.22,571.9,35.4),(5,571.6,34.3),(12,573.1,33.6),(17,575,35.4)').replace('597,44)],2.46)','597,44)],3.36)').replace('C[-1,1]+=1.77+3.76*k','C[-1,1]+=1.12+3.18*k')
s=s.replace('for k in range(4):','for k in range(6):').replace("q=np.linspace(0,1,19)","q=np.linspace(0,1,22)").replace('B,.05+.05','B,.043+.039')
s=s.replace("lock([(19,576,38),(24,578,44),(23,577,49),(26,582,53),(29,585,61),(28,586,67),(29,588,75),(30,592,81),(30,591,88),(31,587,94)],.79,16","lock([(19,576,38),(24,578,44),(23,577,49),(26,582,53),(29,585,61),(28,586,67),(29,588,75),(30,592,81),(30,591,88),(31,587,94)],.93,25")
s=s.replace('(.22,571.9,35.4)','(.22,571.67,35.4)').replace('112,\'Braid.01\'','111,\'Braid.01\'')
s=s.replace('np.sin(ph)*7.14','np.sin(ph)*7.68').replace('642+12*t+7.2*ramp','642+12.85*t+4.94*ramp').replace('6.27*scale','6.57*scale')
s=s.replace('for i in range(4):','for i in range(3):')
open(p,'w').write(s)
p='portrait.py'
s=open(p).read().replace('1.-.042*np.exp(-((h-327)/9)**2)','1.-.058*np.exp(-((h-325)/12)**2)')
s=s.replace('c[e]=.59*c[e]+.41*base+tone[:,None]', '''# Inner Y of the pinna and helical rim in the profile sheet.
        zz=(vv-68.)+.28*(uu-609.5)
        xx=(uu-609.5)+.27*(vv-68.)
        rr=np.hypot(xx/6.1,zz/9.08)
        tone-=.176*np.exp(-((rr-.79)/.163)**2)*head.ss(2.,-4.,zz)
        tone+=.092*np.exp(-((rr-1.05)/.16)**2)
        tone-=.128*np.exp(-((zz+.7-.63*xx)/1.21)**2-(xx/5.3)**2)
        tone+=.115*np.exp(-((zz+2.25-.69*xx)/1.06)**2-(xx/4.1)**2)
        tone-=.127*np.exp(-((zz-5.27+.2*xx)/1.52)**2-(xx/3.73)**2)
        c[e]=.64*c[e]+.36*base+tone[:,None]
        # Freckles and smile lines from the sheet survive mip filtering.
        grain=val-head._blur(val,3.4)
        c+=np.minimum(grain,0.)*(mask*head.ss(200,228,z)*head.ss(321,283,z)*.57)[...,None]
        c+=np.array([.004,-.002,-.004])[None,None,:]*mask[...,None]
        c+=np.array([.077,.027,.025])*(K>2)[...,None]
        c+=.014*head.ss(1.6,.98,orbit)[...,None]''')
open(p,'w').write(s)
