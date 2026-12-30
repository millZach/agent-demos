p='paint.py';s=open(p).read().replace('48,36,30','51,38,31').replace('band*7+strand*9+fine*11+glow*3','band*8.5+strand*11+fine*14+glow*3.8').replace('.625-.02*fine-.035*band','.69-.031*fine-.055*band')
s=s.replace("out('Arms',c*[.975,.96,.94])","""# Fine scattered sun spots over deeper tones and the extensor tendon.
    v2=smooth(.0,.38,t)
    streak=exp(-((u-.75+.06*sin(t*5))/.026)**2)*smooth(.53,.17,t)
    c-=((3.1*streak+2.3*noise(1.8)+mx(0,noise(1.4)-1.67)*36.0)*v2)[...,None]/255
    c+=((-.017*streak+.014*noise(5))*v2)[...,None]*[.4,.9,1.2]
    out('Arms',c*[1.014,1.015,1.005])""")
s=s.replace("d=(noise(1.8)*1.6+noise(7)*1.65+noise(19)*1.45-mx(noise(1.7)-2.,0)*14)*fade","""d=(noise(1.6)*2.27+noise(6)*2.2+noise(19)*2.09-mx(noise(1.7)-1.92,0)*23)*fade
    d-=((mx(0,noise(3.)-2.02)*21.5+mx(0,noise(2.1)-2.18)*32.)*fade)*(mask[:,:,2]<.3)""")
s=s.replace('[.975,.96,.94]-(crease[...,None]*[.17,.16,.132]+np.maximum(0,m[...,None])*.085)','[1.014,1.015,1.005]-(crease[...,None]*[.13,.137,.118]+np.maximum(0,m[...,None])*.122)').replace("c-=((.045*mask[:,:,2]+.016)*fade)[...,None]*[.26,.8,.74]","c+=((.038*mask[:,:,2]+.029)*fade)[...,None]*[-.13,.79,1.12]")
s=s.replace("out('Hands.n',im('mesh-wizard/hands/normal.png'))","""no=im('mesh-wizard/hands/normal.png')
    no+=normal((.044*noise(1.1)+.06*noise(3.5)-crease*.57)*fade)-[.5,.5,1]
    out('Hands.n',no)""")
open(p,'w').write(s)
p='portrait.py';s=open(p).read().replace("head._save(c*[.965,.933,.9],'tex/Face.png')","""c=c*np.array([1.055,1.038,.995])
        # Restore high spatial frequencies lost in fitting and filtering.
        extra=(c-head._blur(c,2))*.39
        c+=extra*(K==0)[...,None]
        head._save(c,'tex/Face.png')""")
open(p,'w').write(s)
p='atelier.py';s=open(p).read()
s=s.replace("    c=(np.array(color","""    # Resolve the microscopic surface normals and sky visibility separately.
    # Texture-scale relief as a dense grid. Evaluate eight horizons one strip at a time.
    ao*=relief_ao(z)
    if tile=='sleeve':color=[131.,71.,61.]
    if tile=='cuff':color=[136.,74.,64.]
    if tile=='red':detail-=smooth(.27,.39,u)*smooth(.73,.61,u)*6.
    if tile in ['welt','tread']:color=[114,92,75]
    if tile=='wood':color=[196,149,92]
    if tile in ['pocket','canvas','bib']:color=[81.5,74.5,61.]
    if g=='linen':
        detail+=r*5.6
        ao*=sat(1.+mn(r,0)*.146)
    if tile=='denim':
        detail+=high*.5+flecks*.45+gr*.35+crack(W*H//2700,29,(10,82))*.53
    if tile=='strap':detail+=1.57*a3
    if tile=='pouch':
        seam(x-W/2,y,.91,.97)
        detail+=3.5*high**.68+3.6*a2
    if tile in ['boot','quarters','cap']:detail+=mx(.0,v-.66)*16+crack(W*H//590,35,(6,63))*.55
    c=(np.array(color""")
s=s.replace('def make(tile,w,h,g):','''def relief_ao(z):
    h,w=z.shape
    # Bake from the triangulated height field, sampling at twice texture resolution.
    dense=np.array(Image.fromarray(z.astype('f')).resize((w*2,h*2),Image.Resampling.BICUBIC))
    outside=np.zeros_like(dense)
    for i,j in [(0,1),(1,1),(1,0),(1,-1),(0,-1),(-1,-1),(-1,0),(-1,1)]:
        slope=np.zeros_like(dense)
        for k in [1,2,4,7,13,21]:
            dz=np.roll(dense,(k*i,k*j),(0,1))-dense
            slope=mx(slope,dz*(2./(k*np.hypot(i,j))))
        outside+=slope*slope/(1+slope*slope)
    return sat(1.-outside.reshape(h,2,w,2).mean((1,3))*.15)
def make(tile,w,h,g):''')
s=s.replace('detail+=light*edge*(14*lip-24*valley+6*wrinkle)+thread*(74+7*a1)','detail+=light*edge*(17*lip-30*valley+6*wrinkle)+thread*(89+7*a1)')
open(p,'w').write(s)
