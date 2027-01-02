using UnrealBuildTool;

public class ArcadeEditorTarget : TargetRules
{
	public ArcadeEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.V2;
		ExtraModuleNames.Add("Arcade");
	}
}
