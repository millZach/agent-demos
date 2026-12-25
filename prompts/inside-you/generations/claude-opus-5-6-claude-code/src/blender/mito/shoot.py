"""blender -b tmp/x.blend -P shoot.py -- out.png w h samples"""
import sys; sys.path.insert(0, '/root/work/insideyou/lead'); import look; a = sys.argv[sys.argv.index('--') + 1:]; look.render(a[0], int(a[1]), int(a[2]), int(a[3]))
