group='Portrait'
bone='Head'
side=1
# front surface, posterior surface, profile of nasal bridge
sections=[
(30,12,-13,12,0),(35,20,-22,20,0),(42,23,-26,24,0),
(50,24.4,-28.8,25,0),(57,24,-29.6,25.5,0),
(62,23.6,-29.1,25,0),(65,23.4,-28.6,24.6,1),(68.5,23.3,-28.3,24.4,2.2),
(72,23.2,-28.4,24,3.45),(76,22.6,-28.35,23,5.45),(79.8,21.9,-28.7,21,8.35),(81.45,21.6,-29.05,20,7.7),
(83,21.3,-29.4,19,3.85),(84.8,20.9,-29.8,17,1.6),(87.7,20.15,-30.2,14,1.25),(89.1,19.6,-30,12,1),
(91.5,17.9,-29.6,9,1),(94,15,-29.3,5,.3),(98,11,-29.7,0,0),(102.8,5.4,-29.3,-13,0),(104,3.8,-27.9,-20,0)]
faceRows=[];faceUV=[]
fractions=[0,.065,.125,.205,.31,.45,.62,.76,.87,.953,1]
for z,rx,fr,bk,bump in sections:
 row=[];uv=[]
 for a in [-t for t in fractions[:0:-1]]+fractions:
  x=rx*a
  mid=-5 if z<95 else -5-(z-95)*1.65
  d=fr+(mid-fr)*(1-sqrt(max(0,1-abs(a)**2.45)))-bump*exp(-((x/2.55)**2)) 
  d+=.68*exp(-((z-68)/3.5)**2-((abs(x)-11)/5.8)**2)
  row.append(vertex((x,d,z)))
  uv.append(((128+x*4.28)*3,max(7,(404+(z-104)*4.35-95)*3)))
 for i in range(1,12):
  a=pi*i/12
  row.append(vertex((rx*cos(a),mid+(bk-mid)*sin(a),z)))
  uv.append((780,10))
 faceRows.append(row);faceUV.append(uv)
def faceColor(i,j):
 if i<20:return [faceUV[j][i],faceUV[j][i+1],faceUV[j+1][i+1],faceUV[j+1][i]]
 return 'fbb88f' if j<18 else 'b6644a'
grid(faceRows,faceColor,cap=('5b3442','b56149'))
for side in [1,-1]:
 # auricle with rolled edge and concha
 outline=[(-4,7),(-4,-4),(-1.8,-7),(1,-8),(3.8,-6.5),(4.7,-3.5),(4.6,1),(3,5),(.4,8),(-2,8.3)]
 rings=[];uvs=[]
 for sc,dp in [(.32,-2.4),(.68,-3.7),(.91,-3.9),(1,-2.7),(.86,.4),(.54,2.3)]:
  row=[];uv=[]
  for x,h in outline:
   row.append(vertex((24.7+x*sc,.8+dp+x*sc*1.28,77+h*sc)))
   uv.append((768+120+22*x*sc,188+20*h*sc))
  rings.append(row);uvs.append(uv)
 grid(rings,lambda i,j:[uvs[a][b%10] for a,b in [(j,i),(j,i+1),(j+1,i+1),(j+1,i)]] if j<3 else 'cb7d5c',cap=('b96744','b16550'),rev=True)
side=1
