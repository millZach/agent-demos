"""The calm shapes of a few pictures only (no card).  python src/v_some.py <film> 13,31"""
import sys, numpy as np
from vprep import soft
from layout import *
if __name__ == '__main__':
    B = f'{DATA}/film_{sys.argv[1]}'; q = np.load(f'{B}/film.npz'); a = [int(v) for v in q['piece']]
    for k in map(int, sys.argv[2].split(',')): soft((str(q['files'][k - 1]), f'{B}/shape_{k:04d}.npz', *a))
    print('done')
