from PIL import Image,ImageOps
im=Image.open('reference.png').convert('RGB')
def render(n):
    a=Image.open('checks/'+n+'.png').convert('RGBA')
    return Image.alpha_composite(Image.new('RGBA',a.size,(229,228,228,255)),a).convert('RGB')
def lineup(n,pics):
    canvas=Image.new('RGB',(sum(a.width for a in pics),max(a.height for a in pics)),(229,228,228))
    x=0
    for a in pics:canvas.paste(a,(x,0));x+=a.width
    canvas.save('checks/'+n+'.png')
f=im.crop((0,0,630,724));b=im.crop((939,0,1569,724));s=im.crop((628,0,942,724))
lineup('front_pair',[f,render('importF')])
lineup('back_pair',[b,render('importB')])
lineup('side_pair',[s,render('importL'),render('importR')])
lineup('angle_pair',[f,render('importQ')])
lineup('play_pair',[b.resize((731,840)),render('importG')])
a=render('faceQ')
lineup('face_pair',[im.crop((1625,20,2051,489)),render('importH')])

