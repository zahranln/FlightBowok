// Jet yang diterbangkan pemain: fisika dari Fisika.h, model dari Glb.h, kamera dan tombol seperti di mode bumi
#pragma once
#include "CoreMinimal.h"
#include "Fisika.h"
#include "GameFramework/Pawn.h"
#include "JetPawn.generated.h"

UCLASS()
class AJetPawn : public APawn
{
	GENERATED_BODY()

public:
	AJetPawn();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

	FString NamaJet() const;
	FString Kredit() const;
	FVector KeUnreal(const Fisika::Vek& V) const { return FVector((float)V.x, (float)-V.y, (float)V.z) * 100; }

	Fisika::Jet J;
	FString Kabar; // pesan besar di layar, misalnya waktu jatuh
	bool bBantuan = true;
	bool bTanpaBatas = false; // fps tidak dibatasi (tombol P), diingat di GameUserSettings.ini

private:
	void Pilih(int32 N);
	void Mulai(bool bLandasan);
	Fisika::Kendali Tombol(class APlayerController* PC, float Dt);
	void Gerakkan();
	void Kamera(float Dt);
	void Uji(float Dt);
	void BatasFps();

	UPROPERTY() class USceneComponent* Akar;
	UPROPERTY() class UCameraComponent* Mata;
	UPROPERTY() TMap<FName, class USceneComponent*> Bagian;
	UPROPERTY() TArray<class UMaterialInstanceDynamic*> Panas; // bagian nosel yang menyala waktu afterburner
	UPROPERTY() TArray<class UMaterialInstanceDynamic*> Api;
	TMap<FName, FTransform> Asal;
	int32 Nomor = 0, Pandangan = 0;
	bool bJatuh = false;
	Fisika::Vek CamF, CamU; // arah kamera, menyusul arah jet pelan-pelan
	float Putar = 0, Tunduk = 0, Umur = 0;
	// mode uji (-uji di baris perintah): nomor adegan, lama adegan, jumlah gambar dan waktu untuk menghitung fps
	bool bUji = false;
	int32 Adegan = -1, Gambar = 0;
	float Lama = 0, Waktu = 0, CpuGame = 0, CpuGambar = 0, Gpu = 0; // tiga yang terakhir dalam milidetik, dijumlah lalu dirata-rata
	bool bRinci = false; // -rinci: waktu GPU tiap tahap ikut ditulis ke log
};
