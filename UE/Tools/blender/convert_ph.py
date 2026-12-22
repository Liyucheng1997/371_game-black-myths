"""Poly Haven glTF -> .mbin (one file per object). Vertex colour: R = wind weight, G = random per leaf cluster, B = height."""
import bpy, os, sys, numpy as np
P='F:/UEProjects/Tianming/'; sys.path.insert(0,P+'Tools/world')
from mbin import Mesh
R=P+'Art/ph/models/'; O=P+'Art/mesh/ph/'; os.makedirs(O,exist_ok=True)
PLANT=('tree','sapling','fern','shrub','grass','moss_01','nettle')
SKIP=('tiny','moss_01','nettle','bermuda','dead_tree','tree_stump')
def conv(o,plant):
    me=o.data; me.calc_loop_triangles(); nl=len(me.loops); nt=len(me.loop_triangles)
    co=np.empty(len(me.vertices)*3,'f4'); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    M=np.array(o.matrix_world); co=co@M[:3,:3].T
    li=np.empty(nl,'i4'); me.loops.foreach_get('vertex_index',li)
    n=np.empty(nl*3,'f4'); me.corner_normals.foreach_get('vector',n); n=n.reshape(-1,3)@np.linalg.inv(M[:3,:3]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
    uv=np.empty(nl*2,'f4'); me.uv_layers[0].data.foreach_get('uv',uv); uv=uv.reshape(-1,2)
    t=np.empty(nt*3,'i4'); me.loop_triangles.foreach_get('loops',t); t=t.reshape(-1,3)
    m=np.empty(nt,'i4'); me.loop_triangles.foreach_get('material_index',m)
    key=np.c_[li.astype('i8'),np.round(uv*8192).astype('i8'),np.round(n*60).astype('i8')]
    h=(key*np.array([73856093,19349663,83492791,2654435761,49979687,86028121],'i8')).sum(1)
    _,ix,inv=np.unique(h,return_index=True,return_inverse=True); t=inv.reshape(-1)[t]
    v=co[li[ix]]; H=max(v[:,2].max(),.01); c=np.ones((len(ix),4)); z=np.clip(v[:,2]/H,0,1); rad=np.linalg.norm(v[:,:2],axis=1); rr=max(rad.max(),.01)
    c[:,0]=(z**1.5*.6+rad/rr*z*.4) if plant else 0; c[:,1]=(np.sin(v[:,0]*7)+np.sin(v[:,1]*9)+np.sin(v[:,2]*8)+3)/6; c[:,2]=z
    x=Mesh(); x.v=[v]; x.n=[n[ix]]; x.uv=[uv[ix]]; x.c=[c]; x.t=[t]; x.m=[m]; x.count=len(v); x.slots=[q.name for q in me.materials]; return x
names=sys.argv[sys.argv.index('--')+1:] or sorted(os.listdir(R))
for a in names:
    if a in ('moss_01','nettle_plant','grass_bermuda_01'): continue
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=R+a+'/'+a+'.gltf')
    for o in list(bpy.data.objects):
        if o.type!='MESH' or 'tiny' in o.name: continue
        f=O+'SM_'+o.name.replace('_LOD0','')+'.mbin'
        if os.path.exists(f): continue
        plant=any(k in a for k in PLANT) and not a.startswith(('dead_tree','tree_stump'))
        x=conv(o,plant); x.save(f); print('CONV',o.name,len(x.v[0]),len(x.t[0]),flush=True)
