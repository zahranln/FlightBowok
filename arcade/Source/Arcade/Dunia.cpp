#include "Dunia.h"
#include "Async/ParallelFor.h"
#include "Awan.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/VolumeTexture.h"
#include "EngineUtils.h"
#include "Glb.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Parse.h"
#include "Peta.h"
#include "ProceduralMeshComponent.h"
#include "UObject/ConstructorHelpers.h"

// Awan dimatikan dulu atas permintaan pemilik, dikerjakan lagi paling akhir. true = awan kembali
static const bool bPakaiAwan = false;

// Suasana yang bisa dipilih waktu main (menu Esc). Sengaja lebih dramatis daripada aslinya: permintaan pemilik, yang penting keren
struct FSuasana { const TCHAR* Nama; float Tinggi; FLinearColor Cahaya, Kabut, Arah; float Pangkat, Sorot; FLinearColor Gelap, Terang; float Jenuh, Kontras, Vinyet; };
static const FSuasana Semua[] = {
	// nama, tinggi matahari, warna cahaya, kabut (ditambahkan ke warna langit), kabut ke arah matahari dan seberapa sempit, sorot matahari, warna bagian gelap dan terang, kejenuhan, kontras, tepi gelap
	{TEXT("senja"), 8, {1, .80f, .60f}, {.02f, .03f, .06f}, {.20f, .075f, .022f}, 22, .16f, {.82f, .98f, 1.22f}, {1.08f, 1, .90f}, 1.25f, 1.14f, .5f}, // senja
	{TEXT("sore"), 19, {1, .92f, .82f}, {.035f, .05f, .065f}, {.16f, .085f, .035f}, 16, .12f, {.90f, 1, 1.12f}, {1.05f, 1, .94f}, 1.25f, 1.12f, .4f}, // sore
	{TEXT("siang"), 42, {1, 1, 1}, {.035f, .05f, .065f}, {.03f, .03f, .03f}, 16, .1f, {.94f, 1, 1.08f}, {1.02f, 1, .97f}, 1.3f, 1.12f, .35f}, // siang
};

ADunia::ADunia()
{
	RootComponent = Akar = CreateDefaultSubobject<USceneComponent>(TEXT("Akar"));

	Matahari = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Matahari"));
	Matahari->SetupAttachment(Akar);
	Matahari->SetMobility(EComponentMobility::Movable);
	Matahari->Intensity = 10;
	Matahari->LightSourceAngle = .53f;
	Matahari->SetAtmosphereSunLight(true);
	Matahari->DynamicShadowDistanceMovableLight = 300000; // 3 km
	Matahari->DynamicShadowCascades = 5;
	Matahari->CascadeDistributionExponent = 4; // bayangan di badan jet paling tajam
	Matahari->bCastCloudShadows = true;
	Matahari->CloudShadowStrength = .7f;
	Matahari->CloudShadowExtent = 40;
	Matahari->bEnableLightShaftBloom = true;
	Matahari->LightFunctionFadeDistance = 100000000; // bayangan gunung (M_Bayangan) sampai cakrawala

	CahayaLangit = CreateDefaultSubobject<USkyLightComponent>(TEXT("CahayaLangit"));
	CahayaLangit->SetupAttachment(Akar);
	CahayaLangit->SetMobility(EComponentMobility::Movable);
	CahayaLangit->bRealTimeCapture = true; // pantulan di badan jet ikut langit dan awan
	CahayaLangit->bLowerHemisphereIsBlack = true; // artinya: belahan bawah memakai warna di bawah ini, pantulan laut ke perut jet
	CahayaLangit->LowerHemisphereColor = FLinearColor(.13f, .19f, .23f);

	Udara = CreateDefaultSubobject<USkyAtmosphereComponent>(TEXT("Udara"));
	Udara->SetupAttachment(Akar);

	if (bPakaiAwan)
	{
		Gumpalan = CreateDefaultSubobject<UVolumetricCloudComponent>(TEXT("Awan")); // bahannya M_Awan, dipasang Mendung()
		Gumpalan->SetupAttachment(Akar);
		Gumpalan->LayerBottomAltitude = 2.1f; // km, di atas hampir semua puncak gunung
		Gumpalan->LayerHeight = 4.2f;
	}

	Kabut = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("Kabut"));
	Kabut->SetupAttachment(Akar);
	Kabut->FogDensity = .004f;
	Kabut->FogHeightFalloff = .04f;
	Kabut->SecondFogData.FogDensity = .0003f; // kabut tipis dan tinggi: cakrawala menyatu dengan langit, dari atas pun
	Kabut->SecondFogData.FogHeightFalloff = .006f;

	Warna = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Warna"));
	Warna->SetupAttachment(Akar);
	Warna->bUnbound = true;
	FPostProcessSettings& S = Warna->Settings;
	S.bOverride_BloomIntensity = true; S.BloomIntensity = .8f;
	S.bOverride_MotionBlurAmount = true; S.MotionBlurAmount = .2f;
	S.bOverride_MotionBlurMax = true; S.MotionBlurMax = 3;
	S.bOverride_AutoExposureBias = true; S.AutoExposureBias = .3f;
	S.bOverride_AutoExposureSpeedUp = true; S.AutoExposureSpeedUp = 2;
	S.bOverride_VignetteIntensity = S.bOverride_ColorSaturation = S.bOverride_ColorContrast = S.bOverride_ColorGainShadows = S.bOverride_ColorGainHighlights = true; // isinya dari GantiSuasana()
	S.bOverride_ScreenSpaceReflectionIntensity = true; S.ScreenSpaceReflectionIntensity = 100;
	S.bOverride_ScreenSpaceReflectionQuality = true; S.ScreenSpaceReflectionQuality = 60;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Datar(TEXT("/Engine/BasicShapes/Plane.Plane")), Kotak(TEXT("/Engine/BasicShapes/Cube.Cube"));
	Kubus = Kotak.Object;
	Laut = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Laut"));
	Laut->SetupAttachment(Akar);
	Laut->SetStaticMesh(Datar.Object);
	Laut->SetRelativeScale3D(FVector(400000, 400000, 1)); // 400 km, sampai cakrawala
	Laut->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Laut->SetCastShadow(false);
}

void ADunia::BeginPlay()
{
	Super::BeginPlay();
	if (bPakaiAwan) Mendung();
	Pulau();
	Bangunan();
	int32 N = 0; // pilihan terakhir dari menu Esc
	if (!FParse::Param(FCommandLine::Get(), TEXT("uji"))) GConfig->GetInt(TEXT("Arcade"), TEXT("Suasana"), N, GGameUserSettingsIni);
	FParse::Value(FCommandLine::Get(), TEXT("suasana="), N);
	GantiSuasana(N);
}

ADunia* ADunia::Ambil(UWorld* W)
{
	for (TActorIterator<ADunia> D(W); D; ++D) return *D;
	return nullptr;
}

FString ADunia::NamaSuasana() const { return Semua[Suasana].Nama; }

void ADunia::GantiSuasana(int32 N)
{
	Suasana = FMath::Abs(N) % UE_ARRAY_COUNT(Semua);
	const FSuasana& A = Semua[Suasana];
	Matahari->SetRelativeRotation(FRotator(-A.Tinggi, 145, 0));
	Matahari->SetLightColor(A.Cahaya);
	Matahari->SetBloomScale(A.Sorot);
	Matahari->SetLightFunctionMaterial(Saring[Suasana]);
	Kabut->SetFogInscatteringColor(A.Kabut);
	Kabut->SetDirectionalInscatteringColor(A.Arah);
	Kabut->SetDirectionalInscatteringExponent(A.Pangkat);
	FPostProcessSettings& S = Warna->Settings;
	S.VignetteIntensity = A.Vinyet;
	S.ColorSaturation = FVector4(A.Jenuh, A.Jenuh, A.Jenuh, 1);
	S.ColorContrast = FVector4(A.Kontras, A.Kontras, A.Kontras, 1);
	S.ColorGainShadows = FVector4(A.Gelap);
	S.ColorGainHighlights = FVector4(A.Terang);
}

// Pola gumpalan awan 128 x 128 x 128 (Awan.h), dihitung waktu game mulai
void ADunia::Mendung()
{
	const int32 L = Awan::Sisi;
	UVolumeTexture* T = NewObject<UVolumeTexture>(this, NAME_None, RF_Transient);
	T->PlatformData = new FTexturePlatformData();
	T->PlatformData->SizeX = T->PlatformData->SizeY = L;
	T->PlatformData->SetNumSlices(L);
	T->PlatformData->PixelFormat = PF_B8G8R8A8;
	FTexture2DMipMap* M = new FTexture2DMipMap();
	M->SizeX = M->SizeY = M->SizeZ = L;
	T->PlatformData->Mips.Add(M);
	M->BulkData.Lock(LOCK_READ_WRITE);
	uint8* P = (uint8*)M->BulkData.Realloc((int64)L * L * L * 4);
	ParallelFor(L, [&](int32 Z) { for (int32 Y = 0; Y < L; Y++) for (int32 X = 0; X < L; X++) Awan::Titik(X, Y, Z, P + ((int64)(Z * L + Y) * L + X) * 4); });
	M->BulkData.Unlock();
	T->SRGB = false;
	T->NeverStream = true;
	T->UpdateResource();
	UMaterialInstanceDynamic* B = UMaterialInstanceDynamic::Create(AmbilBahan(TEXT("M_Awan")), this);
	B->SetTextureParameterValue(TEXT("Pola"), T);
	TArray<uint8> Atas;
	Atas.SetNumUninitialized(Awan::SisiLetak * Awan::SisiLetak * 4);
	ParallelFor(Awan::SisiLetak, [&](int32 Y) { for (int32 X = 0; X < Awan::SisiLetak; X++) FMemory::Memset(&Atas[(Y * Awan::SisiLetak + X) * 4], Awan::Letak(X, Y), 4); });
	B->SetTextureParameterValue(TEXT("Letak"), BuatTekstur(Awan::SisiLetak, Awan::SisiLetak, Atas.GetData(), false, false));
	Gumpalan->SetMaterial(B);
}

// shortcut: petanya 48 km dari satu titik nol, di tepinya letak benda dibulatkan 2,5 mm. Kalau mau lebih lebar, geser titik nolnya ikut jet
void ADunia::Pulau()
{
	const int32 Petak = 1920, Potong = 80, L = Petak + 3; // kotak 25 m, potongan 2 km; satu baris ekstra di tiap tepi untuk arah permukaan
	const double Kotak = Peta::Lebar / Petak;
	const auto Xm = [&](int32 I) { return (I - 1) * Kotak - Peta::Lebar / 2; }; // Unreal: y ke kanan (selatan), jadi y peta dibalik
	TArray<float> H;
	H.SetNumUninitialized(L * L);
	ParallelFor(L, [&](int32 B) { for (int32 A = 0; A < L; A++) H[B * L + A] = (float)Peta::Tinggi(Xm(A), -Xm(B)); });

	// Di tiap suasana mataharinya diam, jadi bayangan gunung cukup dihitung sekali di sini: lebih ringan dari peta bayangan Unreal dan sampai ke pulau terjauh
	for (const FSuasana& A : Semua)
	{
		const FVector Sinar = FRotator(-A.Tinggi, 145, 0).Vector();
		const double Datar = FMath::Sqrt(Sinar.X * Sinar.X + Sinar.Y * Sinar.Y);
		const std::vector<float> Teduh = Peta::Bayangan(H.GetData(), L, Kotak, -Sinar.X / Datar, -Sinar.Y / Datar, -Sinar.Z / Datar);
		UTexture2D* T = UTexture2D::CreateTransient(L, L, PF_R16F);
		FFloat16* Isi = (FFloat16*)T->PlatformData->Mips[0].BulkData.Lock(LOCK_READ_WRITE);
		for (int32 I = 0; I < L * L; I++) Isi[I] = Teduh[I];
		T->PlatformData->Mips[0].BulkData.Unlock();
		T->SRGB = false;
		T->AddressX = T->AddressY = TA_Clamp;
		T->UpdateResource();
		Saring.Add(UMaterialInstanceDynamic::Create(AmbilBahan(TEXT("M_Bayangan")), this));
		Saring.Last()->SetTextureParameterValue(TEXT("Teduh"), T);
	}

	// kedalaman laut untuk warna air dangkal dan buih di pantai
	TArray<uint8> Dalam;
	Dalam.SetNumUninitialized(Petak * Petak * 4);
	for (int32 B = 0; B < Petak; B++) for (int32 A = 0; A < Petak; A++)
	{
		uint8* P = &Dalam[(B * Petak + A) * 4];
		P[0] = P[1] = P[2] = (uint8)FMath::Clamp(FMath::RoundToInt((H[(B + 1) * L + A + 1] - Peta::DasarLaut) / 70 * 255), 0, 255);
		P[3] = 255;
	}
	UMaterialInstanceDynamic* Air = UMaterialInstanceDynamic::Create(AmbilBahan(TEXT("M_Laut")), this);
	Air->SetTextureParameterValue(TEXT("Dalam"), BuatTekstur(Petak, Petak, Dalam.GetData(), false, false));
	Laut->SetMaterial(0, Air);

	UMaterialInterface* Tanah = AmbilBahan(TEXT("M_Pulau"));
	// titiknya tiap 25 m sampai jarak 12 km (ke tengah potongan), lalu tiap 50 m. Yang jauh diambil dari rata-rata sekitarnya, kalau tidak punggung gunungnya bergerigi
	static const float Batas = 1200000;
	TArray<float> R2;
	R2.SetNumUninitialized(L * L);
	ParallelFor(L, [&](int32 B) { for (int32 A = 0; A < L; A++)
	{
		const auto Ambil = [&](int32 X, int32 Y) { return H[FMath::Clamp(B + Y, 0, L - 1) * L + FMath::Clamp(A + X, 0, L - 1)]; };
		R2[B * L + A] = Ambil(0, 0) / 4 + (Ambil(1, 0) + Ambil(-1, 0) + Ambil(0, 1) + Ambil(0, -1)) / 8 + (Ambil(1, 1) + Ambil(-1, 1) + Ambil(1, -1) + Ambil(-1, -1)) / 16;
	} });
	for (int32 PB = 0; PB < Petak / Potong; PB++) for (int32 PA = 0; PA < Petak / Potong; PA++)
	{
		const int32 I0 = PA * Potong + 1, K0 = PB * Potong + 1;
		float Puncak = -1000;
		for (int32 B = 0; B <= Potong; B++) for (int32 A = 0; A <= Potong; A++) Puncak = FMath::Max(Puncak, H[(K0 + B) * L + I0 + A]);
		if (Puncak < -2) continue; // laut saja
		for (const bool bJauh : {false, true})
		{
			const TArray<float>& Z = bJauh ? R2 : H;
			const int32 S = bJauh ? 2 : 1, R = Potong / S + 3; // satu baris ekstra di tiap tepi
			TArray<FVector> P, N;
			TArray<FVector2D> UV;
			TArray<int32> Urut;
			for (int32 B = 0; B < R; B++) for (int32 A = 0; A < R; A++)
			{
				const int32 X = FMath::Clamp(A - 1, 0, R - 3) * S, Y = FMath::Clamp(B - 1, 0, R - 3) * S, Q = (K0 + Y) * L + I0 + X;
				const bool bTepi = A == 0 || B == 0 || A == R - 1 || B == R - 1; // tirai ke bawah, menutup celah antara potongan rapat dan jarang
				P.Add(FVector(X * Kotak, Y * Kotak, Z[Q] - (bTepi ? 60 : 0)) * 100);
				N.Add(FVector(Z[Q - 1] - Z[Q + 1], Z[Q - L] - Z[Q + L], 2 * Kotak).GetSafeNormal());
				UV.Add(FVector2D(X, Y));
				const int32 I = B * R + A;
				if (A < R - 1 && B < R - 1) Urut.Append({I, I + R, I + 1, I + 1, I + R, I + R + 1});
			}
			UProceduralMeshComponent* M = NewObject<UProceduralMeshComponent>(this);
			M->SetupAttachment(Akar);
			M->SetRelativeLocation(FVector(Xm(I0), Xm(K0), 0) * 100);
			M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			M->SetCastShadow(false); // bayangannya dari M_Bayangan
			if (bJauh) M->MinDrawDistance = Batas - 6000; // bertumpuk 60 m supaya tidak pernah ada saat kosong
			else M->SetCullDistance(Batas);
			M->RegisterComponent();
			M->CreateMeshSection_LinearColor(0, P, Urut, N, UV, TArray<FLinearColor>(), TArray<FProcMeshTangent>(), false);
			M->SetMaterial(0, Tanah);
		}
	}
}

// Hanggar di pangkalan, dan beberapa kota kecil di dataran dekat pantai
void ADunia::Bangunan()
{
	UHierarchicalInstancedStaticMeshComponent* M = NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
	M->SetupAttachment(Akar);
	M->SetStaticMesh(Kubus);
	M->SetMaterial(0, AmbilBahan(TEXT("M_Bangunan")));
	M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	M->RegisterComponent();
	TArray<FTransform> Isi;
	// x, y peta (m), putaran, lebar, panjang, tinggi
	const auto Taruh = [&](double X, double Y, float Putar, float A, float B, float T) {
		const double Z = FMath::Min(Peta::Tinggi(X, Y), FMath::Min(Peta::Tinggi(X + A / 2, Y + B / 2), Peta::Tinggi(X - A / 2, Y - B / 2)));
		Isi.Add(FTransform(FRotator(0, Putar, 0), FVector((float)X, (float)-Y, (float)Z + T / 2 - 1) * 100, FVector(A, B, T + 2)));
	};
	for (int32 I = 0; I < 9; I++) Taruh(-900 + I * 75, 275, 0, 55, 60, 16);
	for (int32 I = 0; I < 5; I++) Taruh(150 + I * 60, 285, 0, 38, 28, 9);
	Taruh(60, 270, 0, 10, 10, 34); // menara
	Taruh(60, 270, 0, 15, 15, 30);
	FRandomStream Acak(7);
	const FVector2D Kota[] = {{4600, 1800}, {4600, -3000}, {-2200, 3000}, {-600, -3000}, {-2600, 9400}, {-5400, 18200}, {7800, 10200}, {-17400, -4200}, {14600, 7400}, {-5400, -10200}, {-14600, 3000}, {9400, -3400}};
	for (const FVector2D& K : Kota)
	{
		const float Putar = Acak.FRandRange(0, 90), C = FMath::Cos(FMath::DegreesToRadians(Putar)), S = FMath::Sin(FMath::DegreesToRadians(Putar));
		for (int32 A = -14; A <= 14; A++) for (int32 B = -14; B <= 14; B++)
		{
			const float Jauh = FMath::Sqrt((float)(A * A + B * B)) / 14, U = A * 46.f + (A % 4) * 4, V = B * 38.f;
			if (Acak.FRand() < .25f + Jauh * .8f) continue;
			const double X = K.X + U * C - V * S, Y = K.Y + U * S + V * C, H = Peta::Tinggi(X, Y);
			if (H < 5 || FMath::Abs(Peta::Tinggi(X + 25, Y) - H) > 5 || FMath::Abs(Peta::Tinggi(X, Y + 25) - H) > 5) continue;
			Taruh(X, Y, -Putar, Acak.FRandRange(13, 30), Acak.FRandRange(11, 24), Acak.FRandRange(5, 9) + FMath::Square(FMath::Max(0.f, 1 - Jauh * 2)) * Acak.FRandRange(0, 45));
		}
	}
	M->bAutoRebuildTreeOnInstanceChanges = false;
	for (const FTransform& T : Isi) M->AddInstance(T);
	M->BuildTreeIfOutdated(true, true);
}
