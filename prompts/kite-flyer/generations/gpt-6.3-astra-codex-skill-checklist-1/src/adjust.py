p='motion.py'
s=open(p).read()
s=s.replace('orient(13,58),orient(-20,35),orient(-58,9)','orient(55,45),orient(-22,68),orient(-60,30)')
s=s.replace('orient(32,48),orient(4,34),orient(-16,18)','orient(42,44),orient(2,38),orient(-28,26)')
s=s.replace("if pose=='open':dest=[orient(66", "if pose=='clear':dest=[orient(72,37),orient(46,39),orient(8,30)]\n   if pose=='open':dest=[orient(66")
s=s.replace(' return a\ndef phase',''' for f in [12,16,18,20,32,34,36,40,52,55,60]:
  for sideval in [1,-1]:
   plan={12:('open','open',0),16:('open','clear',.8),18:('clear','fist',.24),20:('fist','fist',0),32:('fist','fist',0),34:('fist','clear',.72),36:('point','clear',.67),40:('point','point',0),52:('point','point',0),55:('point','clear',.21),60:('relax','relax',0)}
   x,y,t=plan[f]
   r1=handrot(sideval,x);r2=handrot(sideval,y)
   for k,q in r1.items():
    if k.startswith('thumb'):
     qset(k,q.slerp(r2[k],t));pb[k].keyframe_insert('rotation_quaternion',frame=f,group=k)
 return a
def phase''')
s=s.replace('s*(13.2-1.6*sin(r))','s*((6.6 if s<0 else 11.6)-1.6*sin(r))').replace('s*(10.4+1.6*cos(r-.8))','s*((2.1 if s<0 else 9.8)+1.6*cos(r-.8))')
s=s.replace('ang(-3-3.7*cos(r-.24),-2-2.4*sin(r*2-.45)','ang(-3-4.7*cos(r-.24),4.6-1.8*sin(r*2-.45)').replace('ang(-5-9*cos(r-.26),-2.9-1.6*sin(r*2-.55)','ang(-9-8*cos(r-.26),-4.6-1.6*sin(r*2-.55)')
s=s.replace('90,27,752','90,32.6,752').replace('(69+rise)','(69.6+rise)')
s=s.replace('14.4-3.1*cos(2*t)+5.9*sin(2*t)','10.8+1.4*cos(2*t)+6.15*sin(2*t)')
s=s.replace('15<=u<=23','15<=u<=23').replace('[149,137,103,64,7,-29,-73,-108,-122]','[150,135,104,62,12,-36,-78,-109,-122]')
open(p,'w').write(s)
p='kit.py'
s=open(p).read().replace('-.967,.231,-.081','-.972,.205,-.107').replace('(-85,-45,332)','(-89,-43,332)').replace('16.7*s','16.45*s').replace('(-59,-49,307)','(-60,-48,301)').replace('(-67,-48,315)','(-73,-47,314)').replace('4.5,reel','4.2,reel').replace('(.97,.84)','(.97,.84)').replace('56+14*t','58+16*t').replace('41+6*t','42+9*t')
s=s.replace('[3.5,4,6.3,6.2,5,3.5]','[3.5,4,5.8,5.7,5,3.5]').replace('[-2,2,4,17,20,21]','[-2,2,4,14,16,17]')
open(p,'w').write(s)
