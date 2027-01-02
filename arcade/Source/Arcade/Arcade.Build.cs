using UnrealBuildTool;

public class Arcade : ModuleRules
{
	public Arcade(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "ProceduralMeshComponent", "Json", "ImageWrapper", "RenderCore", "RHI", "AudioMixer" });
	}
}
