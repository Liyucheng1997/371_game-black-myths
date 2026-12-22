"""Quick look at .mbin files: blender -b -P preview.py -- out.png camx,y,z tx,ty,tz lens file[@x,y,z,yaw] ..."""
import bpy, sys, numpy as np, struct, math
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
COL = {'RoofTile': (.09, .10, .11), 'RoofStone': (.12, .13, .13), 'WoodRed': (.22, .05, .035), 'WoodGreen': (.06, .16, .13), 'WoodBlue': (.05, .11, .19), 'WoodPaint': (.08, .16, .16), 'WoodDark': (.07, .05, .035), 'Stone': (.36, .35, .33), 'PlasterRed': (.36, .10, .07), 'Brick': (.20, .20, .20), 'Gold': (.7, .5, .15), 'Bronze': (.12, .16, .12), 'Cloth': (.5, .03, .02), 'Buddha': (.36, .34, .30)}
def load(f):
    d = open(f, 'rb').read(); p = 4; nv, nt, ns = struct.unpack_from('<iii', d, p); p += 12; S = []
    for _ in range(ns): l = struct.unpack_from('<i', d, p)[0]; p += 4; S.append(d[p:p + l].decode()); p += l
    v = np.frombuffer(d, '<f4', nv * 3, p).reshape(-1, 3) / [100, -100, 100]; p += nv * 12; n = np.frombuffer(d, '<f4', nv * 3, p).reshape(-1, 3) * [1, -1, 1]; p += nv * 12 + nv * 8; c = np.frombuffer(d, 'u1', nv * 4, p).reshape(-1, 4) / 255.; p += nv * 4
    t = np.frombuffer(d, '<i4', nt * 3, p).reshape(-1, 3); p += nt * 12; m = np.frombuffer(d, '<i4', nt, p); return v, n, c, t, m, S
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
for a in A[4:]:
    f, _, at = a.partition('@'); v, n, c, t, m, S = load(f); me = bpy.data.meshes.new('m'); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype('f4').ravel()); me.loops.add(len(t) * 3); me.loops.foreach_set('vertex_index', t.ravel()); me.polygons.add(len(t)); me.polygons.foreach_set('loop_start', np.arange(len(t)) * 3); me.polygons.foreach_set('material_index', m)
    ca = me.color_attributes.new('C', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', c.astype('f4').ravel()); me.update()
    for s in S:
        M = bpy.data.materials.new(s); M.use_nodes = True; nt_ = M.node_tree; b = nt_.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .8; x = nt_.nodes.new('ShaderNodeVertexColor'); x.layer_name = 'C'; mx = nt_.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[6].default_value = (*COL.get(s, (.3, .3, .3)), 1); nt_.links.new(x.outputs[0], mx.inputs[7]); nt_.links.new(mx.outputs[2], b.inputs['Base Color']); me.materials.append(M)
    me.normals_split_custom_set_from_vertices(n.tolist()); o = bpy.data.objects.new('o', me); sc.collection.objects.link(o)
    if at: q = [float(i) for i in at.split(',')]; o.location = q[:3]; o.rotation_euler = (0, 0, math.radians(q[3]))
cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); sc.collection.objects.link(co); sc.camera = co; cd.lens = float(A[3]); cd.clip_end = 2000; P, T = [Vector([float(q) for q in A[i].split(',')]) for i in (1, 2)]; co.location = P; co.rotation_euler = (T - P).to_track_quat('-Z', 'Y').to_euler()
l = bpy.data.lights.new('l', 'SUN'); l.energy = 4; l.angle = .02; lo = bpy.data.objects.new('l', l); lo.rotation_euler = (.9, .25, -.7); sc.collection.objects.link(lo); w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.45, .52, .6, 1)
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 1280; sc.render.resolution_y = 720; sc.render.filepath = A[0]; bpy.ops.render.render(write_still=True)
