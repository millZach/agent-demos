import glob, numpy as np; from PIL import Image
m = g = 0; F = sorted(glob.glob('/path/to/gecko/work/vid/*.png'))
for f in F: a = np.asarray(Image.open(f).convert('RGB').resize((240, 160)), int); m += (a.sum(2) < 150).sum() < 60; g += a[150, 20, 2] > 130
print('frames', len(F), 'model missing', m, 'ground missing', g)
