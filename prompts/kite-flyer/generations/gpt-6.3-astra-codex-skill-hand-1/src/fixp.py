f='lower.py';s=open(f).read()
s=s.replace("v=y-b*copysign(abs(cos(t))**.88,cos(t))*(.665+.335*sm(sin(t),0,.65))","v=y-b*copysign(abs(cos(t))**.75,cos(t))*(.75+.25*sm(sin(t),0,.43))")
s=s.replace("z+=6*sm(sin(t),.6,0)","z+=6*sm(sin(t),.6,0)")
s=s.replace('x=.5*r*(1-cos(pi*min(1,i/6))) if i<7 else .5*r*(1-cos(pi*(12-i)/6))','x=r*(.72*sin(t)+.28*sin(t)**2)')
s=s.replace("s*81,-16,434","s*85.2,-14.8,435").replace('52,14,82','52,15,82').replace("s*.928,-.334,-.177","s*.936,-.3,-.199").replace('s*.342,.94,0','s*.305,.952,0')
s=s[:s.index('  def pocket(')]+s[s.index('  outward='):]
s=s.replace("  pocket(center,p,-outward,down,(52,15,82),'twillbag',0,True,'khaki')","  patch(g,center,p,outward,down,52,15,82,'twill',s,lambda pt:legweight(pt,suf),.0095)").replace("  pocket(center+outward*9.5-down*26,p,-outward,down,(55,6.5,27),'twillflap',0,True,'tan',.165)","  patch(g,center+outward*9.7-down*26,p,outward,down,55,5.7,27,'twill',s,lambda pt:legweight(pt,suf),.0095,True)")
s=s.replace("65.,-25.,331.","61.4,-29.,332.").replace(".731,-.663,-.188",".617,-.762,-.20").replace(".672,.74,0",".778,.63,0").replace('A([51,-23,303])+a*u*11','A([48,-22,303])+a*u*10').replace('6,6.5,30','6,8,29')
s=s[:s.index(' g.block(center,(a,-out,d)')]+""" patch(g,center,a,out,d,43,24,56,'oilskin',1,lambda p:b,.0025)
 patch(g,center+out*14.-d*12,a,out,d,45,6,27,'oilskin',1,lambda p:b,.0025,True)
 g.build()

def patch(g,center,x,out,down,width,deep,height,fabric,s,w,curve,flap=False):
 # grid front panel with a bound and bevelled perimeter
 R=[];U=[];cap=[];side=[]
 H=height*.5;W=width*.5
 us=[-1,-.89,-.5,0,.5,.89,1]
 for j,v in enumerate([-H,-H+2.1,0,H-2.1,H]):
  r=[];u=[]
  for i,a in enumerate(us):
   u0=a*(W-(2 if j in (0,4) else 0))
   v0=v-(abs(a)*4.6-2.3)*sm(j,0,4) if flap else v
   if i in (0,6) and j in (0,4):v0-=copysign(1.5,v)
   d=deep*.5-curve*u0*u0-(1.7 if j in (0,4) or i in (0,6) else 0)
   pt=center+x*u0+down*v0+out*d
   r.append(g.v(pt,w(pt)))
   u.append((29*a,(v/H*15 if flap else v/H*44)))
  R.append(r);U.append(u)
 g.join(R,fabric+('flap' if flap else 'bag'),U,False,s<0)
 rim=R[0]+[r[-1] for r in R[1:-1]]+R[-1][::-1]+[r[0] for r in R[-2:0:-1]]
 for v in rim:
  pt=g.V[v]-out*(deep-1.7)
  side.append(g.v(pt,w(pt)))
 k='khaki' if fabric=='twill' else 'bag'
 g.join([rim,side],k,flip=s>0,caps=(None,k))
"""
s=s.replace('[-76.,-24.,331.]','[-78.,-29.,333.]').replace('.93,-.285,.256','.912,-.34,.232').replace('c=center-a*20+up*16','c=center-a*20+up*13+d*1.2')
s=s.replace("g.block(A([-55,-14,307])","g.block(A([-54,-19,309])").replace('(18,8,34)','(18,11,37)')
s=s.replace('g=Geo(\'11   Harness\',\'Pelvis\',.62)','g=Geo(\'11   Harness\',\'Pelvis\',.78)')
open(f,'w').write(s)
p='lower.art';s=open(p).read().replace("dot(0,7.4,3.95","dot(0,6.4,3.5").replace("dot(0,7.35,3,","dot(0,6.35,2.8,").replace("dot(0,7.6,2.1","dot(0,6.5,1.9").replace("dot(-.85,6.25,.9","dot(-.85,5.25,.9")
s=s.replace("line('bark',.9","line('bark',.9").replace("p('b1997f','98 427 L96 501 102 482 Q123 490 132 474 L125 419')","p('b1997f','92 436 L84 493 92 480 Q117 488 127 474 L120 435')")
s=s.replace("line(edge,.45,'-26 -10","line(edge,.65,'-26 -10")
s=s.replace("rect(-29,-44,58,88,grad(0,-13,0,14,light,main,main))","rect(-29,-44,58,88,grad(0,-13,0,14,light,main,main));line('trim' if not cloth else 'tan',1.5,'-28 -14 L-28 13 28 13 28 -14 Z')")
s=s.replace("p(dark,'-29 -43 L29 -43 29 -11 1 -5 -29 -10')","p(dark,'-29 -43 L29 -43 29 -12 1 -7 -29 -12');line(edge,1.45,'-28 -44 L-28 37 -23 42 22 42 28 37 28 -44')")
open(p,'w').write(s)
