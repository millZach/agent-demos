from PIL import Image,ImageDraw,ImageFont,ImageFilter
import subprocess,sys,os,math
from functools import lru_cache
root='check/reel/'
W,H=1440,900
ink='#27283f';sec='#6b6672';coral='#a84637';sand='#c99450'
font=lambda family,n:ImageFont.truetype('/usr/share/fonts/noto/Noto'+family+'.ttf',n)
title=font('Serif-Medium',35);sub=font('Sans-Medium',19);tiny=font('Sans-Medium',15);cap=font('Serif-Italic',23)
def header(label,num):
 p=Image.new('RGB',(W,H),'#f1f0ef');d=ImageDraw.Draw(p)
 d.text((50,45),'Lamplighter',ink,font=title,anchor='lm')
 d.text((1390,45),label,sec,font=sub,anchor='rm')
 d.line([(50,86),(1390,86)],fill='#d9d5d1',width=1)
 d.line([(50,86),(50+1340*num/240,86)],fill=coral,width=2)
 return p,d
def place(bg,key,center,size):
 pic=Image.open(root+key+'.png').convert('RGBA')
 if isinstance(size,int):size=(round(pic.width*size/pic.height),size)
 a=pic.resize(size,Image.Resampling.LANCZOS)
 x,y=center;bg.paste(a,(x-a.width//2,y-a.height//2),a)
def shadow(bg,x,y,rx=114):
 a=Image.new('RGBA',(rx*2+80,110));m=ImageDraw.Draw(a)
 m.ellipse((38,45,rx*2+42,65),fill=(53,35,62,38));a=a.filter(ImageFilter.GaussianBlur(11))
 bg.paste(a,(x-a.width//2,y-a.height//2),a)
def get(i):
 if i<96:
  p,d=header('Turnaround',i)
  shadow(p,339,846)
  place(p,'body%03d'%i,(339,486),780)
  place(p,'face%03d'%i,(960,483),761)
 elif i<168:
  p,d=header('Walk     /     24 fps',i)
  t=i%24
  for k,x in [('front',272),('side',720),('back',1168)]:
   shadow(p,x,841,119 if k=='side' else 82)
   place(p,k+'%02d'%t,(x,483),779)
 else:
  t=i-167
  k=(t-1)//20
  pose=('Open','Fist','Point','Relax')[k]
  j=1+20*k if t<=13+20*k else t
  p,d=header('Hands     /     24 fps',i)
  shadow(p,305,846)
  place(p,'model%02d'%j,(305,486),780)
  for name,x,y in [('right',798,279),('left',1184,279),('rightBack',798,659),('leftBack',1184,659)]:
   place(p,name+'%02d'%j,(x,y),356)
  d.text((995,467),pose if j==1+20*k else '·',coral,font=cap,anchor='mm')
 return p
if len(sys.argv)>1:
 for i in [0,23,55,96,105,168,188,208,228]:
  im=get(i)
  im.save('check/proof%03d.png'%i)
else:
 m=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-video_size',f'{W}x{H}','-pixel_format','rgb24','-framerate','24','-i','-','-c:v','libx264','-threads','3','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-crf','15','-preset','fast','-movflags','+faststart','check/preview.mp4'],stdin=subprocess.PIPE)
 for i in range(240):
  im=get(i);m.stdin.write(im.tobytes())
 m.stdin.close();assert m.wait()==0
