import ast
s=open('work/base6.py').read()
results=[ast.literal_eval(l) for l in open('work/solve.log') if l.startswith('{')]
def form(d):
 return dict((k,(a,c)) for k,(a,b,c) in d.items())
a=s.index("  if name=='relaxed':")
s=s[:a]+"""   # Correct the surface contact of the pads against the palm for this build.
   press={
    'fist':%s,
    'point':%s}
   for knuckle,(flex,side) in press[name].items():
    q=pb[knuckle+'.'+l]
    q.rotation_quaternion=q.rotation_quaternion@Quaternion(Vector((radians(flex),0,radians(s*side))).normalized(),radians(sqrt(flex*flex+side*side))) if flex or side else q.rotation_quaternion
"""%tuple(form(d) for d in results)+s[a:]
a=s.index("  pb[n].keyframe_insert(data_path='rotation_quaternion',frame=fa")
s=s[:a]+"""  if n.split('.')[0]=='Thumb1':
   direction=1 if n.endswith('.L') else -1
   pb[n].rotation_quaternion=pb[n].rotation_quaternion@Z(direction*{13:7,31:10,49:7}[fa])
"""+s[a:]
open('build.py','w').write(s)
