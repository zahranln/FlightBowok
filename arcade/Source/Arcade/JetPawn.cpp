#include "JetPawn.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Dunia.h"
#include "Glb.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Peta.h"
#include "ProceduralMeshComponent.h"
#include "RHI.h"
#include "RenderCore.h"
#include "Rinci.h"
#include "SuaraJet.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogUji, Log, All);

AJetPawn::AJetPawn()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = Akar = CreateDefaultSubobject<USceneComponent>(TEXT("Akar"));
	Mata = CreateDefaultSubobject<UCameraComponent>(TEXT("Mata"));
	Mata->SetupAttachment(Akar);
	Mata->SetUsingAbsoluteLocation(true);
	Mata->SetUsingAbsoluteRotation(true);
	Suara = CreateDefaultSubobject<USuaraJet>(TEXT("Suara"));
	Suara->SetupAttachment(Akar);
	Suara->bAutoActivate = true; // bawaannya mati di USynthComponent, tanpa ini Unreal tidak pernah meminta suaranya
	Suara->bAllowSpatialization = false; // kiri kanannya sudah diatur Bunyi.h
}

void AJetPawn::BeginPlay()
{
	Super::BeginPlay();
	Pilih(0);
	Mulai(DiUdara);
	bUji = FParse::Param(FCommandLine::Get(), TEXT("uji"));
	bRinci = FParse::Param(FCommandLine::Get(), TEXT("rinci"));
	if (!bUji)
	{
		GConfig->GetBool(TEXT("Arcade"), TEXT("TanpaBatas"), bTanpaBatas, GGameUserSettingsIni);
		GConfig->GetInt(TEXT("Arcade"), TEXT("JenisSuara"), JenisSuara, GGameUserSettingsIni);
		GConfig->GetInt(TEXT("Arcade"), TEXT("KerasSuara"), KerasSuara, GGameUserSettingsIni);
		JenisSuara = FMath::Clamp(JenisSuara, 0, Bunyi::BanyakGaya - 1);
		KerasSuara = FMath::Clamp(KerasSuara, 0, 100);
	}
	if (FParse::Param(FCommandLine::Get(), TEXT("tanpabatas"))) bTanpaBatas = true;
	BatasFps();
}

// 60 fps supaya laptop tidak panas dan kipasnya pelan. -tanpabatas di baris perintah: untuk mengukur fps tertinggi
void AJetPawn::BatasFps()
{
	GEngine->SetMaxFPS(bTanpaBatas ? 0 : 60);
}

// Menu Esc: panah atau mouse untuk memilih, Enter atau klik untuk menjalankan
void AJetPawn::Menu(APlayerController* PC)
{
	const auto Baru = [&](const FKey& A, const FKey& B) { return PC->WasInputKeyJustPressed(A) || PC->WasInputKeyJustPressed(B); };
	const auto Buka = [&](bool b) { bMenu = b; Pilihan = 0; PC->bShowMouseCursor = b; };
	if (Baru(EKeys::Escape, EKeys::Gamepad_Special_Right)) { Buka(!bMenu); return; }
	if (!bMenu) return;
	if (Baru(EKeys::Up, EKeys::Gamepad_DPad_Up)) Pilihan = (Pilihan + BanyakMenu - 1) % BanyakMenu;
	if (Baru(EKeys::Down, EKeys::Gamepad_DPad_Down)) Pilihan = (Pilihan + 1) % BanyakMenu;
	bool bJalan = Baru(EKeys::Enter, EKeys::Gamepad_FaceButton_Bottom);
	FVector2D T;
	int32 W = 0, H = 0;
	PC->GetViewportSize(W, H);
	if (PC->GetMousePosition(T.X, T.Y))
	{
		const bool bKlik = PC->WasInputKeyJustPressed(EKeys::LeftMouseButton);
		for (int32 I = 0; I < BanyakMenu; I++) if ((bKlik || T != Tikus) && KotakMenu(I, W, H).IsInside(T)) { Pilihan = I; bJalan |= bKlik; }
		Tikus = T;
	}
	if (!bJalan) return;
	if (Pilihan == Lanjut) Buka(false);
	else if (Pilihan == MenuKapal) { Mulai(DiKapal); Buka(false); }
	else if (Pilihan == MenuKeluar) UKismetSystemLibrary::QuitGame(this, PC, EQuitPreference::Quit, false);
	else if (Pilihan == MenuSuasana)
	{
		ADunia* D = ADunia::Ambil(GetWorld());
		if (!D) return;
		D->GantiSuasana(D->Suasana + 1);
		if (bUji) { UE_LOG(LogUji, Display, TEXT("menu: suasana %s%s"), *D->NamaSuasana(), D->Suasana == 1 ? TEXT("") : TEXT(" GAGAL")); return; }
		GConfig->SetInt(TEXT("Arcade"), TEXT("Suasana"), D->Suasana, GGameUserSettingsIni);
		GConfig->Flush(false, GGameUserSettingsIni);
	}
	else
	{
		if (Pilihan == MenuFps) { bTanpaBatas = !bTanpaBatas; BatasFps(); }
		else if (Pilihan == MenuJenisSuara) JenisSuara = (JenisSuara + 1) % Bunyi::BanyakGaya;
		else KerasSuara = KerasSuara > 0 ? FMath::Max(0, KerasSuara - 25) : 100;
		if (bUji) { UE_LOG(LogUji, Display, TEXT("menu: batas fps %s, suara %s %d%%"), bTanpaBatas ? TEXT("tidak ada") : TEXT("60"), UTF8_TO_TCHAR(Bunyi::SemuaGaya[JenisSuara].Nama), KerasSuara); return; }
		GConfig->SetInt(TEXT("Arcade"), TEXT("JenisSuara"), JenisSuara, GGameUserSettingsIni);
		GConfig->SetInt(TEXT("Arcade"), TEXT("KerasSuara"), KerasSuara, GGameUserSettingsIni);
		GConfig->SetBool(TEXT("Arcade"), TEXT("TanpaBatas"), bTanpaBatas, GGameUserSettingsIni);
		GConfig->Flush(false, GGameUserSettingsIni);
	}
}

FString AJetPawn::NamaJet() const { return UTF8_TO_TCHAR(Fisika::Semua[Nomor].Nama); }

// Pembuat model wajib disebut di layar
FString AJetPawn::Kredit() const
{
	const FString N = NamaJet();
	if (N == TEXT("F-15")) return TEXT("Model F-15: Muhamad Mirza Arrafi, CC BY 4.0, diubah");
	if (N == TEXT("SR-71")) return TEXT("Model SR-71: helijah, Sketchfab Standard");
	return FString::Printf(TEXT("Model %s: bohmerang, %s, diubah"), *N, N == TEXT("MiG-29") || N == TEXT("Su-57") ? TEXT("CC BY-NC-SA 4.0") : TEXT("CC BY 4.0"));
}

void AJetPawn::Pilih(int32 N)
{
	const FString File = UTF8_TO_TCHAR(Fisika::Semua[N].File);
	FGlb G;
	if (!AdaGlb(File) || !MuatGlb(File, this, G)) { Kabar = FString::Printf(TEXT("Model %s tidak ada"), *File); return; }
	for (const auto& B : Bagian) if (B.Value) B.Value->DestroyComponent();
	for (UPointLightComponent* S : Sinar) S->DestroyComponent();
	Sinar.Reset();
	Bagian.Reset();
	Asal.Reset();
	Panas.Reset();
	Api.Reset();
	Nomor = N;
	Kabar.Empty();

	TArray<USceneComponent*> Jadi;
	for (const FGlbNode& O : G.Node)
	{
		UProceduralMeshComponent* M = NewObject<UProceduralMeshComponent>(this);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetupAttachment(Akar);
		M->RegisterComponent();
		const bool bSembur = O.Nama.ToString().StartsWith(TEXT("flame"));
		if (bSembur)
		{
			// api afterburner: kerucut halus sebesar api di file (F-22 gepeng), pangkalnya sedikit masuk ke nosel. Digambar bahan M_Api
			float RY = 20, RZ = 20, L = 400;
			for (const FGlbBagian& B : O.Bagian) for (const FVector& P : B.P) { RY = FMath::Max(RY, FMath::Abs(P.Y)); RZ = FMath::Max(RZ, FMath::Abs(P.Z)); L = FMath::Max(L, -P.X); }
			TArray<FVector> P, Nr;
			TArray<FVector2D> UV;
			TArray<int32> I;
			const int32 A = 24, C = 32;
			for (int32 X = 0; X <= A; X++) for (int32 Y = 0; Y <= C; Y++)
			{
				const float T = (float)X / A, S = 2 * PI * Y / C, Rt = (.78f + .22f * FMath::SmoothStep(0.f, .16f, T)) * (1 - .3f * T) * (1 - T * T * T);
				P.Add(FVector((.05f - T) * L, Rt * RY * FMath::Cos(S), Rt * RZ * FMath::Sin(S)));
				Nr.Add(FVector(0, FMath::Cos(S) / RY, FMath::Sin(S) / RZ).GetSafeNormal());
				UV.Add(FVector2D((float)Y / C, T));
				if (X < A && Y < C) { const int32 K = X * (C + 1) + Y; I.Append({K, K + 1, K + C + 1, K + 1, K + C + 2, K + C + 1}); }
			}
			M->CreateMeshSection_LinearColor(0, P, I, Nr, UV, TArray<FLinearColor>(), TArray<FProcMeshTangent>(), false);
			M->SetCastShadow(false);
			Api.Add(UMaterialInstanceDynamic::Create(AmbilBahan(TEXT("M_Api")), this));
			M->SetMaterial(0, Api.Last());
			UPointLightComponent* S = NewObject<UPointLightComponent>(this);
			S->SetupAttachment(M);
			S->SetRelativeLocation(FVector(-.3f * L, 0, 0));
			S->SetCastShadows(false);
			S->IntensityUnits = ELightUnits::Candelas;
			S->AttenuationRadius = 2200;
			S->SpecularScale = .3f;
			S->LightColor = FColor(255, 150, 80);
			S->RegisterComponent();
			Sinar.Add(S);
		}
		else for (int32 K = 0; K < O.Bagian.Num(); K++)
		{
			const FGlbBagian& B = O.Bagian[K];
			if (!B.I.Num()) continue;
			M->CreateMeshSection_LinearColor(K, B.P, B.I, B.N, B.UV, TArray<FLinearColor>(), B.T, false);
			if (B.Bahan <= -2)
			{
				// warna, logam, kasar untuk Kelopak, Dalam, Cincin, Turbin, Karet
				static const FLinearColor Warna[] = {{.30f, .27f, .25f}, {.10f, .095f, .09f}, {.20f, .15f, .12f}, {.16f, .15f, .15f}, {.022f, .021f, .02f}};
				static const float Logam[] = {.9f, .3f, .8f, .9f, 0}, Kasar[] = {.38f, .75f, .5f, .4f, .85f};
				const int32 R = -2 - B.Bahan;
				UMaterialInstanceDynamic* I = UMaterialInstanceDynamic::Create(AmbilBahan(TEXT("M_Nosel")), this);
				I->SetVectorParameterValue(TEXT("Faktor"), Warna[R]);
				I->SetScalarParameterValue(TEXT("Logam"), Logam[R]);
				I->SetScalarParameterValue(TEXT("Kasar"), Kasar[R]);
				I->SetScalarParameterValue(TEXT("Pijar"), R == Rinci::Cincin ? 1.f : R == Rinci::Dalam ? .12f : R == Rinci::Turbin ? .3f : 0.f);
				M->SetMaterial(K, I);
				Panas.Add(I);
			}
			else if (G.Bahan.IsValidIndex(B.Bahan)) M->SetMaterial(K, G.Bahan[B.Bahan]);
		}
		Jadi.Add(M);
		Bagian.Add(O.Nama, M);
		Asal.Add(O.Nama, O.Asal);
	}
	for (int32 I = 0; I < G.Node.Num(); I++)
	{
		if (Jadi.IsValidIndex(G.Node[I].Induk)) Jadi[I]->AttachToComponent(Jadi[G.Node[I].Induk], FAttachmentTransformRules::KeepRelativeTransform);
		Jadi[I]->SetRelativeTransform(G.Node[I].Asal);
	}
}

void AJetPawn::Mulai(int32 Tempat)
{
	const bool bLandasan = Tempat != DiUdara;
	const Fisika::Pesawat& P = Fisika::Semua[Nomor];
	J = Fisika::Jet();
	Alat = Dek::Alat();
	const double V = bLandasan ? 0 : 230;
	J.p = bLandasan ? Fisika::Vek{-Peta::LandasanPanjang / 2 + 80, 0, Peta::LandasanTinggi + P.hg} : Fisika::Vek{-7000, -3500, 900};
	J.f = bLandasan ? Fisika::Vek{1, 0, 0} : Fisika::Norm({.75, .66, 0});
	J.v = J.f * V;
	J.V = V;
	if (Tempat == DiKapal) Dek::Mulai(Alat, J, P, 0);
	J.h = J.p.z;
	J.thr = bLandasan ? 0 : .7;
	J.gear = J.gearPos = J.ground = bLandasan;
	if (P.lipat > 0) J.sweep = Fisika::LipatOtomatis(V / 340);
	CamF = J.f;
	CamU = J.u;
	Putar = Tunduk = 0;
	Tukik = Ringan = 0;
	bLurus = bJatuh = false;
	Kabar.Empty();
}

Fisika::Kendali AJetPawn::Tombol(APlayerController* PC, float Dt)
{
	const auto Tekan = [&](const FKey& A, const FKey& B) { return (PC->IsInputKeyDown(A) || PC->IsInputKeyDown(B)) ? 1. : 0.; };
	const auto Stik = [&](const FKey& A) { return (double)PC->GetInputAnalogKeyState(A); };
	const auto Baru = [&](const FKey& A, const FKey& B) { return PC->WasInputKeyJustPressed(A) || PC->WasInputKeyJustPressed(B); };
	const double RT = Stik(EKeys::Gamepad_RightTriggerAxis), LT = Stik(EKeys::Gamepad_LeftTriggerAxis);
	const auto J1 = [](double X) { return Fisika::Jepit(X, -1, 1); };
	Fisika::Kendali C;
	C.pitch = J1(Tekan(EKeys::W, EKeys::Up) - Tekan(EKeys::S, EKeys::Down) + Stik(EKeys::Gamepad_LeftY));
	C.roll = J1(Tekan(EKeys::D, EKeys::Right) - Tekan(EKeys::A, EKeys::Left) + Stik(EKeys::Gamepad_LeftX));
	C.yaw = J1(Tekan(EKeys::Q, EKeys::Gamepad_LeftShoulder) - Tekan(EKeys::E, EKeys::Gamepad_RightShoulder));
	C.thr = J1(Tekan(EKeys::X, EKeys::X) - Tekan(EKeys::Z, EKeys::Z) + RT - LT);
	C.ab = Tekan(EKeys::SpaceBar, EKeys::Gamepad_FaceButton_Bottom);
	C.brake = Tekan(EKeys::B, EKeys::Gamepad_FaceButton_Right);
	C.man = Tekan(EKeys::T, EKeys::T) > 0 || (RT > .5 && LT > .5) ? 1 : 0;

	if (Baru(EKeys::G, EKeys::Gamepad_FaceButton_Left) && !J.ground) J.gear = 1 - J.gear;
	if (Baru(EKeys::F, EKeys::Gamepad_DPad_Right) && Fisika::Semua[Nomor].lipat > 0) J.wing = (J.wing + 1) % 3;
	if (Baru(EKeys::C, EKeys::Gamepad_FaceButton_Top)) Pandangan = (Pandangan + 1) % 3;
	if (Baru(EKeys::H, EKeys::Gamepad_DPad_Up)) bBantuan = !bBantuan;
	if (Baru(EKeys::R, EKeys::Gamepad_Special_Left)) Mulai(DiUdara);
	if (Baru(EKeys::L, EKeys::Gamepad_DPad_Down)) Mulai(DiLandasan);
	if (PC->WasInputKeyJustPressed(EKeys::K)) Mulai(DiKapal);
	const FKey Angka[] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine};
	int32 Mau = -1;
	for (int32 I = 0; I < FMath::Min(Fisika::Banyak, 9); I++) if (PC->WasInputKeyJustPressed(Angka[I])) Mau = I;
	if (PC->WasInputKeyJustPressed(EKeys::Gamepad_DPad_Left)) Mau = (Nomor + 1) % Fisika::Banyak;
	if (Mau >= 0 && Mau != Nomor) { Pilih(Mau); if (Mau == Nomor) Mulai(!J.ground ? DiUdara : Dek::DiDek(J.p.x, J.p.y) ? DiKapal : DiLandasan); }

	// melihat sekeliling: stik kanan, atau geser mouse sambil menahan tombol kiri. Kamera diam di arah terakhir sampai stik kanan atau P ditekan
	if (Baru(EKeys::P, EKeys::Gamepad_RightThumbstick)) bLurus = true;
	float MX = 0, MY = 0;
	if (PC->IsInputKeyDown(EKeys::LeftMouseButton)) { PC->GetInputMouseDelta(MX, MY); MX *= .05f; MY *= .05f; bLurus = false; }
	else if (!PC->IsInputKeyDown(EKeys::Gamepad_RightThumbstick)) { MX = (float)Stik(EKeys::Gamepad_RightX) * 2.5f * Dt; MY = (float)Stik(EKeys::Gamepad_RightY) * 1.8f * Dt; } // stik sering ikut tergeser waktu ditekan
	if (bLurus)
	{
		Putar *= FMath::Exp(-Dt * 10);
		Tunduk *= FMath::Exp(-Dt * 10);
		if (FMath::Abs(Putar) + FMath::Abs(Tunduk) < .005f) { Putar = Tunduk = 0; bLurus = false; }
	}
	else
	{
		Putar = FMath::UnwindRadians(Putar - MX);
		Tunduk = FMath::Clamp(Tunduk + (Pandangan == 2 ? -MY : MY), -1.2f, 1.2f); // dari luar, ke atas = kameranya naik; dari hidung, ke atas = melihat ke atas
	}
	return C;
}

void AJetPawn::Tick(float Dt)
{
	Super::Tick(Dt);
	Dt = FMath::Min(Dt, .1f);
	Umur += Dt;
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC) return;
	Menu(PC);
	const Fisika::Kendali C = bUji || bMenu ? Fisika::Kendali() : Tombol(PC, Dt);
	if (!bJatuh && !bMenu)
	{
		const int32 N = FMath::CeilToInt(Dt / .01f);
		for (int32 I = 0; I < N && !bJatuh; I++)
		{
			const Fisika::Pesawat& P = Fisika::Semua[Nomor];
			if (Dek::Nabrak(J, P)) { bJatuh = true; Kabar = TEXT("Menabrak kapal induk. Tekan R untuk mengulang"); break; }
			const Fisika::Vek Lalu = J.p;
			const Fisika::Tabrak T = Fisika::Langkah(J, C, Dt / N, Dek::Permukaan(J.p.x, J.p.y), P);
			static const TCHAR* const Sebab[] = {TEXT(""), TEXT("Rodanya ditarik waktu masih di tanah"), TEXT("Menyentuh tanah tanpa roda"), TEXT("Turun terlalu cepat"), TEXT("Sayap menyentuh tanah"), TEXT("Hidung menyentuh tanah")};
			const bool bLaut = J.agl < 6 && !Dek::DiDek(J.p.x, J.p.y) && Peta::Tinggi(J.p.x, J.p.y) < 0 && (J.ground || T != Fisika::Tabrak::Tidak);
			if (T == Fisika::Tabrak::Tidak && !bLaut) { Dek::Atur(Alat, J, C, Lalu, Dt / N, P); continue; }
			bJatuh = true;
			Kabar = FString(bLaut ? TEXT("Masuk laut") : Sebab[(int32)T]) + TEXT(". Tekan R untuk mengulang");
		}
	}
	if (bUji) Uji(Dt);
	SetActorHiddenInGame(bJatuh || Pandangan == 2); // pandangan hidung: layar bersih tanpa badan jet
	Gerakkan();
	Kamera(Dt);
	Bunyikan();
}

// Keadaan jet menjadi bunyi. Bunyinya sendiri dihitung di Bunyi.h
void AJetPawn::Bunyikan()
{
	using namespace Bunyi;
	Mesin& M = Suara->M;
	const Fisika::Pesawat& P = Fisika::Semua[Nomor];
	const bool bDua = Bagian.Contains(TEXT("flameR")), bGerak = std::abs(J.gear - J.gearPos) > .01;
	const auto Isi = [&](int32 N, double X) { M.Mau[N] = (float)X; };
	Isi(Hidup, bJatuh ? 0 : 1);
	Isi(Gas, J.thr);
	Isi(Bunyi::Api, J.ab);
	Isi(Angin, bJatuh ? 0 : Fisika::Jepit(std::sqrt(.5 * Fisika::Udara(J.h) / 90000) * J.V, 0, 1));
	Isi(Getar, bJatuh ? 0 : FMath::Max3((double)Goncangan(), Fisika::Jepit((std::abs(J.g) - 5) / 4, 0, 1) * .6, J.man ? Fisika::Jepit((J.a - .3) * 2, 0, .8) : 0.));
	Isi(GerakRoda, bGerak && !bJatuh);
	Isi(Gelinding, J.ground && !bJatuh ? Fisika::Jepit(J.V / 80, 0, 1) : 0);
	Isi(Dalam, Pandangan == 2);
	const bool bTerbang = !J.ground && !bJatuh && !bMenu;
	Isi(AwasTanah, bTerbang && J.sink > 15 && J.agl < FMath::Max(120., J.sink * 4));
	Isi(AwasStall, bTerbang && J.goyang > .5);
	Isi(Kembar, bDua);
	Isi(Besar, Fisika::Jepit(P.dry / (bDua ? 160000 : 80000), .6, 1.5));
	Isi(Belakang, Pandangan == 2 ? 0 : FVector::DotProduct(Mata->GetForwardVector(), GetActorForwardVector()));
	const float V = KerasSuara / 100.f * (bMenu ? .5f : 1.f);
	Isi(Keras, bUji ? 0 : V * V); // -uji selalu bisu
	M.Jenis = JenisSuara;

	const auto Sekali = [&](bool& bDulu, bool bKini, int32 N) { if (bKini && !bDulu) M.Kejadian[N]++; bDulu = bKini; };
	Sekali(bApi, J.ab > (bApi ? .03 : .1), ApiNyala);
	Sekali(bCepat, J.mach > (bCepat ? .97 : 1.), Dentum);
	Sekali(bHancur, bJatuh, Hancur);
	Sekali(bTanah, J.ground && J.touch > 0, Mendarat); // mulai di landasan: touch masih 0
	if (bRodaGerak && !bGerak) M.Kejadian[RodaPas]++;
	bRodaGerak = bGerak;
}

// Arcade.uproject -game -uji: terbang sendiri lewat beberapa adegan, mengambil gambar ke Saved/Uji dan menulis fps ke log, lalu keluar
void AJetPawn::Uji(float Dt)
{
	struct FAdegan { const TCHAR* Nama; int32 Jet; bool bLandasan; float Putar, Tunduk, Ab; int32 Pandangan; Fisika::Vek P; bool bGerak; int32 Kapal; }; // Kapal: 1 di katapel, 2 mendarat, 3 diam di dekat kapal
	static const FAdegan Semua[] = {
		{TEXT("f22-belakang"), 0, false, 0, 0, 0, 0, {-7000, -3500, 900}},
		{TEXT("f22-depan"), 0, false, 2.6f, .15f, 0, 0, {-7000, -3500, 900}},
		{TEXT("f22-landasan"), 0, true, 2.2f, .1f, 0, 0, {}},
		{TEXT("f16-api"), 3, false, .5f, .1f, 1, 0, {6000, -5000, 1500}},
		{TEXT("f14-samping"), 1, false, 1.5f, .2f, 0, 0, {-3000, 5000, 1200}},
		{TEXT("peta-atas"), 0, false, 0, .6f, 0, 1, {-9000, -9000, 5500}},
		{TEXT("rendah-laut"), 4, false, 0, 0, 1, 0, {-9500, -500, 90}},
		{TEXT("hidung"), 5, false, 0, 0, 0, 2, {-7000, -3500, 900}},
		{TEXT("f15"), 2, false, 2.3f, .2f, 0, 0, {-8500, -4500, 2900}}, {TEXT("mig29"), 6, false, 2.3f, .2f, 0, 0, {-8500, -4500, 2900}}, {TEXT("su57"), 7, false, 2.3f, .2f, 0, 0, {-8500, -4500, 2900}}, {TEXT("atas-awan"), 5, false, .4f, .12f, 0, 0, {-9000, -9000, 5200}}, {TEXT("sr71"), 8, false, 2.3f, .2f, 0, 0, {-8500, -4500, 2900}},
		{TEXT("f22-gerak"), 0, false, 0, .6f, 1, 0, {-8500, -4500, 2900}, true},
		{TEXT("f14-gerak"), 1, false, 0, .6f, 1, 0, {-8500, -4500, 2900}, true},
		{TEXT("kapal-atas"), 7, false, 0, .05f, 0, 0, {Dek::X - 330, Dek::Y + 170, 95}, false, 3},
		{TEXT("kapal-katapel"), 4, false, 2.4f, .12f, 0, 0, {}, false, 1},
		{TEXT("kapal-luncur"), 0, false, .7f, .1f, 1, 0, {}, false, 1},
		{TEXT("kapal-kawat"), 1, false, 2.5f, .35f, 0, 0, {Dek::X, Dek::Y, 900}, false, 2},
		{TEXT("menukik"), 0, false, 0, 0, 0, 0, {-7000, -3500, 2500}},
		{TEXT("stall"), 3, false, .5f, 0, 0, 0, {-7000, -3500, 900}},
		{TEXT("kamera"), 0, false, 0, 0, 0, 0, {-7000, -3500, 900}},
		{TEXT("menu"), 0, false, 0, 0, 0, 0, {-7000, -3500, 900}},
	};
	Lama += Dt;
	if (Adegan == UE_ARRAY_COUNT(Semua) - 1)
	{
		// buka menu, ganti suasana, batas fps dilepas dan dipasang lagi, lalu jenis dan keras suara diganti, lewat tombol sungguhan; hasilnya di log
		static const struct { float T; FKey Key; } Tekan[] = {{1.f, EKeys::Escape}, {1.2f, EKeys::Down}, {1.4f, EKeys::Down}, {1.6f, EKeys::Enter}, {1.9f, EKeys::Down}, {2.2f, EKeys::Enter}, {2.5f, EKeys::Enter}, {2.8f, EKeys::Down}, {3.1f, EKeys::Enter}, {3.4f, EKeys::Down}, {3.7f, EKeys::Enter}};
		for (const auto& K : Tekan) if (Lama - Dt <= K.T && Lama > K.T) for (const EInputEvent E : {IE_Pressed, IE_Released}) CastChecked<APlayerController>(GetController())->InputKey(K.Key, E, 1, false);
	}
	const bool bKamera = Adegan == UE_ARRAY_COUNT(Semua) - 2;
	if (bKamera)
	{
		// stik kanan didorong ke atas setengah detik, dilepas, lalu ditekan, lewat masukan sungguhan: kamera harus naik, diam di situ, lalu lurus lagi
		static float Naik = 0, Diam = 0, Tinggi = 0;
		APlayerController* PC = CastChecked<APlayerController>(GetController());
		const auto Lewat = [&](float T) { return Lama - Dt <= T && Lama > T; };
		PC->InputAxis(EKeys::Gamepad_RightY, Lama > 1 && Lama < 1.5f ? 1.f : 0.f, Dt, 1, true);
		if (Lewat(4)) { Diam = Tunduk; Tinggi = (Mata->GetComponentLocation().Z - GetActorLocation().Z) / 100; for (const EInputEvent E : {IE_Pressed, IE_Released}) PC->InputKey(EKeys::Gamepad_RightThumbstick, E, 1, true); }
		Tombol(PC, Dt);
		if (Lewat(2)) Naik = Tunduk;
		if (Lewat(6)) UE_LOG(LogUji, Display, TEXT("kamera: stik ke atas %.2f, dua detik kemudian %.2f, %.0f m di atas jet, sesudah stik ditekan %.2f%s"), Naik, Diam, Tinggi, Tunduk, Naik > .3f && Diam == Naik && Tinggi > 8 && Tunduk == 0 ? TEXT("") : TEXT(" GAGAL"));
	}
	if (Adegan == UE_ARRAY_COUNT(Semua) - 4)
	{
		// menukik 45 derajat di 900 km/jam, tingginya ditahan supaya tidak sampai laut: pandangan melebar dan garis angin terlihat di gambar
		if (Lama - Dt <= 0) { J.f = Fisika::Norm({.53, .47, -.7}); J.u = Fisika::Norm(Fisika::Vek{0, 0, 1} - J.f * J.f.z); J.v = J.f; }
		J.v = Fisika::Norm(J.v) * 250; J.p.z = 2500; J.adaHold = false;
		if (Lama - Dt <= 8 && Lama > 8) UE_LOG(LogUji, Display, TEXT("menukik: turun %.0f m/dtk, rasa %.2f%s"), J.sink, Tukik, Tukik > .5 ? TEXT("") : TEXT(" GAGAL"));
	}
	if (Adegan == UE_ARRAY_COUNT(Semua) - 3)
	{
		// kecepatannya ditahan 180 km/jam: sayapnya harus oleng, dan tulisan STALL muncul di gambar
		static float Kiri = 0, Kanan = 0;
		const float Miring = (float)Fisika::Cross(J.u, J.f).z;
		J.v = Fisika::Norm(J.v) * 50;
		Kiri = FMath::Min(Kiri, Miring); Kanan = FMath::Max(Kanan, Miring);
		if (Lama - Dt <= 8 && Lama > 8) UE_LOG(LogUji, Display, TEXT("stall: goyang %.2f, sayap oleng %.0f sampai %.0f derajat%s"), J.goyang, FMath::RadiansToDegrees(FMath::Asin(Kiri)), FMath::RadiansToDegrees(FMath::Asin(Kanan)), J.goyang > .5 && Kiri < -.05f && Kanan > .05f ? TEXT("") : TEXT(" GAGAL"));
	}
	if (Adegan >= 0)
	{
		const FAdegan& A = Semua[Adegan];
		if (!bKamera) { Putar = A.Putar; Tunduk = A.Tunduk; }
		J.ab = A.Ab;
		// katapel: gas baru dibuka di detik 5,6 supaya gambarnya kena waktu jet meluncur. Mendarat: didekatkan ke kawat di detik 6,4
		if (A.Kapal == 1 && Lama < 5.6f) J.ab = 0;
		if (A.Kapal == 3) { J.p = A.P; J.f = Fisika::Norm({1, -.42, -.12}); J.u = Fisika::Norm(Fisika::Vek{0, 0, 1} - J.f * J.f.z); J.v = J.f * 120; }
		if (A.Kapal == 2 && Lama < 6.4f)
		{
			const Fisika::Pesawat& P = Fisika::Semua[Nomor];
			J = Fisika::Jet(); Alat = Dek::Alat();
			J.gear = J.gearPos = 1;
			J.p = Dek::TitikMiring(35, 1, Dek::Tinggi + P.hg + 1);
			CamF = J.f = {Dek::Miring[2], Dek::Miring[3], 0};
			J.v = J.f * Dek::LajuLuncur(P) - Fisika::Vek{0, 0, 3.5};
		}
		if ((A.Kapal == 1 || A.Kapal == 2) && Lama - Dt <= 8 && Lama > 8)
			UE_LOG(LogUji, Display, TEXT("%s: %.0f km/jam, tahap %d, penahan semburan %.1f%s"), A.Nama, J.V * 3.6, (int32)Alat.tahap, Alat.tahan[0], !bJatuh && Alat.tahap == (A.Kapal == 2 ? Dek::Tahap::Ditahan : A.Ab > 0 ? Dek::Tahap::Luncur : Dek::Tahap::Siap) ? TEXT("") : TEXT(" GAGAL"));
		if (A.bGerak) { J.q = .6 * FMath::Sin(Lama * 5); J.r = 2 * FMath::Sin(Lama * 3); J.y = .15 * FMath::Sin(Lama * 4); } // semua sirip bergerak terus
		if (Lama > 5 && Lama < 8) { Gambar++; Waktu += GetWorld()->GetDeltaSeconds(); CpuGame += FPlatformTime::ToMilliseconds(GGameThreadTime); CpuGambar += FPlatformTime::ToMilliseconds(GRenderThreadTime); Gpu += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()); } // 5 detik pertama: tunggu tekstur, awan, dan terang layar
		if (Gambar && Lama - Dt <= 8 && Lama > 8) FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Uji") / (FString(A.Nama) + TEXT(".png")), true, false);
		if (bRinci && Lama - Dt <= 8.5f && Lama > 8.5f) GEngine->Exec(GetWorld(), TEXT("ProfileGPU")); // rincian waktu GPU per tahap, masuk log
		if (Lama < 9) return;
		float Geser = 0; // jarak terjauh sirip, sayap, dan nosel dari engselnya
		for (const auto& B : Bagian) Geser = FMath::Max(Geser, (float)FVector::Dist(B.Value->GetRelativeLocation(), Asal[B.Key].GetLocation()));
		UE_LOG(LogUji, Display, TEXT("%s: %.1f fps (GPU %.1f, CPU game %.1f, CPU gambar %.1f ms), %s, sirip bergeser %.2f cm%s"), A.Nama, Gambar / FMath::Max(Waktu, .001f), Gpu / FMath::Max(Gambar, 1), CpuGame / FMath::Max(Gambar, 1), CpuGambar / FMath::Max(Gambar, 1), bJatuh ? *Kabar : TEXT("terbang"), Geser, Geser > 1 ? TEXT(" GAGAL") : TEXT(""));
		const float Puncak = Suara->M.Puncak.exchange(0);
		const int32 Terisi = Suara->Terisi();
		if (Terisi) { UE_LOG(LogUji, Display, TEXT("%s: suara terkeras %.2f, %d contoh%s"), A.Nama, Puncak, Terisi, Puncak > .02f && Puncak < 1 ? TEXT("") : TEXT(" GAGAL")); }
		else UE_LOG(LogUji, Display, TEXT("%s: suara tidak diminta Unreal%s"), A.Nama, FParse::Param(FCommandLine::Get(), TEXT("nosound")) ? TEXT(" (-nosound)") : TEXT(" GAGAL"));
	}
	Lama = Waktu = CpuGame = CpuGambar = Gpu = 0;
	Gambar = 0;
	FString Cuma; // -adegan=f15+menu: cuma adegan itu
	FParse::Value(FCommandLine::Get(), TEXT("adegan="), Cuma);
	do Adegan++; while (Adegan < UE_ARRAY_COUNT(Semua) && !Cuma.IsEmpty() && !(TEXT("+") + Cuma + TEXT("+")).Contains(FString(TEXT("+")) + Semua[Adegan].Nama + TEXT("+")));
	if (Adegan >= UE_ARRAY_COUNT(Semua)) { FPlatformMisc::RequestExit(false); Adegan = 0; return; }
	const FAdegan& A = Semua[Adegan];
	if (A.Jet != Nomor) Pilih(A.Jet);
	Mulai(A.Kapal == 1 ? DiKapal : A.bLandasan ? DiLandasan : DiUdara);
	if (!A.bLandasan && A.Kapal != 1) { J.p = A.P; J.h = J.p.z; }
	Pandangan = A.Pandangan;
	bBantuan = Adegan == 0;
}

// Letak badan dan gerak sirip, sama dengan pose() di game.html. Sudut positif = ujung belakang naik
void AJetPawn::Gerakkan()
{
	const float Getar = Goncangan() * .012f; // waktu stall badannya bergetar cepat, olengnya sudah ada di fisika
	SetActorLocationAndRotation(KeUnreal(J.p), FRotationMatrix::MakeFromXZ(KeUnreal(J.f), KeUnreal(J.u)).ToQuat() * FQuat(FVector(1, 0, 0), Getar * FMath::Sin(Umur * 57)) * FQuat(FVector(0, 1, 0), .5f * Getar * FMath::Sin(Umur * 43)));
	// letak engsel ikut diisi ulang: SetRelativeRotation saja menghitung letak lewat koordinat dunia, dan sisa pembulatannya menumpuk sampai sirip lepas
	const auto Putaran = [&](const TCHAR* Nama, const FQuat& Q) {
		if (USceneComponent** M = Bagian.Find(Nama)) { const FTransform& A = Asal[Nama]; (*M)->SetRelativeLocationAndRotation(A.GetLocation(), A.GetRotation() * Q); }
	};
	// sumbu x di file GLB (kiri) = -y Unreal, dan arah putarnya berbalik
	const auto Sirip = [&](const TCHAR* Nama, double A) { Putaran(Nama, FQuat(FVector(0, 1, 0), (float)A)); };
	const auto Batas = [](double X, double B) { return Fisika::Jepit(X, -B, B); };
	const double Ail = Batas(J.r * .13, .4), Turun = Bagian.Contains(TEXT("flapL")) ? 0 : .3 * J.gearPos, Ekor = Batas(-J.y * 1.5, .3), Flap = -.5 * J.gearPos * (1 - J.sweep);
	const double Kiri = Batas(J.q * .45 - J.r * .07, .4), Kanan = Batas(J.q * .45 + J.r * .07, .4);
	Sirip(TEXT("stabL"), Kiri); Sirip(TEXT("stabR"), Kanan);
	Sirip(TEXT("elevL"), Kiri); Sirip(TEXT("elevR"), Kanan);
	Sirip(TEXT("ailL"), -Ail - Turun); Sirip(TEXT("ailR"), Ail - Turun);
	Sirip(TEXT("flapL"), Flap); Sirip(TEXT("flapR"), Flap);
	Sirip(TEXT("rud"), Ekor); Sirip(TEXT("rudL"), Ekor); Sirip(TEXT("rudR"), Ekor);
	const float Lipat = (float)(J.sweep * Fisika::Semua[Nomor].lipat);
	if (Lipat > 0) { Putaran(TEXT("wingL"), FQuat(FVector(0, 0, 1), -Lipat)); Putaran(TEXT("wingR"), FQuat(FVector(0, 0, 1), Lipat)); }

	// nosel F-22 cuma naik turun, Su-57 juga ke samping dan kiri kanannya beda waktu miring
	const double Tv = Fisika::Semua[Nomor].tv;
	const bool b3d = Tv == 1;
	const auto Nosel = [&](const TCHAR* Nama, double Sisi) {
		const double B = b3d ? .28 : .22, Naik = Batas(J.q * .6 + (b3d ? Sisi * Batas(J.r * .05, .12) : 0), B), Samping = b3d ? Batas(-J.y * .8, B) : 0;
		Putaran(Nama, FQuat(FVector(0, 0, 1), (float)-Samping) * FQuat(FVector(0, 1, 0), (float)Naik));
	};
	if (Tv > 0) { Nosel(TEXT("nozL"), -1); Nosel(TEXT("nozR"), 1); }

	const auto Tampil = [&](const TCHAR* Nama, bool b) { if (USceneComponent** M = Bagian.Find(Nama)) (*M)->SetVisibility(b); };
	Tampil(TEXT("gearDown"), J.gearPos > .5);
	Tampil(TEXT("gearUp"), J.gearPos <= .5);
	const float Ab = (float)J.ab, Goyang = Ab * (.94f + .035f * FMath::Sin(Umur * 41) + .025f * FMath::Sin(Umur * 67));
	for (const TCHAR* N : {TEXT("flameL"), TEXT("flameR")})
	{
		Tampil(N, Ab > .04f);
		if (USceneComponent** M = Bagian.Find(N)) (*M)->SetRelativeScale3D(FVector(FMath::Max(.05f, Goyang), .7f + .3f * Ab, .7f + .3f * Ab));
	}
	for (UMaterialInstanceDynamic* M : Api) { M->SetScalarParameterValue(TEXT("Kuat"), Goyang); M->SetVectorParameterValue(TEXT("Sumbu"), FLinearColor(GetActorForwardVector())); }
	for (UPointLightComponent* S : Sinar) { S->SetVisibility(Ab > .04f); S->SetIntensity(140 * Goyang); }
	for (UMaterialInstanceDynamic* M : Panas) M->SetScalarParameterValue(TEXT("Nyala"), Goyang + .04f * (float)J.thr);
}

// Sama dengan camera() di game.html: 0 di belakang jet, 1 jauh, 2 dari hidung
void AJetPawn::Kamera(float Dt)
{
	using namespace Fisika;
	const double S = FMath::Min(1.f, Dt * 5);
	CamF = Norm(CamF * (1 - S) + J.f * S);
	CamU = Norm(CamU * (1 - S) + J.u * S);
	CamU = Norm(CamU - CamF * Dot(CamU, CamF));
	if (!bMenu)
	{
		const double K = FMath::Min(1.f, Dt * 3);
		Tukik += ((J.ground || bJatuh ? 0 : Jepit((J.sink - 20) / 100, 0, 1)) - Tukik) * K;
		Ringan += ((J.ground || bJatuh ? 0 : Jepit((1 - J.g) / 4, 0, 1)) - Ringan) * K;
	}
	Vek F, U, P;
	if (Pandangan == 2)
	{
		F = Rot(Rot(J.f, J.u, Putar), Cross(J.u, Rot(J.f, J.u, Putar)), Tunduk);
		U = Norm(J.u - F * Dot(J.u, F));
		const Pesawat& A = Semua[Nomor];
		P = J.p + J.f * A.mataDepan + J.u * A.mataAtas;
	}
	else
	{
		F = Rot(CamF, CamU, Putar);
		const Vek L = Cross(CamU, F);
		F = Rot(F, L, Tunduk);
		U = Cross(F, L);
		const double Jauh = (Pandangan == 1 ? 46 : 21) * Semua[Nomor].jauh * (1 + J.ab * .12);
		P = J.p - F * Jauh + U * (Jauh * .2);
		P.z = std::max(P.z, Dek::Permukaan(P.x, P.y) + 1.2);
		F = Norm(J.p + U * (Jauh * .075) - P);
		P = P + U * (Jauh * .12 * Ringan);
		U = Norm(U - F * Dot(U, F));
	}
	const double G = bJatuh || bMenu ? 0 : J.ab * .0011 + Jepit(std::abs(J.g) - 4, 0, 5) * .0006 + (J.ground ? std::min(J.V, 80.) * .000012 : 0) + Goncangan() * .005 + (Alat.tahap == Dek::Tahap::Luncur || (Alat.tahap == Dek::Tahap::Ditahan && J.V > 1) ? .003 : 0) + (bMenu ? 0 : Tukik * .0012);
	F = Norm(F + U * ((FMath::FRand() - .5) * G) + Cross(U, F) * ((FMath::FRand() - .5) * G));
	Mata->SetWorldLocationAndRotation(KeUnreal(P), FRotationMatrix::MakeFromXZ(KeUnreal(F), KeUnreal(U)).ToQuat());
	Mata->SetFieldOfView((float)((Pandangan == 2 ? 72 : 62) + Jepit(J.V / 400, 0, 1) * 14 + J.ab * 4 + Tukik * 9) * 1.25f); // Unreal memakai sudut mendatar
}
