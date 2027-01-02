// Jet yang diterbangkan pemain: fisika dari Fisika.h, model dari Glb.h, kamera dan tombol seperti di mode bumi
#pragma once
#include "CoreMinimal.h"
#include "Dek.h"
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
	int32 NomorJet() const { return Nomor; }
	FString Kredit() const;
	FVector KeUnreal(const Fisika::Vek& V) const { return FVector((float)V.x, (float)-V.y, (float)V.z) * 100; }

	Fisika::Jet J;
	Dek::Alat Alat; // katapel dan kawat di kapal induk
	double Tukik = 0; // rasa menukik, 0 sampai 1 dari laju turunnya: pandangan melebar, bergetar halus, dan garis angin muncul
	FString Kabar; // pesan besar di layar, misalnya waktu jatuh
	bool bBantuan = true;
	bool bTanpaBatas = false; // setelan di menu: fps tidak dibatasi, diingat di GameUserSettings.ini
	bool bMenu = false; // menu Esc terbuka, permainan berhenti
	int32 Pilihan = 0; // baris menu yang dipilih
	enum EMenu { Lanjut, MenuKapal, MenuSuasana, MenuFps, MenuJenisSuara, MenuKeras, MenuKeluar, BanyakMenu };
	int32 JenisSuara = 0, KerasSuara = 100; // setelan di menu: nomor di Bunyi::SemuaGaya, dan persen. Diingat di GameUserSettings.ini
	static FBox2D KotakMenu(int32 Baris, float W, float H) { const float S = H / 1080, Y = H / 2 + (Baris - (BanyakMenu - 1) * .5f) * 64 * S; return FBox2D(FVector2D(W / 2 - 340 * S, Y - 27 * S), FVector2D(W / 2 + 340 * S, Y + 27 * S)); }

private:
	void Pilih(int32 N);
	enum { DiUdara, DiLandasan, DiKapal };
	void Mulai(int32 Tempat);
	Fisika::Kendali Tombol(class APlayerController* PC, float Dt);
	void Gerakkan();
	void Kamera(float Dt);
	float Goncangan() const { return (float)(J.goyang * std::min(1., J.V / 40)); } // getaran stall, 0 sampai 1
	void Bunyikan();
	void Uji(float Dt);
	void BatasFps();
	void Menu(class APlayerController* PC);

	UPROPERTY() class USceneComponent* Akar;
	UPROPERTY() class UCameraComponent* Mata;
	UPROPERTY() class USuaraJet* Suara;
	UPROPERTY() TMap<FName, class USceneComponent*> Bagian;
	UPROPERTY() TArray<class UMaterialInstanceDynamic*> Panas; // bagian nosel yang menyala waktu afterburner
	UPROPERTY() TArray<class UMaterialInstanceDynamic*> Api;
	UPROPERTY() TArray<class UPointLightComponent*> Sinar; // cahaya api afterburner di ekor jet dan landasan
	TMap<FName, FTransform> Asal;
	int32 Nomor = 0, Pandangan = 0;
	bool bJatuh = false;
	bool bApi = false, bTanah = false, bRodaGerak = false, bCepat = false, bHancur = false; // keadaan di gambar sebelumnya, supaya bunyi sekali jadi tidak berulang
	bool bLurus = false; // kamera sedang kembali ke depan
	double Ringan = 0; // 0 sampai 1: G hilang atau negatif, jet turun duluan dan kameranya tertinggal di atas
	Fisika::Vek CamF, CamU; // arah kamera, menyusul arah jet pelan-pelan
	float Putar = 0, Tunduk = 0, Umur = 0;
	// mode uji (-uji di baris perintah): nomor adegan, lama adegan, jumlah gambar dan waktu untuk menghitung fps
	bool bUji = false;
	int32 Adegan = -1, Gambar = 0;
	FVector2D Tikus = FVector2D::ZeroVector; // letak mouse terakhir di menu
	float Lama = 0, Waktu = 0, CpuGame = 0, CpuGambar = 0, Gpu = 0; // tiga yang terakhir dalam milidetik, dijumlah lalu dirata-rata
	bool bRinci = false; // -rinci: waktu GPU tiap tahap ikut ditulis ke log
};
