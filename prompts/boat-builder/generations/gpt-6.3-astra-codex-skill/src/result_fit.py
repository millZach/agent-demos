p='skein.py'
s=open(p).read().replace("if width>7.25:","if width>7.52:")
s=s.replace("C[:,0]+=2.49*np.cos","C[:,0]+=2.51*np.cos")
s=s.replace("C[:,2]+=.27*np.exp","C[:,2]+=.72*np.exp")
s=s.replace("C[:,1]+=4.08","C[:,1]+=3.89")
s=s.replace("C[:,0]+=sg*1.65*np.sin","C[:,0]+=sg*1.64*np.sin")
s=s.replace('angleNO','angleNO')
s=s.replace('C[:,1]+=.88*np.sin(t*9+sg+offset)*np.sin(t*pi)','''C[:,1]+=1.2*np.sin(t*9+sg+offset)*np.sin(t*pi)
            C[:,2]+=1.02*np.cos(t*17-1.07*sg+offset*1.92)*np.sin(t*pi)
            C[:,0]+=1.24*np.sin(t*11+sg*.73+offset*.6)*(1.-t)**.9''')
s=s.replace('1.45*np.sin(8.7*t)','1.94*np.sin(8.7*t)+.57*np.sin(t*15-1.32)').replace('+.9*np.sin(12*t)+np.sin(2*ph)','-3.26*np.sin(t*pi)+1.39*np.sin(12*t)+np.sin(2*ph)')
s=s.replace('4.75*scale','4.64*scale').replace('ph=t*14.+t*t*5.3+tau*i/3','ph=t*14.+t*t*5.3+tau*i/3+.133*np.sin(16*t+1.34*i)')
s=s.replace('6.57*scale','6.46*scale*(1+.075*np.sin(t*22+1.8*i))')
s=s.replace("(3,666,193),(3,666,201),(-1,663,208),(-4,663,213)],4.6,10,7,.86","(2.66,665.,193),(1.12,666,201),(-.25,663,207),(-2.36,661.91,212+i*2)],3.84,10,6,.8")
s=s.replace("(0,669,196),(0,669,201),(-3,665,205)],3.1","(1.5,666.6,196),(.15,666.2,201),(-2.7,663,210)],3.64")
s=s.replace('C[:,0]+=sg*.77','C[:,0]+=sg*.87').replace('C[:,1]+=1.32','C[:,1]+=1.25')
s=s.replace('C[1:,1]=np.maximum(C[1:,1],568+3.25*k)','C[1:,1]=np.maximum(C[1:,1],568+3.25*k)')
s=s.replace('W=D*a([.045,.64,.91,.31])','W=D*a([.052,.74,1.22,.55])')
s=s.replace("    obj('Hair | plait and tie')",'''    # In silhouette the short flyaways around the temples run in loose, interrupted arcs.
    rr=np.random.default_rng(953)
    for sg in [1,-1]:
        for j in range(12):
            ix=rr.integers(0,6)
            pts,r=waves[ix]
            c=path(pts,64)
            j0=rr.integers(1,28)
            c=c[j0:j0+26:2].copy();c[:,0]*=sg
            t=np.linspace(0.,1.,len(c));a0=rr.uniform(0,5)
            T,B,U=frames(c,unit(c-[0.,608.,61.]))
            C=c+B*((np.sin(t*pi)**.7)*(r*.61+rr.uniform(.4,1.61)+1.12*np.sin(t*11.3+a0)))[:,None]+U*(1.5+2.32*np.sin(t*6.7+a0))[:,None]
            ribbon(C,U,rr.uniform(.052,.093),'Head')
    obj('Hair | plait and tie')''')
s=s.replace("            C[-1,1]+=1.12+3.18*k","            C[-1,1]+=1.12+3.18*k")
s=s.replace('2.46,16','2.46,16')
open(p,'w').write(s)
p='paint.py';s=open(p).read()
s=s.replace('4.2*noise(35,98)+1.7*noise(10,87)','6.8*noise(31,84)+2.37*noise(12,69)').replace('band*9.2+strand*13+fine*17+glow*3.8','band*6.9+strand*12.5+fine*17+glow*4.1')
s=s.replace("out('Wave.n',normal(z*.7))","out('Wave.n',normal(z*.59))")
s=s.replace("out('Hands',c)",'''nail_edge=nd.gaussian_filter(mask[:,:,1],4.2)
    c+=(np.maximum(m,0.)*nail_edge*1.1)[...,None]*[.35,.30,.255]
    c+=(nail_edge-mask[:,:,1])[...,None]*[.11,.079,.061]
    out('Hands',c)''')
s=s.replace("out('Arms',c*[1.,.98,.955])","""# A narrow wrist crease and subtle change of plane immediately above the palm.
    cw=exp(-((t-.023-.013*cos(u*21.))/.005)**2)*exp(-((u-.248)/.12)**2)
    c-=cw[...,None]*[.047,.065,.069]
    out('Arms',c*[.994,.982,.958])""")
s=s.replace('out(\'Arms.n\',normal((noise','out(\'Arms.n\',normal(-.22*cw+(noise')
s=s.replace("out('Hands.o',orm(1-.62*mx(0,m),r))","out('Hands.o',orm(1-.52*mx(0,m)*(1.-nail_edge*.62),r))")
open(p,'w').write(s)
p='portrait.py';s=open(p).read().replace('        head._save(c,\'tex/Face.png\')','''        philtrum=head.ss(282,287,z)*head.ss(294,291,z)*head.ss(46,26,x)*mask
        c-=philtrum[...,None]*[.019,.039,.029]
        wing=np.exp(-((z-254)/4.8)**2-((x-18)/8.25)**2)*head.ss(.003,-.01,Y)
        c+=wing[...,None]*[.04,.028,.019]
        c+=.009*np.exp(-((z-195)/14)**2-((x-46)/27)**2)[...,None]
        head._save(c,'tex/Face.png')''')
open(p,'w').write(s)
