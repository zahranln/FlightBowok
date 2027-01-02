#include "ArcadeHUD.h"
#include "Bunyi.h"
#include "Dunia.h"
#include "Camera/PlayerCameraManager.h"
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "GameFramework/PlayerController.h"
#include "JetPawn.h"
#include "RenderUtils.h"

// Rata: 0 kiri, .5 tengah, 1 kanan
void AArcadeHUD::Tulis(const FString& Teks, float X, float Y, float Besar, float Rata, const FLinearColor& Warna)
{
	UFont* F = GEngine->GetLargeFont();
	float W = 0, H = 0;
	GetTextSize(Teks, W, H, F, Besar);
	// pinggiran gelap supaya terbaca di atas awan dan badan jet yang terang
	for (const FVector2D& G : {FVector2D(-1, -1), FVector2D(1, -1), FVector2D(-1, 1), FVector2D(1, 1)}) DrawText(Teks, FLinearColor(0, 0, 0, .5f * Warna.A), X - W * Rata + G.X * Besar, Y + G.Y * Besar, F, Besar);
	DrawText(Teks, Warna, X - W * Rata, Y, F, Besar);
}

void AArcadeHUD::DrawHUD()
{
	Super::DrawHUD();
	const AJetPawn* P = Cast<AJetPawn>(GetOwningPawn());
	if (!P || !Canvas) return;
	const Fisika::Jet& J = P->J;
	const float W = Canvas->SizeX, H = Canvas->SizeY, S = H / 1080;
	const FLinearColor Hijau(.45f, 1, .6f, .95f), Putih(1, 1, 1, .9f), Merah(1, .25f, .15f, 1);

	Tulis(P->Kredit(), W - 20 * S, H - 28 * S, .8f * S, 1, FLinearColor(1, 1, 1, .55f));
	Tulis(TEXT("Kapal induk: k26_k29 (Sketchfab), CC BY 4.0, diubah"), W - 20 * S, H - 50 * S, .8f * S, 1, FLinearColor(1, 1, 1, .55f));
	if (P->bMenu)
	{
		DrawRect(FLinearColor(0, 0, 0, .55f), 0, 0, W, H);
		const ADunia* D = ADunia::Ambil(GetWorld());
		const FString Isi[] = {TEXT("Lanjut terbang"), TEXT("Mulai di kapal induk"), TEXT("Suasana:  ") + (D ? D->NamaSuasana() : FString()), P->bTanpaBatas ? TEXT("Batas fps:  tanpa batas (kipas lebih berisik)") : TEXT("Batas fps:  60"), FString(TEXT("Jenis suara:  ")) + UTF8_TO_TCHAR(Bunyi::SemuaGaya[P->JenisSuara].Nama), P->KerasSuara ? FString::Printf(TEXT("Keras suara:  %d%%"), P->KerasSuara) : FString(TEXT("Keras suara:  mati")), TEXT("Keluar dari game")};
		for (int32 I = 0; I < AJetPawn::BanyakMenu; I++)
		{
			const FBox2D K = AJetPawn::KotakMenu(I, W, H);
			const bool b = I == P->Pilihan;
			DrawRect(b ? FLinearColor(.1f, .45f, .2f, .85f) : FLinearColor(0, 0, 0, .5f), K.Min.X, K.Min.Y, K.GetSize().X, K.GetSize().Y);
			Tulis(Isi[I], W / 2, K.Min.Y + 18 * S, 1.3f * S, .5f, b ? FLinearColor::White : Putih);
		}
		return;
	}

	const auto Garis = [&](float X1, float Y1, float X2, float Y2, const FLinearColor& C, float Tebal) {
		DrawLine(X1, Y1, X2, Y2, FLinearColor(0, 0, 0, .35f * C.A), Tebal + 2 * S);
		DrawLine(X1, Y1, X2, Y2, C, Tebal);
	};
	// garis tempat jet menuju dan cakrawala, digambar di dunia supaya selalu pas
	const auto Layar = [&](const Fisika::Vek& Arah, FVector2D& O) {
		const FVector T = P->KeUnreal(J.p + Arah * 2000), Q = Project(T);
		O = FVector2D(Q.X, Q.Y);
		return Q.Z > 0;
	};
	FVector2D A, B;
	if (P->Tukik > .02 && PlayerOwner && PlayerOwner->PlayerCameraManager)
	{
		// garis angin waktu menukik: butir udara yang diam di dunia, diulang tiap 60 m di sekitar kamera
		const FVector Mata = PlayerOwner->PlayerCameraManager->GetCameraLocation(), Ekor = P->KeUnreal(J.v) * .02f;
		const FVector Badan = Project(P->GetActorLocation());
		const float Kotak = 6000, KeJet = FVector::Dist(Mata, P->GetActorLocation());
		TArray<FCanvasUVTri> Segitiga; // DrawLine selalu pekat, jadi garisnya segitiga tipis yang memudar ke ujung
		FRandomStream Acak(7);
		for (int32 I = 0; I < 200; I++)
		{
			const FVector T = FVector(Acak.GetFraction(), Acak.GetFraction(), Acak.GetFraction()) - Mata / Kotak;
			const FVector C = FVector(FMath::Frac(T.X) - .5f, FMath::Frac(T.Y) - .5f, FMath::Frac(T.Z) - .5f) * Kotak;
			const float Jarak = C.Size(), Terang = (float)P->Tukik * .7f * FMath::Clamp((Jarak - 500) / 500, 0.f, 1.f) * FMath::Clamp(2 - Jarak / 1500, 0.f, 1.f);
			if (Terang < .02f) continue;
			const FVector Q = Project(Mata + C), R = Project(Mata + C + Ekor);
			const FVector2D Panjang(R.X - Q.X, R.Y - Q.Y);
			if (Q.Z <= 0 || R.Z <= 0 || (Jarak > KeJet && Badan.Z > 0 && FVector2D(Q.X - Badan.X, Q.Y - Badan.Y).Size() < 260 * S)) continue; // tertutup badan jet
			const FVector2D Tebal = FVector2D(-Panjang.Y, Panjang.X).GetSafeNormal() * 1.5f * S;
			FCanvasUVTri G;
			G.V0_Pos = FVector2D(Q.X, Q.Y) + Tebal; G.V1_Pos = FVector2D(Q.X, Q.Y) - Tebal; G.V2_Pos = FVector2D(R.X, R.Y);
			G.V0_Color = G.V1_Color = FLinearColor(1, 1, 1, Terang); G.V2_Color = FLinearColor(1, 1, 1, 0);
			Segitiga.Add(G);
		}
		if (Segitiga.Num()) // daftar kosong membuat Unreal berhenti
		{
			FCanvasTriangleItem Semua(Segitiga, GWhiteTexture);
			Semua.BlendMode = SE_BLEND_Translucent;
			Canvas->DrawItem(Semua);
		}
	}
	if (Layar(J.f, A)) { Garis(A.X - 12 * S, A.Y, A.X - 4 * S, A.Y, Hijau, 2 * S); Garis(A.X + 4 * S, A.Y, A.X + 12 * S, A.Y, Hijau, 2 * S); Garis(A.X, A.Y + 4 * S, A.X, A.Y + 12 * S, Hijau, 2 * S); }
	if (J.V > 20 && Layar(Fisika::Norm(J.v), A))
		for (int32 I = 0; I < 16; I++)
		{
			const float T = I * PI / 8, U = (I + 1) * PI / 8;
			Garis(A.X + FMath::Cos(T) * 8 * S, A.Y + FMath::Sin(T) * 8 * S, A.X + FMath::Cos(U) * 8 * S, A.Y + FMath::Sin(U) * 8 * S, Hijau, 2 * S);
		}
	const Fisika::Vek Datar = Fisika::Norm({J.f.x, J.f.y, 0}), Kiri = {-Datar.y, Datar.x, 0};
	for (int32 D = -60; D <= 60; D += 10)
	{
		const double R = D * .017453292519943295;
		const Fisika::Vek C = Datar * std::cos(R) + Fisika::Vek{0, 0, std::sin(R)};
		const double L = D ? .05 : .12;
		for (const double K : {-1., 1.}) if (Layar(C + Kiri * (K * L), A) && Layar(C + Kiri * (K * L * 2), B)) Garis(A.X, A.Y, B.X, B.Y, FLinearColor(.45f, 1, .6f, D ? .45f : .8f), 1.5f * S);
	}

	const float X = W / 2, Y = H / 2;
	// penunjuk kapal induk, dan keadaan katapel atau kawatnya
	const double Jauh = Fisika::Len(Fisika::Vek{Dek::X, Dek::Y, Dek::Tinggi} - J.p);
	const FVector K = Project(P->KeUnreal({Dek::X, Dek::Y, 70}));
	if (Jauh > 600 && K.Z > 0) Tulis(FString::Printf(TEXT("KAPAL INDUK %.1f km"), Jauh / 1000), K.X, K.Y - 24 * S, .9f * S, .5f, Hijau);
	const Dek::Alat& D = P->Alat;
	if (D.tahap == Dek::Tahap::Siap) Tulis(D.tahan[D.nomor] < 1 ? TEXT("Terpasang di katapel, penahan semburan naik") : TEXT("KATAPEL SIAP, tahan gas sampai penuh"), X, H * .72f, 1.4f * S, .5f, Hijau);
	else if (D.tahap == Dek::Tahap::Tegang) Tulis(TEXT("BERSIAP"), X, H * .72f, 1.4f * S, .5f, Hijau);
	else if (D.tahap == Dek::Tahap::Ditahan) Tulis(FString::Printf(TEXT("KAWAT %d"), D.nomor + 1), X, H * .72f, 1.4f * S, .5f, Hijau);
	Tulis(FString::Printf(TEXT("%.0f"), J.V * 3.6), X - 430 * S, Y - 20 * S, 2 * S, 1, Hijau);
	Tulis(TEXT("km/jam"), X - 430 * S, Y + 22 * S, S, 1, Hijau);
	Tulis(FString::Printf(TEXT("M %.2f   G %.1f"), J.mach, J.g), X - 430 * S, Y + 46 * S, S, 1, Hijau);
	Tulis(FString::Printf(TEXT("%.0f"), J.h), X + 430 * S, Y - 20 * S, 2 * S, 0, Hijau);
	Tulis(TEXT("m di atas laut"), X + 430 * S, Y + 22 * S, S, 0, Hijau);
	if (J.agl < 600) Tulis(FString::Printf(TEXT("tanah %.0f m"), J.agl), X + 430 * S, Y + 46 * S, S, 0, J.agl < 120 && J.sink > 15 ? Merah : Hijau);
	Tulis(FString::Printf(TEXT("%s   GAS %.0f%%%s%s"), *P->NamaJet(), J.thr * 100, J.ab > .1 ? TEXT("   AFTERBURNER") : TEXT(""), J.gear > .5 ? TEXT("   RODA") : TEXT("")), X, H - 60 * S, 1.2f * S, .5f, Putih);
	if (!P->Kabar.IsEmpty()) Tulis(P->Kabar, X, H * .3f, 2 * S, .5f, Merah);
	else if (J.goyang > .5) Tulis(TEXT("STALL, turunkan hidung dan tambah gas"), X, H * .3f, 2.2f * S, .5f, Merah);
	if (P->bBantuan)
	{
		const TCHAR* Baris[] = {TEXT("W S  dongak, tunduk      A D  miring      Q E  belok"), TEXT("X Z  gas      Spasi  afterburner      B  rem      T  manuver ekstrem"), TEXT("1 - 9  ganti pesawat      C  kamera      P  kamera lurus lagi      G  roda      F  sayap F-14"), TEXT("Mouse kiri ditahan  lihat sekeliling      R  ulang di udara      L  mulai di landasan      K  mulai di kapal induk      H  tutup bantuan ini      Esc  menu dan setelan"), TEXT("Xbox: stik kiri terbang, stik kanan lihat (ditekan: lurus lagi), RT LT gas, A afterburner, B rem, X roda, Y kamera, LB RB belok, Start menu (mulai di kapal induk ada di situ)")};
		for (int32 I = 0; I < 5; I++) Tulis(Baris[I], 40 * S, 40 * S + I * 26 * S, S, 0, Putih);
	}
}
