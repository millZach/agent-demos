p='apron.py';s=open(p).read()
s=s.replace('Y-=F*(2.61*np.sin(.48*Z+.093*X)+1.5*np.cos(.28*Z-.20*X)+1.5)','''Y-=F*(2.53*np.sin(.37*Z+.117*X)+1.7*np.cos(.28*Z-.20*X)+1.34)
    # Pleats caused by the stiff leather strap pressing against the gathered waist.
    Z+=ramp(245,262,Z)*ramp(289,279,Z)*ramp(593,563,Y)*2.82*np.cos(X*.081+Z*.077)
    Y[7:13]=.52*Y[7:13]+.24*(Y[6:12]+Y[8:14])''')
s=s.replace('r=1.55+1.05*exp','r=1.46+1.05*exp').replace('row.append([x,p-r,h1])','row.append([x,p-r+.56*ramp(260,264,h),h1])')
s=s.replace('7.24*max(0,c)**3','6.11*max(0,c)**3').replace('1.22*sin(5*t+.67)*q','.68*sin(5*t+.67)*q')
s=s.replace('fl+=.45*sin(t*11+.088*h)','''fl+=.55*sin(t*11+.088*h)+.99*ramp(.82,.975,c)*ramp(345,445,h)*sin(17*t+.024*h)''')
s=s.replace('j,2],2.42,1.57','j,2],2.6,1.73')
open(p,'w').write(s)
p='shirt.py';s=open(p).read()
s=s.replace("        grid(G3,'cuff'",'''        # Smooth the two folded edges circumferentially without losing their overlap.
        G3=.70*G3+.15*(np.roll(G3,1,axis=1)+np.roll(G3,-1,axis=1))
        G3=CubicSpline(np.arange(25),np.concatenate([G3,G3[:,0:1]],axis=1),axis=1,bc_type='periodic')(np.arange(32)*24/32)
        grid(G3,'cuff' ''').replace("grid(G3,'cuff' ,","grid(G3,'cuff',")
s=s.replace("1.1+2*min(1,6*f)+f*(4.39-1.25*ramp(1.6,2.5,q))","1.1+2*min(1,6*f)+f*(4.39-2.32*ramp(1.6,2.5,q))")
s=s.replace('11.3+1.72*ramp(1.4,2.7,t)','11.3+3.2*ramp(1.4,2.7,t)')
s=s.replace('G2[1:-1]=.71*G2[1:-1]+.145*(G2[2:]+G2[:-2])','''G2[1:-1]=.68*G2[1:-1]+.16*(G2[2:]+G2[:-2])
        for j in range(1,11):
            b=ramp(1,4,j)*ramp(10,6,j)
            G2[j,:,0]-=sg*(1.18+1.3*np.cos(2*ts+.18*sg))*np.maximum(0,np.cos(ts))*b
            G2[j,:,1]+=.98*b*np.sin(4.*ts+.39*j+sg*.75)''')
open(p,'w').write(s)
p='toolbelt.py';s=open(p).read().replace('(-6,532.2,303),(.3,535,302.6),(1,537.6,302.6)','(-6,532.2,303),(-1.68,535,302.6),(-.59,537.6,302.6)').replace('p[0]+=sg*f*8.8','p[0]+=sg*f*8.1').replace('p[1]-=f*7.6','p[1]-=f*7.18').replace('17.2 if sg>0 else 14.5','16.46 if sg>0 else 13.82').replace('C+A*k*(.994+.012*t/25)','C+A*k*(.989+.012*t/25-.064*ramp(21,25,t))')
s=s.replace("G[-3]-B*.68,1.,'edge'","G[-3]-B*.53,.87,'edge'").replace("2.05,1.4,name,'brass'","2.28,1.56,name,'brass'")
s=s.replace('1.8,1.12,\'Mallet\'','2.13,1.42,\'Mallet\'')
open(p,'w').write(s)
p='boots.py';s=open(p).read().replace('tube(pts,.945','tube(pts,.83').replace('tube(pp,.875','tube(pp,.81').replace('tube(tail,1.02','tube(tail,.91')
s=s.replace('up=6.8*toe+3.8*ramp','up=5.34*toe+3.8*ramp').replace('z-7.3*ramp','z-6.18*ramp').replace('2.68*exp(-((p[1]-599)','1.94*exp(-((p[1]-599)').replace('1.98*exp(-((h-686)/12.)**2)','2.65*exp(-((h-686)/12.)**2)').replace('.38*side**4','.44*side**4')
s=s.replace('bh*=ramp(701,664,h)','bh*=ramp(701,664,h)\n            bh+=q*2.28*f*sin(j*.95+t*2.36+.73*q)')
s=s.replace('n=16\n    for y0,d','n=16\n    for y0,d')
open(p,'w').write(s)
p='atelier.py';s=open(p).read().replace('(.8*marks+3*a2+high*1.2+sm+3)','(.51*marks+2.81*a2+high*1.12+sm+3.7)').replace('[138,74,63]','[136,72,61]').replace('[126.,67.,56.]','[124.,66.,55.]').replace('[128.,69.,58.]','[126.,65.,54.]')
s=s.replace('if g==\'end\':i=np.hypot(x-25,y+18)+a3*1.14',"""if g=='end':i=np.hypot(x-54,y+2)+a3*1.14""")
s=s.replace('if g==\'block\':detail+=crack(W*H/580,18)*.53',"""if g=='block':
            detail+=crack(W*H/460,24)*.71
            detail+=11.3*exp(-((abs(v-.48)-.414)/.057)**2)+3.2
        if g=='end':
            detail+=13.*sin(i*.37+a3*.53)+7.*sin(i*.54)-14.*exp(-((u-.44)/.22)**2-((v-.63)/.17)**2)
            z+=.29*sin(i*.39)""")
s=s.replace("if tile=='wood':color=[191,144,89]","if tile=='wood':color=[189,143,90]")
s=s.replace('if tile==\'cap\':detail+=8.3','if tile==\'cap\':detail+=12.3')
s=s.replace("    if tile in ['boot','quarters','cap']:detail-=3.7","""    if tile in ['boot','quarters','cap']:detail-=3.7
    if tile=='canvas':
        # Rubbed-in sawdust and the warmer horizontal highlights where the wax has worn.
        aged=smooth(.41,.035,mn(u,1-u))*smooth(.09,.19,v)*smooth(.94,.59,v)
        color=color+((.72+.73*a3+.52*a2)*aged)[...,None]*[6.3,4.16,.94]
        detail-=mx(0.,detail-26.)*.34
    if tile=='strap':color=[113.,85.,71.]
    if tile=='belt':color=[136.,100.,75.]
    if tile=='brass':detail+=5.""")
open(p,'w').write(s)
