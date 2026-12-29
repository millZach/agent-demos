from fittings import *
from bootpaint import *
M.grp='09   /   Trail boots'
def laces(s):
 M.s=s;M.bone=legwt(s)
 tongue=[(81,-16,743,11,4),(81,-21,749,14,4.6),(81,-21,767,14,4.6),(81,-21.5,791,13.8,4.3),(81,-28,804,14,4.1),(81,-36,810,14,4),(81,-52,814,14,3.2),(81,-62,821,15,1.8)]
 tube('Tongue',tongue,simple('494448',ends=.07),8,11,(86,128),axis=(1,0,0),power=.53)
 pairs=[(15,-20,759),(14.3,-19.3,776),(14,-20.7,791),(14,-28.5,804),(14,-38.8,810),(14,-52.5,812.1)]
 for sign in [-1,1]:
  edge=[(81+sign*a,y+.9,z,3.7,3.3) for a,y,z in pairs]
  tube('Stay',[(81+sign*16,-17,751,3.9,3.6)]+edge+[(81+sign*14.7,-58,820,2,2)],simple('322d30'),6,8,(42,93),axis=(1,0,0),power=.63)
  # metal lace guides
  for i,(a,y,z) in enumerate(pairs):
   o=V([81+sign*a,y,z])
   d=clip((i-2)*.48,.0,1.36)
   rot=V([[1,0,0],[0,cos(d),-sin(d)],[0,sin(d),cos(d)]])
   o=o+rot@V([0,-3,0])
   blob('Eyelet',o,(3,1.55,3.1),bronze,6,3,(22,17),rot=rot)
   if i:
    a1,y1,z1=pairs[i-1]
    B=V([81-sign*a1,y1-3.78,z1-clip(i-3,0,2)*2.03])
    C=mix(o,B,.5)-V([0,6.8-.71*i,1.1*mx(0,i-2)])+sign*V([0,.83,.46])
    pipe('Lace',[o,C,B],1.23,cord,5,3,tex=(18,36),caps=False,axis=(0,0,1))
  loop=[(81,-30,757),(81+sign*11,-29,758),(81+sign*19,-27,764),(81+sign*18,-27,769),(81+sign*12,-28,769),(81,-30,758)]
  pipe('Bow',loop,1.35,cord,5,9,tex=(17,54),axis=(0,-1,0),caps=False)
  pipe('Free end',[(81+sign*1.5,-29,757),(81+sign*8,-30,772),(81+sign*11,-30.5,784)],1.26,cord,5,4,tex=(18,28))
  pipe('Ferrule',[(81+sign*11,-30.5,783),(81+sign*10.8,-31,788)],1.45,bronze,6,1,tex=(16,15))
 blob('Knot',(81,-30.2,757),(3.7,3.1,3.6),cord,8,4,(29,21))
 pipe('Bar',[(67,-56,809),(81,-57,808),(95,-56,809)],1.3,cord,5,4,tex=(19,25))
 for i,(y,r,w) in enumerate([(-75,7,19),(-61,5.7,26),(-46,6.2,27),(-30,5.3,26),(6,5.3,25),(19,5.4,26),(31,5.4,22)]):
  if i in [1,3,5]:w+=1.5
  loft('Lug',[(854,81,y,w-1,r-.5,.37),(859,81,y,w,r,.35),(866,81,y,w-.2,r,.38)],8,2,simple('342f32',.48),(43,16))
for s in [1,-1]:laces(s)
M.s=1
