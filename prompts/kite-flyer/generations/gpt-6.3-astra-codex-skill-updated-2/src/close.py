import glcheck as gl
gl.extract()
ims=[]
for f in [13,14,15,16,17,18,19,32,33,34,35,36,50,51,52,53,54,55]:
 tri,c=gl.pose('Hands',f)
 left=tri[(tri[:,:,0].mean(1)>113)]
 P=c['Hand.L']+[18,-10,31];ims.append(gl.render(left,gl.TX,None,28,-18,P,(115,114),2.3,ss=2))
gl.sheet('breakdown',ims,6)
