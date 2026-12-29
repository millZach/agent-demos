from forms import *
def closure(c):
 side=1 if c.name.endswith('.L') else -1
 org,n,x,u=(mirror(v,side) for v in orbit())
 out=[]
 for v,tag in zip(c.ob.data.vertices,c.tags):
  p=v.co.copy()
  if c.kind=='hood':
   i,s,t,d=tag
   # re-parameterize the aperture as a pair of curved lids
   if 4<=i<=12:
    a,b,depth,sides,arc,factor={
    4:(.501,.471,.042,-.055,.021,.32),
    5:(.492,.443,.174,.044,.043,.72),
    6:(.464,.334,.314,.115,.052,1.),
    7:(.427,.182,.409,.171,.063,1.),
    8:(.396,.064,.429,.192,.066,1.),
    9:(.371,.002,.416,.184,.066,1.),
    10:(.337,.001,.352,.16,.064,1.),
    11:(.328,.085,.238,.098,.043,.77),
    12:(.305,.194,.064,.016,.022,.51),
    }[i]
    rise=arc*t*t+.009*s-.017+.062*max(0,-t)*sm((10-i)/3.)
    dc=mix(sides,depth,abs(t)**1.50)-.044*max(0,-t)*sm((10-i)/3.)
    target=org+x*(a*s)+u*(rise+b*t)+n*dc
    p=p.lerp(target,factor)
  else:
   p-=n*(.054+.142*max(0,(p-org).dot(n)))
  out.append(p)
 return out
def importkeys():
 for c in parts.values():
  if c.kind not in ('eye','hood'):continue
  o=c.ob;o.shape_key_add(name='Basis')
  blend=o.shape_key_add(name='Blink'+c.name[-2:])
  for v,p in zip(blend.data,closure(c)):v.co=p
def wink(left,right):
 for c in parts.values():
  o=c.ob
  if o.data.shape_keys:
   o.data.shape_keys.key_blocks[1].value=left if c.name.endswith('.L') else right
