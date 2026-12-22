"""The move list: which motion-capture clip each move uses, when it hits, how far it travels, what it triggers.
Times are seconds of the source clip; hit windows come from the measured speed of the weapon tip (Tools/hitframes.py)."""
import json, os
W = "/Game/ParagonSunWukong/Characters/Heroes/Wukong/"; G = "/Game/ParagonGrux/Characters/Heroes/Grux/"; WF = "/Game/ParagonSunWukong/FX/Particles/Wukong/"; GS = WF + "Skins/GreatSage/FX/P_Wukong_GreatSage_"; GF = "/Game/ParagonGrux/FX/Particles/Abilities/"
def hit(t0, t1, dmg, poise=10, reach=190, arc=70, **k): return dict(t0=t0, t1=t1, dmg=dmg, poise=poise, reach=reach, arc=arc, **k)
def mv(clip, a=0, b=None, **k):
    d = dict(clip=clip); d['from'] = a
    if b is not None: d['to'] = b
    if 'in_' in k: d['in'] = k.pop('in_')
    d.update(k); return d
def rec(clip, b): return mv(clip, 0, b, cancel=0.0, in_=.12, out=.30)
hero = {
    # light chain: the five clips were captured as one phrase, each has its own recovery
    "Light1": mv("Primary_Melee_A_Slow", 0, .62, in_=.07, speed=[[0, .62], [.10, .95], [.20, 1.05]], cancel=.33, then="Rec1", turn=900, lunge=[[.02, .17, 95]], hits=[hit(.11, .20, 21, 9)], cues=[[.07, "s:Swing1"], [.09, "v:Swing", "head", .6]]),
    "Light2": mv("Primary_Melee_B_Slow", 0, .62, in_=.07, speed=[[0, .55], [.09, .95], [.20, 1.05]], cancel=.33, then="Rec2", turn=700, lunge=[[.02, .17, 85]], hits=[hit(.10, .20, 21, 9)], cues=[[.06, "s:Swing2"]]),
    "Light3": mv("Primary_Melee_C_Slow", 0, .70, in_=.07, speed=[[0, .72], [.15, .95], [.26, 1.05]], cancel=.42, then="Rec3", turn=700, lunge=[[.04, .22, 120]], hits=[hit(.16, .26, 27, 12, 225, 80)], cues=[[.11, "s:Swing3"], [.12, "v:Attack", "head", .7]]),
    "Light4": mv("Primary_Melee_D_Slow", 0, .85, in_=.07, speed=[[0, .85], [.22, 1.0], [.36, .9]], cancel=.60, then="Rec4", turn=600, lunge=[[.05, .30, 170]], hits=[hit(.02, .05, 12, 5, 210, 70), hit(.26, .35, 34, 18, 235, 55, heavy=0)], cues=[[.02, "s:Swing2"], [.22, "s:Swing4"], [.20, "v:Swing", "head", .8], [.335, "dust", "tip", 1.0], [.335, "s:Stomp1", "tip", .7], [.335, "shake", "", .18]]),
    "Light5": mv("Primary_Melee_E_Slow", 0, .78, in_=.07, speed=[[0, .48], [.09, .9], [.18, 1.0]], cancel=.52, then="Rec5", turn=600, lunge=[[.02, .16, 150]], hits=[hit(.10, .19, 46, 30, 225, 85, heavy=1)], cues=[[.05, "s:Swing4"], [.06, "v:Attack", "head", 1.0]]),
    "Rec1": rec("Primary_Melee_A_Slow_Recovery", 1.25), "Rec2": rec("Primary_Melee_B_Slow_Recovery", .95), "Rec3": rec("Primary_Melee_C_Slow_Recovery", 1.15), "Rec4": rec("Primary_Melee_D_Slow_REcovery", 1.55), "Rec5": rec("Primary_Melee_E_Slow_Recovery", 1.2),
    "SprintHit": mv("Primary_Melee_Air", 0, .55, in_=.06, speed=[[0, .8], [.24, .9]], cancel=.40, then="Rec4", arc=[[0, .42, 95]], lunge=[[0, .30, -520]], hits=[hit(.15, .23, 34, 16, 215, 60)], cues=[[.10, "s:Swing4"], [.08, "v:Attack", "head", .9]]),
    "AirLight": mv("Primary_Melee_Air", 0, .7, in_=.05, cancel=.45, hits=[hit(.15, .23, 26, 12, 215, 75)], cues=[[.10, "s:Swing3"]]),
    # charged smash, by stored focus: 0-1 leaping chop, 2 somersault slam, 3 the staff grows
    "Charge": mv("RMB_Targeting_Start", 0, .2, in_=.12, rate=.7, cancel=.05, turn=400),
    "Smash1": mv("Primary_Melee_D_Slow", .05, 1.05, in_=.08, speed=[[0, .62], [.21, 1.0], [.36, .8]], cancel=.72, then="Rec4", super=1, turn=500, arc=[[.05, .33, 45]], lunge=[[.06, .30, -330]], hits=[hit(.25, .36, 62, 42, 245, 60, heavy=1)], cues=[[.12, "v:Heavy", "head", 1], [.20, "s:Swing4"], [.335, "slam", "tip", .75]]),
    "Smash2": mv("Q_Flip_Fwd", .04, .60, in_=.07, rate=1.25, cancel=.60, then="Smash2b", super=1, turn=500, arc=[[.05, .60, 150]], lunge=[[.10, .60, -620]], cues=[[.05, "v:Heavy", "head", 1], [.10, "s:Whirl"], [.05, "ghost", "", .5], [.25, "ghost", "", .5], [.42, "ghost", "", .4]]),
    "Smash2b": mv("Q_Slam", .03, 1.45, in_=.05, speed=[[0, .8], [.18, .55], [.5, 1.0]], cancel=.62, super=1, out=.35, hits=[hit(.11, .22, 88, 60, 90, 180, heavy=2, aoe=1, r=290)], cues=[[.05, "s:Swing4"], [.13, "slam", "", 1.05], [.13, "fx:Slam", "", 1.0]]),
    "Smash3": mv("RMB_Push", 0, 1.35, in_=.07, speed=[[0, .5], [.10, .9], [.16, .55], [.30, .75], [.62, 1.0]], cancel=.86, super=1, out=.35, turn=260, hits=[hit(.115, .34, 120, 85, 860, 13, heavy=2)], cues=[[.03, "v:Heavy", "head", 1], [.09, "s:Swing4"], [.12, "s:Slam", "", .9], [.12, "shake", "", .8], [.12, "fx:Extend", "tip", 1.0], [.60, "s:Whirl", "", .6]]),
    # movement
    "DodgeF": mv("Q_Flip_Fwd", .10, .66, in_=.05, rate=1.42, cancel=.56, out=.20, turn=2000, arc=[[.10, .60, -38]], cues=[[.13, "v:Jump", "head", .45]]),
    "DodgeB": mv("Q_Flip_Bwd", .02, .72, in_=.05, rate=1.55, cancel=.58, out=.20, turn=2000, cues=[[.05, "v:Jump", "head", .45]]),
    "Jump": mv("Jump_Start", 0, .23, in_=.05, out=.12, cancel=.05),
    "Spell": mv("Cast", 0, 1.10, in_=.08, rate=1.25, cancel=.78, out=.3, cues=[[.15, "s:Swing2"], [.30, "fx:Eyes", "head", 1.0], [.30, "shake", "", .15]]),
    "CloneCast": mv("Cast", 0, 1.10, in_=.08, rate=1.15, cancel=.80, out=.3, cues=[[.15, "s:Swing2"], [.2, "v:Laugh", "head", .8]]),
    "Drink": mv("Cast", .02, 1.10, in_=.15, rate=.80, cancel=.95, out=.3),
    # taking blows (additive clips layered over the stance)
    "HitF": mv("HitReact_Front", 0, .86, in_=.03, rate=1.1, cancel=.38), "HitB": mv("HitReact_Back", 0, .95, in_=.03, rate=1.1, cancel=.38), "HitL": mv("HitReact_Left", 0, .95, in_=.03, rate=1.1, cancel=.38), "HitR": mv("HitReact_Right", 0, .95, in_=.03, rate=1.1, cancel=.38),
    "Knock": mv("Knockback", 0, .62, in_=.06, cancel=.62, then="GetUp", arc=[[0, .55, 55]]), "GetUp": mv("Jump_Recovery", .10, 1.55, in_=.10, rate=1.25, cancel=.55, out=.3, cues=[[.12, "dust", "", .8]]),
    "Death": mv("Stun_Start", 0, 1.66, in_=.08, rate=.85, hold=1, cues=[[.55, "s:Clang", "", .4], [.8, "dust", "", .6]]),
    "Enter": mv("LevelStart", .0, 4.75, in_=.0, rate=1.0, cancel=4.0, out=.5, arc=[[-.30, .30, 420]], cues=[[.30, "slam", "", .55], [1.95, "s:Swing2"], [2.35, "s:Swing3"], [2.65, "s:Swing3"], [2.85, "s:Swing4"], [3.0, "v:Attack", "head", .7]]),
    "Win": mv("Emote_StaffSpin", 0, 7.0, in_=.35, out=.5, cues=[[t, "s:Swing%d" % (1 + i % 3), "", .5] for i, t in enumerate((1.85, 2.15, 2.45, 2.8, 3.05, 5.35, 6.05, 6.3))]),
}
g = lambda n: [G + "Sounds/SoundWaves/Grux_Effort_%s_0%d" % (n, i) for i in (1, 2, 3)]; w = lambda n: ["/Game/ParagonSunWukong/Audio/Wavs/Wukong_Effort_%s_01%d" % (n, i) for i in range(5)]
boss = {
    "A1": mv("PrimaryAttack_LA", 0, 1.0, in_=.16, speed=[[0, .30], [.12, .55], [.20, .95], [.34, .8]], cancel=.56, out=.40, turn=150, lunge=[[.12, .30, 150]], hits=[hit(.21, .33, 30, 10, 265, 85, heavy=0)], cues=[[.05, "v:Swing"], [.17, "s:Swing4"], [.24, "dust", "", .5]]),
    "A2": mv("PrimaryAttack_RA", 0, 1.0, in_=.14, speed=[[0, .36], [.14, .6], [.19, .95], [.34, .8]], cancel=.56, out=.40, turn=140, lunge=[[.10, .27, 150]], hits=[hit(.20, .31, 30, 10, 265, 85)], cues=[[.06, "v:Attack"], [.16, "s:Swing4"]]),
    "A3": mv("DoublePain", 0, .86, in_=.16, speed=[[0, .30], [.22, .42], [.33, 1.0], [.46, .45]], cancel=.80, out=.45, turn=120, lunge=[[.26, .40, 190]], hits=[hit(.345, .46, 44, 20, 285, 65, heavy=1)], cues=[[.10, "v:Heavy"], [.31, "s:Swing4"], [.42, "slam", "tip", .70], [.42, "fx:Smash", "tip", 1.0]]),
    "Slam": mv("Stampede_Knockup", 0, 1.45, in_=.18, speed=[[0, .22], [.14, .40], [.24, 1.0], [.40, .7], [.80, 1.0]], cancel=1.05, out=.45, turn=130, lunge=[[.14, .34, 210]], hits=[hit(.26, .39, 58, 25, 175, 180, heavy=2, aoe=1, r=215)], cues=[[.05, "v:Heavy"], [.22, "s:Swing4"], [.345, "slam", "tip", 1.15], [.345, "fx:Smash", "tip", 1.3]]),
    "Spin": mv("PrimaryAttack_FourStrikes", .02, 3.40, in_=.18, speed=[[0, .50], [.16, 1.15], [.42, 1.35], [.95, 1.05], [1.25, 1.45], [1.95, 1.05], [2.2, 1.45], [2.75, 1.05], [3.05, .9]], cancel=3.15, out=.45, turn=190, lunge=[[.10, .32, 90], [.92, 1.18, 130], [1.88, 2.1, 130], [2.7, 2.98, 150]], hits=[hit(.17, .36, 24, 8, 255, 95), hit(.96, 1.20, 24, 8, 255, 95), hit(1.95, 2.14, 24, 8, 255, 95), hit(2.77, 3.0, 36, 12, 265, 95, heavy=1)], cues=[[.12, "s:Swing4"], [.92, "s:Swing4"], [1.92, "s:Swing4"], [2.74, "s:Swing4"], [.05, "v:Heavy"], [1.8, "v:Attack"], [2.6, "v:Heavy"]]),
    "Rush": mv("Stampede", 0, .69, in_=.20, rate=.95, cancel=.69, then="Rush2", super=1, turn=75, lunge=[[.14, .69, 520]], hits=[hit(.16, .69, 34, 15, 120, 70, heavy=1)], cues=[[.02, "v:Heavy"], [.18, "s:Stomp1"], [.36, "s:Stomp2"], [.55, "s:Stomp1"], [.2, "dust", "", 1.0], [.4, "dust", "", 1.0], [.6, "dust", "", 1.0], [.3, "shake", "", .2]]),
    "Rush2": mv("Stampede", 0, .69, in_=.04, rate=1.05, cancel=.62, super=1, turn=55, out=.35, lunge=[[0, .62, 560]], hits=[hit(.02, .60, 34, 15, 120, 70, heavy=1)], cues=[[.02, "s:Stomp2"], [.2, "s:Stomp1"], [.4, "s:Stomp2"], [.1, "dust", "", 1.0], [.35, "dust", "", 1.0], [.55, "dust", "", 1.0]]),
    "Leap": mv("Jump_Start", 0, .33, in_=.16, speed=[[0, .20], [.09, .9]], cancel=.33, then="Leap2", super=1, turn=200, cues=[[.04, "v:Jump"], [.12, "dust", "", 1.2], [.12, "s:Stomp1"]]),
    "Leap2": mv("Attack_Melee_Air", 0, .34, in_=.10, rate=.52, cancel=.34, then="Leap3", super=1, turn=160, arc=[[-.12, .32, 330]], lunge=[[0, .30, -900]], hits=[hit(.17, .33, 40, 15, 200, 55, heavy=1)], cues=[[.14, "s:Swing4"], [.12, "v:Heavy"]]),
    "Leap3": mv("Jump_Land", .06, .88, in_=.05, speed=[[0, .8], [.2, .6], [.5, 1.0]], cancel=.78, out=.4, hits=[hit(.06, .16, 52, 25, 60, 180, heavy=2, aoe=1, r=300)], cues=[[.075, "slam", "", 1.35], [.075, "fx:Quake", "", 1.3]]),
    "Roar": mv("Ultimate_Roar", 0, 1.38, in_=.20, speed=[[0, .6], [.42, .22], [.95, .8]], cancel=1.36, out=.5, super=1, cues=[[.34, "slam", "", .9], [.42, "v:Roar"], [.42, "s:Roar", "head", .8], [.45, "shake", "", .6], [.55, "shake", "", .6], [.65, "shake", "", .5], [.44, "fx:Roar", "head", 1.2]]),
    "Rise": mv("LevelStart", .62, 4.9, in_=.0, rate=1.0, cancel=4.8, out=.5, cues=[[2.05, "s:Stomp1"], [2.6, "s:Stomp2"], [1.4, "v:Laugh"]]),
    "Hit": mv("HitReact_Front", 0, .86, in_=.03, cancel=.6), "Stun": mv("Stun_Idle", 0, 5.2, in_=.30, out=.45, cues=[[.1, "v:PainHeavy"]]),
    "Death": mv("Death_A", 0, 1.66, in_=.10, speed=[[0, .8], [.8, .7]], hold=1, cues=[[.78, "slam", "", .9], [.78, "s:Stomp1", "", 1]]),
}
chain = lambda *n, **k: dict(b=list(n), **k)
kit = dict(
    hero=dict(mesh=W + "Skins/GreatSage/Meshes/Wukong_GreatSage", lib=W + "Animations/", tip="weapon_r", tipoff=[0, -112, 0], base="weapon_r", baseoff=[0, -44, 0], head="head",
        clips={"Idle": "Idle", "JogF": ["Jog_Fwd", 495], "JogB": ["Jog_Bwd", 475], "JogL": ["Jog_Left", 528], "JogR": ["Jog_Right", 552], "Fall": "Q_Fall_Loop"},
        chains=[chain(*["tail_0%d" % i for i in range(2, 8)], k=.22, d=.90, g=.35)],
        fx={"Hit": GS + "Primary_Impact", "HitFire": GS + "Primary_ImpactFirey", "Slam": GS + "DJO_StaffImpact", "Quake": GS + "DJO_Radius", "Extend": WF + "Abilities/Poke/FX/p_StaffExtend_Shockwave", "CloneIn": GS + "ULT_CloneSpawn", "CloneOut": GS + "ULT_CloneDespawn", "Eyes": GS + "Toggle_Burst_GoldenEyes"},
        voice={"Swing": w("Swing"), "Attack": w("Attack"), "Heavy": w("Ability_Q") + w("Ability_RMB"), "Jump": w("Jump"), "Pain": w("Pain"), "PainHeavy": w("PainHeavy"), "Death": w("Death"), "Laugh": w("Laugh")}, moves=hero),
    boss=dict(mesh=G + "Skins/Tier_2/Grux_Qilin/Meshes/GruxQilin", scale=1.25, lib=G + "Animations/", tip="weapon_r", tipoff=[0, -150, 0], base="weapon_r", baseoff=[0, -80, 0], tip2="weapon_l", tip2off=[0, 150, 0], base2off=[0, 80, 0], head="head", mats=[G + "Skins/Tier_2/Grux_Qilin/Materials/M_Grux_Qilin_Gear"],
        clips={"Idle": "Idle", "JogF": ["Jog_Fwd", 402], "JogB": ["Jog_Bwd", 396], "JogL": ["Jog_Lft", 402], "JogR": ["Jog_Rgt", 402], "Fall": "Jump_Loop"},
        chains=[chain(*["whisker_%s_0%d" % (s, i) for i in range(1, 9)], k=.20, d=.90, g=.25) for s in "lr"],
        fx={"Smash": GF + "Primary/FX/P_Grux_Melee_ShockwaveImpact", "Hit": GF + "Primary/FX/P_Grux_Melee_SucessfulImpact", "Quake": GF + "HardKnocks/FX/P_Hardknocks_AOE", "Roar": GF + "Ultimate/FX/Rework/P_GruxUlt_Roar"},
        voice={"Swing": g("Swing"), "Attack": g("Attack"), "Heavy": g("Ability_Q") + g("Ability_RMB"), "Jump": g("JumpHeavy"), "Pain": g("Pain"), "PainHeavy": g("PainHeavy"), "Death": g("Death"), "Laugh": g("Laugh"), "Roar": g("Ability_Ultimate")}, moves=boss))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); json.dump(kit, open('Content/Tianming/Data/moves.json', 'w'), indent=1); print(len(hero), len(boss), 'moves')
