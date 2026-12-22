"""Small wrapper that keeps material graphs readable from code."""
import unreal, os
E = unreal; MEL = unreal.MaterialEditingLibrary; EAL = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); MP = unreal.MaterialProperty
DIR = "/Game/Tianming/Materials"; TX = "/Game/Tianming/Textures/T_"
FOL = E.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE; SSS = E.MaterialShadingModel.MSM_SUBSURFACE; UNLIT = E.MaterialShadingModel.MSM_UNLIT
def fresh(path, cls, factory):
    if EAL.does_asset_exist(path): return EAL.load_asset(path)
    folder, name = path.rsplit("/", 1); return AT.create_asset(name, folder, cls, factory)
MPC = fresh(DIR + "/MPC_World", unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
def collection(want):
    have = {str(p.get_editor_property("parameter_name")): p for p in MPC.get_editor_property("scalar_parameters")}; arr = []
    for k, v in want.items(): p = have.get(k) or unreal.CollectionScalarParameter(); p.set_editor_property("parameter_name", k); p.set_editor_property("default_value", v); arr.append(p)
    MPC.set_editor_property("scalar_parameters", arr); EAL.save_loaded_asset(MPC)
class Mat:
    def __init__(s, name, **props):
        s.path = DIR + "/" + name; s.m = fresh(s.path, unreal.Material, unreal.MaterialFactoryNew())
        while MEL.get_num_material_expressions(s.m) > 0: MEL.delete_all_material_expressions(s.m)
        for k, v in props.items(): s.m.set_editor_property(k, v)
        s.x = -1600; s.y = -600
    def n(s, cls, **props):
        e = MEL.create_material_expression(s.m, cls, s.x, s.y); s.y += 170
        if s.y > 1400: s.y = -600; s.x += 320
        for k, v in props.items(): e.set_editor_property(k, v)
        return e
    def c(s, a, b, pin="", out=""):
        if isinstance(a, tuple): a, out = a
        if not MEL.connect_material_expressions(a, out, b, pin): unreal.log_error("TM bad link %s %s->%s" % (s.path, out, pin))
        return b
    def scalar(s, name, v): return s.n(E.MaterialExpressionScalarParameter, parameter_name=name, default_value=v)
    def color(s, name, v): return s.n(E.MaterialExpressionVectorParameter, parameter_name=name, default_value=unreal.LinearColor(*v))
    def mpc(s, name): return s.n(E.MaterialExpressionCollectionParameter, collection=MPC, parameter_name=name)
    def const(s, v): return s.n(E.MaterialExpressionConstant, r=v)
    def wp(s): return s.n(E.MaterialExpressionWorldPosition)
    def time(s): return s.n(E.MaterialExpressionTime)
    def vc(s): return s.n(E.MaterialExpressionVertexColor)
    def uv(s): return s.n(E.MaterialExpressionTextureCoordinate)
    def tex(s, name, path, uv, kind="color"):
        """kind: color, normal, mask, linear"""
        t = EAL.load_asset(path)
        if t is None: unreal.log_error("TM texture " + path)
        st = {"color": E.MaterialSamplerType.SAMPLERTYPE_COLOR, "normal": E.MaterialSamplerType.SAMPLERTYPE_NORMAL, "mask": E.MaterialSamplerType.SAMPLERTYPE_MASKS, "linear": E.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR}[kind]
        e = s.n(E.MaterialExpressionTextureSampleParameter2D, parameter_name=name, texture=t); e.set_editor_property("sampler_type", st); e.set_editor_property("sampler_source", E.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        if uv is not None: s.c(uv, e, "UVs")
        return e
    def hlsl(s, code, inputs, out="float3", extra=None):
        t = {"float": E.CustomMaterialOutputType.CMOT_FLOAT1, "float2": E.CustomMaterialOutputType.CMOT_FLOAT2, "float3": E.CustomMaterialOutputType.CMOT_FLOAT3, "float4": E.CustomMaterialOutputType.CMOT_FLOAT4}; ins = []; outs = []
        for k in inputs: i = unreal.CustomInput(); i.set_editor_property("input_name", k); ins.append(i)
        for k, ty in (extra or {}).items(): o = unreal.CustomOutput(); o.set_editor_property("output_name", k); o.set_editor_property("output_type", t[ty]); outs.append(o)
        e = s.n(E.MaterialExpressionCustom, code=code, output_type=t[out], inputs=ins, additional_outputs=outs)
        for k, a in inputs.items(): s.c(a, e, k)
        return e
    def out(s, node, prop, pin=""):
        if isinstance(node, tuple): node, pin = node
        if not MEL.connect_material_property(node, pin, prop): unreal.log_error("TM bad output %s %s" % (s.path, prop))
    def done(s): MEL.recompile_material(s.m); EAL.save_loaded_asset(s.m); return s.m
def inst(name, parent, scalars=None, colors=None, textures=None):
    i = fresh(DIR + "/MI_" + name, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()); MEL.clear_all_material_instance_parameters(i); MEL.set_material_instance_parent(i, parent)
    for k, v in (scalars or {}).items(): MEL.set_material_instance_scalar_parameter_value(i, k, v)
    for k, v in (colors or {}).items(): MEL.set_material_instance_vector_parameter_value(i, k, unreal.LinearColor(*(list(v) + [1.0])[:4]))
    for k, v in (textures or {}).items():
        t = EAL.load_asset(v)
        if not t: unreal.log_error("TM texture " + v)
        MEL.set_material_instance_texture_parameter_value(i, k, t)
    MEL.update_material_instance(i); EAL.save_loaded_asset(i); return i
NOISE = """
struct N { static float h(float2 p){ p=frac(p*float2(123.34,456.21)); p+=dot(p,p+45.32); return frac(p.x*p.y); }
 static float v(float2 p){ float2 i=floor(p),f=frac(p); f=f*f*(3-2*f); return lerp(lerp(h(i),h(i+float2(1,0)),f.x),lerp(h(i+float2(0,1)),h(i+1),f.x),f.y); }
 static float f(float2 p){ return (v(p)*.5+v(p*2.03+7.1)*.25+v(p*4.1+3.3)*.125+v(p*8.2+1.7)*.0625)*1.067; } };
"""
