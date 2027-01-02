#pragma once
#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "ArcadeHUD.generated.h"

UCLASS()
class AArcadeHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

private:
	void Tulis(const FString& Teks, float X, float Y, float Besar, float Rata, const FLinearColor& Warna);
};
