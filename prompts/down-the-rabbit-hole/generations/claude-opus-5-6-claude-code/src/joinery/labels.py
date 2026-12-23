"""draws the drawer label sheet: 4 x 8 cells, handwritten and printed names on old paper (ink only: white paper, dark ink)"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import random, os
random.seed(4); F='/root/work/alice/tex/PRP_fonts/'; O='/root/work/alice/tex/joinery/'; os.makedirs(O,exist_ok=True)
N='Cloves,Mace,Nutmegs,Cinnamon,Ginger,Allspice,Caraway,Aniseed,Cardamom,White Pepper,Black Pepper,Long Pepper,Turmeric,Coriander,Saffron,Senna,Liquorice,Orris Root,Bay Leaves,Mustard,Isinglass,Sago,Arrowroot,Cochineal,Alum,Borax,Camphor,Gum Arabic,Tapioca,Vanilla,String,Candles'.split(',')
W,H=512,150; S=2; im=Image.new('L',(4*W*S,8*H*S),255); d=ImageDraw.Draw(im)
for i,n in enumerate(N):
    x,y=(i%4)*W*S,(i//4)*H*S; hand=i%3!=0; f=ImageFont.truetype(F+('pinyon.ttf' if hand else 'fellsc.ttf'),int((84 if hand else 62)*S)); 
    w=d.textlength(n,font=f)
    if w>W*S*.80: f=ImageFont.truetype(F+('pinyon.ttf' if hand else 'fellsc.ttf'),int((84 if hand else 62)*S*W*S*.80/w)); 
    c=(x+W*S//2+random.randint(-10,10),y+H*S//2+random.randint(-6,6)); d.text(c,n,font=f,fill=random.randint(20,60),anchor='mm')
    m=11*S; d.rectangle((x+m,y+m,x+W*S-m,y+H*S-m),outline=70,width=2*S)
    if not hand: d.rectangle((x+m+7*S,y+m+7*S,x+W*S-m-7*S,y+H*S-m-7*S),outline=90,width=S)
im=im.filter(ImageFilter.GaussianBlur(.8)).resize((4*W,8*H),Image.LANCZOS); im.save(O+'labels.png'); print(im.size)
