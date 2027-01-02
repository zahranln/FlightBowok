// Membaca model GLB langsung dari disk (Model/ kalau ada, kalau tidak ../src/), lalu menghaluskannya. Tidak ada langkah import.
#pragma once
#include "CoreMinimal.h"
#include "ProceduralMeshComponent.h"

class UMaterialInstanceDynamic;
class UMaterialInterface;
class UTexture2D;

struct FGlbBagian
{
	TArray<FVector> P, N;
	TArray<FVector2D> UV;
	TArray<FProcMeshTangent> T;
	TArray<int32> I;
	int32 Bahan = -1; // nomor bahan di file; -2 dan seterusnya: bahan nosel baru (Rinci.h)
};
struct FGlbNode
{
	FName Nama;
	int32 Induk = -1;
	FTransform Asal;
	TArray<FGlbBagian> Bagian;
};
struct FGlb
{
	TArray<FGlbNode> Node;
	TArray<UMaterialInterface*> Bahan; // sepanjang bahan di file
};

// File: nama di Data.inl, misalnya "f16". false kalau filenya tidak ada atau rusak
bool MuatGlb(const FString& File, UObject* Pemilik, FGlb& Hasil);
bool AdaGlb(const FString& File);
// Tekstur dari piksel BGRA, tanpa kompresi. bMip: buat versi kecilnya untuk jarak jauh
UTexture2D* BuatTekstur(int32 W, int32 H, const uint8* Piksel, bool bWarna, bool bMip);
UMaterialInterface* AmbilBahan(const TCHAR* Nama);
