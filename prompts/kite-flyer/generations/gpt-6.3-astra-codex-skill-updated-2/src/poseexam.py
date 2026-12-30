import glcheck as gl
gl.extract()
for cl,f,y in [('Hands',1,0),('Hands',19,-19),('Hands',37,-42),('Hands',55,190),('Walk',7,165),('Walk',5,-67)]:
 tri,c=gl.pose(cl,f)
 if cl=='Hands':
  left=tri[(tri[:,:,0].mean(1)>116)]
  P=c['Hand.L']+[18,-10,31]
  ims=[gl.render(left,gl.TX,None,yaw,el,P,(107,112),3,ss=3) for yaw,el in [(0,0),(35,20),(150,-20),(-50,-60)]]
  gl.sheet('dex'+str(f),ims,4)
 else:gl.render(tri,gl.TX,'crank'+str(f),y,12,(-115,-45,337),(134,170),3.4)
