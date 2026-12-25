"""neuron/surface2.npz (7.1 million triangles) -> neuron/thin.npz: python thin_neuron.py <triangles>"""
import sys, numpy as np, fast_simplification as fs
d = np.load('neuron/surface2.npz'); n = int(float(sys.argv[1])); v, f = fs.simplify(d['v'], d['f'], 1 - n / len(d['f']), agg=8); np.savez('neuron/thin.npz', v=v.astype('f4'), f=f.astype('i4')); print(len(d['f']), '->', len(f))
