import unreal
p = "/Game/Tianming/Maps/BlackWind"
if not unreal.EditorAssetLibrary.does_asset_exist(p):
    s = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); print("TM map", s.new_level(p)); s.save_current_level()
