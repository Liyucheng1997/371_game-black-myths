import bpy, os, sys
R='F:/UEProjects/Tianming/Art/ph/models/'
for a in sorted(os.listdir(R)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try: bpy.ops.import_scene.gltf(filepath=R+a+'/'+a+'.gltf')
    except Exception as e: print('ERR',a,e); continue
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        me=o.data; me.calc_loop_triangles(); d=o.dimensions; bb=[o.matrix_world@__import__('mathutils').Vector(c) for c in o.bound_box]; mn=[min(v[i] for v in bb) for i in range(3)]
        print('PH %s | %s tris %d dim %.2f %.2f %.2f min %.2f %.2f %.2f mats %s uv %d col %d'%(a,o.name,len(me.loop_triangles),*d,*mn,[m.name+':'+(m.blend_method if hasattr(m,'blend_method') else '') for m in me.materials],len(me.uv_layers),len(me.color_attributes)),flush=True)
    for i in bpy.data.images: print('   IMG',i.name,i.size[:],i.filepath[-60:],flush=True)
