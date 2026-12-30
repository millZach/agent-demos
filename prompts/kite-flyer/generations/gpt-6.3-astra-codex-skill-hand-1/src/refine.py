p='head.py'
s=open(p).read().replace('flip=s<0,caps=(None,\'shade\')','flip=s>0,caps=(None,\'shade\')').replace("U[0],flip=s<0","U[0],flip=s>0").replace("e.join(R,'flush'", "e.join(R,'flush'")
s=s.replace('d=z-(max(0,z-91))*a**4*.48','d=z-(max(0,z-91))*a**5*.105').replace('98.5,10.6','98.5,10.8').replace('103,5.1,-30.15','103.8,5.4,-29.75').replace('104.6,3.4,-27.9','105.15,3.6,-27.55').replace('85.8,19.9,-31.5','85.8,19.9,-32.2').replace('19.9,-32.2,-2,21.9,.67,0','19.9,-32.2,-2,21.9,.67,.8').replace('89.65,18.6,-32.65','89.65,18.6,-32.4').replace('6.65','6.1').replace('-.23','-.185')
s=s.replace("h.join(rings,'throat',lambda j,i:((i-8)*64/12 if i<=20 else (i-32)*64/12,h.V[rings[j][i%24]][2]),caps=(None,'shade'))","h.join([r[20:]+r[:20] for r in rings],'throat',lambda j,i:((i-12)*64/12,h.V[rings[j][(i+20)%24]][2]),caps=(None,'shade'))")
s=s.replace('k=0,out=(0,-1,0),ratio=.56,bind=None,n=7','k=0,out=(0,-1,0),ratio=.56,bind=None,n=6').replace("g.join(R,'lock'+str(k),U,caps=('hair','ink'))","g.join(R,'lock'+str(k),U,caps=(None,'ink'))")
s=s.replace("    if i<n:R[-1].append(g.v(p,wmix('Head',bind,sm(t,.24,1)*.88) if bind else None,min(.4,.15+r*.085)))","    if i<n:R[-1].append(g.v(p,wmix('Head',bind,sm(t,.24,1)*.88) if bind else None,min(.345,.05+r*.09) if k not in (4,5) else 0))")
s=s.replace('33*sm(abs(t-pi),2.1,.27)','29*sm(abs(t-pi),2.1,.27)').replace('24-abs(i)*1.7,63','27-abs(i)*1.7,63').replace('24-abs(i)*1.6,80','27-abs(i)*1.6,80').replace('21-abs(i)*1.7,92','24-abs(i)*1.7,91').replace('19-abs(i)*1.3,99','22-abs(i)*1.3,99')
s=s.replace("(-10+i*2,7,31,3),(-7+x*.73,21,36+abs(i),7),(x-2,31-abs(i)**2,50,9.4),(x+2,30-abs(i)**2,66-abs(i)*3,7),(x-2,27-abs(i)**2,79-abs(i)*4,.16)","(-9+i*2,6,26,4),(-7+x*.72,24,32+abs(i)*2,9),(x-2,35-abs(i)**2,47,10),(x+3,35-abs(i)**2,63-abs(i)*3,7),(x-1,32-abs(i)**2,80-abs(i)*4,.16)").replace("1,5,3,1,5,3,1","1,5,3,0,5,3,1").replace("'Nape',7)","'Nape',6)")
s=s.replace(" # Forehead part.",""" # crown across to behind the ears
 for s,suf in sides:
  for j in range(3):
   lock([(-10,-17+5*j,32,4),(-5+s*9,-8+6*j,26+j,7),(s*18,1+7*j,28+3*j,8.5),(s*29,9+7*j,36+5*j,7),(s*33,18+7*j,41+5*j,4.4),(s*31,29+6*j,38+4*j,.16)],[1,3,5][j],((s*.5,0,-1),(s*.8,.45,-.2)),.68,'Locks'+suf)
 lock([(-11,-15,32,4),(-12,-8,26,6),(-4,3,23.8,7),(7,14,25.5,7),(11,26,31,6),(7,34,43,.1)],2,((0,-.2,-1),(.2,1,-.35)),.64,'Nape')
 lock([(-11,0,29,2),(1,15,26,6),(17,26,35,8),(17,33,50,5),(13,36,59,.16)],1,((0,0,-1),(.22,1,0)),.65,'Nape')
 # Forehead part.""")
s=s.replace("(-10,-35,38,3.3)","(-10,-35,36.5,3.5)").replace("(-3,-35,59,1.7),(-6,-34,67","(-4.3,-35,57,1.2),(-7,-34,64")
s=s.replace('g.build()','g.build()')
open(p,'w').write(s)
p='paint.py';s=open(p).read().replace('76 118 L150 138 140 393 14 411 27 399 73 348 Q93 269 76 118','95 118 L180 110 180 416 14 411 27 404 81 355 Q97 269 95 118').replace('18 74 L45 139 64 143 64 72','14 74 L53 101 64 107 64 70').replace('12 110 6 128','12 110 6 129')
s=s.replace("p('cb7953'","p('cb7953'").replace('14 232 Q32 229','14 233 Q32 229')
open(p,'w').write(s)
