"""How much the light still shimmers from frame to frame: the same moments drawn with two different sets of random numbers, compared after the fine film grain is blurred away. python tools/noise.py out/a out/b 66,745"""
import sys, numpy as np, cv2
for n in sys.argv[3].split(','):
    a, b = (cv2.imread(f'{d}/f{int(n):04d}.png').astype('f4').mean(2) for d in sys.argv[1:3]); d = a - b; r = []
    for k in (1, 9, 31): e = cv2.blur(d, (k, k)); r.append(f'{k} px: {np.sqrt((e ** 2).mean()):.2f} (worst 0.1%: {np.quantile(np.abs(e), .999):.1f})')
    print(f'frame {n}: ' + ', '.join(r))
