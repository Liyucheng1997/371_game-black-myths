using UnrealBuildTool;
public class TianmingEd : ModuleRules
{
	public TianmingEd(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "UnrealEd", "AssetRegistry",
			"MeshDescription", "StaticMeshDescription", "SkeletalMeshDescription", "PhysicsCore", "RenderCore", "RHI", "ImageCore" });
	}
}
