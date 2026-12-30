import cairo, math, re
from math import pi
SIZE=2048
surface=cairo.ImageSurface(cairo.FORMAT_RGB24,SIZE,SIZE)
ctx=cairo.Context(surface)
def rgb(c):
 if isinstance(c,tuple): return c
 return tuple(int(c[i:i+2],16)/255 for i in (0,2,4))
def source(c):
 if isinstance(c,str) or isinstance(c,tuple): ctx.set_source_rgb(*rgb(c))
 else:ctx.set_source(c)
def fill(c):
 source(c);ctx.fill()
def stroke(c,w):
 source(c);ctx.set_line_width(w);ctx.set_line_cap(cairo.LINE_CAP_ROUND);ctx.set_line_join(cairo.LINE_JOIN_ROUND);ctx.stroke()
def box(x,y,w,h,c):
 ctx.rectangle(x,y,w,h);fill(c)
def ellipse(x,y,w,h,c,outline=None,t=.7):
 ctx.save();ctx.translate(x,y);ctx.scale(w,h);ctx.arc(0,0,1,0,2*pi);ctx.restore()
 if outline:
  source(c);ctx.fill_preserve();stroke(outline,t)
 else:fill(c)
def grad(x,y,a,b,*stops):
 g=cairo.LinearGradient(x,y,a,b)
 for p,col in stops:
  if len(rgb(col))==4:g.add_color_stop_rgba(p,*rgb(col))
  else:g.add_color_stop_rgb(p,*rgb(col))
 return g
def patch(c,cmd,w=None):
 nums=iter(re.findall(r'[MLCQZ]|[-.\d]+',cmd));op='M'
 for a in nums:
  if a=='Z':ctx.close_path();continue
  if a in ('M','L','C','Q'):op=a;a=next(nums)
  x,y=float(a),float(next(nums))
  if op=='M':ctx.move_to(x,y);op='L'
  elif op=='L':ctx.line_to(x,y)
  elif op=='Q':
   u,v=ctx.get_current_point();xx,yy=float(next(nums)),float(next(nums))
   ctx.curve_to((2*x+u)/3,(2*y+v)/3,(2*x+xx)/3,(2*y+yy)/3,xx,yy)
  else:ctx.curve_to(x,y,*[float(next(nums)) for _ in range(4)])
 if w:stroke(c,w)
 else:fill(c)
def start(x,y,width,height,scale=1):
 ctx.save();ctx.rectangle(x,y,width,height);ctx.clip();ctx.translate(x,y);ctx.scale(scale,scale)
def end():ctx.restore()
box(0,0,SIZE,SIZE,'382735')
# angular face, close-up coordinates centred on bridge of nose
skin='ffc49e'; line='421e20'
start(0,0,768,1024,3)
ctx.translate(128,-95)
box(-128,95,256,342,grad(0,153,0,413,(0,'cf7758'),(.14,'f8ac82'),(.33,'ffc59b'),(.5,'ffbf97'),(.76,'ffc69f'),(.94,'ffbf98'),(1,'c57351')))
def mirror_draw(fn):
 for side in (1,-1):
  ctx.save();ctx.scale(side,1);fn();ctx.restore()
def face():
 # Fringe shadows and temples
 patch('ce7859','M-1 165 L12 176 19 190 26 189 63 219 94 249 125 234 125 101 -1 101Z')
 patch('ef9d76','M89 268 L86 318 75 351 34 394 66 377 96 353 116 275 89 214Z')
 patch('7b3829','M94 324 L79 349 26 397 34 400 90 353Z')
 patch('e7976b','M9 240 Q25 213 63 219 L85 234 76 246 Q67 230 9 240')
 patch('a35039','M10 241 Q35 214 75 227 L81 243 Q67 234 12 246')
 patch('a7583d','M12 251 Q29 240 66 241 L74 245 66 255 24 255')
 # porcelain whites
 patch('fff5e2','M15 249 Q33 242 71 244 L60 254 Q46 257 25 254Z')
 patch('bba49a','M15 249 Q38 239 71 244 L66 248 Q56 246 21 251')
 ctx.save()
 patch0='M15 249 Q33 242 71 244 L60 254 Q46 257 25 254Z'
 ctx.move_to(15,249);ctx.curve_to(32,242,61,243,69,244);ctx.line_to(60,254);ctx.curve_to(47,256,36,256,25,254);ctx.clip()
 ellipse(48,246,10.5,10.8,grad(48,241,48,256,(0,'27141a'),(.45,'763311'),(.79,'e88921'),(1,'ffb741')),'241219',2)
 ellipse(48,246,5,6.5,'24151c')
 patch('ffca66','M40.2 248 Q43 254 48.5 254 Q43 255 41 253Z')
 ellipse(53,245.9,2.45,1.65,'fff9df');ellipse(44,252,1.1,.7,'ffe398')
 ctx.restore()
 patch('361f23','M16 249 C29 240 60 239 73 242 L81 240 73 246 Q46 243 16 251Z')
 patch('130f16','M13 251 Q29 238 70 242 L76 241 71 246 Q48 243 26 249Z')
 patch('402321','M56 255 Q64 252 69 245 L74 245 63 254Z')
 patch('6d3322','M24 253 Q34 254.8 44 256 Q33 256 24 253Z')
 patch('994c38','M18 254 L30 261 13 254')
 patch('6c342a','M20 241 Q44 229 67 235 Q49 229 20 241')
 patch('381e21','M11 241 L9 233 Q53 217 76 219 L85 235 Q72 228 59 231 L14 243Z')
 patch('1f1721','M11 234 Q37 228 64 220 L76 222 82 232 Q69 227 58 230 L14 241Z')
 patch('4b3341','M17 234 L63 221 52 226 26 234Z')
 patch('bb6044','M7 223 L9 243 5 241')
 # lower lip and smile
 patch('ce805f','M0 337 Q20 339 34 336 L35 338 Q17 340 0 340')
 patch('5c3027','M-.2 338 Q10 336.6 23 337.4 Q35 338 37 335 L38 337 Q30 340 17 339 L-.2 339.7Z')
 patch('351a1b','M25 338 Q37 337 36 334 Q39 334 39 337 L34 338.2Z')
mirror_draw(face)
patch('b86f54','M-16 351 Q0 353 16 351 L7 357 Q0 361 -9 357Z')
patch('ffdfb8','M-9 349 Q-2 347 9 349 L-4 350')
patch('f2a57e','M4 263 L5 304 Q15 304 14 310 L2 320 -12 311 Q-10 304 -3 307 L2 306Z')
patch('bb6e50','M-12 311 Q-11 304 2 309 Q10 301 13 308 L12 311 2 320Z')
patch('64312a','M-11 310 Q-8 307 -4 312 L-10 311Z M6 310 Q8 306 11 309 L7 311Z')
patch('8a4234','M2 284 Q4 304 2 314Z')
patch('fff1d2','M-3 292 Q-4 302 -1 303 L-2 295Z')
end()
# ear, local coordinates (u=0 inner edge, 1 outer)
start(768,0,240,384,4)
box(0,0,60,96,grad(20,0,20,96,(0,'c27054'),(.42,'ffbd90'),(.8,'ffc399'),(1,'e1886a')))
patch('a25239','M9 60 Q24 5 43 11 C64 24 41 74 20 82 L7 67')
patch('6c3023','M9 58 Q30 1 44 14 Q55 24 46 46 Q50 22 42 18 Q30 14 17 56')
patch('ffc89f','M15 68 Q35 57 26 36 L34 23 Q43 23 43 43 L36 33 32 38 38 50 Q34 64 16 69')
patch('813825','M16 69 L31 58 36 48 34 60')
patch('ffc49e','M5 72 Q21 58 22 50 L26 55 19 66 11 78')
patch('502027','M8 67 Q22 60 21 48 Q26 59 8 67')
end()
# hair lock strips, lit ridges, split reflected streaks
for j in range(4):
 x=1024+j*244
 start(x,0,240,640)
 cols=[['251622','422434','674052','75465a','593347','311d2c','1d1321'],
 ['1c131e','372031','503244','5d3647','48293b','2d1928','1a121b'],
 ['1a121c','261827','402434','49293d','3b2234','241722','18121c'],
 ['1d131e','3c2232','583345','744358','563345','351c2a','251726']][j]
 box(0,0,240,640,grad(0,0,240,0,*zip([0,.07,.27,.42,.65,.9,1],cols)))
 patch(['462a3a','392333','2d1a2a','412335'][j],'M12 15 C33 199 0 356 102 640 L-2 641 -2 0Z')
 patch(['311a2c','291826','251625','311b2b'][j],'M141 640 Q231 462 202 171 L224 234 230 67 240 141 240 640Z')
 patch(['91556b','734355','60394e','93516a'][j],'M49 286 Q78 216 94 105 L104 206 123 158 116 242 157 180 118 331 121 264 75 345 81 260Z')
 patch(['aa6379','80485f','633a4e','ab6178'][j],'M58 272 L90 172 68 268Z M164 217 L140 280 138 267Z')
 patch('211423','M11 13 Q9 462 57 571 L6 632 0 632 0 0Z M231 0 Q221 376 156 577 L235 631 240 0Z')
 end()
# named swatches
swatches={}
def flat(c):
 if c not in swatches:
  k=len(swatches);x,y=768+(k%10)*24,408+(k//10)*24
  assert y<985
  box(x,y,24,24,c)
  swatches[c]=(x+12,y+12)
 return swatches[c]
# flight jacket panel from centre front to spine
start(0,1024,740,580,3.5)
ctx.translate(5,-108)
orange='df6d32'; seam='77341f'
box(-5,108,214,172,grad(0,0,200,0,(0,'cf5422'),(.16,'e47034'),(.26,'df672b'),(.38,'cd5421'),(.46,'9f3d1c'),(.62,'cb5424'),(.72,'de662d'),(1,'de6c31')))
patch('b8461b','M0 108 L26 114 19 155 9 136 10 226 9 272 -5 272 -5 107')
# radial pull lines and tucked fabric
patch('8e371b','M47 159 L82 175 73 207 64 202 61 234 53 208 62 177Z')
patch('fab15f','M37 156 L51 130 38 163')
patch('a6431f','M32 157 L44 126 39 153Z')
patch('782713','M15 112 L23 148 20 139Z')
patch('b5481c','M14 145 L14 110 26 115 15 121')
patch('8e3419','M64 192 L56 237 42 209 49 231 61 242 74 211')
patch('f0833c','M36 204 L48 229 42 213')
patch('a13e1b','M112 155 L140 189 135 178 141 218 149 208 143 242 136 249 122 202')
patch('a7411d','M164 253 L183 213 177 248 172 256Z')
patch('c45320','M195 154 L199 200 201 139')
# stitched panels
for x in [29,155]:
 patch('ae421a',f'M{x} 164 L{x+3} 164 {x+3} 267 {x} 267')
 patch('813218',f'M{x} 164 L{x} 268',.72)
 patch('ec7935',f'M{x+3} 164 L{x+3} 266',1.1)
patch('ff964b','M2 161 Q42 159 85 168 L96 169 110 169 Q154 159 203 159',2.8)
patch('873119','M2 161 Q42 159 85 168 L96 169 110 169 Q154 159 203 159',.9)
patch('762b14','M2 164 Q42 162 85 171 L96 172 110 172 Q154 162 203 162',1.12)
patch('ff873e','M2 165 Q42 163 85 172 L96 173 110 173 Q154 163 203 163',.8)
box(-5,252,218,18,grad(0,252,0,269,(0,'bf4b1c'),(.16,'ed7734'),(.9,'cb5623'),(1,'843118')))
patch('9b3616','M0 253 L199 253',.6)
patch('803219','M-2 266 L205 266',.9)
end()
# windblown sleeve from front seam around arm
start(748,1024,480,568,3)
ctx.translate(4,4)
box(-4,-4,160,190,grad(0,0,152,0,(0,'e67132'),(.23,'e37133'),(.45,'dc6126'),(.58,'c45423'),(.74,'90351a'),(.89,'cd5422'),(1,'e67132')))
patch('f07f37','M0 20 Q30 33 56 32 L44 34 25 32')
patch('ad451d','M25 101 L37 81 43 67 34 92')
patch('8c361a','M43 125 Q40 112 23 107 L0 88 7 103 16 112 -2 102 -3 123 10 137 41 141 66 127 49 132')
patch('f08644','M9 108 L21 113 34 119 20 117Z')
patch('a23d18','M49 53 L50 86 60 73 50 78Z')
patch('9c3617','M53 113 L61 78 73 45 79 52 69 94 76 82 70 116')
patch('732514','M74 139 L85 80 91 95 105 72 103 98 131 48 124 90 145 81 125 103 139 101 132 110 115 112 92 134')
patch('a73e1f','M111 118 L145 100 154 93 156 109 131 121 146 124 135 133 114 143Z')
patch('f58d47','M133 86 L150 40 141 83')
patch('a73d1b','M149 44 L155 57 156 90Z M-5 36 L12 84 -4 73')
box(-4,140,160,43,grad(0,140,0,182,(0,'8e321b'),(.08,'ad461e'),(.17,'f99349'),(.26,'ffa955'),(.47,'fb964d'),(.74,'ef7b35'),(.88,'e77332'),(.95,'b64d25'),(1,'742817')))
patch('ad491f','M65 172 Q96 163 83 143 Q106 156 98 174')
patch('a83e19','M-2 172 L153 172',1.2)
patch('ffbc71','M-2 151 L153 151',.76)
end()
# throat
start(1236,1024,356,342,4)
ctx.translate(44,-67)
box(-44,67,90,90,'ffc39b')
patch('b66246','M-25 74 L-18 96 -7 109 -1 116 2 116 17 96 28 68Z')
patch('7f3e2f','M-21 79 L-5 107 4 108 24 80')
def throat():
 patch('b56548','M2 132 L14 99 5 128 18 126 7 129 3 133Z')
 patch('c5704b','M14 106 L17 122 27 126 16 131 12 125 14 117 14 125 17 127')
 patch('ffdfb4','M4 133 L9 129 15 129')
mirror_draw(throat)
end()
# undershirt
start(1600,1024,440,410,2.3)
ctx.translate(95,-120)
box(-95,120,192,180,grad(-72,0,72,0,(0,'241c26'),(.5,'433b43'),(1,'251e28')))
patch('251d28','M-24 125 Q0 144 24 125 L21 137 Q0 155 -22 138Z')
patch('211c26','M-44 135 L-25 194 -20 215 -17 170 -6 209 -17 192 -24 262 -4 246 31 221 11 246 -15 264 29 257 -9 274 -41 265Z')
patch('25202a','M33 152 L15 201 22 239 20 262 45 244Z M-1 180 L14 217 0 192')
patch('1c1820','M-42 267 L-20 279 -5 274 -10 281 29 276 18 289 -18 294 -36 287Z')
end()
# cargo trousers, half seat and one full leg
start(0,1610,580,432,1.12)
ctx.translate(7,-273)
box(-7,273,520,389,grad(0,0,500,0,(0,'ecd8bf'),(.15,'f2dfc7'),(.34,'ecd8bf'),(.48,'f0dcc3'),(.62,'ecd8be'),(.72,'e2ccb1'),(.82,'c2a387'),(.87,'bea182'),(1,'ecd8bf')))
patch('b69e82','M1 348 L41 338 17 348 1 349')
patch('b39779','M-6 369 L16 360 1 361 0 358 34 355 8 361 43 383 6 368')
patch('b49a7f','M1 356 L11 379 38 443 27 424 -6 390')
patch('f8e7cd','M34 403 L54 458 25 411')
patch('a98e75','M-2 467 L44 512 66 544 41 524 -2 493')
patch('aa9076','M141 456 L96 525 120 499 108 559 130 526 153 498')
patch('b1987d','M28 546 L88 575 106 590 67 582 16 559')
patch('a3886b','M148 529 L114 564 151 545 189 521 200 487 170 503')
patch('a4896c','M134 584 L79 613 92 590 161 545')
patch('fbead3','M16 589 L47 601 86 586 52 608Z')
patch('ae9178','M169 442 L197 489 193 459 176 422')
patch('aa8f73','M214 528 L237 501 249 548 292 506 333 479 269 548 227 568Z')
patch('b59a7f','M215 573 L248 567 291 593 282 565 327 582 306 600 252 606Z')
patch('ba9f80','M236 436 L274 508 244 475 254 493 221 461')
patch('b59c81','M354 346 L314 355 270 355 314 360 354 357')
patch('c4aa8d','M349 356 L310 369 331 366 299 396 336 374 345 398 357 379')
patch('b29579','M321 402 L353 470 335 445')
patch('947961','M350 286 L350 363 M174 306 L175 531 169 593 176 624',1.1)
patch('ffebd1','M172 322 L173 490 166 590 172 628',1.4)
patch('98785d','M0 294 L0 366',1.5)
patch('a58a6b','M11 294 L12 342 Q12 351 1 351',1)
patch('fff0d6','M10 294 L10 341 Q10 349 2 350',1.2)
patch('977c61','M0 625 L24 606 46 621 102 599 88 621 164 611 175 625 201 610 234 619 326 607 357 623 420 610 505 624 508 643 0 643Z')
box(-7,625,518,30,grad(0,625,0,647,(0,'aa8c70'),(.11,'d9bc99'),(.2,'f4dfbe'),(.75,'ead6bb'),(.9,'ccad91'),(1,'967a61')))
for i in range(0,510,46):
 patch('c4a886',f'M{i} 625 L{i+7} 645 {i+5} 626Z')
 patch('ffebd1',f'M{i+9} 625 L{i+8} 641 {i+16} 630Z')
end()
# boot quarters and lace shield
start(596,1610,398,430,2)
ctx.translate(4,-580)
box(-5,580,203,220,grad(0,0,190,0,(0,'13252a'),(.14,'32454a'),(.23,'253a3e'),(.5,'1c3034'),(.74,'30444a'),(1,'13252a')))
patch('18282b','M17 653 L62 684 22 673 47 692 16 691 59 696 63 707 22 700Z')
patch('141f23','M73 697 L94 673 111 688 97 687 119 699')
patch('41565a','M111 659 L149 663 132 678 139 666Z')
patch('16262b','M10 657 L21 691 24 749 9 749 M180 648 L167 694 162 749 172 750Z')
patch('111c20','M13 649 Q25 709 39 741 M177 649 Q165 709 151 741',1.45)
patch('4b5a5b','M15 649 Q27 709 42 741 M175 649 Q163 709 148 741',1.05)
patch('111c22','M46 739 Q59 693 95 700 Q132 693 142 740',2.1)
patch('415154','M48 739 Q59 696 95 702 Q132 696 140 740',1.5)
patch('0f2023','M95 638 L95 702',1.5)
end()
# flax kite line wound around the drum
start(1016,660,612,342)
import random
rng=random.Random(179)
box(0,0,612,342,grad(0,0,0,340,(0,'684331'),(.12,'d3b693'),(.38,'f5e8cf'),(.84,'f4dec2'),(1,'6a4230')))
for i in range(49):
 y=i*7+rng.random()*3
 dy=rng.choice([-20,-10,8,12,0,0])
 x=rng.randint(-260,520)
 patch(rng.choice(['dcc2a5','f9ead3','fae5c9','e9d2b5','d3b79d']),f'M-10 {y} L{x} {y+dy} 614 {y}',rng.random()*5+1)
 patch(rng.choice(['b59879','c9aa88','b09377']),f'M-10 {y+3} L{x} {y+dy+3} 617 {y+3}',.93)
for k in range(15):
 x=rng.randint(-65,555);y=rng.randint(42,288)
 patch('fff2d9',f'M{x} {y} l'.replace('l','L')+f'{x+95} {y+5} {x+42} {y+4}Z')
end()
start(1640,660,384,340)
box(0,0,384,340,grad(0,0,144,340,(0,'9f6747'),(.46,'865133'),(1,'713d28')))
for y in range(0,400,14):
 x=rng.randint(-156,276)
 patch('77402b',f'M{x} {y} q'.replace('q','Q')+f'{x+64} {y-20} {x+215} {y-47} Q{x+99} {y-36} {x} {y}')
ellipse(192,170,146,146,(.46,.246,.154),'603322',3)
ellipse(192,170,141,141,grad(192,0,208,340,(0,'955f40'),(1,'753f2a')))
for y in range(68,300,28):
 x=rng.randint(84,191)
 patch('78422c',f'M{x} {y} L{x+95} {y-19} {x+68} {y-11}Z')
end()
# Uncovered arms and hand details
start(1012,1610,288,422,2.75)
ctx.translate(2,110)
box(-3,-111,108,220,grad(0,0,100,0,(0,'d78668'),(.11,'f6ad88'),(.26,'ffc59d'),(.45,'ffc099'),(.54,'ec966f'),(.72,'ffc39e'),(.9,'fab58c'),(1,'d78668')))
box(-2,-18,105,26,grad(0,-18,0,0,(0,(1,.75,.58,0)),(1,(1,.75,.58,1))))
patch('ca795e','M0 -107 L50 -110 56 -86 42 -78 23 -80 15 -75 7 -82 -2 -82 M50 -109 L101 -110 103 -83 80 -79 66 -83 56 -78Z')
patch('ffd4aa','M19 -82 L15 -61 27 -34 21 -55 25 -75Z M70 -80 L80 -72 86 -34 80 -57 70 -64')
patch('e1926e','M44 -81 Q32 -46 41 -8 L37 -22 36 -45 M61 -62 L56 -21 58 -6 56 -14 56 -42')
patch('e69574','M5 -77 L17 -41 14 -57 M18 -28 L18 -10 14 -3 16 -12 M22 -23 L24 -10 22 -5 M66 -51 L77 -70 71 -48 M81 -55 L87 -23 89 -6 84 -22')
patch('d88c70','M9 -6 Q21 -2 39 -7 Q32 -3 15 -4 M19 -2 L29 -2 28 -1 22 -1')
end()
# palmar / dorsal islands; dimension 44 x 56
for dorsal in [0,1]:
 start(1312,1460+dorsal*290,380,280,5)
 ctx.translate(38,6)
 box(-38,-6,77,57,grad(0,-5,0,48,(0,'ffbc94'),(.23,'ffc9a1'),(.66,'ffc299'),(.93,'ffb78e'),(1,'dd8a6d')))
 if dorsal:
  for i in range(4):
   x=-12.9+i*8.5
   patch('f2a77f',f'M{x-2} 39 L{x*.43} 7 {x+1.2} 29 {x} 24 {x} 38')
   patch('ffd3a9',f'M{x+2} 37 L{x*.45} 8 {x+2.5} 31')
   patch('e78f72',f'M{x-2.7} 39 Q{x} 37 {x+2.4} 39 L{x} 37Z')
   patch('ffdeaf',f'M{x-2} 40 Q{x-.2} 37 {x+2} 40 L{x} 39Z')
  patch('ea9875','M-9 5 L-12 14 -12 20 M9 1 L8 8 6 18 M11 10 L8 32 12 20 M17 30 L13 24 10 11 14 14Z')
 else:
  patch('ec9c77','M-13 11 Q-13 22 -15 35 L-11 32 -7 36 -1 33 -7 29 -10 21Z')
  patch('eea27f','M15 9 Q3 5 -3 23 L-4 28 0 22 Q3 28 13 27 L22 31 25 11Z')
  patch('ce795b','M14 9 Q4 5 -2 19 Q-4 24 -4 28 Q-2 13 7 10Z')
  patch('ffd7ae','M2 17 L5 13 9 12 5 14Z M-13 14 L-9 19 -8 26 -11 21 M-1 31 L5 30 -7 29')
  patch('cc795b','M-14 26 Q-7 30 1 27 Q8 25 15 30 Q9 26 4 26 L10 24 Q5 24 -1 27 Q-7 29 -14 26')
  patch('d37a5b','M-14 32 Q-6 29 5 32 Q-6 30 -14 33 M-8 21 L-6 28 -7 22 M5 29 L4 33 7 30')
  patch('e3946e','M-12 34 Q-4 35 2 34 L16 33 15 38 6 35 -1 39 -6 36 -12 38Z')
  patch('c87c5e','M-8 1 Q-3 -.8 8 1 Q0 1 -8 1')
  for i in range(4):
   x=-12.9+i*8.5
   patch('d17a60',f'M{x-3} 38 Q{x} 39 {x+3} 37 Q{x+1} 40 {x-3} 38')
 end()
# cylinder from the radial edge, palm at x=20, nail at x=60 
start(1702,1456,340,580,4)
ctx.translate(2,4)
box(-2,-4,86,145,grad(0,0,80,0,(0,'d78365'),(.11,'f6ad86'),(.25,'ffc59c'),(.38,'ffbc93'),(.5,'e88f70'),(.61,'f9b08b'),(.75,'ffc69f'),(.88,'ffbc94'),(1,'d78365')))
for y in [8,60,94]:
 patch('efa07a',f'M6 {y-4} Q21 {y+1} 34 {y-4} L28 {y+4} 23 {y+2} 18 {y+5} 11 {y}Z')
 patch('ce805e',f'M10 {y-1} Q17 {y+1} 29 {y-2} Q20 {y+2} 10 {y-1}')
 patch('cc775d',f'M19 {y+3} L30 {y} 27 {y+2}Z')
 patch('e69676',f'M52 {y-3} Q59 {y-6} 69 {y-2} L63 {y-3} M53 {y+3} Q61 {y} 67 {y+4} Q58 {y+2} 53 {y+3}')
 patch('ffd3aa',f'M54 {y} L61 {y-2} 66 {y+1} 62 {y}Z')
patch('ffcea5','M10 112 Q18 100 30 108 Q32 127 20 132 Q10 125 10 112')
patch('c26957','M50 109 Q53 101 60 102 Q69 102 70 110 L69 124 Q61 128 51 124Z')
patch('ffbcab','M51 110 Q52 103 60 103 Q68 103 69 110 L68 124 53 124Z')
patch('ffd3b9','M51 113 Q58 102 68 108 Q57 100 51 109Z')
patch('fff1d1','M52 121 Q60 123 68 121 L68 124 Q60 126 52 124Z M53 113 L55 110 54 118Z')
end()
