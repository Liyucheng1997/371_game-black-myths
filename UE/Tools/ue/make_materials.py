"""Builds every material of the demo. Safe to run again. TM_MAT=name,... limits the work to some builders."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from matlib import *
S = E.MaterialSamplerType
collection({"Wet": .35, "Wind": 1.0, "Moss": 1.0, "GoldTime": 0.0, "BladeX": 0.0, "BladeY": 0.0, "BladeZ": -9999.0})
NAN = dict(used_with_nanite=True, used_with_instanced_static_meshes=True)


def surface():
    """scans (UV0) and architecture (UV0 in metres): recolouring, peeling paint, grime, moss on upward faces, damp stone"""
    m = Mat("M_Surface", **NAN); wp = m.wp(); nw = m.n(E.MaterialExpressionVertexNormalWS); vc = m.vc(); tc = m.uv()
    uv = m.hlsl("return UV*T;", {"UV": tc, "T": m.scalar("Tiling", 1)}, "float2"); mu = m.hlsl("float3 a=abs(NW); return (a.z>.55?W.xy:(a.x>a.y?W.yz:W.xz))*.0065;", {"W": wp, "NW": nw}, "float2")
    d, n, a = m.tex("Diff", TX + "mossy_rock_D", uv), m.tex("Nor", TX + "mossy_rock_N", uv, "normal"), m.tex("Arm", TX + "mossy_rock_M", uv, "mask"); md = m.tex("MossTex", TX + "forest_leaves_02_D", mu); mn = m.tex("MossNor", TX + "forest_leaves_02_N", mu, "normal")
    px = m.n(E.MaterialExpressionPixelNormalWS)
    h = m.hlsl(NOISE + """
float lum=dot(D,float3(.3,.59,.11)); float3 t=lerp(lum.xxx,D,Sat); float paint=saturate((D.b-D.r)*Pk+.5)*Paint; float3 c=lerp(t*Tint,Tint2*(.55+lum*2.6),paint);
c*=lerp(1,VC,VCAmt); float3 w=W*.01; float3 an=abs(NW); float2 q=an.z>.6?w.xy:(an.x>an.y?w.yz:w.xz);
float g=N::f(q*.45+3), st=N::f(float2((an.x>an.y?w.y:w.x)*3.1,w.z*.22)); c*=lerp(1,lerp(.45,1.1,g),Grime); c*=lerp(1,lerp(.42,1.05,smoothstep(.25,.6,st)),Grime*(1-an.z)*Streak);
float cav=A.r; float mo=smoothstep(.0,.35,NW.z*.62+g*.9-1.02+(1-lum)*.25+(1-cav)*.6+MossBias)*Moss*GM; float3 mc=lerp(float3(.030,.045,.010),float3(.085,.098,.024),dot(Mt,.5))*(.4+dot(Mt,.75)); c=lerp(c,mc,mo);
float wet=Wet*saturate(.35+.65*NW.z); float pud=smoothstep(.62,.74,N::f(w.xy*.23+11)*.8+.2*N::f(w.xy*.9)+.12*(1-cav))*saturate(NW.z*4-3)*Pud*step(.01,Wet);
float r=lerp(R0,R1,A.g)+ (g-.5)*.12; r=lerp(r,r*.62,wet*(1-mo)); r=lerp(r,.95,mo*.8); r=lerp(r,.07,pud); Ro=saturate(r); Fl=1-pud*.92; Mo=mo; Me=A.b*0+Metal*(1-mo)*(1-saturate(Pat*smoothstep(.35,.6,g)));
float3 pc=lerp(c,Patina*(.5+lum),saturate(Pat*smoothstep(.35,.6,g))); c=lerp(c,pc,step(.001,Pat)); Ao=lerp(1,cav,.85); return saturate(c*lerp(1,.62,wet)*lerp(1,.55,pud));""",
        {"D": (d, "RGB"), "A": (a, "RGB"), "Mt": (md, "RGB"), "W": wp, "NW": nw, "VC": vc, "VCAmt": m.scalar("VCAmt", 0), "Tint": m.color("Tint", (1, 1, 1, 1)), "Tint2": m.color("PaintColor", (.2, .03, .02, 1)), "Paint": m.scalar("Paint", 0), "Pk": m.scalar("PaintSharp", 9), "Sat": m.scalar("Sat", 1), "Grime": m.scalar("Grime", .4), "Streak": m.scalar("Streak", .6), "Moss": m.scalar("MossAmt", .6), "MossBias": m.scalar("MossBias", 0), "GM": m.mpc("Moss"), "Wet": m.mpc("Wet"), "Pud": m.scalar("Puddle", 0), "R0": m.scalar("RoughA", .25), "R1": m.scalar("RoughB", 1), "Metal": m.scalar("Metallic", 0), "Pat": m.scalar("PatinaAmt", 0), "Patina": m.color("Patina", (.08, .19, .14, 1))}, "float3", {"Ro": "float", "Fl": "float", "Mo": "float", "Me": "float", "Ao": "float"})
    nn = m.hlsl("float3 n=float3(Nm.xy*Amt,Nm.z); n=lerp(n,float3(Mn.xy*1.3,Mn.z),Mo); return normalize(float3(n.xy*Fl,n.z));", {"Nm": (n, "RGB"), "Mn": (mn, "RGB"), "Mo": (h, "Mo"), "Fl": (h, "Fl"), "Amt": m.scalar("NormalAmt", 1)})
    m.out(h, MP.MP_BASE_COLOR); m.out((h, "Ro"), MP.MP_ROUGHNESS); m.out((h, "Me"), MP.MP_METALLIC); m.out((h, "Ao"), MP.MP_AMBIENT_OCCLUSION); m.out(nn, MP.MP_NORMAL); m.out(m.scalar("Spec", .4), MP.MP_SPECULAR); return m.done()


def ground():
    m = Mat("M_Ground", **NAN); wp = m.wp(); vc = m.vc(); nw = m.n(E.MaterialExpressionVertexNormalWS); u = lambda s, r=0: m.hlsl("float2 q=W.xy*.01*S; return R>0?float2(q.x*.8-q.y*.6,q.x*.6+q.y*.8):q;", {"W": wp, "S": m.const(s), "R": m.const(r)}, "float2")
    ua, ub, uc, ud = u(.42), u(.36, 1), u(.33, 1), u(.18)
    L = [(m.tex(k, TX + t + "_D", q), m.tex(k + "N", TX + t + "_N", q, "normal"), m.tex(k + "M", TX + t + "_M", q, "mask")) for k, t, q in (("Leaf", "leaves_forest_ground", ua), ("Moss", "forest_leaves_02", ub), ("Mud", "mud_forest", uc), ("Rock", "mossy_rock", ud))]
    h = m.hlsl(NOISE + """
float2 p=W.xy*.01; float n=N::f(p*.13), n2=N::f(p*.6+9), n3=N::f(p*2.7+4); float hl=dot(L,.4), hm=dot(Mo,.4), hd=dot(D,.6), hr=dot(R,.4);
float4 w=float4(VC.r*(1.15-VC.g)*(.6+n2), VC.g*(.55+n), VA*(.5+n3*.9), VC.b*1.6); w=max(w,0)+float4(hl,hm,hd,hr)*.55*step(.02,w); float mx=max(max(w.x,w.y),max(w.z,w.w))-.16; w=max(w-mx,0); w/=max(dot(w,1),1e-4); Wt=w;
float3 lc=lerp(dot(L,.333).xxx,L,.62)*float3(.62,.50,.40); float3 mc=Mo*lerp(float3(.35,.46,.24),float3(.52,.54,.34),n2); float3 dc=D*float3(.95,.9,.85); float3 rc=dot(R,.333).xxx*float3(.62,.61,.56);
float3 c=lc*w.x+mc*w.y+dc*w.z+rc*w.w; float ao=La*w.x+Ma*w.y+Da*w.z+Ra*w.w; float pud=smoothstep(.60,.68,n2*.6+n*.45)*saturate(NW.z*9-8)*saturate(VA*1.6)*step(.01,Wet);
Ro=lerp(lerp(.92,.72,w.z),.55,Wet*.6); Ro=lerp(Ro,.05,pud); Ao=ao; Fl=1-pud; return c*lerp(.62,1.1,n)*lerp(1,.72,Wet)*lerp(1,.5,pud);""",
        {"W": wp, "VC": (vc, ""), "VA": (vc, "A"), "NW": nw, "L": (L[0][0], "RGB"), "Mo": (L[1][0], "RGB"), "D": (L[2][0], "RGB"), "R": (L[3][0], "RGB"), "La": (L[0][2], "R"), "Ma": (L[1][2], "R"), "Da": (L[2][2], "R"), "Ra": (L[3][2], "R"), "Wet": m.mpc("Wet")}, "float3", {"Ro": "float", "Ao": "float", "Fl": "float", "Wt": "float4"})
    nn = m.hlsl("float3 n=A*w.r+B*w.g+C*w.b+D*w.a; return normalize(float3(n.xy*1.25*Fl,n.z));", {"A": (L[0][1], "RGB"), "B": (L[1][1], "RGB"), "C": (L[2][1], "RGB"), "D": (L[3][1], "RGB"), "w": (h, "Wt"), "Fl": (h, "Fl")})
    m.out(h, MP.MP_BASE_COLOR); m.out((h, "Ro"), MP.MP_ROUGHNESS); m.out((h, "Ao"), MP.MP_AMBIENT_OCCLUSION); m.out(nn, MP.MP_NORMAL); m.out(m.const(.3), MP.MP_SPECULAR); i = m.done(); inst("Ground", i); return i


WINDF = """float ph=O.x*.0011+O.y*.0013; float g=.55+.45*sin(T*.55+ph*3)*sin(T*.31+ph*1.7); float s=sin(T*1.25+ph*6)*.6+sin(T*2.6+ph*13)*.3; float fl=(sin(T*6+W.x*.045+W.z*.06)+sin(T*8.3+W.y*.05))*.07; return float3(s*g+fl,s*.55*g-fl,-abs(s)*.2+fl*.6)*VC.r*Amt*Wind;"""
def foliage():
    m = Mat("M_Foliage", two_sided=True, shading_model=FOL, **NAN); tc = m.uv(); wp = m.wp(); vc = m.vc(); pr = m.n(E.MaterialExpressionPerInstanceRandom); op = m.n(E.MaterialExpressionObjectPositionWS)
    d, n, a = m.tex("Diff", TX + "fir_tree_01_twig_D", tc), m.tex("Nor", TX + "fir_tree_01_twig_N", tc, "normal"), m.tex("Arm", TX + "fir_tree_01_twig_M", tc, "mask")
    h = m.hlsl(NOISE + """float lum=dot(D,float3(.3,.59,.11)); float k=N::v(W.xy*.004+R*9)*.6+R*.4; float3 c=lerp(lum.xxx,D,Sat)*lerp(TA,TB,saturate(k*1.4-.2)); c*=lerp(.62,1.08,saturate(VC.b*1.2))*Bright; Sub=c*SubT*Ar; return saturate(c)*lerp(1,.8,Wet);""",
        {"D": (d, "RGB"), "Ar": (a, "R"), "W": wp, "R": pr, "VC": vc, "TA": m.color("TintA", (1, 1, 1, 1)), "TB": m.color("TintB", (1, 1, 1, 1)), "SubT": m.color("SubTint", (1.3, 1.4, .5, 1)), "Sat": m.scalar("Sat", 1), "Bright": m.scalar("Bright", 1), "Wet": m.mpc("Wet")}, "float3", {"Sub": "float3"})
    w = m.hlsl(WINDF, {"W": wp, "O": op, "T": m.time(), "VC": vc, "Amt": m.scalar("WindAmt", 10), "Wind": m.mpc("Wind")})
    ro = m.hlsl("return lerp(A.g,A.g*.7,Wet);", {"A": (a, "RGB"), "Wet": m.mpc("Wet")}, "float")
    m.out(h, MP.MP_BASE_COLOR); m.out((h, "Sub"), MP.MP_SUBSURFACE_COLOR); m.out(ro, MP.MP_ROUGHNESS); m.out((a, "R"), MP.MP_AMBIENT_OCCLUSION); m.out((n, "RGB"), MP.MP_NORMAL); m.out(m.const(.35), MP.MP_SPECULAR); m.out(w, MP.MP_WORLD_POSITION_OFFSET); m.m.set_editor_property("max_world_position_offset_displacement", 60.0); return m.done()
def dryleaf():
    m = Mat("M_DryLeaf", two_sided=True, shading_model=FOL, **NAN); uv = m.uv(); vc = m.vc()
    h = m.hlsl(NOISE + """float r=VC.g; float3 a=lerp(float3(.20,.065,.018),float3(.36,.19,.045),r); a=lerp(a,float3(.10,.050,.022),step(.62,frac(r*7.3))); a=lerp(a,float3(.30,.03,.012),step(.86,frac(r*13.7))); float2 q=UV*2-1; float vein=smoothstep(.05,.0,abs(q.y))*.35+smoothstep(.12,.0,abs(frac((abs(q.y)*.7-q.x)*4)-.5)*.5)*.12; float n=N::f(UV*6+r*30); a*=lerp(.5,1.25,n)*(1+vein); Sub=a*.9; return a*VC.b*lerp(1,.7,Wet);""", {"UV": uv, "VC": vc, "Wet": m.mpc("Wet")}, "float3", {"Sub": "float3"})
    m.out(h, MP.MP_BASE_COLOR); m.out((h, "Sub"), MP.MP_SUBSURFACE_COLOR); m.out(m.const(.55), MP.MP_ROUGHNESS); m.out(m.const(.35), MP.MP_SPECULAR); inst("DryLeaf", m.done())
def cloth():
    m = Mat("M_Cloth", two_sided=True, shading_model=FOL, **NAN); uv = m.uv(); vc = m.vc(); wp = m.wp()
    h = m.hlsl(NOISE + """float r=VC.g; float f=N::f(UV*float2(3,14)+r*40); float3 c=lerp(float3(.21,.012,.010),float3(.10,.010,.012),f)*lerp(.6,1.2,r); c=lerp(c,float3(.16,.10,.055),smoothstep(.62,.75,f)*.5); Sub=c*1.3; return c*(.85+.15*sin(UV.x*220)*sin(UV.y*900));""", {"UV": uv, "VC": vc}, "float3", {"Sub": "float3"})
    w = m.hlsl("float k=VC.r; float p=W.x*.011+W.y*.013+VC.g*17; return float3(sin(T*2.1+p-k*3)*.7+sin(T*3.7+p*1.7-k*5)*.35+.5,cos(T*1.8+p-k*2.6)*.8,abs(sin(T*1.9+p))*.35)*k*26*Wind;", {"W": wp, "VC": vc, "T": m.time(), "Wind": m.mpc("Wind")})
    m.out(h, MP.MP_BASE_COLOR); m.out((h, "Sub"), MP.MP_SUBSURFACE_COLOR); m.out(m.const(.85), MP.MP_ROUGHNESS); m.out(w, MP.MP_WORLD_POSITION_OFFSET); m.m.set_editor_property("max_world_position_offset_displacement", 60.0); inst("Cloth", m.done())
def peak():
    m = Mat("M_Peak", **NAN); wp = m.wp(); nw = m.n(E.MaterialExpressionVertexNormalWS); uv = m.hlsl("float3 a=abs(NW); return (a.x>a.y?W.yz:W.xz)*.00022;", {"W": wp, "NW": nw}, "float2"); t = m.tex("Diff", TX + "coastal_cliff_02_D", uv)
    h = m.hlsl(NOISE + "float n=N::f(W.xy*.0011+W.z*.0007); float g=smoothstep(.30,.62,NW.z+n*.5-.1); return lerp(D*float3(.55,.56,.56),float3(.022,.034,.014)*(.6+n),g);", {"W": wp, "NW": nw, "D": (t, "RGB")}); m.out(h, MP.MP_BASE_COLOR); m.out(m.const(.95), MP.MP_ROUGHNESS); m.out(m.const(.2), MP.MP_SPECULAR); inst("Peak", m.done())
def glow():
    m = Mat("M_Glow", **NAN); wp = m.wp(); pr = m.n(E.MaterialExpressionPerInstanceRandom); h = m.hlsl("float f=.78+.22*sin(T*9+R*40+W.x*.9)*sin(T*5.3+R*17+W.y*.7); return C*I*f;", {"W": wp, "R": pr, "T": m.time(), "C": m.color("Color", (1, .42, .12, 1)), "I": m.scalar("Intensity", 20)}); m.out(m.const(0), MP.MP_BASE_COLOR); m.out(h, MP.MP_EMISSIVE_COLOR); g = m.done()
    inst("Ember", g, {"Intensity": 14}, {"Color": (1, .36, .10)}); inst("Flame", g, {"Intensity": 60}, {"Color": (1, .50, .17)})
    m = Mat("M_Wax", shading_model=SSS, **NAN); m.out(m.color("C", (.62, .10, .06, 1)), MP.MP_BASE_COLOR); m.out(m.color("S", (.9, .16, .06, 1)), MP.MP_SUBSURFACE_COLOR); m.out(m.const(.38), MP.MP_ROUGHNESS); m.out(m.const(.4), MP.MP_OPACITY); inst("Wax", m.done())


def fx():
    """translucent effect sprites; each quad spans y,z with UV 0..1"""
    T = E.BlendMode.BLEND_TRANSLUCENT; A = E.BlendMode.BLEND_ADDITIVE; base = dict(shading_model=UNLIT, two_sided=True, used_with_instanced_static_meshes=True)
    m = Mat("M_Puff", blend_mode=T, two_sided=True, shading_model=E.MaterialShadingModel.MSM_DEFAULT_LIT, translucency_lighting_mode=E.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL); uv = m.uv(); df = m.n(E.MaterialExpressionDepthFade, fade_distance_default=45.0)
    h = m.hlsl(NOISE + "float2 q=UV*2-1; float r=length(q); float n=N::f(UV*3.2+Seed+float2(0,-Age*.5)), n2=N::f(UV*7+Seed*1.7-Age); float a=saturate(1-r); a=smoothstep(0,.75,a*(.55+n*1.1)-(1-a)*.12*Age); a*=lerp(1,n2*1.6,.55); Em=C*Glow*a*lerp(1,n*2,.6); return saturate(a*Op);", {"UV": uv, "Seed": m.scalar("Seed", 0), "Age": m.scalar("Age", 0), "Op": m.scalar("Opacity", 1), "C": m.color("Color", (.5, .5, .5, 1)), "Glow": m.scalar("Glow", 0)}, "float", {"Em": "float3"}); mu = m.n(E.MaterialExpressionMultiply); m.c(h, mu, "A"); m.c(df, mu, "B")
    m.out(m.color("Color", (.5, .5, .5, 1)), MP.MP_BASE_COLOR); m.out((h, "Em"), MP.MP_EMISSIVE_COLOR); m.out(mu, MP.MP_OPACITY); m.out(m.const(1), MP.MP_ROUGHNESS); m.done()
    m = Mat("M_Streak", blend_mode=A, **base); h = m.hlsl("float2 q=abs(UV*2-1); float a=pow(saturate(1-q.x),2.2)*pow(saturate(1-q.y),.7); return C*I*a*Op;", {"UV": m.uv(), "C": m.color("Color", (1, .6, .2, 1)), "I": m.scalar("Intensity", 24), "Op": m.scalar("Opacity", 1)}); m.out(h, MP.MP_EMISSIVE_COLOR); m.done()
    # ribbon behind the staff: u = age 0..1 (0 = newest), v = along the staff
    m = Mat("M_Trail", blend_mode=T, **base); uv = m.uv(); vc = m.vc(); pd = m.n(E.MaterialExpressionPixelDepth)
    h = m.hlsl(NOISE + "float a=saturate(1-UV.x); float edge=smoothstep(0,.10,UV.y); float tip=pow(saturate(UV.y),2.2); float st=N::f(float2(UV.x*2.2,UV.y*26)+Sd); float o=pow(a,2.2)*edge*(.04+tip*.62)*(.12+st*1.05); float hot=pow(a,7)*smoothstep(.86,.99,UV.y); Em=lerp(C*.55,float3(1,.86,.62)*2.6,hot)*Pw; return saturate(o*VA*Op*.62*lerp(.75,1.35,saturate(Pw-1)))*saturate((Dp-170)/260);", {"Dp": pd, "UV": uv, "VA": (vc, "A"), "Sd": m.scalar("Seed", 0), "C": m.color("Color", (.75, .72, .66, 1)), "Pw": m.scalar("Power", 1), "Op": m.scalar("Opacity", 1)}, "float", {"Em": "float3"}); m.out((h, "Em"), MP.MP_EMISSIVE_COLOR); m.out(h, MP.MP_OPACITY); m.done()
    # ground shock ring
    m = Mat("M_Ring", blend_mode=T, **base); h = m.hlsl(NOISE + "float2 q=UV*2-1; float r=length(q); float th=atan2(q.y,q.x); float n=N::f(float2(th*5,r*3)+Sd); float w=.18; float a=smoothstep(w,0,abs(r-Rad+ (n-.5)*.12))*smoothstep(1,.85,r); float inner=smoothstep(Rad,Rad*.4,r)*0; float rays=pow(saturate(N::v(float2(th*22,Sd))*1.4-.3),2)*smoothstep(Rad,Rad*.55,r)*smoothstep(.05,.3,r); Em=C*(a*3+rays*1.4)*Pw; return saturate((a*.8+rays*.35)*Op);", {"UV": m.uv(), "Rad": m.scalar("Radius", .5), "Sd": m.scalar("Seed", 0), "C": m.color("Color", (.9, .75, .5, 1)), "Pw": m.scalar("Power", 1), "Op": m.scalar("Opacity", 1)}, "float", {"Em": "float3"}); m.out((h, "Em"), MP.MP_EMISSIVE_COLOR); m.out(h, MP.MP_OPACITY); m.done()
    # cracks left on the paving
    m = Mat("M_Crack", material_domain=E.MaterialDomain.MD_DEFERRED_DECAL, blend_mode=T); h = m.hlsl(NOISE + "float2 q=UV*2-1; float r=length(q); float th=atan2(q.y,q.x); float n=(N::f(q*3+Sd)-.5); float k=th/6.2832*11+n*1.6+Sd; float c=abs(frac(k)-.5)*2; float ln=smoothstep(.10*(1-r)+.015,0,(1-c)*r*.55); float rg=smoothstep(.02,.0,abs(frac(r*2.6+n*1.3)-.5)*.35)*step(r,.8); float a=saturate(ln+rg*.6)*smoothstep(1,.55,r); float dust=smoothstep(1,.1,r)*.35*(.4+N::f(q*4)); Em=float3(1,.35,.08)*Hot*a*8; return saturate(a*.95+dust)*Op;", {"UV": m.uv(), "Sd": m.scalar("Seed", 0), "Op": m.scalar("Opacity", 1), "Hot": m.scalar("Hot", 0)}, "float", {"Em": "float3"}); m.out(m.color("C", (.012, .010, .009, 1)), MP.MP_BASE_COLOR); m.out((h, "Em"), MP.MP_EMISSIVE_COLOR); m.out(h, MP.MP_OPACITY); m.out(m.const(.9), MP.MP_ROUGHNESS); m.done()
    # falling leaf: instanced, animated entirely in the vertex shader; custom data 0..2 = random
    m = Mat("M_FallLeaf", two_sided=True, shading_model=FOL, used_with_instanced_static_meshes=True); pr = m.n(E.MaterialExpressionPerInstanceRandom); op = m.n(E.MaterialExpressionObjectPositionWS); lp = m.n(E.MaterialExpressionWorldPosition); cam = m.n(E.MaterialExpressionCameraPositionWS)
    h = m.hlsl("float3 a=lerp(float3(.26,.085,.02),float3(.44,.24,.05),R); a=lerp(a,float3(.32,.03,.012),step(.85,frac(R*13.7))); Sub=a; return a;", {"R": pr}, "float3", {"Sub": "float3"})
    w = m.hlsl("float r=frac(sin(R*917.3)*4375.5), r2=frac(r*77.7), r3=frac(r*913.1); float3 B=float3(3200,3200,1400); float sp=70+70*r; float3 o=O+float3(T*(38+30*r2),T*(16+20*r3),-T*sp); float3 c=Cm-float3(0,0,250); float3 q=frac((o-c)/B+.5)*B-B*.5+c; q+=float3(sin(T*1.1+r*40),cos(T*.9+r2*40),0)*70; float3 l=W-O; float a=T*(1.5+2.5*r2)+r*40, b=T*(1+2*r3)+r2*30; float2 s=float2(sin(a),cos(a)); l.xz=float2(l.x*s.y-l.z*s.x,l.x*s.x+l.z*s.y); s=float2(sin(b),cos(b)); l.yz=float2(l.y*s.y-l.z*s.x,l.y*s.x+l.z*s.y); return q+l-W;", {"W": lp, "O": op, "R": pr, "T": m.time(), "Cm": cam}); m.out(h, MP.MP_BASE_COLOR); m.out((h, "Sub"), MP.MP_SUBSURFACE_COLOR); m.out(w, MP.MP_WORLD_POSITION_OFFSET); m.out(m.const(.5), MP.MP_ROUGHNESS); m.done()
    # drifting motes
    m = Mat("M_Mote", blend_mode=A, **base); pr = m.n(E.MaterialExpressionPerInstanceRandom); op = m.n(E.MaterialExpressionObjectPositionWS); lp = m.wp(); cam = m.n(E.MaterialExpressionCameraPositionWS); fw = m.n(E.MaterialExpressionCameraVectorWS); uv = m.uv()
    h = m.hlsl("float2 q=UV*2-1; float a=saturate(1-length(q)); float tw=.5+.5*sin(T*1.7+R*60); return lerp(float3(1,.72,.40),float3(1,.38,.08)*4,step(.86,R))*a*a*tw*I;", {"UV": uv, "R": pr, "T": m.time(), "I": m.scalar("Intensity", .5)})
    w = m.hlsl("float r=frac(sin(R*917.3)*4375.5), r2=frac(r*77.7); float3 B=float3(1800,1800,700); float3 o=O+float3(T*(12+14*r),T*(8+9*r2),T*(6+16*step(.86,R))); float3 c=Cm; float3 q=frac((o-c)/B+.5)*B-B*.5+c; q+=float3(sin(T*.6+r*40),cos(T*.5+r2*40),sin(T*.4+r*20))*35; float3 V=normalize(Cm-q); float3 X=normalize(cross(float3(0,0,1),V)), Y=cross(V,X); float s=(1.1+1.6*r2); return q+(X*(UV.x*2-1)+Y*(UV.y*2-1))*s-W;", {"W": lp, "O": op, "R": pr, "T": m.time(), "Cm": cam, "UV": uv}); m.out(h, MP.MP_EMISSIVE_COLOR); m.out(w, MP.MP_WORLD_POSITION_OFFSET); m.done()
    m = Mat("M_Ghost", blend_mode=A, shading_model=UNLIT, two_sided=False, used_with_skeletal_mesh=True); fr = m.n(E.MaterialExpressionFresnel, exponent=2.6, base_reflect_fraction=.03); h = m.hlsl("return C*(F*.55+.012)*Op;", {"F": fr, "C": m.color("Color", (.8, .85, 1, 1)), "Op": m.scalar("Opacity", 1)}); m.out(h, MP.MP_EMISSIVE_COLOR); m.done()
    m = Mat("M_Veil", blend_mode=A, shading_model=UNLIT, two_sided=False, used_with_skeletal_mesh=True); fr = m.n(E.MaterialExpressionFresnel, exponent=2.2, base_reflect_fraction=.04); h = m.hlsl(NOISE + "float n=N::f(W.xz*.035+float2(0,-T*.5)); return float3(1,.52,.14)*(F*.62+.012)*(.3+n*1.1);", {"F": fr, "W": m.wp(), "T": m.time()}); m.out(h, MP.MP_EMISSIVE_COLOR); m.done()
    # immobilise spell: golden rings wrapped around the target
    m = Mat("M_Seal", blend_mode=A, **base); h = m.hlsl(NOISE + "float2 q=UV*2-1; float r=length(q), th=atan2(q.y,q.x); float ring=smoothstep(.03,0,abs(r-.88))+smoothstep(.02,0,abs(r-.70)); float gl=step(.80,r)*0+step(.72,r)*step(r,.86)*step(.45,N::h(floor(float2(th*10+T*.0,r*22)))) * step(.25,frac(th*5+T*.25)); float n=N::f(q*4+T*.4); float sp=pow(saturate(1-abs(frac(th*1.5915+T*.15)-.5)*6),3)*smoothstep(.9,.1,r)*.0; return C*(ring*1.4+gl*.8+smoothstep(.95,.3,r)*n*.10)*Op*I;", {"UV": m.uv(), "T": m.time(), "C": m.color("Color", (1, .62, .16, 1)), "Op": m.scalar("Opacity", 1), "I": m.scalar("Intensity", 6)}); m.out(h, MP.MP_EMISSIVE_COLOR); m.done()


def instances():
    su = EAL.load_asset(DIR + "/M_Surface"); fo = EAL.load_asset(DIR + "/M_Foliage"); tx = lambda b: {"Diff": TX + b + "_D", "Nor": TX + b + "_N", "Arm": TX + b + "_M"}
    st = dict(Tiling=.36, VCAmt=1, Sat=.45, Grime=.55, MossAmt=.75, RoughA=.3, RoughB=1)
    inst("Stone", su, {**st, "Puddle": 1, "MossBias": -.06}, {"Tint": (1.25, 1.18, 1.06)}, tx("mossy_rock")); inst("Buddha", su, {**st, "Tiling": .11, "Grime": .85, "Streak": 1, "Sat": .5, "MossAmt": .9, "MossBias": .03, "VCAmt": 0, "NormalAmt": 1.2}, {"Tint": (.70, .66, .58)}, tx("worn_mossy_plasterwall"))
    inst("Brick", su, {**st, "Tiling": .5, "Sat": .3, "MossAmt": .8}, {"Tint": (.55, .55, .54)}, tx("worn_mossy_plasterwall")); inst("RoofTile", su, {**st, "Tiling": .9, "Sat": .25, "Grime": .6, "MossAmt": .85, "MossBias": -.13, "RoughA": .2, "RoughB": .85}, {"Tint": (.24, .26, .28)}, tx("worn_mossy_plasterwall")); inst("RoofStone", su, {**st, "Tiling": .6, "Sat": .25, "MossAmt": .8}, {"Tint": (.28, .30, .31)}, tx("worn_mossy_plasterwall"))
    pt = dict(Tiling=.55, VCAmt=1, Paint=1, Grime=.6, Streak=.8, MossAmt=.0, RoughA=.45, RoughB=1.0, Sat=.7)
    for n, c in (("WoodRed", (.26, .032, .018)), ("WoodGreen", (.035, .17, .115)), ("WoodBlue", (.035, .10, .20)), ("WoodPaint", (.045, .16, .15))): inst(n, su, pt, {"PaintColor": c, "Tint": (.75, .66, .58)}, tx("wood_peeling_paint_weathered"))
    inst("WoodDark", su, {**pt, "Paint": 0, "Sat": .8, "Tiling": .4}, {"Tint": (.42, .34, .27)}, tx("rough_wood")); inst("PlasterRed", su, {**st, "Tiling": .30, "Sat": .95, "Grime": .8, "Streak": 1, "MossAmt": .5}, {"Tint": (.62, .40, .36)}, tx("red_plaster_weathered"))
    inst("Gold", su, {**st, "Tiling": .8, "Sat": .2, "Metallic": 1, "MossAmt": 0, "Grime": .8, "RoughA": .25, "RoughB": .7}, {"Tint": (1.9, 1.20, .42)}, tx("worn_mossy_plasterwall")); inst("Bronze", su, {**st, "Tiling": .7, "Sat": .2, "Metallic": .9, "PatinaAmt": .9, "MossAmt": .25, "RoughA": .3, "RoughB": .8}, {"Tint": (.42, .27, .14)}, tx("rusty_metal_02"))
    inst("Cinnabar", su, {**st, "Sat": 0, "MossAmt": 0}, {"Tint": (.75, .06, .03)}, tx("mossy_rock")); inst("IncenseRed", su, {**st, "MossAmt": 0}, {"Tint": (.5, .05, .03)}, tx("mossy_rock")); inst("Rope", su, {**st, "Tiling": 8, "MossAmt": 0}, {"Tint": (.6, .45, .3)}, tx("rough_wood"))
    root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Art/ph/models/"; names = {}
    for a in sorted(os.listdir(root)):
        for f in os.listdir(root + a + "/textures"):
            if "_diff_" in f and "dry" not in f and a not in ("moss_01", "nettle_plant", "grass_bermuda_01"): names[f.split("_diff_")[0]] = a
    leafy = {"fir_tree_01_twig": dict(b=1.0, a=(.80, .86, .70), c=(1.05, 1.0, .72), w=9), "fir_sapling_medium_twigs": dict(b=1.15, a=(.8, .88, .7), c=(1.1, 1.05, .7), w=8), "fir_sapling_twigs": dict(b=1.1, a=(.85, .9, .7), c=(1.1, 1.0, .7), w=5), "pine_sapling_small_twig": dict(b=1.0, a=(.85, .9, .7), c=(1.1, 1.0, .7), w=5), "island_tree_01_leaves": dict(b=1.15, a=(1.15, .92, .42), c=(1.75, .92, .26), w=16), "island_tree_02_leaves": dict(b=1.2, a=(1.3, .85, .34), c=(2.0, .82, .20), w=16), "jacaranda_tree_leaves": dict(b=1.1, a=(.95, .95, .6), c=(1.35, 1.0, .45), w=16), "tree_small_02_leaves": dict(b=1, a=(1, 1, .7), c=(1.3, 1, .5), w=14),
             "fern_02": dict(b=.72, a=(.8, .9, .7), c=(1.1, 1.0, .6), w=5), "shrub_01": dict(b=.8, a=(1, 1, .8), c=(1, 1, .8), w=4), "shrub_02": dict(b=.8, a=(1, .9, .7), c=(1.2, .9, .6), w=6), "shrub_03": dict(b=.8, a=(.9, .9, .7), c=(1.1, 1, .7), w=5), "shrub_04": dict(b=.8, a=(1, 1, .8), c=(1, 1, .8), w=4), "grass_medium_01": dict(b=1.0, a=(.85, .92, .55), c=(1.25, 1.05, .55), w=7), "grass_medium_02": dict(b=.95, a=(.9, .95, .55), c=(1.35, 1.05, .55), w=9)}
    for n in names:
        if n in leafy: q = leafy[n]; inst(n, fo, {"Bright": q["b"], "WindAmt": q["w"]}, {"TintA": q["a"], "TintB": q["c"]}, tx(n))
        else: big = any(k in n for k in ("cliff", "mountain", "rock_face")); red = "root_cluster" in n; inst(n, su, dict(Tiling=1, VCAmt=0, Sat=.45 if big or red else .7, Grime=.45, Streak=.7, MossAmt=.0 if "wooden" in n else .95, MossBias=.12 if big else .16 if "rock" in n or "boulder" in n else .02, RoughA=.2, RoughB=1), {"Tint": (.60, .58, .54) if big else (.55, .5, .45) if red else (.80, .78, .74)}, tx(n))
    for n, s in (("fir_tree_01_dead_branches", "fir_tree_01_bark"), ("fir_tree_01_trunk_c", "fir_tree_01_trunk_b" if "fir_tree_01_trunk_c" not in names else "fir_tree_01_trunk_c"), ("fir_sapling_medium_branches_dead", "fir_sapling_medium_branches"), ("tree_small_02_trunk", "tree_small_02"), ("tree_small_02_branches", "tree_small_02_branch"), ("wooden_lantern_01_glass", "wooden_lantern_01")):
        if s in names or n in names: inst(n, su, dict(Tiling=1, VCAmt=0, Sat=.8, Grime=.4, MossAmt=.6), {"Tint": (.8, .78, .74)}, tx(s))
    unreal.log("TM materials %d scans" % len(names))


J = dict(surface=surface, ground=ground, foliage=foliage, dryleaf=dryleaf, cloth=cloth, peak=peak, glow=glow, fx=fx, instances=instances)
for k in (os.environ.get("TM_MAT") or ",".join(J)).split(","): J[k](); unreal.log("TM mat " + k)
