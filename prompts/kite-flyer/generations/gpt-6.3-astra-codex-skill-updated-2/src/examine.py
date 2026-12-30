import glcheck as gl
from view import sheet,render
import numpy as np
gl.extract()
for a,frames in [('open',range(13,20)),('point',range(31,38)),('out',range(49,56))]:
 imgs=[]
 for f in frames:
  tri,co=gl.pose('Hands',f)
  for yaw,el in [(0,0),(64,20),(128,48),(248,14),(0,80)]:
   imgs.append(render(tri,gl.TX,None,yaw,el,c=(178,-26,353),sz=(91,91),zoom=3.6))
 sheet('curl'+a,imgs,5)
