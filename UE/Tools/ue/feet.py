import unreal
EAL = unreal.EditorAssetLibrary
for d, L in (("/Game/ParagonSunWukong/Characters/Heroes/Wukong/Animations/", "Jog_Fwd Jog_Bwd Jog_Left Jog_Right"), ("/Game/ParagonGrux/Characters/Heroes/Grux/Animations/", "Jog_Fwd Jog_Bwd Jog_Lft Jog_Rgt TravelMode_Fwd")):
    for a in L.split():
        p = [[float(q) for q in s.split()] for s in unreal.TMImport.track_point(EAL.load_asset(d + a), "foot_l", unreal.Vector(0, 0, 0)).split(";") if s]; z0 = min(q[2] for q in p); v = sorted(((p[i + 1][0] - p[i][0]) ** 2 + (p[i + 1][1] - p[i][1]) ** 2) ** .5 * 60 for i in range(len(p) - 1) if p[i][2] < z0 + 3.5); print("TM foot %s %.0f n%d z0 %.0f" % (a, v[len(v) // 2] if v else 0, len(v), z0))
