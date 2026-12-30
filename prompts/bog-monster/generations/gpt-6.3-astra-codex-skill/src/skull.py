p='form.py';s=open(p).read()
s=s.replace('(576,124,577,91,577,52,51)','(582,153,577,91,577,54,54)').replace('(571,130,585,95,596,48,53)','(582,157,585,95,596,52,55)').replace('(576,139,596,102,611,49,57)','(583,160,596,102,611,52,58)').replace('(579,150,608,111,627,53,63)','(583,163,608,111,627,55,63)').replace('(580,159,619,120,643,58,69)','(581,166,619,120,643,60,69)')
s=s.replace('  v=lip-(lip-top)*c**.93','  v=lip-(lip-top)*c**.90+2.1*sm((y-508)/40)*c').replace('  x-=2.5*','  x-=np.sign(s)*2.5*')
s=s.replace('  if abs(k)==10 and j>0:v=mix(v,corner-.2,.88)','  if abs(k)==10 and j>0:v=corner-.13+.35*sin(j*2.1)*sm((11-j)/4)')
s=s.replace('  v2=corner+1.5+(bot-corner-1)*c**.79','''  # a soft slope from the jaw to the ventral neck
  bottom=bot-3.4*bell((y-511)/31)-4*bell((y-533)/35)+31*sm((y-533)/47)
  v2=corner+.49+(bottom-corner-.49)*c**.87
  v2-=3.2*bell((c-.5)/.19)*sm((y-514)/21)
  v2+=.85*cos(8*t+py*.23)*bell((y-551)/23)*c
  wt2=blend(wt2,neck,.64*c*c*sm((y-526)/42))''').replace('  v2-=2.8*bell((y-527)/16)*c','  v2-=.9*bell((y-527)/16)*c')
s=s.replace('  x2=bx*(.975+.019*sm(j/10)+.06*bell((c-.3)/.31))','  x2=bx*(.959+.019*sm(j/10)+.110*bell((c-.41)/.25)*sm(j/5))')
s=s.replace('g.append(pt((x*.993,py,lip-4*c-3*bell((y-550)/19)*c),wt))','g.append(pt((bx*.87,py+.42,corner-2.7*c-1.8*bell((y-550)/19)*c-.4),wt))')
s=s.replace('d.append(pt((bx*.89,py+2.4*sm((8-j)/8),corner+1+6*c),wt2))','d.append(pt((bx*.83,py+1.35*sm((8-j)/8),corner+.57+(2.8+2.2*sm(j/4))*c),wt2))')
s=s.replace('mid=[pt(mix(P[a],P[b],.5)+Y*3,blend(W[a],W[b],.52)) if a!=b else a for a,b in zip(gums[-1],floor[-1])]\ngrid([gums[-1],mid,floor[-1]],\'throat\',False)','''mid=[]
for f in [.16,.36,.54,.73,.91]:
 mid.append([pt(mix(P[a],P[b],f)+Y*(9*sin(f*pi)*sin(i*pi/20)),blend(W[a],W[b],f)) if a!=b else a for i,(a,b) in enumerate(zip(gums[-1],floor[-1]))])
grid([gums[-1]]+mid+[floor[-1]],'throat',False)''')
s=s.replace('((30.8,524,82.25),(.745,-.65,-.13)),((41.6,540,80),(.81,-.56,-.135))','((30.6,524.7,82.55),(.64,-.764,-.085)),((41.4,540.5,80.4),(.72,-.69,-.083))')
s=s.replace('p-axis*1.2,(u,v,axis),(9.6,7.6,4.9)','p-axis*1.85,(u,v,axis),(9.6,7.6,5.25)')
s=s.replace('  for a in [-.18,.04,.49,1.03,1.49,1.78]:','  for a in [-.17,.12,.49,.95,1.40,1.78]:').replace('t=k*pi/10','t=(k+.37)*pi/10.74').replace('  for row in rows+shell:\n   P[row[0]]+=axis*(.12*rows.index(row) if row in rows else .12*shell.index(row))\n   P[row[-1]]+=axis*(.12*rows.index(row) if row in rows else .12*shell.index(row))','')
s=s.replace('  # lower eye rim','  # lower eye rim').replace('(u*7*cos(t)+v*5.8*sin(t))+axis*2.15,1.46','(u*6.9*cos(t)+v*5.4*sin(t))+axis*2.70,1.63')
s=s.replace('((15,503,83),0),((20,508,79.9),5,4.9),((24,513,75.4),7,5.8)','((14,500,84),0),((18,506,81.3),4.2,4.2),((23,513,76.8),6.5,5.5)').replace('((32,526,69.3),10,7.6),((36,534,68),11.5,8.2),((41,542,66.8),12.6,8.4),((46,551,67.5),11.5,9.5)','((32,526,70.4),9.6,6.95),((35,534,69.6),11,7.8),((40,542,69.2),11.8,7.3),((43,551,69.9),11,8.5)').replace('((50,560,67),9.8,9),((50,565,67),7.6,7.4),((47,578,66),0)','((47,558,70.5),8.7,8.5),((47,564,70.4),6.9,6.4),((44,575,68),0)')
s=s.replace('((37,518,94.5),6,4.7),((40,527,93),7,5.1),((45,536,90),7,5.5),((49,546,90),7,5.5),((54,558,89),7,6.4)','((37,518,94.5),6.9,5.7),((40,527,92),7.9,5.7),((45,536,90),8,6.2),((49,546,89),9,7.4),((54,558,89),8.3,6.4)')
s=s.replace(' # nostril and its rim',''' # rounded jaw adductor and pleated corner membrane
 loft([((28,502,108),0),((32,513,107.5),5.8,6.1),((36,526,106),8.3,9),((40,538,104),9.5,10),((43,548,105),9,9),((46,556,105),7.6,6.4),((47,568,101),0)],lambda p,j:ramp(j,[(0,jaw),(4,jaw),(6,blend(jaw,head,.41))]),'chin',10,fn=furrow,quality=1.24)
 rows=[]
 for j in range(6):
  w=blend(head,jaw,j/5);rr=[]
  for k in range(10):
   t=k*2*pi/10
   rr.append(pt((38.5+4.2*sin(t)+4.6*cos(t)-2.2*sin(pi*j/5),550+15*cos(t)+7*sin(pi*j/5),91.8+1.6*j),w))
  rows.append(rr)
 grid([[pt(cen(rows[0]),head)]*10]+rows+[[pt(cen(rows[-1]),jaw)]*10],'gum',quality=.8)
 # nostril and its rim''')
s=s.replace('n=A(11.6,478.2,91.7)','n=A(10.4,477,91.2)').replace('(4.2,3.45,2.25)','(4.35,3.45,2.45)').replace('(2.47,1.23,.97)','(2.58,1.42,1.09)')
s=s.replace('((38,553,70),8),((42,564,68),16),((46,571,65),16.8),((48,580,63),14.8),((50,591,59),13.8),((51,603,55),12),((54,615,51),10.3),((57,627,48),9.7),((60,638,44),8.3),((62,646,39),7),((63,652,35),5.5),((64,657,31),3.5),((64,660,29),0)','((36,556,74),8),((41,566,71),14.4),((44,573,69),15.4),((46,580,66),13.8),((48,591,62),12.9),((50,603,58),11),((53,615,54),10.1),((56,626,52),9.1),((58,636,49),7.7),((60,644,44),6.3),((61,651,38),5.1),((62,656,33),3.4),((62,660,30),0)')
s=s.replace('1+.115*cos(6*t+j*.52)+.046*cos(3*t-j*.34)','1+.144*cos(6*t+j*.52)+.092*cos(3*t-j*.44)')
s=s.replace('  h*=.89','''  h*=[.76,.68,.68,1.09,.76,.87,.69,.99,.74,.67][i]
  r*=[.87,.95,.89,1.02,.84,.89,.95,1,.91,.8][i]''').replace('tip=anchor+V*sign*h+Y*1.5','tip=anchor+V*sign*h+Y*(1.5+1.7*sin(i*4.3))')
s=s.replace('anchor+V*(sign*h*.82)+ax*.63+Y*.85','anchor+V*(sign*h*.82)+ax*.63+Y*(.85+1.1*sin(i*4.3))')
# Variations along the smaller inward-pointing teeth
s=s.replace('loc+V*sign*10+Y*3','loc+V*sign*(9+1.7*cos(j*4))+Y*3')
open(p,'w').write(s)
