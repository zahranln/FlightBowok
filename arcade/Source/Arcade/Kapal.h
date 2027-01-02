// Kapal induk: model dari Glb.h. Penahan semburan, pengait katapel, dan kawatnya digerakkan mengikuti Dek.h
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Kapal.generated.h"

UCLASS()
class AKapal : public AActor
{
	GENERATED_BODY()

public:
	AKapal();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

private:
	class UProceduralMeshComponent* Buat(const struct FGlbNode& N, const TArray<class UMaterialInterface*>& Bahan);

	UPROPERTY() class USceneComponent* Akar;
	UPROPERTY() class UProceduralMeshComponent* Tahan[2];
	UPROPERTY() class UProceduralMeshComponent* Kait[2];
	UPROPERTY() class UProceduralMeshComponent* Kawat[9]; // kiri dan kanan tiap kawat, lalu kait ekor jet
	FTransform AsalTahan[2], AsalKait[2];
	FVector Tengah[4]; // titik tengah tiap kawat (cm, dunia): di garis tengah, atau di kait ekor jet
};
