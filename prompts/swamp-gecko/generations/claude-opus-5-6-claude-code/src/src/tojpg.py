from PIL import Image
for n, q in (('basecolor', 91), ('normal', 89), ('orm', 88)): Image.open(f'../work/gecko_{n}.png').convert('RGB').save(f'../work/gecko_{n}.jpg', quality=q, subsampling=0)
