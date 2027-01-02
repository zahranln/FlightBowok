#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "ArcadeMode.generated.h"

UCLASS()
class AArcadeMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AArcadeMode();
	virtual void StartPlay() override;
};
