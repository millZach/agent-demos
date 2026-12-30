from kit import *
sides=[(1,'L'),(-1,'R')]
sand='eddac3';fold='a48f78';edge='8d7763';lite='fff1d6'
def legweight(side,x,y,z):
 return ramp([(305,'Hips'),(322,wt('Hips','Thigh.'+side,.15)),(351,wt('Hips','Thigh.'+side,.6)),(390,'Thigh.'+side),(458,'Thigh.'+side),(492,wt('Thigh.'+side,'Shin.'+side,.41)),(510,wt('Thigh.'+side,'Shin.'+side,.73)),(536,'Shin.'+side),(624,'Shin.'+side),(664,'Foot.'+side)],z)
def chinos():
 m=Mesh('08  •  Canvas trousers','Hips')
 n=16
 for s,side in sides:
  # dedicated dart and wrinkle map on each leg, from centre front out, around to inseam
  t=Tile('Canvas.'+side,352,624,sand,(0,281,160,641))
  t.grad([(0,'9b856e'),(.075,'dec7ae'),(.092,sand),(.55,sand),(.9,'eddbc5'),(1,'d2b691')])
  t.poly(fold,'0 349 5 348 22 339 11 345 0 353')
  t.poly('b09b83','0 357 21 354 4 362 20 387 0 368' if s==1 else '0 357 14 358 3 361 24 385 0 367')
  t.poly(fold,'0 375 17 444 6 417 0 400')
  t.poly('907960','0 362 4 366 0 371')
  t.poly(fold,'34 300 45 300 61 313 56 353 46 364 27 358 27 349')
  t.poly(fold,'28 463 45 475 38 480 29 480 25 476')
  t.poly('b19d87','120 352 106 359 93 365 100 367 120 367' if s==1 else '120 352 104 360 94 365 105 366 120 367')
  t.poly('aa9682','120 367 109 381 101 388 120 371' if s==1 else '120 367 104 382 120 370')
  t.poly('b7a38f','120 377 113 423 119 404 145 380 160 411 160 376' if s==1 else '120 377 112 409 119 391 145 380 160 398 160 376')
  t.line('896e55',.69,'0 287 .5 349 .7 362 0 376')
  if s==1:
   t.line('8a755f',.6,'6 303 6 346 5 351 .25 355')
   t.line(lite,.91,'5.3 308 5.3 346 4.7 350 0 353')
   t.poly(fold,'0 383 12 421 17 461 7 425')
  t.line('9c836c',.37,'120 304 120 364 120 382')
  t.line('91795f',.56,'60 330 60.6 431 60 501 61 535 60 573 60 630',True)
  t.line('ffead0',.46,'59.2 330 59.8 431 59 501 60 535 59.2 573 59 630',True)
  if s==-1:
   t.poly(fold,'124 458 102 490 94 502 87 533 96 523 112 493')
   t.poly(fold,'-1 467 3 480 19 509 21 540 14 531 7 511 -1 495')
   t.poly(fold,'-1 555 12 578 25 601 13 591 -1 577')
   t.slash(fold,'32 539 38 563 44 576 50 595',[0,9,11,0])
   t.poly(fold,'82 493 87 524 90 556 81 535')
   t.poly(fold,'116 555 96 581 90 596 102 584')
   t.slash(fold,'69 565 73 595 83 613',[0,10,0])
  else:
   t.poly(fold,'0 475 14 506 8 537 5 521 0 514')
   t.poly(fold,'31 489 32 539 26 566 23 546')
   t.slash(fold,'0 549 12 569 15 589',[0,12,5,0])
   t.slash(fold,'49 546 39 575 28 599 21 612',[0,10,12,0])
   t.poly(fold,'116 476 102 497 88 528 89 561 106 514')
   t.slash(fold,'108 563 91 586 84 609',[0,9,0])
   t.poly(fold,'60 454 77 485 79 503 68 489')
  t.poly(fold,'60 468 61 504 76 525 67 510')
  t.poly(fold,'52 510 62 535 42 500')
  t.slash(fold,'44 596 58 609 72 615',[0,14,0])
  t.poly(fold,'0 606 19 622 27 629 40 616 50 616 28 630 72 633 83 611 101 603 90 618 109 631 123 612 132 609 136 622 160 617 160 642 0 642')
  G=[];U=[]
  def w(x,y,z):
   return wt(legweight(side,x,y,z),'Hips',(1-smooth(.5,18,abs(x)))*(1-smooth(352,387,z)))
  # 12 around the outside of each leg, 4 more in gusset
  for j,(z,rx,ry,y) in enumerate([(284,48,39,-4),(294,51,41,-4),(302,54,42,-4),(312,56,42,-3),(325,61,43,-2),(340,64,43,-2),(353,67,42,-1),(363,69,41,-1),(372,70,40,-1)]):
   row=[]
   for i in range(13):
    a=pi*i/12;f=smooth(319,377,z)
    ax=lerp(rx*signpow(sin(a),.88),rx/2*(1+sin((i-3)*pi/8)),f)
    ay=lerp(-ry*signpow(cos(a),.88),-ry*cos((i-3)*pi/8),f)
    zz=z+max(0,-cos(a))*f*3
    if i in (0,12):ax=0
    if i in (0,12) and s<0:row.append(other[j][i])
    else:row.append(m.v((ax*s,ay+y,zz),w))
   G.append(row)
  m.grid(G,t,.91,flip=s<0,uv=lambda i,j:t.uv(i*10,m.V[G[j][i]][2]))
  if s==1:other=G
  bridge=[]
  if s==1:
   for i in range(3):bridge.append(m.v((0,7-8*i,376.8+2*sin((i+1)*pi/4)),'Hips'))
   saved=bridge
  else:bridge=saved
  G=[G[-1]+bridge]
  rows=[(384,36.7,-2,34,39),(403,40.6,-3,35,39),(444,48.75,-5,35,38),(466,53.5,-6,36.4,37),(484,57,-4,36,39),(500,61,-1,34,43),(516,65,3,30,39),(532,69,6,34,38),(548,73,8,37,40),(557,76,10,37,37),(577,81,13,30,31),(589,83,11,31,36),(600,86,9,34,40),(608,85,10,32,37),(618,85,11,26,27),(623,86,12,22,24),(630,87,12,20,20)]
  for z,x,y,rx,ry in rows:
   r=[]
   for i in range(n):
    a=(i-3)*pi/8;d=sin(a);e=-cos(a)
    k=smooth(403,570,z)
    dr=k*(1.55*sin(4*a+z*.083)+.81*sin(3*a+z*.11))
    zz=z+k*(2.2*cos(3*a+z*.064)-3.3*d*sin(z*.083))
    r.append(m.v(((x+(rx+dr)*d+2.05*max(0,-d)**3*smooth(384,423,z)*(1-smooth(448,502,z)))*s,y+(ry+dr)*e,zz),w))
   G.append(r)
  m.grid(G,t,.91,True,flip=s<0,uv=lambda i,j:t.uv(i*10,m.V[G[j][i%n]][2]),cap=(None,'8e745e'))
  # narrow ankle band
  band=Tile('gaiter'+side,228,64,sand)
  band.grad([(0,'a48c76'),(.3,sand),(.8,sand),(1,'ad957e')])
  for l in (13,41,45,98,132,149,191,196):
   band.slash('967c63',[(l,1),(l-2,24),(l,60)],[1,2,1])
   band.line('fce9d3',1,[(l+2,1),(l+1,30),(l+2,60)],True)
  loft(m,[(619,s*86,12,18,19),(624,s*88,12,19.5,21),(638,s*90,11,18,20),(642,s*90,11,16.7,19)],band,.56,14,b='Shin.'+side,cap=(None,'896749'))
  loft(m,[(636,s*90,11,13,14),(655,s*92,10,13.7,14)],'644732',.36,12,b=w)
