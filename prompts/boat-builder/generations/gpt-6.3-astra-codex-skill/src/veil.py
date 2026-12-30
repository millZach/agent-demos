"""Break up long specular bands along locks and over braid ends."""
p='skein.py'
s=open(p).read()
s=s.replace('    def ribbon(C,D,width,w):','''        if width>5.5 and offset!=0 or width>7:
            # Split edge, a scuff of much finer irregular thread over the large lock.
            rr=np.random.default_rng(int(989+abs(offset*53)+width*23+17*sg))
            for z in (-1,1):
                alpha=rr.uniform(.11,1.02)*z+rr.uniform(.14,.59)*np.sin(t*rr.uniform(7.,14.2)+rr.random()*5)
                d=(B*(np.cos(alpha)*squash)[:,None]+U*np.sin(alpha)[:,None])
                e=(U*np.cos(alpha)[:,None]-B*(np.sin(alpha)*squash)[:,None])
                C2=C+d*rad[:,None]*.98+B*((np.sin(pi*t))**.6*(rr.uniform(.37,1.17)+rr.uniform(.4,.84)*np.sin(t*rr.uniform(13.,22.)+phase+z)))[:,None]
                W=e*(rr.uniform(.19,.52)*np.sin(pi*(t*.979+.010))**.77)[:,None]
                u=rr.uniform(.055,.82)
                grid(np.stack([C2-W,C2+W],axis=1),'wave',weight,uv=lambda x,y,p:(u+x*.079,y))
    def ribbon(C,D,width,w):''')
s=s.replace('n=n+6 if width>5 else n+4','n=n+5 if width>5 else n+4')
s=s.replace('C[:,2]+=1.23*np.cos','C[:,2]+=1.46*np.cos')
s=s.replace('C[:,0]+=sg*1.35*np.sin','C[:,0]+=sg*1.65*np.sin')
s=s.replace('width<1.8:rad=.68','width<1.8:rad=.55')
s=s.replace('R.uniform(.052,.179)','R.uniform(.047,.132)')
s=s.replace('for k in range(6):','for k in range(4):')
s=s.replace('B,.06+.058','B,.05+.05')
s=s.replace('y=float(forehead(sg*x,z))','y=float(forehead(sg*x,z).item())')
open(p,'w').write(s)
