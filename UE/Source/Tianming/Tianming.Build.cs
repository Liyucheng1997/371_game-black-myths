using UnrealBuildTool;
public class Tianming : ModuleRules
{
	public Tianming(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicIncludePaths.Add(ModuleDirectory);
		PublicDependencyModuleNames.AddRange(new string[] {
			"Core", "CoreUObject", "Engine", "InputCore", "PhysicsCore", "Chaos",
			"Slate", "SlateCore", "Json", "JsonUtilities", "RenderCore", "RHI", "AudioMixer", "ApplicationCore", "AnimGraphRuntime", "AnimationCore", "ProceduralMeshComponent", "Niagara"
		});
	}
}
