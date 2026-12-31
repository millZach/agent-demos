"""which computed pose belongs to second t (no bpy here, so that plain python can use it)"""
def key(t): return "type" if t < 6.0 else "click" if t < 7.1 else "push" if t < 8.4 else "up"
