p='skein.py'
s=open(p).read()
s=s.replace('    obj(\'Hair | plait and tie\')','''    # Parting: the small locks lie against the actual surface of the brow before turning out.
    from portrait import fit,head
    from scipy.interpolate import LinearNDInterpolator
    F=head.build(fit(),(0.,568.8,720.),44.6)['skin'][0]
    F[:,2]=784-F[:,2];F=F[(F[:,2]<59)&(F[:,1]<600)]
    forehead=LinearNDInterpolator(F[:,[0,2]],F[:,1])
    for sg in (1,-1):
        for j in range(28):
            x=.3+j*.93
            z=np.interp(x,[0,4,9,15,19,22,25,26],[36.6,35.3,34.9,36.,38.,42.,47.6,53])
            z+=.51*sin(.84*j+sg*.8)+.38*sin(1.63*j)
            y=float(forehead(sg*x,z))
            if not np.isfinite(y):continue
            k=ramp(12,24,x)
            p0=a([sg*x,y,z])
            d0=a([sg*(.65+1.*k+R.normal()*.36),-1.7,-1.86+1.82*k])
            d1=a([sg*(1.4+1.52*k),-4.24,-4.42+5.31*k])
            d2=a([sg*(1.67+3.08*k),-6.55,-6.89+9.28*k])
            C=p0+np.array([[0.,.37,.06],d0,d1,d2])
            D=unit(np.cross(np.gradient(C,axis=0),[sg*.3,-.95,-.1]))
            W=D*a([.045,.64,.91,.31])[:,None]
            u0=R.uniform(.02,.85)
            grid(np.stack([C-W,C+W],1),'wave','Head',uv=lambda u,v,p:(u0+u*.051,.18+v*.33))
    obj('Hair | plait and tie')''')
s=s.replace('C[:,1]+=2.8','C[:,1]+=4.26')
s=s.replace('C[:,2]-=1.1*np.exp','C[:,2]-=.7*np.exp')
s=s.replace('1.12*sin(.72+offset*.36)','1.32*sin(.72+offset*.36)')
s=s.replace('tied,8,cap=True','tied,7,cap=True')
s=s.replace('6.38*scale','6.27*scale')
s=s.replace('for i in range(5):','for i in range(4):')
s=s.replace('C=path(points,18)','C=path(points,18)')
open(p,'w').write(s)
