exec(open('fit.py').read().split("edit('anatomy'")[0])
edit('kit',
 ('c=A([7,-138,365])','c=A([7,-141,365])'),
 ('t=sample(2*pi,26)[None,:]-pi','t=sample(2*pi,26)[None,:]-pi'),
 ('width+=folded+off;depth+=folded+off','''width+=folded+off;depth+=folded+off
  depth-=13*sm(c)**4*sm((427-h)/45)
  depth+=3.4*sin(t*13+.018*h)*k*sm(c*5)'''),
 ('if rng.random()<.62:mask[row,j]=False','''if rng.random()<.62:
    mask[row,j]=False
    cp=p[row:row+2,j:j+2].mean((0,1))
    weights=A([[.27,.75],[.75,.43]])
    p[row:row+2,j:j+2]=cp+(p[row:row+2,j:j+2]-cp)*broad(weights)'''),
 ('[0,.26,.55,.76,.87,.94,.982,1]','[0,.24,.51,.71,.83,.925,.97,1]'),
 ('n=28 if long else 16','n=32 if long else 17'),
 ('h=mix(beltpos(t)[...,2]-7,end,f)-41*G((t+.755)/.29)*f**2+sin(5*x+11*f)*1.65*f','h=mix(beltpos(t)[...,2]-7,end,f)+sin(5*x+11*f)*1.65*f'),
 ('1-.21*f**4','1-.27*f**4'),
 ('(105,-127,397,-11,67),(118,-128,401,4,68),(133,-119,394,11,65)','(102,-118,395,-9,69),(116,-111,402,5,70),(131,-103.5,393,14,67)'),
 ('v=unit(A([dx,-15,L]))','v=unit(A([dx,-21,L]))'),
 ('7.5,9.5,2.55','8.1,9.7,2.92'),
 ('axes=[unit([.38,.93,0]),v]','axes=[unit([-.46,.88,.15]),v]'),
 ('n=96','n=88'),
 ('t=sample(2*pi,52)','t=sample(2*pi,48)'),
 ('[(-19,-5),(-20,1)','[(-19,-8),(-20,1)'),
 ('3 if r>4.6 else 2','3 if r>4.4 else 2'),
 ('sash();shoulder()\n\ndef skirts','sash();shoulder()\n\ndef skirts'))
edit('painting_temp' if False else 'paint',
 ('rng=np.random.default_rng(1501)','''def background_distance(im):
 return edt((im[...,0]-im[...,2]>7)&(im.mean(-1)<222)).astype(np.float32)
border_dist=background_distance(ref)
rng=np.random.default_rng(1501)'''),
 ('  return color(default,c+boost,w*safe)','''  if m in ('face','leg','foot','arm','skin','ear','finger'):
   edge=mc(border_dist,[iy-.5,ix-.5],order=1,mode='nearest')
   w*=sm((edge-.85)/3.85)
  return color(default,c+boost,w*safe)'''),
 ('al+=broad(8*streaks-11)','al+=broad(9*streaks-13)'),
 ('grain([139,120,91],1.1)','grain([135,118,91],1.0)'),
 ('al+=broad(fine*1.5)','al+=broad(fine*1.6)'),
 ('col=grain([99,66,46])','col=grain([88,61,41])'),
 ('al=color(al,[89,114,134]','al=color(al,[89,114,134]') if False else ('al=color(al,grain([89,114,134])','al=color(al,grain([76,100,121])'),
 ('13*G((aX-49-.74','22*G((aX-49-.74'),
 ('if m==\'ear\':','''   al-=broad(14*G((Y-102)/87)*closer)
  if m=='ear':'''),
 ('rough-=.053;height=al.mean(-1)*.62','rough-=.053;height=al.mean(-1)*.78\n   if m==\'brow\':al*=.91'),
 ('grain([140,127,95])','grain([134,122,92])'),
 ('safe=sm((46-abs(diff))/15)','safe=sm((45-abs(diff))/18)'),
 ('sm((39-abs(diff))/12)','sm((34-abs(diff))/12)'),
 ('al-=broad(18*G((v-.26)/.04)*sm(-nh*3))','al-=broad(18*G((v-.26)/.04)*sm(-nh*3)+25*G((v-.12)/.06)*sm(-nh*3))'),
 ('grain([164,127,96])','grain([161,125,93])'),
 ('nail\':[190,147,114]','nail\':[190,150,117]'),
 ('53*G((abs(u-.5)-.195)/.026)','59*G((abs(u-.5)-.187)/.035)'),
 ('17*G((petal-.37)/.22)-16*G((petal-.14)/.18)','23*G((petal-.37)/.18)-17*G((petal-.14)/.16)'),
 ('al+=broad(-7*sm','al+=broad(6*sin(5*pa+2*pb)+6*sin(19*pa+.9*pb)-7*sm'),
 ('al=grain([156,127,87])+broad(29*G','al=grain([130,112,86])+broad(23*G'),
 ('al+=broad(34*G((v-a.dv[5])/.039)','al+=broad(41*G((v-a.dv[5])/.039)'),
 ('al+=broad(22*G((v-.34)/.1))','al+=broad(25*G((v-.34)/.1)-22*G((v-.88)/.091))'))
edit('anatomy',
 ('[x*s,dd+4.9,697.4-rz*1.48],[r*.624,2.3,rz*.424]','[(x+.54)*s,dd+2.21,697.4-rz*1.49],[r*.64,3.3,rz*.456]'),
 ('(181,12,-99)','(181,12,-99)') if False else ('(.3,1),(.5,.95)','(.3,1),(.5,.95)'),
 ('n=7 if r>4 else 6,m=4 if r>6 else 3','n=9 if r>5 else 6,m=5 if r>6 else 3'),
 ('(r*1.06,r*.88,r*.92)','(r*1.12,r*.85,r*.94)'),
 ('-r*.18','-r*.29'),
 ('12,5,orient=[[.92','12,5,orient=[[.92'))
edit('rig',('t=sm((h-357)/57)','t=sm((h-357-20*sm((63-ax)/55))/62)'))
