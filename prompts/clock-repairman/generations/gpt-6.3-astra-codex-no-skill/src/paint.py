import cairo, math, re, json
from math import pi,sin,cos
S=2
size=2048
im=cairo.ImageSurface(cairo.FORMAT_RGB24,size*S,size*S)
c=cairo.Context(im)
c.scale(S,S)
c.set_line_join(cairo.LINE_JOIN_ROUND)
c.set_line_cap(cairo.LINE_CAP_ROUND)
def rgb(h):
 h=h.strip('#')
 return tuple(int(h[i:i+2],16)/255 for i in range(0,6,2))
def col(h,a=1):
 if type(h)==str:c.set_source_rgba(*rgb(h),a)
 else:c.set_source(h)
def grad(pts,*clrs):
 g=cairo.LinearGradient(*pts) if len(pts)==4 else cairo.RadialGradient(*pts)
 for i,v in enumerate(clrs):
  t,h=v if isinstance(v,tuple) else (i/(len(clrs)-1),v)
  if isinstance(h,str):g.add_color_stop_rgb(t,*rgb(h))
  else:g.add_color_stop_rgba(t,*rgb(h[0]),h[1])
 return g
def draw(f,s=None,w=1,alpha=1):
 if f:col(f,alpha);c.fill_preserve()
 if s:col(s,alpha);c.set_line_width(w);c.stroke()
 c.new_path()
def rect(x,y,w,h,f,s=None,l=1):
 c.rectangle(x,y,w,h);draw(f,s,l)
def ell(x,y,w,h,f,s=None,l=1):
 c.save();c.translate(x,y);c.scale(w,h);c.arc(0,0,1,0,2*pi);c.restore();draw(f,s,l)
def p(path,f=None,s=None,w=1,alpha=1):
 it=iter(re.findall(r'[MLCQZ]|[-.0-9]+',path));v=lambda:float(next(it))
 for t in it:
  if t=='M':c.move_to(v(),v())
  elif t=='L':c.line_to(v(),v())
  elif t=='C':c.curve_to(v(),v(),v(),v(),v(),v())
  elif t=='Q':
   x,y=c.get_current_point();a,b,d,e=v(),v(),v(),v()
   c.curve_to((x+2*a)/3,(y+2*b)/3,(d+2*a)/3,(e+2*b)/3,d,e)
  elif t=='Z':c.close_path()
  else:c.line_to(float(t),v())
 draw(f,s,w,alpha)
def line(path,s,w=1,a=1):p(path,None,s,w,a)
def fade(x,y,rx,ry,h,a):
 c.save();c.translate(x,y);c.scale(rx,ry);ell(0,0,1,1,grad((0,0,0,0,0,1),(0,(h,a)),(1,(h,0))));c.restore()
rect(0,0,size,size,'765749')
atlas={}
c.save()
def tile(k,x,y,w,h,fill,W=None,H=None):
 c.restore();c.save()
 atlas[k]=[x,y,w,h]
 W=W or w;H=H or h
 c.translate(x,y);c.rectangle(-5,-5,w+10,h+10);c.clip()
 c.scale(w/W,h/H);rect(-30,-30,W+60,H+60,fill)
skin='f7c9a6'
tile('face',8,8,712,800,grad((0,200,0,820),'e1a47d',(0.22,'f7c9a6'),(0.58,'facba9'),(0.87,'f6c6a0'),'ecb88e'),700,800)
ink='291c1c'
for rev in [False,True]:
 c.save()
 if rev:c.translate(696,0);c.scale(-1,1)
 fade(183,493,111,79,'ec8677',.24);fade(252,520,90,65,'ffe4bc',.42)
 fade(249,438,103,69,'b35e44',.29)
 p('M35 227 192 200 147 284 193 250 138 330 157 315 Q129 357 148 444 L103 432 131 560 89 518Z','ca926f')
 p('M147 273 185 272 172 308 212 263 264 281 251 269 329 298 316 280 350 306 350 184 207 165Z','cf9976')
 p('M91 463 Q135 577 186 632 Q240 698 310 770 L218 767 73 646Z','ce896a',alpha=.075)
 # soft orbital shadow
 p('M173 406 Q205 398 233 403 L308 415 328 438 320 453 301 455 306 461 274 478 290 459 216 449 186 437Z',grad((0,408,0,479),'996546','c88460','d99e76'))
 p('M173 408 Q212 393 309 416 L296 425 Q223 422 186 432Z','edba91')
 p('M191 439 Q230 435 274 440 Q294 444 301 458 Q282 463 239 462 Q202 461 191 439Z','fbf5ed')
 c.save()
 pth='M191 439 Q238 432 274 438 Q293 445 299 457 Q285 462 239 462 Q201 461 191 439Z'
 p(pth,'fcf9f0')
 c.move_to(190,437);c.line_to(276,435);c.line_to(300,458);c.line_to(286,461);c.line_to(211,461);c.close_path();c.clip()
 ell(248,440,17.9,17.7,grad((247,436,247,459),'3d4c59','8295a3','b6cbd4'),'20272d',2.6)
 ell(248,439,8,8.6,'212a34')
 p('M237 449 Q248 456 260 448 Q252 462 237 449Z','d6e2e3')
 p('M180 420 301 427 299 453 Q262 440 194 448Z','493339',alpha=.34)
 ell(253 if rev else 242,441,3.3,2.2,'fffef1')
 ell(240 if rev else 256,448.5,1.3,1.1,'f2f7fe')
 c.restore()
 p('M186 436 Q221 429 267 433 Q291 434 304 452 L285 442 296 443 Q246 433 202 442 203 449 213 455 L197 442Z','261819')
 p('M184 435 Q222 430 260 432 L276 434 259 427 290 433 282 433 Q299 440 304 448 L282 438 229 437Z','36201d')
 line('M202 446 Q212 464 259 461 L289 459','775242',1.8)
 line('M193 428 Q218 420 254 424','a3634c',1.7)
 p('M280 451 296 457 283 460 260 460 280 457Z','aa7259')
 p('M295 463 274 477 287 473 304 460Z','c68c68')
 p('M168 414 187 399 199 399 Q261 406 311 418 L322 437 280 433 208 412Z','985f40',alpha=.38)
 p('M164 410 181 398 196 400 189 396 Q236 399 309 412 L323 433 296 428 303 433 Q252 414 196 408Z',grad((0,398,0,433),'947c62','706048','5d4d3a'),ink,2.5)
 p('M190 398 228 399 293 411 242 406Z','b39b79')
 p('M315 411 327 432 322 429Z','865334')
 c.restore()
# Nose, lip edges and chin
fade(338,559,51,40,'e48664',.28)
p('M336 457 Q332 535 319 563 Q314 572 323 578 L344 594 336 563Z','cf8964')
p('M332 492 Q326 552 320 565 L335 563Z','efb391')
p('M337 455 Q341 478 338 563 Q347 580 345 598 L340 586 335 567Z','56372b')
p('M341 467 345 563 340 564Z','ffe2bc')
p('M323 576 Q331 575 338 585 332 583 323 576Z','412220')
p('M362 585 Q369 576 377 581 Q366 581 363 587Z','442721')
line('M323 438 Q334 447 336 454','955335',2.4)
fade(350,649,107,21,'e5a180',.4)
p('M275 645 Q344 646 409 640 Q379 651 330 652 Q275 654 275 645Z','ffe0be')
line('M271 642 C276 649 303 642 341 643 C375 642 435 644 439 631',ink,3.6)
ell(274,643,3.7,2.1,ink);ell(438,632,3,3.1,ink)
p('M325 673 Q348 670 376 673 Q355 692 325 673Z',grad((0,672,0,685),'995c41','e5a680'))
line('M334 673 L369 673','78442f',1.5)
tile('ear',736,8,156,224,skin,120,190)
p('M4 85 Q21 -6 79 14 Q118 31 105 84 L93 64 Q95 26 68 27 Q30 24 22 93 Q41 51 64 65 Q83 69 79 91 Q65 108 78 119 L62 125 Q24 129 18 145Z','b37150')
p('M27 102 Q72 60 86 99 Q89 125 54 131 L22 143Z','d48e69')
p('M25 111 C62 85 38 72 58 73 Q86 77 69 102 L50 122 30 129Z','90563d')
line('M15 89 Q32 3 74 20 Q98 30 98 66 M71 71 Q42 63 50 87 Q58 109 21 124 L17 144 47 132 Q82 127 92 100','633725',3)
p('M28 145 Q60 143 87 119 Q59 159 35 164Z','ffe1bf')
# locks
for j,(ca,cb,cc,cd) in enumerate([('edcfaa','f1dabc','d8bc9a','9b7b5f'),('d5b995','e4cba7','bd9e7d','85684a'),('f1d9b9','f7e2c8','dfc5a5','a68866')]):
 tile('lock'+str(j),908+168*j,8,152,456,grad((0,0,0,448),cd,(.17,cc),(.44,ca),(.8,cc),cd))
 rect(0,-4,38,480,cd);rect(118,-4,44,480,cd)
 p('M33 -4 63 -5 Q29 104 44 211 L40 183 Q55 359 68 470 L41 466Z',cd)
 p('M46 -7 114 -7 Q122 92 115 232 L109 190 Q114 275 86 467 L72 464 60 326 64 354 Q27 104 46 -7Z',grad((0,0,0,455),cc,(.27,ca),(.55,cb),(.85,ca),cc))
 p('M98 -7 Q131 176 86 439 Q117 183 98 -7Z',cc)
 p('M55 68 Q48 184 76 316 Q52 269 55 68Z',cb)
 p('M39 40 Q46 300 78 460 L56 400 Q37 258 39 40Z','685039',alpha=.9)
 p('M113 0 Q128 195 93 432 Q116 208 113 0Z','735840')
 p('M101 22 Q126 172 90 303 Q114 184 101 22Z','94704e',alpha=.7)
 p('M43 77 Q49 271 86 416 L60 362 73 387 Q50 288 43 77Z','997450',alpha=.6)
 p('M96 78 Q91 160 96 204 L90 187 Q92 128 96 78Z','fff2d6',alpha=.46)
 p('M59 142 L88 132 86 141 95 137 98 164 81 171 82 163 68 166 69 158 63 160Z','fff1d7',alpha=.35)
 p('M66 42 73 134 70 113Z',cb)
tile('lens',1412,8,232,232,grad((114,98,1,118,114,114),'494646','3a3b40','222329'))
ell(119,122,109,109,None,'1a1a20',5)
p('M28 98 Q44 22 141 29 L149 38 Q77 45 28 98Z','707580',alpha=.28)
ell(86,67,35,23,'a6a7ae')
ell(86,65,29,19,'bbbbbf')
ell(132,45,6,4,'d8d4c4')
p('M56 179 Q133 206 187 157 Q137 221 56 179Z','53555c')
tile('cap',736,250,156,212,grad((0,0,0,215),'ba9977',(.37,'a48464'),(.62,'836849'),'b59878'))
for i in range(11):
 x=i*15
 p(f'M{x} 108 l'.replace('l','')+f'{x+9} 187 {x+13} 201 {x+4} 184Z','715638',alpha=.35)
tile('band',1412,256,232,76,grad((0,0,0,76),'19151a',(.15,'443934'),(.7,'352d27'),(.88,'251e1b'),'100f11'))
line('M0 10 L232 10','77604a',1.5)
exec(open('clothpaint.py').read())
exec(open('legpaint.py').read())
exec(open('handpaint.py').read())
exec(open('palette.py').read())
