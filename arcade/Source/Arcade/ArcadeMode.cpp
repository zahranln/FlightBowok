#include "ArcadeMode.h"
#include "ArcadeHUD.h"
#include "Dunia.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"
#include "JetPawn.h"
#include "Kapal.h"

AArcadeMode::AArcadeMode()
{
	DefaultPawnClass = AJetPawn::StaticClass();
	HUDClass = AArcadeHUD::StaticClass();
}

void AArcadeMode::StartPlay()
{
	GetWorldSettings()->bEnableWorldBoundsChecks = false; // petanya lebih lebar dari batas bawaan Unreal (21 km)
	GetWorld()->SpawnActor<ADunia>();
	GetWorld()->SpawnActor<AKapal>();
	Super::StartPlay();
}
