# draw extra cel shadows in hand UVs, keeping editable colour separations
import cairo
m=cairo.ImageSurface.create_from_png('work/rev4/Hands.png');c=cairo.Context(m)
def poly(col,*pts):
 c.set_source_rgb(*[q/255 for q in bytes.fromhex(col)])
 for pt in pts:
  if len(pt)==6:c.curve_to(*pt)
  else:c.line_to(*pt)
 c.close_path();c.fill()
poly('e5a07a',(804,759),(747,780,702,835,727,944),(699,911,703,837,684,770),(705,775,744,775,804,759))
poly('ce815f',(812,755),(743,779,687,833,727,946),(682,860,707,803,690,770),(701,779,765,757,812,755))
poly('9f543a',(816,750),(747,771,667,858,727,947),(683,886,706,786,816,750))
poly('eaa67f',(570,784),(626,771,690,750,715,721),(694,750,645,778,570,784))
poly('cd8060',(574,783),(612,774,677,753,713,721),(684,753,624,778,574,783))
poly('d58665',(615,663),(666,687,750,664,789,656),(745,672,658,700,615,663))
poly('dd9072',(717,685),(724,708),(727,678))
poly('de956e',(661,691),(669,707),(670,688))
poly('b86a4a',(413,972),(435,965,454,967,463,972),(449,971,433,969,413,972))
m.write_to_png('work/Hands.png')
# Small warmth in the fleshy center of the palm. UV island mask fades at the wrist.
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
P='~/.agents/skills/blender-game-assets/hands/'
im=np.array(Image.open('work/Hands.png').convert('RGB'),dtype='f')
palm=np.asarray(Image.open(P+'mask1.png').convert('RGB').resize((1024,1024)))[:,:,2].astype('f')/255
fade=np.asarray(Image.open(P+'mask2.png').convert('RGB').resize((1024,1024)))[:,:,2].astype('f')/255
f=gaussian_filter(palm*fade,4)[:,:,None]
Image.fromarray(np.uint8(np.clip(im-f*[5,6,4],0,255))).save('work/Hands.png')
