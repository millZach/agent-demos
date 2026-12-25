"""cpu.py: test pictures without a card. ROOM_FLOOR=40 WHO=insideyou room 4 blender -b --factory-startup -t 8 -P film/membrane/cpu.py -- membrane <from s> <to s> <step> <w> <h> <samples> <folder>"""
import sys; sys.path[:0] = ['/root/work/insideyou/film', '/root/work/insideyou/lead']; import bpy, look, stage
def cards(): bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'; bpy.context.scene.cycles.device = 'CPU'
look.cards = cards; sys.modules['__main__'] = stage; stage.main()
