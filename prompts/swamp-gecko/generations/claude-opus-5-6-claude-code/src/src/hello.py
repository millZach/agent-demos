import bpy,sys,numpy
print(bpy.app.version_string, sys.version, numpy.__version__)
try:
    import scipy; print('scipy',scipy.__version__)
except Exception as e: print(e)
