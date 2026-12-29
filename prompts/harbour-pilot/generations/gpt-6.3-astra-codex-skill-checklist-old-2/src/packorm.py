from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter
ao=np.array(Image.open('work/Cavity.png').convert('L'),dtype='f')/255
occlusion=(.57+.43*gaussian_filter(ao,1.46))
orm=np.array(Image.open('work/ORM.png'))
orm[:,:,0]=np.round(occlusion*255).astype('B')
Image.fromarray(orm).save('work/ORM.png',compress_level=8)
