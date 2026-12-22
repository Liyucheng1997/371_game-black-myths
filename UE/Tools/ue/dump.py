import unreal, os
EAL = unreal.EditorAssetLibrary; P = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Saved/"
W = "/Game/ParagonSunWukong/Characters/Heroes/Wukong/"; G = "/Game/ParagonGrux/Characters/Heroes/Grux/"
o = open(P + "dump.txt", "w", encoding="utf8")
for n in (W + "Meshes/Wukong", W + "Skins/GreatSage/Meshes/Wukong_GreatSage", W + "Skins/Royal/Meshes/Wukong_Royal", G + "Meshes/Grux", G + "Skins/Tier_2/Grux_Qilin/Meshes/GruxQilin", G + "Skins/Tier_1/War_Chief/Meshes/GruxWarchief"): o.write("### %s\n%s\n" % (n, unreal.TMImport.dump_mesh(EAL.load_asset(n))))
for d, m, b in ((W, W + "Meshes/Wukong", "weapon_r"), (G, G + "Meshes/Grux", "weapon_r")):
    M = EAL.load_asset(m)
    for a in sorted(EAL.list_assets(d + "Animations", False)):
        s = EAL.load_asset(a.split(".")[0])
        if isinstance(s, unreal.AnimSequence): o.write("ANIM %s %s\n" % (a.split("/")[-1].split(".")[0], unreal.TMImport.dump_anim(s, M, "pelvis", 5)))
o.close(); print("TM dump done")
