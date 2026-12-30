import os, sys, math, bpy
from mathutils import Matrix,Vector,Euler
from math import sin,cos,pi,radians
from mathutils import Quaternion
import numpy as np
S=.00224
def pt(p):
    return Vector((p[0]*S,(p[1]-604)*S,(784-p[2])*S))
def studio(lit=True):
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=int(os.getenv('SAMPLES','8'));sc.cycles.use_denoising=True
    sc.cycles.max_bounces=3;sc.cycles.diffuse_bounces=1;sc.cycles.glossy_bounces=1;sc.cycles.transparent_max_bounces=6
    sc.render.film_transparent=True;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA'
    sc.view_settings.view_transform='Standard';sc.view_settings.look='None'
    sc.render.resolution_percentage=100
    prefs=bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type='OPTIX';prefs.get_devices()
        for d in prefs.devices:d.use=d.type=='OPTIX'
        if any(d.use for d in prefs.devices):sc.cycles.device='GPU'
    except Exception as e:print(e)
    W=bpy.data.worlds.new('Open sky');sc.world=W;W.use_nodes=True
    N=W.node_tree.nodes.get('Background')
    N.inputs[0].default_value=(1,1,1,1);N.inputs[1].default_value=.37 if lit else .85
    def light(name,pos,e,size,col=(1,1,1)):
        d=bpy.data.lights.new(name,'AREA');d.energy=e;d.shape='DISK';d.size=size;d.color=col
        ob=bpy.data.objects.new(name,d);sc.collection.objects.link(ob);ob.location=pos;ob.rotation_euler=(Vector((0,0,1.1))-ob.location).to_track_quat('-Z','Y').to_euler()
    if lit:
        light('Overcast',(-2.6,-3,4.3),191,3.35,(1,.976,.95))
        light('Bounce',(2.5,-2,2.),62,2.8,(.93,.97,1))
        light('Skylight',(1.2,2.8,3.7),108,2.6,(.97,.98,1))
    d=bpy.data.cameras.new('Inspection');ob=bpy.data.objects.new('Camera',d);sc.collection.objects.link(ob);sc.camera=ob;d.type='ORTHO'
    return sc
def snap(filename,target,span,yaw=0,pitch=0,w=640,h=640,dist=0):
    sc=bpy.context.scene
    cam=sc.camera;cam.data.type='ORTHO';cam.data.ortho_scale=S*span
    ay,el=map(radians,(yaw,pitch));cam.location=Vector(target)+Vector((sin(ay)*cos(el),-cos(ay)*cos(el),sin(el)))*(dist or 5)
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    if dist:cam.data.type='PERSP';cam.data.lens=36*dist/(span*S);cam.data.sensor_fit='AUTO'
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.filepath=os.path.abspath('checks/'+filename+'.png')
    bpy.ops.render.render(write_still=True)
def shot(k):
    fn,_,yaw=k.partition(':');angle=float(yaw or '0')
    attr={'face':((0,596,66),123,672,672),'head':((0,606,73),150,660,660),'hair':((0,630,114),224,506,708),'bust':((0,600,109),232,720,720),
    'shirt':((0,603,198),290,850,660),'tools':((0,587,352),270,890,655),'apron':((0,602,361),398,588,720),'boots':((0,586,722),260,910,546),
    'heel':((76,584,735),145,710,535),'pants':((0,599,634),256,690,690),
    'body':((0,604,404.5),809,506,809),'full':((0,604,399),814,544,896),
    'game':((0,590,390),918,640,824),'palm':((181,578,387),131,576,680),
    'arm':((144,602,320),240,460,700)}
    C,span,w,h=attr[fn]
    snap(k.replace(':','_'),pt(C),span,angle,13 if fn=='game' else -25 if fn=='bust' else 0,w,h,2.9 if fn=='game' else 0)
