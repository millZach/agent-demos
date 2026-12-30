p='outfit.py';s=open(p).read()
s=s.replace("t.poly(OR,'50 112 101 112 101 129 93 137 75 140 54 134')","t.poly(OR,'44 112 107 112 107 132 99 138 75 144 48 138')").replace("t.slash('a84721','57 119 75 124 90 117',[0,1.1,0])","t.slash('a84721','75 119 75 128 75 139',[0,1.1,0])")
s=s.replace(' H=pickle.load',''' # Ink along finger pads and across the arch of the palm
 T.box=(0,0,608,608)
 T.poly('e6a47e','389 468 397 461 404 449 417 448 435 447 454 450 467 451 453 454 442 460 430 469 422 485 417 512 412 490 411 474 407 466')
 T.slash('c27c5b','402 453 421 456 441 452 470 442',[0,5,8,0])
 T.slash('a65940','410 452 426 456 449 450 473 444',[0,2.6,2.8,0])
 T.slash('c88160','337 467 373 453 403 443 423 426',[0,2.9,2.2,0])
 T.slash('d28b69','307 422 340 406 388 396 437 387 467 390',[1,8,12,9,2])
 for p in ('333 413 343 426 346 431','361 405 372 415 374 423','407 396 407 408 405 415','445 389 443 399 438 407'):
  T.slash('ca8462',p,[0,2.8,.2])
 T.slash('d18b67','406 529 407 547 418 569',[0,2,0])
 T.slash('ffd7ae','460 479 455 495 455 512',[0,2,0])
 T.slash('cd7e5c','111 128 121 145 145 157',[.1,4,0])
 for p in ('110 156 123 166 125 175','155 155 164 166 167 179','197 148 199 159 197 170','237 145 236 154 233 165'):
  T.slash('d8906f',p,[0,3,0])
 T2.slash('c67a5b','164 464 157 422 150 384',[0,2.8,0])
 H=pickle.load''').replace("T2.slash('c67a5b','164 464 157 422 150 384'","T2.slash('c67a5b','164 382 157 363 150 346'")
s=s.replace("m.grid(G,t,.73,True,flip=s<0","m.grid(G,t,.8,True,flip=s<0")
s=s.replace("  m.grid(grid,t if s==1 else tb,.71","  m.grid(grid,t if s==1 else tb,.92")
open(p,'w').write(s)
p='head.py';s=open(p).read().replace("eye.dot('ffae39',48.4,251,5.9,3.7)","eye.dot('e78622',48.4,251,5.65,3.4)").replace("eye.dot('27100a',48.3,245.6,4.25,5.7)","eye.dot('27100a',48.3,245.8,4.8,6.35)").replace("eye.dot('170e0d',48.3,244.6,3.6,5.6)","eye.dot('170e0d',48.3,245,4,5.7)").replace('53.5,246,2.3,1.9','53.5,246,2.15,1.9').replace("t.slash('ab5b40','1 263 1.4 287 0 316'","t.slash('ab5b40','1 269 1.4 287 0 316'")
# soften transition from side-face
s=s.replace("else 'cd8466',lambda","else 'eaa77f',lambda")
open(p,'w').write(s)
p='gear.py';s=open(p).read().replace('ae9982','ccb99c').replace('e7d4ba','f1e4cd').replace('e8d8c1','f5e8d5').replace('b39d84','ccbaa2').replace('a9937d','c9b499').replace('c3a78c','cfbaa2').replace('bca48f','cdb797').replace('(.80,','(.83,')
# reinforce belt loops with painted edging
s=s.replace("t.line('43241a'","t.line('321c17',1.7,'0 37 476 37')\n t.line('43241a'")
open(p,'w').write(s)
p='hair.py';s=open(p).read().replace('if j==8:zz-=3.4+3*abs(x)','if j==8:zz-=2.1+1.2*abs(x)').replace('(93,16,-12,23)','(93,18.4,-12,25)').replace('w0=w-5*ss*abs(x)**4','w0=w-4.2*ss*abs(x)**4').replace("lock([(79*s,258","lock([(79*s,258")
s=s.replace(' for k in [-5,-4,-2,-1,0,2,3,5]:',' for k in [-5,-4,-2,-1,0,2,3,4,5]:').replace('x=k*19','x=k*18.75').replace('x*.945,322,y-2,22','x*.945,322,y-2,24').replace('x*.94,lerp(322,h,.67),y-4,11','x*.94,lerp(322,h,.67),y-5,14').replace('x*1.05 if abs(k)>3','x*1.055 if abs(k)>3').replace('(s,.45,0),.76','(s,.45,0),.76')
s=s.replace('lock([(-43,148,-27,6),(-61,127,-33,11),(-83,142,-39,13),(-107,162,-44,10),(-118,172,-47,5),(-126,179,-47,.22)],1,(-.9,-.7,-.17)','lock([(-43,148,-27,6),(-61,127,-33,11),(-83,142,-39,13),(-107,162,-44,10),(-118,172,-47,5),(-126,179,-47,.22)],1,(.28,-1,-.17)')
open(p,'w').write(s)
p='build.py';s=open(p).read().replace('337+6.8*cos(2*a-.43)','333.8+4.65*cos(2*a-1.05)-1.4*cos(4*a-.3)').replace("Hands=action('Hands')","Hands=action('Hands')\ngestures={}").replace(" key(f)\nif 'stress' in argv:",""" key(f)
 gestures[f]={b.name:b.rotation_quaternion.copy() for b in pb if groups[b.name].startswith('Fingers')}
# Stagger curl from the little finger toward the thumb. Release the thumb first.
for fa,fb in [(13,19),(31,37),(49,55)]:
 for n,q in gestures[fa].items():
  q2=gestures[fb][n]
  if q.rotation_difference(q2).angle<0.001:continue
  finger=n.split('.')[0][:-1]
  timing={'Little':.36,'Ring':.42,'Middle':.56,'Index':.64,'Thumb':.78}
  t=timing[finger]
  if fa==31:t=.25 if finger=='Thumb' else .64
  if fa==49:t=1-t
  pb[n].rotation_quaternion=q.slerp(q2,1-t)
  pb[n].keyframe_insert(data_path='rotation_quaternion',frame=fa+3,group=n)
if 'stress' in argv:""")
open(p,'w').write(s)
