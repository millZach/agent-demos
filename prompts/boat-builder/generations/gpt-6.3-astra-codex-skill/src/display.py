"""Two softboxes and sky light in a collapsible, native-only collection."""
preview_collection=bpy.data.collections.new("Studio • render only")
sc.collection.children.link(preview_collection)
before=set(sc.objects)
studio()
sc.cycles.device='CPU'
sc.cycles.samples=24
sc.render.resolution_x=768;sc.render.resolution_y=1152
sc.render.fps=24
sc.render.filepath='//'
cam=sc.camera
cam.name="Portrait • full length"
cam.data.ortho_scale=1.92
aim=Vector((0.,-.003,.873))
cam.location=Vector((1.75,-5.5,1.2))
cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
for o in set(sc.objects)-before:
    preview_collection.objects.link(o)
    sc.collection.objects.unlink(o)
    o.hide_set(True)
preview_collection.hide_viewport=True
