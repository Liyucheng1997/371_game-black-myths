"""moves.json for looking at raw clips: view_moves.py hero|boss clip clip ... [mesh=path]"""
import json, sys
W = "/Game/ParagonSunWukong/Characters/Heroes/Wukong/"; G = "/Game/ParagonGrux/Characters/Heroes/Grux/"; who = sys.argv[1]; clips = [a for a in sys.argv[2:] if '=' not in a]; opt = dict(a.split('=') for a in sys.argv[2:] if '=' in a)
hero = dict(mesh=W + opt.get('hmesh', "Skins/GreatSage/Meshes/Wukong_GreatSage"), lib=W + "Animations/", tip="weapon_r", tipoff=[0, -112, 0], base="weapon_r", baseoff=[0, 0, 0], head="head", clips={"Idle": "Idle", "JogF": "Jog_Fwd"}, moves={})
boss = dict(mesh=G + opt.get('bmesh', "Skins/Tier_2/Grux_Qilin/Meshes/GruxQilin"), lib=G + "Animations/", tip="weapon_r", tipoff=[0, -150, 0], base="weapon_r", baseoff=[0, -30, 0], tip2="weapon_l", tip2off=[0, 150, 0], base2off=[0, 30, 0], head="head", scale=1.25, clips={"Idle": "Idle", "JogF": "Jog_Fwd"}, moves={})
(hero if who == 'hero' else boss)['moves'] = {"v%02d_%s" % (i, c): dict(clip=c, **{'in': .02}, out=.1) for i, c in enumerate(clips)}
json.dump(dict(hero=hero, boss=boss), open("Content/Tianming/Data/moves.json", "w"), indent=1)
