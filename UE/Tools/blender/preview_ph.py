"""Contact sheet of the downloaded models, one image per asset."""
import bpy, os, sys, math
from mathutils import Vector
R='F:/UEProjects/Tianming/Art/ph/models/'; O='F:/UEProjects/Tianming/Saved/prev/'; os.makedirs(O,exist_ok=True)
names=sys.argv[sys.argv.index('--')+1:]
for a in names:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=R+a+'/'+a+'.gltf')
    pts=[o.matrix_world@Vector(c) for o in bpy.data.objects if o.type=='MESH' for c in o.bound_box]
    lo=Vector([min(p[i] for p in pts) for i in range(3)]); hi=Vector([max(p[i] for p in pts) for i in range(3)]); c=(lo+hi)/2; r=(hi-lo).length/2
    cd=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cd); bpy.context.scene.collection.objects.link(co); cd.lens=60; cd.clip_end=1000; cd.clip_start=.01
    d=Vector((.45,-1,.35)).normalized(); co.location=c+d*r*2.9; co.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); s=bpy.context.scene; s.camera=co
    l=bpy.data.lights.new('l','SUN'); l.energy=4; lo_=bpy.data.objects.new('l',l); lo_.rotation_euler=(.7,.2,.6); s.collection.objects.link(lo_)
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.5,.55,.6,1)
    s.render.engine='BLENDER_EEVEE'; s.render.resolution_x=640; s.render.resolution_y=480; s.render.filepath=O+a+'.png'; bpy.ops.render.render(write_still=True)
