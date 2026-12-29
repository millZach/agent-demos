exec(open('tune.py').read().split("change('head'")[0])
change('gear',('N=unit(np.cross(U,V))*s','N=unit([s*.28,-1,.045])'),("C=coatPt(t,u,s)","C=coatPt(t,u,s)+[0,-.7,0]"),('x=-49+(19+.8*j)*sin(t)+6*cos(t)+2.55*sin(2*t)-.82*j','x=-45+(13.75+1.15*j)*sin(t)+3.7*cos(t)+1.8*sin(2*t)-1.6*j'),('y=-62.7+4.35*j-2.5*cos(t)+3.22*sin(t)-6*sin(t)**2','y=-55.7+2.2*j-2.5*cos(t)-8.2*sin(t)-3*sin(t)**2'),('45.5+5.6*j','47+5.7*j'),('y-=(1-cos(t))*1.65*j','y-=(1-cos(t))*1.2*j'),('4.85,\'rope\'','5.14,\'rope\''),('[-42,-57,289],[-43,-63,294],[-43,-68,302],[-45,-69,308],[-48,-65,313],[-48,-56,310]','[-42,-60,284],[-43,-65,289],[-43,-66,300],[-45,-66,306],[-48,-60,313],[-48,-49,310]'),('44,-58,312','41,-58,312'),('59,-65,403','55.8,-66,403'),('46,-57,346','46,-59,346'),('44,-57,328','44,-58,328'),('2.75,-62.1','2.6,-61.2'),('0,-62.3','0,-61.9'),('2.75,-63.1','2.6,-62.1'),('0,-63.3','0,-62.75'))
change('clothes',('(1-cos(an)**.86)','(1-cos(an)**.86)**1.45'),('*.92','*.87'),('bulge*cos(pi*u)','bulge*cos(pi*u)*(.24+.76*smooth((u-.19)/.18))'),('0,-8,24,20','0,-8,24,20'),('110,20,20','108,19,20'),('109,23,24','106,23,24'),('110,25,26','108,25,26'),('z+cos(t)*9','z+cos(t)*8'),('p=sample(1553+61*u,540+177*v)','p=sample(1553+61*u,540+177*v)'),('40,49,40','35,43,34'),('-.03*t','-.03*t'),('12*sin(pi*u)**3','8*sin(pi*u)**3'),('c+scratches+s','c+scratches+s+abrasion(u,v,part)'),('def canvas(u,v','''def abrasion(u,v,part):
    h,w=u.shape
    img=Image.new('L',(w,h))
    d=ImageDraw.Draw(img)
    for i in range(870 if part else 2510):
        x=random.uniform(0,w); y=random.uniform(0,h)
        f=1 if part else ((y/h)**3+.45)
        angle=random.choice([.6,2.3,1.5])+random.uniform(-.43,.43)
        dx=cos(angle);dy=sin(angle)
        amp=random.uniform(12,69)*f
        for j in range(random.choice([1,1,1,2,2,4])):
            step=random.uniform(3,18)
            xx=x+step*dx+random.uniform(-5,5);yy=y+step*dy+random.uniform(-5,5)
            d.line([x,y,xx,yy],fill=int(amp*random.uniform(.43,1)),width=random.choice([1,1,2,3]))
            x=xx;y=yy
    return gaussian_filter(a(img).astype('f'),.8)*1.52
def canvas(u,v'''),('88,60,24','88,60,21'),('106,73,32','106,73,26'))
change('arms',('128,86,41','123,83,32'),('smooth((.8-u)/.1)*.64','smooth((.8-u)/.1)*.45'),('ang=2*pi*np.arange(16)/16+2.31','ang=2*pi*np.arange(16)/16+3.65'),('P[1:,0]','P[1:,0]'),('b=(r+amp*1.18)*f','b=(r+amp*1.45)*f'),('b+','b+')) if False else None
change('arms',('128,86,41','123,83,32'),('smooth((.8-u)/.1)*.64','smooth((.8-u)/.1)*.38'),('ang=2*pi*np.arange(16)/16+2.31','ang=2*pi*np.arange(16)/16+3.65'),('b=(r+amp*1.18)*f','b=(r+amp*1.29)*f'))
p='legs.py';s=open(p).read()
s=s[:s.index('for s in (-1,1):')]+'''# Trouser body, cut from a single waist ring into the fork
inseamStart=len(meshes[cat]['pts'])
lower=a([(334,0,-1,63,38),(351,0,-1,65,41),(365,0,-1,69,43),(381,0,-1,72,43),(397,0,-1,74,40)])
pants=loft(lower,24,pi/2,.91)
patch(pants,'denim',leg,True,caps=[0],uv=linearuv(25,[.02,.05,.10,.15,.19]))
'''+s[s.index('for s in (-1,1):'):]
s=s[:s.index('    patch(P,\'denim\'')]+'''    ring=pants[-1]
    if s<0:
        ring=ring[(12-np.arange(24))%24]
    fork=np.concatenate([ring[:7],np.stack([np.zeros(5),np.linspace(39,-41,7)[1:-1],397+21*sin(pi*seq(7)[1:-1])],-1),ring[18:]],axis=0)
    P[4]=fork
    P[5]=(P[5]*.6+P[4]*.4)
    P[5,7:12,2]=P[4,7:12,2]+9
    P[5,9,0]=s*1.8
    patch(P[4:],'denim',leg,True,caps=[-1],flip=s<0,uv=linearuv(n+1,(a(rows)[4:,0]-335)/341))
'''+s[s.index("    foot='Foot'"):]
s=s[:s.index('# Flat placket')]+'''weld(inseamStart)
tube([[7,-44.7,362],[7,-44,374],[6,-43,382],[4,-42.8,389],[-1,-42,391]],.97,'rubber',leg,5)
'''
open(p,'w').write(s)
