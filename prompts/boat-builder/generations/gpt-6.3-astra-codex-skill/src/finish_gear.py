p='toolbelt.py';s=open(p).read().replace('[-77.25,550.,322]','[-79.7,555.6,322]').replace('[78.4,550.,374.]','[81.,556.,374.]')
s=s.replace('A=unit([1,.43,.126])','A=unit([1,.59,.126])').replace('A=unit([1,.36,-.136])','A=unit([1,.52,-.136])')
s=s.replace('1.72,1.12','1.8,1.12').replace('sg*f*5.3','sg*f*8.8')
s=s.replace('p[1]-=f*7.5','p[1]-=f*7.6')
s=s.replace('p[1]-=ramp(1.54,.945,theta)*7.7','p[1]-=ramp(1.54,.945,theta)*4.').replace('14.4 if sg>0 else 11.1','17.9 if sg>0 else 14.3').replace('(3.12+b*1.3)','(2.65+b*1.3)').replace('(.904,357,0,9.8)','(.959,357,0,9.8)')
s=s.replace('    # Rear stays','''    # stitched edge binding and corner rivets
    for k in [1,-2]:
        tube(G[:,k]-B*.69,.87,'edge','Chisels',5,uv=lambda u,v,p:(.086+u*.19,v))
    tube(G[-3]-B*.68,1.,'edge','Chisels',5,uv=lambda u,v,p:(.086+u*.19,v))
    for k in (2,-3):stud(G[-3,k]-T*.99,-B,1.32,.91,'Chisels','brass',6)
    # Rear stays''')
s=s.replace('    for s in (-1,):','    for s in (-1,):')
open(p,'w').write(s)
p='shirt.py';s=open(p).read().replace('ramp(220,258,h)','ramp(206,250,h)').replace('2.4*sin((h+7','2.77*sin((h+7')
s=s.replace('23,28.9,2.5','23,27.8,2.5').replace('35,29.3,1.4','35,28.4,1.4')
s=s.replace('G3=.60*G3+.2*(np.roll(G3,1,axis=1)+np.roll(G3,-1,axis=1))','''G3=.52*G3+.24*(np.roll(G3,1,axis=1)+np.roll(G3,-1,axis=1))
        G3=.66*G3+.17*(np.roll(G3,1,axis=1)+np.roll(G3,-1,axis=1))
        G3[5]+=unit(C-G3[5])*1.2''')
s=s.replace('(-12.5,29.2)','(-12.5,28.7)').replace('(-10.5,31)','(-10.5,29.4)').replace('(-6,30.3)','(-6,29.8)')
s=s.replace('1.1*sin(q*6+.18*d)','1.2*sin(q*6+.18*d)').replace('f*4.85','f*4.43')
open(p,'w').write(s)
p='apron.py';s=open(p).read().replace('if h>246:', 'if h>239:').replace('fr=ramp(246,269,h)','fr=ramp(239,266,h)')
s=s.replace('fl=(1.01*sin(ang)+.37*cos(3*ang))*fr','fl=(1.42*sin(ang)+.48*cos(3*ang))*fr')
s=s.replace('x+=s*(fl+.5*fr);y-=c*(fl+1.9*fr)','''x+=s*(fl+.5*fr)
                y-=c*(fl+1.9*fr)+max(0,c)**2*fr*(1.4*sin(3.52*t+h*.29)+1.77*cos(8.65*t+h*.21))
                z+=1.37*fr*sin(4*t+h*.15)''')
s=s.replace('P[12:22,:,2]+=.28','P[12:22,:,2]+=.48')
open(p,'w').write(s)
p='atelier.py';s=open(p).read().replace('205,157,105','184,150,110').replace('m=.88 if g','m=.80 if g')
s=s.replace('114,88,76','110,80,65').replace('196,149,92','191,144,89')
s=s.replace('if tile==\'cap\':detail+=12','''if tile=='cap':
                detail+=19+11*sin(u*pi)+7*sin(v*6.28)
                rough-=.089
            if tile=='boot':detail+=7.5*sin(v*15.)*sin(u*6.)
            if tile=='quarters':detail+=5.''').replace("if tile in ['welt','tread']:color=[114,92,75]","""if tile in ['welt','tread']:
        color=[123,96,74]
        detail+=10.*cos(v*8.1)
    if tile=='welt':detail+=16*smooth(.35,.1,v)-18*smooth(.78,.93,v)
    if tile=='edge':detail+=11
    if tile=='block':detail+=high*.75-flecks*.94+crack(W*H//480,16)*.69
    if tile=='canvas':
        detail+=mx(a2-1.2,0)*4.6+high*.45+mx(0.,noise(6)-1.75)*9
        detail+=13*smooth(25,20,H-y)
    if tile=='sleeve':
        detail+=4.*a3+6*r
    if tile=='cuff':detail+=10.*sin(y*.178+2.2*sin(u*16))
    if tile=='bib':detail+=a3*2.5+2.8*mx(0.,noise(4)-1.68)""")
s=s.replace("seam(U-13,y,.55,.47)","seam(U-13,y,.22,.25)").replace("seam(H-y-22,x,.69,1.1)","seam(H-y-22,x,.85,1.26)")
open(p,'w').write(s)
