exec(open('fit.py').read().split("edit('anatomy'")[0])
edit('paint',
('1750,600,64,60','1733,625,50,38'),
('1915,435,29,35','1899,450,19,19'),
('   under*=1-sm((60','   under=sat(under)\n   under*=1-sm((60'),
('sm((aX-50)/12)*sm((93-aX)/9)*sm((Y-186)/15)*sm((244-Y)/9)','sm((aX-46)/12)*sm((106-aX)/13)*sm((Y-170)/13)*sm((264-Y)/15)'),
('al=sample_sheet(U,V,col,closer*on*sat(under),44,234,12)','''al=sample_sheet(U,V,col,closer*on*sat(under),44,234,10)
   al-=broad(22*gs(aX,Y,49,146,31,19)*closer+13*G((aX-49-.74*(Y-167))/6)*G((Y-196)/28)*closer)'''),
('al=sample_sheet(U,V,col,sm(mask)*sm((-nd+.98)/.93),20,224,16)','al=sample_sheet(U,V,col,sm(mask)*sm((-nd+.58)/.79),34,221,18)'),
('col=grain([173,137,110])','col=grain([99,66,46])'),
('[77,113,132]','[89,114,134]'),
('10.1-rad','9.3-rad'),('6.3-rad','5.8-rad'),
('al=color(col,proj*1.06+7,sm((13-abs(proj[...,0]-proj[...,1]))/8)*.72)','al=color(col,proj*1.1+5,sm((22-abs(proj[...,0]-proj[...,1]))/10)*.89)\n   al+=broad(9*streaks-9)'),
('detail=patch(scales,px*1.02,py*1.04)+patch(belly,px*2,py*2)*.41','''px1=x+big*3+small*.5;py1=h+big*2
  depth=d+big*2
  def tri(img,k):
   return patch(img,px1*k,py1*k)*nd**2+patch(img,px1*k,depth*k)*nh**2+patch(img,depth*k,py1*k)*nx**2
  detail=tri(scales,1.02)*1.27+tri(belly,2.26)*.58'''),
('safe*front*.66','safe*front*.43'),('safe*back*.68','safe*back*.54'),
('al=sample_sheet(1250+ax,h,al,safe*back*.85','al=sample_sheet(1250-ax,h,al,safe*back*.85'),
('al=sample_sheet(1250-x,h,al,sm((h-386)/9)*sm((34-abs(diff))/9)*back*.86','al=sample_sheet(1250-x,h,al,sm((h-386)/9)*sm((34-abs(diff))/9)*sm((428-h)/15)*back*.82'),
(' +broad',' +broad') if False else ('al+=broad((5*big+3*small)*(1-paler))','al+=broad((4*big+3*small)*(1-paler))'),
('w=G((x-xc)/xs)**2*front','w=G((x-xc)/xs)**2*front*(.12 if k==-1 else .7)'),
('al=grain([91,58,43],.81)','al=grain([84,56,44],.7)'),
('patch(leather,px,py)*.75','patch(leather,px,py)*.39'),
('G((q+.49)/.081)*.83','G((q+.49)/.068)*.42'),('43*G((q+.62)/.067)','25*G((q+.62)/.061)'),
('if m==\'trim\' or \'Rolled\' in a.name:al-=22','''if m=='trim' or 'Rolled' in a.name:al-=25
  if m=='trim':
   edge=np.minimum(v,1-v);al+=broad(39*G((edge-.09)/.083)-31*G((edge-.21)/.071))
  if m=='iron':al+=broad(16*sin(u*12.56)+23*G((u-.58)/.046))'''),
('al*=.71','al*=.65'),('grain([128,55,43]','grain([115,49,39]'),
('if m==\'nail\':','if m==\'nail\':\n   al-=broad(30*G((v-.85)/.09)+15*G((v-.2)/.06))'),
('if a.mat==\'eye\':al+=broad(10*sm(-N[:,:,1]))','if a.mat==\'eye\':al+=broad(5*sm(-N[:,:,1]))'))
edit('head',('aX','aX') if False else ('Y*F','Y*F') if False else ('mid=221.5+29*arc-.8*cos(x/16)','mid=221.5+29*arc-.8*cos(x/16)+.6*sin(x/6)'),
('path,.58,','path,.46*sm((106-abs(x[0]))/33)+.045,'),
('a=(x-53)/30','a=(x-53)/30'),('144.3+8.4','144.3+7.4'),
 ('h+sin(t)*r+1.85','h+sin(t)*r+2.85'),('m=6','m=6') if False else ('n=8','n=8') if False else ('20,12,density=3.3','16,10,density=3.3'))
edit('kit',
 ('shield(A([-110,-66,531]),41.3','''ball('Greave liner',[-109,-50,530],[39,18,35],'hide','Leg.R',16,6)
 shield(A([-110,-63,531]),41.3'''),
 ('p[...,1]+=9*(t-.38)*2','p[...,1]+=6*(t-.38)*2'),
 ('if not front:y+=4.5*G((h-181)/35)+3*G((h-90)/19)','if not front:y+=1.25*G((h-181)/35)+1*G((h-90)/19)'),
 ('y=surface(x,h,front)','y=surface(x,h,front)'),
 ('(.74,1.12,-6','(.74,1.08,-6'),
 ('trim\',b,wrap=False,density=1.35','trim\',b,wrap=False,density=1.35'),
 ('for t in np.linspace(.02,.98,10):stud(pos((lo+hi)*.5,t,4.7),3.25,b)','for t in np.linspace(.02,.98,10):stud(pos((lo+hi)*.5,t,5.75),3.32,b)'),
 ('n=6):','n=7):'),
 ('3 if r>3 else 2','3 if r>3.15 else 2'),
 ('if i==14:end-=21','if i==14:end-=21'),
 ('shift','shift') if False else ('np.linspace(69,343 if front else 326,49)','np.linspace(69,343 if front else 326,43)'))
