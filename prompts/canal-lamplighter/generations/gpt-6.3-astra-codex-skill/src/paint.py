import cairo as c, math as m, re,io,json
from PIL import Image
S=2048
atlas=Image.new("RGB",(S,S),"#302335")
boxes={}
tiles=[]
def rgb(x):
 if isinstance(x,str):return tuple(int(x.lstrip('#')[i:i+2],16)/255 for i in (0,2,4))
 return x
def col(x,alpha=1):
 if isinstance(x,str): ctx.set_source_rgba(*rgb(x),alpha)
 else:ctx.set_source(x)
def grad(x,y,u,v,*colors,r=0):
 g=c.RadialGradient(x,y,0,x,y,r) if r else c.LinearGradient(x,y,u,v)
 for i,k in enumerate(colors):
  t,a=k if type(k)==tuple else (i/(len(colors)-1),k)
  g.add_color_stop_rgb(t,*rgb(a))
 return g
def rect(x,y,w,h,color):
 col(color);ctx.rectangle(x,y,w,h);ctx.fill()
def p(d,color,w=0,a=1):
 ctx.new_path()
 it=iter(re.findall(r'[MmLlHVCQZ]|-?(?:\d*\.)?\d+',d))
 cmd=''
 for k in it:
  if k=='Z':ctx.close_path();continue
  if k.isalpha():cmd=k;k=next(it)
  x=float(k); N=lambda:float(next(it))
  if cmd=='M':ctx.move_to(x,N());cmd='L'
  elif cmd=='L':ctx.line_to(x,N())
  elif cmd=='C':ctx.curve_to(x,N(),N(),N(),N(),N())
  elif cmd=='Q':
   y,u,v=N(),N(),N(); a0,b0=ctx.get_current_point();ctx.curve_to((a0+2*x)/3,(b0+2*y)/3,(u+2*x)/3,(v+2*y)/3,u,v)
  elif cmd=='H':ctx.line_to(x,ctx.get_current_point()[1])
  elif cmd=='V':ctx.line_to(ctx.get_current_point()[0],x)
 col(color,a)
 if w:
  ctx.set_line_width(w);ctx.stroke()
 else:ctx.fill()
def oval(x,y,w,h,color,a=1):
 ctx.save();ctx.translate(x,y);ctx.scale(w,h);ctx.arc(0,0,1,0,m.tau);ctx.restore();col(color,a);ctx.fill()
def tile(k,w,h,bg='ffffff',domain=(0,0,1000,1000)):
 global ctx,surf,key
 flush()
 key=k;surf=c.ImageSurface(c.FORMAT_RGB24,w,h);ctx=c.Context(surf);ctx.set_line_join(c.LINE_JOIN_ROUND);ctx.set_line_cap(c.LINE_CAP_ROUND)
 x,y,tw,th=domain;ctx.scale(w/tw,h/th);ctx.translate(-x,-y);col(bg);ctx.paint()
def flush():
 if 'surf' in globals():
  b=io.BytesIO();surf.write_to_png(b);b.seek(0);tiles.append((key,Image.open(b).convert("RGB")))
def pack():
 flush()
 for name in ['palm','arm']:tiles.append((name,Image.open('art/'+name+'.png').convert("RGB")))
 # pack largest shapes first, with dilation
 spans=[0]*S;pad=5
 finaltiles=[]
 for k,a in tiles:
  factor={'palette':.48,'palm':.84,'arm':.63,'iris':.72,'coat':.75,'complexion':.72,'white':.74}.get(k,.60)
  finaltiles.append((k,a.resize((round(a.width*factor),round(a.height*factor)),Image.Resampling.LANCZOS)))
 for name,a in sorted(finaltiles,key=lambda v:-max(v[1].size)):
  w,h=a.size;pw=w+2*pad;ph=h+2*pad
  y,x=min((max(spans[i:i+pw]),i) for i in range(S+1-pw) if not i or spans[i]!=spans[i-1] or i+pw==S or spans[i+pw]!=spans[i+pw-1])
  assert y+ph<=S,(name,x,y,ph)
  spans[x:x+pw]=[y+ph]*pw
  x+=pad;y+=pad;boxes[name]=(x,y,w,h);atlas.paste(a,(x,y))
  for i in range(pad):
   atlas.paste(a.crop((0,0,1,h)),(x-i-1,y));atlas.paste(a.crop((w-1,0,w,h)),(x+w+i,y))
  for i in range(pad):
   atlas.paste(atlas.crop((x-pad,y,x+w+pad,y+1)),(x-pad,y-i-1));atlas.paste(atlas.crop((x-pad,y+h-1,x+w+pad,y+h)),(x-pad,y+h+i))
 atlas.save("art/Evenfall.png");json.dump(boxes,open('art/layout.json','w'));print('fill',sum(spans)/S**2, 'bottom',max(spans))
palette='211a21 391f20 462323 5a2c25 823e32 b65a43 c86a50 813c30 ffaa76 fa9468 242236 161622 393b59 292b45 464969 494250 352d38 5b4140 4b3029 845648 633f33 402a25 986350 a9755d 965337 a24841 c35f52 d97459 783631 5d2427 e59e51 f9c766 85542b ac763b ffe296 fffac6 ffd4bb e69070 b96852 ffeecf 331c19 221210 34201d 2d2433 201921 f6bc9d fffaf3 291211 331e19 f8b885 af6959 331b19 12111e 20151a 75443b ee885e 50302c d48a5d 69352a 292336 483331 3c2020 d69c61 5c4038'.split()
tile('palette',512,512)
for i,a in enumerate(palette):rect(i%8*125,i//8*125,125,125,a)
json.dump(palette,open('art/palette.json','w'))
# head. u runs from -pi to pi. y in sheet coordinates
tile('complexion',1024,576,'ffd4bb',(-180,40,360,102))
rect(-180,40,360,102,grad(0,74,0,141,'f3a389','ffd6bd',(0.63,'ffd2b9'),'ffd9be'))
for s in [-1,1]:
 ctx.save();ctx.scale(s,1)
 for r in [20]:
  ctx.save();ctx.translate(32,108);ctx.scale(1,.45)
  oval(0,0,r,r,grad(0,0,0,0,'fdb99d','ffd3ba',r=r),.39);ctx.restore()
 p('M 0 55 L 0 66 Q 20 60 34 73 Q 42 80 57 85 L 66 94 Q 67 108 63 111 Q 78 111 81 102 L 97 93 L 115 140 L 181 138 181 35 0 35Z','df8c70',0,.85)
 
 
 ctx.restore()
p('M -2.1 111 L -.1 108.6 1.0 114.5 -1 113.8Z','ed9e81')
p('M .1 109 L 1.35 111.4 .55 112Z','fff2d8')
p('M -1 112 L -.15 111.3 .18 114.3 -.65 114Z','955548')
p('M -4 127 Q 0 127.4 4 127 Q .8 129.7 -4 127','e69376')
tile('neck',320,192,'ffd4bb')
p('M 0 0 H 1000 V 850 Q 744 250 629 506 Q 515 802 500 795 Q 477 802 379 505 Q 256 250 0 850 Z',grad(0,290,0,805,'b65d51','e69778'))
tile('ear',160,224,'ffd3b8')
p('M 190 320 Q 407 -10 720 158 Q 980 395 562 723 L 334 828 Q 535 552 190 320',grad(250,343,650,750,'a65543','f0a582'))
p('M 253 310 Q 617 12 721 356 Q 668 281 643 274 Q 574 237 442 327 Q 739 406 578 672 Q 609 440 253 310','ffcca9')
p('M 324 360 Q 685 487 478 679 Q 528 490 324 360','904440')
# eye. aperture is cut with geometry
tile('white',224,168)
rect(0,0,1000,1000,grad(500,10,500,840,'9c8280',(.22,'beaca9'),(.27,'ede5df'),(.55,'fffdfa'),'fffefa'))
p('M 0 0 H 1000 V 420 Q 492 160 0 402Z','78666a',0,.33)
tile('iris',320,368,'2b211c')
oval(500,490,463,472,grad(500,55,500,958,'18191a',(.24,'282717'),(.51,'50522a'),(.73,'898737'),'eed974'))
p('M 91 558 Q 266 435 478 461 Q 775 438 900 616 Q 818 889 527 936 Q 202 910 91 558',grad(500,475,500,929,'595621','aaa039','d4d572'))
p('M 290 788 Q 411 672 687 758 Q 725 836 625 867 Q 362 934 290 788','f9eb83',0,.38)
oval(491,506,195,237,'252417')
oval(490,498,160,209,grad(500,300,500,698,'100f0d','363114'))
p('M 155 644 Q 210 713 235 732 L 179 709Z M 732 780 L 866 643 835 731Z','fff3a3')
oval(201,302,116,99,'fffefa')
oval(238,272,37,36,'ffffff')
oval(817,645,58,47,'fffbd2')
oval(885,691,21,15,'fffbd3')
oval(715,242,26,21,'f6df96',.71)
tile('lips',224,112,'58232a')
p('M 100 900 Q 410 450 900 890 L 1000 1000 H 0Z','e58279')
p('M 0 0 H 1000 Q 500 432 0 0','fff1d9')
# directional satin locks
def locktex(k,b,t,light,y=370,mirror=False,low='793629'):
 tile(k,240,480)
 if mirror:ctx.translate(1000,0);ctx.scale(-1,1)
 rect(0,0,1000,1000,grad(0,0,0,1000,t,b,(.63,b),t))
 p('M0 0 H 395 Q 236 267 349 570 Q 413 814 490 1030 L 0 1030 Z M 665 0 Q 744 203 648 381 Q 573 497 682 788 Q 759 953 591 1010 H 1000 V 0 Z',grad(0,70,0,910,low,t,low))
 p('M 600 887 Q 834 657 628 314 Q 723 659 600 887 M 421 1000 Q 246 691 356 333 Q 304 660 421 1000','602920',0,.74)
 p('M 330 34 Q 244 253 380 567 Q 291 227 330 34 M 572 89 Q 732 311 569 663 Q 690 321 572 89 M 424 732 Q 493 887 536 899 Q 493 869 424 732','632d26',0,.61)
 p('M 403 126 Q 346 218 382 448 Q 350 201 403 126 M 520 869 Q 608 812 573 700 Q 620 814 520 869 M 421 798 Q 472 912 519 989 Q 459 929 421 798','4e2325',0,.53)
 p('M 503 28 Q 671 126 614 277 Q 614 149 503 28 M 408 587 Q 422 649 509 746 Q 446 636 408 587 M 721 383 Q 652 605 781 740 Q 702 542 721 383',light,0,.39)
 if y:
  ctx.save();ctx.translate(0,y);ctx.scale(1,1.29)
  p('M 327 3 L 351 -31 L 361 6 426 -37 421 -9 451 -14 419 26 410 4 365 43 364 15Z M 488 -25 L 493 18 503 -4 532 20 522 -15 512 -5Z M 575 1 L 601 -22 593 13 576 25Z',light,0,.87)
  p('M 384 9 L 416 -92 404 -14 M 552 27 L 569 -26 556 11 M 302 22 L 318 -22 315 8 M 491 -6 L 487 -41 506 14',light,0,.5)
  ctx.restore()
locktex('fire','d16d51','a94c3c','ffac81',321)
locktex('copper','c8664c','a74a39','ff996b',348,True)
locktex('russet','bd5d43','904134','f58c67',0)
locktex('whisker','c46246','9e4738','ff9c69',470)
locktex('tail','cb6a4f','ab523f','ff996c',218,True,'894333')
locktex('coal','9b4738','753629','ba5440',0,True,'623129')
tile('cap',640,384)
rect(0,0,1000,1000,grad(0,0,0,1000,'c7684d','be5b41',(.5,'9a4737'),(.76,'74352c'),'552c29'))
for s in [1,-1]:
 ctx.save()
 if s==-1:ctx.translate(1000,0);ctx.scale(-1,1)
 for i,d in enumerate(['M 350 330 Q 199 -48 61 255 Q 212 0 350 330','M 355 402 Q 96 120 42 271 Q 116 147 355 402','M 407 363 Q 232 506 25 295 Q 192 533 407 363','M 321 594 Q 89 706 20 311 Q 122 638 321 594','M 310 715 Q 78 913 16 323 Q 135 813 310 715','M 268 870 Q 75 1016 8 370 Q 101 949 268 870']):
  p(d,'5d2b26',0,.64);ctx.translate(0,10);p(d,'f48657',0,.34);ctx.translate(0,-10)
 ctx.restore()
tile('ribbon',208,288)
rect(0,0,1000,1000,grad(0,0,1000,0,'1d1b32','30334d','414569','34375a','1c1b30'))
p('M 0 0 H 1000 L 705 180 Q 753 83 485 0 L 592 190 338 0 Q 320 80 372 245 L 200 155 350 881 Q 529 730 824 890 L 1000 700 V 1000 H 0Z','1c1d33')
p('M 387 67 L 512 155 435 77 547 135 462 33Z','262947')
exec(open('fabric.py').read())
pack()
