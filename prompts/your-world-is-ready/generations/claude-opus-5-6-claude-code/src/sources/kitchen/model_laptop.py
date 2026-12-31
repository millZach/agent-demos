"""The laptop with the box of cold noodles as a file of its own: ./W -m 4 -t 4 model_laptop.py [second].  Nothing else of the room, and not the film's picture on the screen."""
import os
import sys
os.environ["WORLDS_CLIPS"] = "/nowhere"                              # no picture there: post.py lays an even glow into its place
sys.path[:0] = ["/root/worlds/src"]
import bpy
from mathutils import Matrix
from common import look, move
from kitchen import kit, laptop, table

a = sys.argv[sys.argv.index("--") + 1:]
t = float(a[0]) if a else 5.0
out = "/root/worlds/publish/models/laptop.blend"
sc = look.fresh()
kit.begin(sc)
move.begin(t)
laptop.build(sc, t)
table.noodles((-.385, .115, table.ZT))
dg = bpy.context.evaluated_depsgraph_get()
bpy.context.view_layer.update()
for o in [o for o in sc.objects if o.type == "FONT"]:                # letters become plain faces, so no typeface is needed to open the file
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    new = bpy.data.objects.new(o.name, me)
    sc.collection.objects.link(new)
    new.parent, new.matrix_parent_inverse, new.matrix_basis = o.parent, o.matrix_parent_inverse.copy(), o.matrix_basis.copy()
    new["says"] = o.data.body
    bpy.data.objects.remove(o)
new = bpy.data.scenes.new("Laptop and noodles")
col = bpy.data.collections.new("Laptop and noodles")
new.collection.children.link(col)
new.render.engine = "CYCLES"
new.unit_settings.system = "METRIC"
top = bpy.data.objects.new("Laptop and noodles", None)
top.empty_display_size = .1
col.objects.link(top)
names = {"LAPTOP": "Laptop", "LID": "Lid hinge (turn X to shut)", "LID_PLANE": "Lid", "base": "Laptop base", "key_well": "Keyboard tray", "key": "Key", "legend": "Key letter", "pad_gap": "Touchpad gap",
         "pad": "Touchpad", "speaker": "Speaker holes", "port": "Port", "foot": "Rubber foot", "hinge": "Hinge", "lid_back": "Lid back", "lid_rim": "Lid rim", "lid_seal": "Lid rubber seal", "bezel": "Screen frame",
         "webcam": "Camera lens", "webcam_ring": "Camera ring", "screen_glass": "Screen glass", "STICKER": "Sticker place", "sticker_ink": "Sticker cat and ink", "sticker_hello": "Sticker hello", "logo": "Lid logo", "SCREEN": "Screen",
         "POST_PLATE": "Screen background", "POST_CLIP": "Screen picture", "POST_CAPTION": "Screen caption", "POST_CURSOR": "Screen text cursor", "POST_GRAY": "Screen gray line", "POST_LOGO": "Screen logo",
         "POST_BUTTON": "Screen button", "POST_WORD": "Screen button word", "POINTER": "Screen arrow", "POINTER_RIM": "Screen arrow edge", "NOODLES": "Noodle box", "pail": "Paper box", "flap": "Paper box flap",
         "flapj": "Flap side", "flapk": "Flap fold", "pail_wire": "Box wire", "noodle": "Noodles", "scallion": "Scallions", "chopstick": "Chopstick"}
obs = list(sc.objects)
up = Matrix.Translation((0, 0, -table.ZT))                           # the table under it is z = 0
for o in obs:
    o.animation_data_clear()
    if o.data:
        o.data.animation_data_clear()
    if o.parent is None:
        w = up @ o.matrix_world
        o.parent = top
        o.matrix_world = w
    for c in list(o.users_collection):
        c.objects.unlink(o)
    col.objects.link(o)
for o in obs:                                                        # the film turns with quaternions; by hand one wants plain angles
    if o.rotation_mode != "XYZ":
        b = o.matrix_basis.copy()
        o.rotation_mode = "XYZ"
        o.matrix_basis = b
        print("ANGLES", o.name, [round(x, 4) for x in o.rotation_euler])
unknown = {o.name.split(".")[0] for o in obs} - set(names)
for o in obs:
    b, s = o.name.split(".")[0], o.get("says")
    o.name = names.get(b, b) + (f" {s}" if s and b == "legend" else "")
    if s:
        del o["says"]
    if o.data:
        o.data.name = o.name
mats = {s.material for o in obs for s in o.material_slots if s.material}
for m in mats:
    m.name = m.name.replace("POST_", "SCREEN_").replace("POINTER", "SCREEN_ARROW").replace("PAIL", "PAPER_BOX").replace("CLIP", "PICTURE").replace("BUTTON_00", "BUTTON").replace("_", " ").capitalize()
imgs = {n.image for m in mats for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image}
for im in imgs:                                                      # every picture into the file, and no path of ours beside it
    b = os.path.basename(im.filepath)
    print("PICTURE IN", im.filepath, im.size[:], im.colorspace_settings.name)
    if im.size[0] > 2000:                                            # grease and dust on the glass: half as wide is enough here
        im.scale(im.size[0] // 2, im.size[1] // 2)
        im.file_format = "JPEG"
        b = b.replace(".png", ".jpg")
        p, old, cs = f"/root/worlds/cache/kitchen/{b}", im, im.colorspace_settings.name
        im.save(filepath=p, quality=92)
        im = bpy.data.images.load(p)
        im.colorspace_settings.name = cs
        old.user_remap(im)
        bpy.data.images.remove(old)
        im.pack()
        os.remove(p)
    im.pack()
    im.name = os.path.splitext(b)[0].replace("_", " ").capitalize()
    for p in im.packed_files:
        p.filepath = "/" * 1000                                      # wipes the whole field, or the end of the old path stays in the file
        p.filepath = "//" + b
    im.filepath_raw = "/" * 1000
    im.filepath_raw = "//" + b
print("UNKNOWN NAMES", unknown, "MATERIALS", sorted(m.name for m in mats))
dg = bpy.context.evaluated_depsgraph_get()
print("OBJECTS", len(obs), "FACES", sum(len(o.data.polygons) for o in obs if o.type == "MESH"))
os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.data.libraries.write(out + ".part", {new}, fake_user=True, compress=True)
os.replace(out + ".part", out)
print("WRITTEN", out, f"{os.path.getsize(out) / 1e6:.1f} MB", flush=True)
