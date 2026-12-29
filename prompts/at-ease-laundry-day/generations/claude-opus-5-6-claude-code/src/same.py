"""same.py a.png b.png [out.png]: how far two pictures of the same moment differ (levels 0..255), worst 8x8 patch; out = difference times 8"""
import sys, numpy as np
from PIL import Image
A, B = (np.asarray(Image.open(q).convert('RGB')).astype(float) for q in sys.argv[1:3]); d = np.abs(A - B).mean(2); h, w = d.shape
s = d[:h // 8 * 8, :w // 8 * 8].reshape(h // 8, 8, w // 8, 8).mean((1, 3)); y, x = np.unravel_index(s.argmax(), s.shape)
print(f'mean {d.mean():.3f}  max {d.max():.0f}  brightness {A.mean():.2f} {B.mean():.2f}  worst patch {s.max():.1f} at x {x * 8} y {y * 8}  patches over 6: {(s > 6).sum()}')
if len(sys.argv) > 3: Image.fromarray(np.clip(d * 8, 0, 255).astype('u1')).save(sys.argv[3])
