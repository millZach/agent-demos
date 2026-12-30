p='atelier.py';s=open(p).read()
s=s.replace('[142,78,67]','[138,74,63]').replace('[131.,71.,61.]','[126.,67.,56.]').replace('[136.,74.,64.]','[128.,69.,58.]').replace('[184,150,110],.393','[168,137,102],.497')
s=s.replace('[105,83,69],.628','[102,79,64],.574').replace('[110,80,65]','[112,83,67]')
s=s.replace('detail+=r*5.6','detail+=r*6.77').replace('(.89,1,v)','(.89,1,v)')
s=s.replace('    # Resolve the microscopic','''    if tile=='denim':
        # Diagonal pressure creases turn around knee, calf and ankles.
        for i,dy in enumerate([206,222,246,269,292,312]):
            az=(u-.04)*2*pi
            q0=(v*349.-dy+(7.+(i%3)*2.7)*sin(az*1.45+2.*i)+3.4*sin(az*2.91-i))
            pr=.46+.48*cos(az*2.+i*.72)
            trough=exp(-((q0+1.6)/2.86)**2)*pr
            lip=exp(-((q0-3.8)/4.23)**2)*pr
            detail+=14.*lip-15.*trough
            z+=2.61*lip-1.74*trough
    if tile=='collar':
        d=H-y;seam(d-11.,x,.78,.85)
        detail+=7.3*exp(-((d-6)/4.)**2)-13*exp(-((d-1.)/3.)**2)
    if tile=='fly':detail+=12.0*exp(-((U-5)/3.5)**2)-22*exp(-((U-1)/2.2)**2)
    if tile=='cuff':
        fold=exp(-((v-.419+.036*sin(u*21))/.062)**2)
        detail-=fold*19;z-=fold*2.1
    if tile=='pocket':
        detail+=8.*exp(-((y-1.4)/7.)**2)+10.*exp(-((U-7.)/6.)**2)
        detail-=12.*exp(-((U-2.)/2.3)**2)
    if tile in ['boot','quarters','cap']:
        detail+=12.*exp(-((U-5.)/4.)**2)+12.*exp(-((V-5.)/4.)**2)
        rough=rough-.077*smooth(.46,.18,v)
    if tile=='canvas':
        detail+=6.*smooth(24,19,H-y)
        seam(abs(U-.24*W)-12,y,.3,.44)
    # Resolve the microscopic''')
s=s.replace("    c=(np.array(color",'''    if tile in ('canvas','pocket','bib'):
        patina=smooth(19,4,U)
        if tile=='canvas':patina=mx(patina*.57,smooth(25,16,H-y))
        if tile=='pocket':patina=mx(patina,smooth(12,3,V))
        color=np.array(color)+patina[...,None]*np.array([11,6,-2])
    if tile=='cap':detail+=8.3*exp(-((u-.49)/.31)**2)
    if tile in ['boot','quarters','cap']:detail-=3.7
    c=(np.array(color''')
open(p,'w').write(s)
