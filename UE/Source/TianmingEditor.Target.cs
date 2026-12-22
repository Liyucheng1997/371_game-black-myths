using UnrealBuildTool;
public class TianmingEditorTarget : TargetRules
{
	public TianmingEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.AddRange(new string[] { "Tianming", "TianmingEd" });
	}
}
