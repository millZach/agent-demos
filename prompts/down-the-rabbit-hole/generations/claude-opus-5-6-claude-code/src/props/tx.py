from PIL import Image
T='/root/work/alice/tex/'; S=Image.new('RGB',(1500,300))
for i,n in enumerate(('coated_pine','ash_veneer','cherry_veneer','olive_veneer','rough_linen')): S.paste(Image.open(f'{T}{n}/{n}_diff_2k.jpg').convert('RGB').resize((296,296)),(i*300,0))
S.save('/root/work/alice/out/props/tx.jpg')
