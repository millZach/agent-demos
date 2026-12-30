p='portrait.py'
s=open(p).read().replace('1.036,1.004,.978','1.055,1.035,1.012')
open(p,'w').write(s)
p='paint.py'
s=open(p).read().replace("out('Hands',c)","c+=(smooth(.08,.49,fade)*(.64*mask[:,:,2]+.34))[...,None]*[.036,.068,.075]\n    out('Hands',c)").replace('[51,38,31]','[53,40,33]').replace('band*8.5+strand*11+fine*14','band*9.2+strand*13+fine*17')
open(p,'w').write(s)
p='skein.py'
s=open(p).read().replace('1.4+1.52*k),-4.24,-4.42+5.31*k','1.4+1.52*k),-2.6,-4.42+4.61*k').replace('1.67+3.08*k),-6.55,-6.89+9.28*k','2.12+3.93*k),-1.88,-7.61+7.57*k').replace('-1.7,-1.86+1.82*k','-1.18,-1.86+1.35*k').replace('C=p0+np.array([[0.,.37,.06],d0,d1,d2])','C=p0+np.array([[0.,.37,.06],d0,d1,d2])\n            C[1:,1]=np.maximum(C[1:,1],568+3.25*k)\n            C[-1,1]+=1.77+3.76*k')
s=s.replace('C[:,1]+=4.26','C[:,1]+=3.69').replace('range(28):','range(24):').replace('x=.3+j*.93','x=.3+j*1.01')
s=s.replace('2.12*np.sin(15*q+k)','2.11*np.sin(15*q+k)').replace('R.uniform(.37,1.17)','R.uniform(.22,.88)').replace('rr.uniform(.37,1.17)','rr.uniform(.22,.87)').replace('rr.uniform(.19,.52)','rr.uniform(.18,.44)').replace('rr.uniform(.4,.84)','rr.uniform(.27,.61)')
s=s.replace('y=float(forehead','y=float(forehead')
# break up the front part, shift the high crest to her right
s=s.replace('C[:,0]+=sg*1.65*np.sin','C[:,0]+=1.68*np.cos(t*12+sg*.87)*ramp(31,16,C[:,2])\n            C[:,0]+=sg*1.65*np.sin')
s=s.replace('if width>5.5 and offset!=0 or width>7:', 'if width>6.95:')
s=s.replace('C2=C+d*rad[:,None]*.98','C2=C+d*rad[:,None]*.97')
s=s.replace('C[:,2]-=1.75','C[:,2]-=2.25')
# Prevent pinprick holes at the nape under the plait
s=s.replace('(1,644,101)','(1,646,97)')
open(p,'w').write(s)
p='inspect_glb.py'
s=open(p).read().replace("if key_point := (name=='Hands' and f==41):","if name=='Hands' and f in (21,41):").replace(")*S*7",")*S*(7 if f==41 else 3)").replace("S*(6 if f==1 else 2)","S*(11 if f==1 else 2)").replace("snap(label,C,130,yaw,0,504,555)","snap(label,C,134 if f==1 else 126,yaw,0,465,554)")
open(p,'w').write(s)
p='shirt.py'
s=open(p).read().replace('1.65,1),(2.1,6),(2.3,11)','1.65,1),(2.1,6),(2.3,11)').replace('1.1+2*min(1,6*f)+f*4.43','1.1+2*min(1,6*f)+f*(4.39-1.25*ramp(1.6,2.5,q))').replace('(-9,22),(-13,26)','(-9,22),(-13,26)').replace('11.3+6.5*exp','11.3+1.72*ramp(1.4,2.7,t)+6.5*exp')
s=s.replace('pts.append(C+T*(d+fall)','pts.append(C+T*(d+fall*1.24)')
s=s.replace('G3[5]+=unit(C-G3[5])*1.2','G3[5]+=unit(C-G3[5])*1.76\n        G3[6,:,2]+=np.sin(2*ts+sg*.72)*1.15')
s=s.replace('(.53+D)*wave','(.62+1.18*D)*wave')
open(p,'w').write(s)
