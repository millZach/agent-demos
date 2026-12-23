import sys, json; sys.path[:0] = ['/root/work/ball', '/root/work/ball/machine']
import machine, geo
f = lambda P: [[float(a), float(b)] for a, b in P]; L = machine.floor_loops(); D = machine.lid_loops()
json.dump(dict(shaft=f(L[1]), lip=f(L[2]), gate=f(L[3]), port=f(D[1]), bolts=[f(x) for x in D[2:]]), open('/root/work/ball/breaking/machine_holes.json', 'w'))
