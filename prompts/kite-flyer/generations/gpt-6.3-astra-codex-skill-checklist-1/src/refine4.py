exec(open('refine2.py').read().split("sub('build',")[0])
p='boots.py';b=open(p).read();open(p,'w').write(b[:b.index(' # curved sole')]+open('outsole.txt').read()+b[b.index(' # double-crossed'):])
sub('boots',[
('y+2.5,z+1.3','y+2.5,z+1.4+sign*.62*sin(1.15*i)'),
('(z+zz)*.5','(z+zz)*.5+.75*sin(i*1.9+sign*2.6)'),
('yy+2.5,zz+1.3','yy+2.5,zz+1.4-sign*.62*sin(1.15*(i+1))'),
('(.5,','(.5,'),
('rot(d*5,-31,651),rot(d*13,-28,651)','rot(d*5,-31,652.4),rot(d*13,-28,650+d*.64)'),
('[2.3,2.55,1.72]','[2.3,2.15,1.74]'),
('rot(d*4.4,-34,658),rot(d*9,-35,662.5)','rot(d*4.4,-34,658+d),rot(d*9.2,-35,663.2+d*1.4)'),
("shin,'f98722'","shin,'fb8625'"),('tube(B,pts,1.71','tube(B,pts,1.66'),
('rot(wd*sign,y+2.7,z+1.4)','rot(wd*sign,y+2.7,z+1.4+sign*.62*sin(i*1.15))'),
('rot(wd*sign,y+4.6,z+1.4)','rot(wd*sign,y+4.6,z+1.4+sign*.62*sin(i*1.15))')])
sub('kit',[("'8d5031','7b4129','683723'","'81482d','7b442d','683723'"),("(.28,'a8673e')","(.28,'a2623d')")])
sub('hands',[("'fcb786'","'fec093'"),('17)*smooth','17)*smooth'),('(.58,\'fcc397\')',"(.58,'f8bc91')")])
sub('motion',[('6.92+1.13','6.96+1.13'),('69.88+rise+max(0,pitch)*.05','69.88+rise+max(0,pitch)*.05')])
sub('build',[('1.31,1.15,1.87,1.78,1.61,1.86,1.87','1.43,1.16,1.94,1.78,2.02,1.89,1.97')])
