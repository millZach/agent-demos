exec(open('fit.py').read().split("edit('anatomy'")[0])
edit('anatomy',('rr=[(.0,.32),(.052,.69)','rr=[(-.012,.06),(.004,.41),(.052,.69)'),('(.61,.92),(.72,.98),(.9,1),(1,.82)','(.61,.92),(.78,.98),(1,.82)'),('yy=.24+.68*vv-.091*u*u','yy=.203+.669*vv-.111*u*u'),('lift=b*1.67-.45','lift=b*1.85-.64'))
edit('paint',
 ('border/.056','border/.089'),('3.3*sin(u*51+1.5*big)','3.8*sin(u*52+1.5*big)'),
 ('[194,154,120]','[190,148,113]'),
 ('if a.mat==\'eye\':al+=broad(5*sm(-N[:,:,1]))','''if a.mat=='eye':al+=broad(5*sm(-N[:,:,1]))
  if a.mat in ('arm','face','skin','brow','lid','nose','leg','foot','toe','beard','kilt','plate','lame','lip','ear','finger'):
   # catch the painted ridges at game scale
   lum=al.mean(-1)
   al+=broad(clip(lum-gaussian_filter(lum,1.72),-22,22)*.31)
  if a.mat in ('toe','finger'):
   if a.mat=='toe':
    al=color(al,np.mean(al[:4],axis=(0,1)),sm((.067-v)/.055))
   else:
    al=color(al,np.mean(al[-3:],axis=(0,1)),sm((v-.938)/.06))
  if a.mat not in ('eye','tusk','beard','nail','claw','dark','cord'):
   al*=.988'''))
edit('rig',('  if a.mat==\'wrap\':k=.12 if h.mean()<525 else .9','  if a.mat==\'wrap\':k=sm((h-493)/62)'),
 (' # ensure mesh has no slack',''' # Preserve finite tangent frames across end fans with a narrow bleed into the padded gutter.
 offset=0
 for a in parts:
  piece=uv[offset:offset+len(a.faces)]
  offset+=len(a.faces)
  axis=0 if a.box[-1] else 1
  vals=piece[:,:,axis]
  fans=np.ptp(vals,axis=1)<1.e-10
  if fans.any():
   center=(vals.min()+vals.max())*.5
   vals[fans,2]+=np.sign(vals[fans,2]-center)*1.05/2048
 # ensure mesh has no slack'''))
edit('build_ogre',('sp.region_3d.view_distance=4.75','sp.region_3d.view_distance=3.64'),("nor.inputs['Strength'].default_value=.72","nor.inputs['Strength'].default_value=.81"),
 ("    sp.shading.background_type='WORLD'","""    sp.shading.background_type='WORLD'
   if area.type=='DOPESHEET_EDITOR' and screen==bpy.context.screen:
    try:
     reg=next(r for r in area.regions if r.type=='WINDOW')
     with bpy.context.temp_override(area=area,region=reg):
      if bpy.ops.action.view_all.poll():bpy.ops.action.view_all()
    except Exception as err:print('Timeline',err)"""))
