// Langit, matahari, awan, laut, dan kepulauan. Semuanya dibuat kode waktu game mulai, bentuk pulaunya dari Peta.h
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Dunia.generated.h"

UCLASS()
class ADunia : public AActor
{
	GENERATED_BODY()

public:
	ADunia();
	virtual void BeginPlay() override;

private:
	void Mendung();
	void Pulau();
	void Bangunan();

	UPROPERTY() class USceneComponent* Akar;
	UPROPERTY() class UDirectionalLightComponent* Matahari;
	UPROPERTY() class USkyLightComponent* CahayaLangit;
	UPROPERTY() class USkyAtmosphereComponent* Udara;
	UPROPERTY() class UVolumetricCloudComponent* Gumpalan;
	UPROPERTY() class UExponentialHeightFogComponent* Kabut;
	UPROPERTY() class UPostProcessComponent* Warna;
	UPROPERTY() class UStaticMeshComponent* Laut;
	UPROPERTY() class UStaticMesh* Kubus;
};
