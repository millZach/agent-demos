p='boots.py';s=open(p).read().replace('ax=radians(9.2)','ax=radians(11.2)')
s=s.replace('norm=(abs(cs)','k-=.46*ramp(751,764,z)*ramp(.12,.68,cs)\n        norm=(abs(cs)')
s=s.replace('g=ramp(727,756,z)','g=ramp(727,756,z)').replace('shape=.98+.057','shape=.979+.05')
s=s.replace('    # reinforced heel counter','''    # Folded leather lip and heel stay
    grid([[outside(h,t,1.13 if j in (1,2) else .25) for t in ang] for j,h in enumerate([693,694,699.3,701])],'welt',weight,True,flip=sg<0,uv=lambda u,v,p:(u,v*.44))
    grid([[outside(h,t+pi,1.36 if abs(t)<.214 else -.17) for t in [-.26,-.201,0,.201,.26]] for h in (700,710,720,725,731,736,741,746,754,767)],'frog',weight,flip=sg<0)
    # reinforced heel counter''')
s=s.replace('row.append(outside(h+(770-h)*f,t+pi,1.1))','row.append(outside(h+(770-h)*f,t+pi,1.06 if f>0 else -.29))')
s=s.replace('up=4.9*toe+3.8*ramp(568,607,p[1])','up=5.3*toe+3.8*ramp(568,607,p[1])')
s=s.replace('        p[2]=h-up-arch','        p[2]=h-up-arch-1.72*ramp(778,784,h)')
s=s.replace('    # Coarse blocks','''    # Low transverse lugs under the forefoot
    for y0,span in [(534,14.72),(544,18.62),(554,20.3),(564,21.57),(574,21.54),(584,19.63)]:
        V=[]
        for z,b in [(781.,1.),(784.,.96)]:
            row=[]
            for x,y in [(span-1.5,-4.2),(span,-2.7),(span,2.7),(span-1.5,4.2),(-span+1.5,4.2),(-span,2.7),(-span,-2.7),(-span+1.5,-4.2)]:
                Y=y0+y*b
                row.append(coord(x*b,Y,z-5.3*ramp(555,519,Y)-3.8*ramp(568,607,Y)-2.68*exp(-((Y-599)/15)**2)))
            V.append(row)
        grid(V,'dark',weight,closed=True,cap=True,flip=sg<0)
    # Coarse blocks''')
s=s.replace('row.append(outside(h,t*(.49+.62*ramp(753,764,h)),.24+.81*ramp(753,757,h)))','row.append(outside(h,t*(.54+.64*ramp(753,764,h)),.18+.64*ramp(753,757,h)-.39*abs(t)**9))')
s=s.replace('row.append(p)\n            G.append(row)\n            if h in zs','row.append(p)\n            G.append(row)\n            if h in zs').replace('if t>1.4:p=outside(h,t*q,.06)','if t>1.4:p=outside(h,t*q,-.84)')
s=s.replace("        grid(G,'quarters',weight,flip=q*sg<0)","""        grid(G,'quarters',weight,flip=q*sg<0)
        grid([G[-1],a(G[-1])+a([-.88*q*sg,.84,1.43])],'edge',weight,flip=q*sg<0,uv=lambda u,v,p:(.2+.1*v,u))""")
s=s.replace('knot=coord(0,582,698)','knot=coord(0,583.8,698)').replace('coord(q*7,574,697+q*2),coord(q*13,575,697+q*4),coord(q*14,577,701+q*4),coord(q*8,577,703+q*2)','coord(q*7,579,697+q*1),coord(q*14,581,696+q*5),coord(q*15,582.3,702+q*5),coord(q*9,582.2,703+q*1.5)')
s=s.replace('n=4,steps=10','n=5,steps=14').replace('n=4,steps=5','n=5,steps=7')
s=s.replace('1.15+(2.07+off)','1.16+(1.64+off)').replace('f)*(1.53+off','f)*(1.4+off')
s=s.replace('(.59+.56*W2+.27*cos(t*3+j*2.6))','(.44+.56*W2+.39*cos(t*3+j*2.6))')
s=s.replace('8.5*W1+4.15*W2+bend*.59*side','8.5*W1+4.48*W2+bend*.71*side').replace('P[1:-1]=.61*P[1:-1]+.195*(P[2:]+P[:-2])','''P[1:-1]=.56*P[1:-1]+.22*(P[2:]+P[:-2])
    P[1:-1,:,2]=np.maximum(P[:-2,:,2]+.85,P[1:-1,:,2])''')
open(p,'w').write(s)
