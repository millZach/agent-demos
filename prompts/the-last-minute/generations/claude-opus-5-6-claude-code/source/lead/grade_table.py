"""writes out/grade.json: exposure, contrast and colour for every frame of the film (blender -b --factory-startup -P lead/grade_table.py)"""
import sys, json; sys.path[:0] = ['/root/work/lastminute/src', '/root/work/lastminute']
from common import *; import timeline as tl, cam
json.dump([[float(v) for v in cam.grade(f / 60)] for f in range(3601)], open('/root/work/lastminute/out/grade.json', 'w')); print('[grade] written')
