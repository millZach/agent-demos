import glcheck as gl
gl.extract()
for a,f in [('Hands',1),('Hands',55),('Walk',7),('Walk',13)]:
 tri,c=gl.pose(a,f)
 if a=='Hands':gl.render(tri,gl.TX,'full'+str(f),0,0,(0,0,390),(480,790),1.26)
 if a=='Walk':
  gl.render(tri,gl.TX,'hip'+str(f),-30,4,(0,0,318),(334,271),2)
  gl.render(tri,gl.TX,'baki'+str(f),168,9,(0,0,340),(342,835),1.2)
