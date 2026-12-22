"""Imports textures, sounds and .mbin meshes that are newer than their assets. TM_ONLY=folder,... limits the mesh folders; TM_TEXONLY=1 skips meshes."""
import unreal, os
P = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()); ART = P + "Art/"; only = os.environ.get("TM_ONLY", "")
def newer(src, pkg):
    f = P + "Content/" + pkg[len("/Game/"):] + ".uasset"; return not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(src)
def tex(f, n, kind, clamp=False):
    pkg = "/Game/Tianming/Textures/" + n
    if newer(f, pkg): unreal.log("TM tex %s %s" % (n, "ok" if unreal.TMImport.import_texture(f, pkg, kind, clamp) else "FAILED"))
def textures():
    d = ART + "ph/tex/"
    for a in sorted(os.listdir(d)):
        for s, t, k in (("Diffuse", "D", 0), ("nor_dx", "N", 1), ("arm", "M", 2)):
            for x in (".jpg", ".png"):
                if os.path.exists(d + a + "/" + s + x): tex(d + a + "/" + s + x, "T_%s_%s" % (a, t), k)
    d = ART + "ph/models/"
    for a in sorted(os.listdir(d)):
        if a in ("moss_01", "nettle_plant", "grass_bermuda_01"): continue
        for f in sorted(os.listdir(d + a + "/textures")):
            b = f.rsplit(".", 1)[0]
            for s, t, k in (("_diff_", "D", 0), ("_nor_gl_", "N", 5), ("_arm_", "M", 2)):
                if s in b: tex(d + a + "/textures/" + f, "T_%s_%s" % (b.split(s)[0], t), k)
    d = ART + "tex/"
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []: n = f.rsplit(".", 1)[0]; tex(d + f, n, 1 if n.endswith("_N") else 2 if n.endswith("_M") else 4 if n.startswith("UI_") else 0, n.startswith("UI_"))
def sounds():
    d = ART + "wav/"
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        n = f[:-4]; pkg = "/Game/Tianming/Audio/" + n
        if f.endswith(".wav") and newer(d + f, pkg): unreal.log("TM wav %s %s" % (n, "ok" if unreal.TMImport.import_wav(d + f, pkg, "_Loop" in n, "_Loop" in n) else "FAILED"))
def meshes():
    root = ART + "mesh/"
    for folder in sorted(os.listdir(root)):
        if only and folder not in only.split(","): continue
        for f in sorted(os.listdir(root + folder)):
            n = f[:-5]; pkg = "/Game/Tianming/Meshes/%s/%s" % (folder, n)
            if not f.endswith(".mbin") or not newer(root + folder + "/" + f, pkg): continue
            nan = folder != "fx"; col = 0
            if folder == "temple": col = 0 if any(k in n for k in ("Ribbon", "Candles")) else 2 if any(k in n for k in ("Lantern", "Stele", "Censer", "WallB", "WallC", "Rubble")) else 1
            if folder == "world" and "Ground" in n: col = 1
            if folder == "ph": col = 3 if "tree" in n and "dead" not in n and "stump" not in n else 1 if any(k in n for k in ("rock", "boulder", "cliff", "mountain", "trunk", "stump")) else 0
            unreal.log("TM mesh %s %s" % (n, "ok" if unreal.TMImport.import_mbin(root + folder + "/" + f, pkg, nan, col, 1.0, "/Game/Tianming/Materials") else "FAILED"))
if not only: textures(); sounds()
if not os.environ.get("TM_TEXONLY"): meshes()
unreal.log("TM import done")
