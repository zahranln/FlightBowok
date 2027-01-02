#include "Kapal.h"
#include "Glb.h"
#include "JetPawn.h"
#include "Kismet/GameplayStatics.h"
#include "ProceduralMeshComponent.h"

AKapal::AKapal()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics; // sesudah jet bergerak, kalau tidak pengaitnya tertinggal satu gambar
	RootComponent = Akar = CreateDefaultSubobject<USceneComponent>(TEXT("Akar"));
}

UProceduralMeshComponent* AKapal::Buat(const FGlbNode& N, const TArray<UMaterialInterface*>& Bahan)
{
	UProceduralMeshComponent* M = NewObject<UProceduralMeshComponent>(this);
	M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	M->SetupAttachment(Akar);
	M->SetRelativeTransform(N.Asal);
	M->RegisterComponent();
	for (int32 K = 0; K < N.Bagian.Num(); K++)
	{
		const FGlbBagian& B = N.Bagian[K];
		if (!B.I.Num()) continue;
		M->CreateMeshSection_LinearColor(K, B.P, B.I, B.N, B.UV, TArray<FLinearColor>(), B.T, false);
		if (Bahan.IsValidIndex(B.Bahan)) M->SetMaterial(K, Bahan[B.Bahan]);
	}
	return M;
}

static FVector Cm(const Fisika::Vek& V) { return FVector((float)V.x, (float)-V.y, (float)V.z) * 100; }
static Fisika::Vek Istirahat(int32 I) { return Dek::TitikMiring(Dek::Kawat[I], 0, Dek::Tinggi + .1); }

void AKapal::BeginPlay()
{
	Super::BeginPlay();
	SetActorLocation(Cm({Dek::X, Dek::Y, 0}));
	FGlb G;
	if (!MuatGlb(TEXT("kapal"), this, G)) return;
	for (const FGlbNode& N : G.Node)
	{
		const FString Nama = N.Nama.ToString();
		if (Nama == TEXT("kawat")) { for (UProceduralMeshComponent*& K : Kawat) K = Buat(N, G.Bahan); continue; }
		UProceduralMeshComponent* M = Buat(N, G.Bahan);
		for (int32 I = 0; I < 2; I++)
		{
			if (Nama == FString::Printf(TEXT("jbd%d"), I)) { Tahan[I] = M; AsalTahan[I] = N.Asal; }
			if (Nama == FString::Printf(TEXT("kait%d"), I)) { Kait[I] = M; AsalKait[I] = N.Asal; }
		}
	}
	for (int32 I = 0; I < 4; I++) Tengah[I] = Cm(Istirahat(I));
}

void AKapal::Tick(float Dt)
{
	Super::Tick(Dt);
	const AJetPawn* Jet = Cast<AJetPawn>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!Jet) return;
	const Dek::Alat& A = Jet->Alat;
	for (int32 I = 0; I < 2; I++)
	{
		const float T = (float)Peta::Halus01(A.tahan[I]) * 50; // sudut berdirinya sama dengan T0 di build_kapal.py
		if (Tahan[I]) Tahan[I]->SetRelativeLocationAndRotation(AsalTahan[I].GetLocation(), AsalTahan[I].GetRotation() * FQuat(FVector(0, 1, 0), FMath::DegreesToRadians(T)));
		// pengaitnya menunggu di bawah roda depan jet yang sedang dipakai
		if (Kait[I]) Kait[I]->SetRelativeLocation(AsalKait[I].GetLocation() + Cm(Dek::Arah(I) * (A.kait[I] + Dek::RodaDepan[Jet->NomorJet()])));
	}
	// Silinder 1 m di sumbu x direntang dari A ke B
	const auto Rentang = [](UProceduralMeshComponent* M, const FVector& Dari, const FVector& Ke) {
		if (M) M->SetWorldTransform(FTransform((Ke - Dari).ToOrientationQuat(), Dari, FVector(FVector::Dist(Dari, Ke) / 100, 1, 1)));
	};
	const bool bTahan = A.tahap == Dek::Tahap::Ditahan;
	for (int32 I = 0; I < 4; I++)
	{
		const bool b = bTahan && A.nomor == I;
		if (b) { Fisika::Vek P = Jet->J.p - Jet->J.f * Dek::Tali; P.z = Dek::Tinggi + .12; Tengah[I] = Cm(P); }
		else Tengah[I] = FMath::VInterpConstantTo(Tengah[I], Cm(Istirahat(I)), Dt, 2500); // ditarik kembali 25 m per detik
		for (int32 S = 0; S < 2; S++) Rentang(Kawat[I * 2 + S], Cm(Dek::TitikMiring(Dek::Kawat[I], S ? Dek::LebarKawat : -Dek::LebarKawat, Dek::Tinggi + .1)), Tengah[I]);
		if (b) Rentang(Kawat[8], Cm(Jet->J.p - Jet->J.f * 1.5 - Jet->J.u * .5), Tengah[I]);
	}
	if (Kawat[8]) Kawat[8]->SetVisibility(bTahan);
}
