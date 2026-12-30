p='boots.py';s=open(p).read()
s=s.replace(" sole=Tile",''' # curved double-stitched toe with one drawn highlight
 for i in (0,160):
  leather.dot('334447',i,725,22.4,12.2)
  leather.dot('46595b',i,720,11,1.7)
  leather.line('172529',.85,[(i-24,735),(i-19,721),(i-9,715.3),(i,714.3),(i+9,715.3),(i+19,721),(i+24,735)],True)
  leather.line('435255',.6,[(i-22.8,735),(i-18.3,722),(i-9,716.6),(i,715.3),(i+9,716.6),(i+18.3,722),(i+22.8,735)],True)
 sole=Tile''').replace('ang=radians(19.5)','ang=radians(16)').replace('X=A(s*cos','X=A(s*cos')
s=s.replace('(711,21.6,-59,24,.8),(715,22,-72,24.5,.73),(718,22.6,-82,24.5,.71),(723,23,-86,24.5,.68),(729,23.3,-87,24,.68),(735,23,-87,23,.68)','(711,21.6,-59,24,.8),(714,22,-73,24.5,.73),(716,22.6,-82,24.5,.71),(721,23,-86,24.5,.68),(727,23.3,-87,24,.68),(736,23,-87.5,23,.68)').replace('n=20','n=18')
s=s[:s.index('  # toe cap')]+s[s.index('  # ordered'):]
s=s.replace('arch=5*smooth(-48,-8,y)*(1-smooth(-5,-2,y))','arch=5.75*smooth(-48,-8,y)*(1-smooth(-12,-5,y))').replace("cap=(None,'242124')","cap=(None,None)")
s=s.replace('  # cross lacing',"""  r=G[-1]
  for i in range(len(half)-1):
   f0=[r[i],r[i+1],r[-(i+1)],r[-i]]
   m.f(list(dict.fromkeys(f0)),'242124',flip=s<0)
  # cross lacing""")
s=s.replace("tube(m,P,width,'f8791e',5,.43","tube(m,P,width,'ed731c',4,.47").replace('pairs=[(652,-26,9.6),(663,-26,10.6),(675,-27,10.8),(685,-29.5,11.1),(694,-35.6,11.3),(702,-45.7,11.6),(708,-56,11.2),(713,-66,10.7)]','pairs=[(654,-26,9.6),(667,-26,10.9),(681,-28.3,10.7),(692,-34.4,11.3),(702,-45.7,11.6),(708,-56,11.2),(713,-66,10.7)]').replace("2.9,2.7],'634226',7","2.9,2.7],'634226',6").replace('z2)],1.55','z2)],1.36').replace('713)],1.73','713)],1.48').replace('655)],1.54','655)],1.37').replace('666)],1.75','666)],1.45').replace('tube(m,P,width,\'ed731c\',4,.47','tube(m,P,width,\'ef751d\',5,.47')
open(p,'w').write(s)
