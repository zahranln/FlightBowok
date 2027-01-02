using UnrealBuildTool;

public class ArcadeTarget : TargetRules
{
	public ArcadeTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.V2;
		ExtraModuleNames.Add("Arcade");
	}
}
