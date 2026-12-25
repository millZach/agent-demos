"""opens files of share/ and writes them again with absolute picture paths: folk_mend.py -- folk_1913 ..."""
import bpy, sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import folk_lib as L
for n in sys.argv[sys.argv.index("--") + 1:]: f = f"/root/work/holdstill/share/{n}.blend"; bpy.ops.wm.open_mainfile(filepath=f); L.save(f)
