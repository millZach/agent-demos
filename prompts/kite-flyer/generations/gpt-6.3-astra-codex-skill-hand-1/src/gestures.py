from pathlib import Path
import ast
fit={'fist' if l.startswith('RESULT 19') else 'point':ast.literal_eval(l[10:]) for l in Path('test/opt.log').read_text().splitlines() if l.startswith('RESULT')}
src=Path('stage3/motion.py').read_text().replace('def gestures(arm):','fit='+str(fit)+'\ndef gestures(arm):')
src=src.replace("      p=P[b+suf];p.rotation_quaternion=I.slerp(p.rotation_quaternion,amt)","""      p=P[b+suf];p.rotation_quaternion=I.slerp(p.rotation_quaternion,amt)
     for b,(x,y,z) in fit[n].items():
      p=P[b+suf];p.rotation_quaternion=p.rotation_quaternion@Quaternion((1.,x*pi/360,s*y*pi/360,s*z*pi/360)).normalized()""")
Path('motion.py').write_text(src)
