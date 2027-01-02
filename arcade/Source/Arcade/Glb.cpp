#include "Glb.h"
#include "Async/ParallelFor.h"
#include "Dom/JsonObject.h"
#include "Engine/Texture2D.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Modules/ModuleManager.h"
#include "Rinci.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "TextureResource.h"
#include <string>

DEFINE_LOG_CATEGORY_STATIC(LogGlb, Log, All);

namespace
{
using FObj = TSharedPtr<FJsonObject>;
using FArr = TArray<TSharedPtr<FJsonValue>>;

// GLB: x kiri, y atas, z depan (m). Unreal: x depan, y kanan, z atas (cm)
FVector KeUe(const Fisika::Vek& V) { return FVector((float)V.z, (float)-V.x, (float)V.y); }

FString Cari(const FString& File)
{
	for (const FString& D : {FPaths::ProjectDir() / TEXT("Model"), FPaths::ProjectDir() / TEXT("../src")})
	{
		const FString P = D / (File + TEXT(".glb"));
		if (FPaths::FileExists(P)) return P;
	}
	return FString();
}

// Letak data dibaca ke angka biasa waktu dibuka, karena isi JSON tidak boleh disentuh beberapa thread sekaligus
struct FBaca
{
	struct FView { int64 Awal = 0, Panjang = 0; int32 Jarak = 0; };
	struct FAkses { int32 View = -1, Jenis = 0, Banyak = 0, Geser = 0; bool bNormal = false; };
	TArray<uint8> Isi;
	FObj J;
	TArray<FView> View;
	TArray<FAkses> Akses;

	const FArr& Daftar(const TCHAR* Nama) const
	{
		static const FArr Kosong;
		const FArr* A = nullptr;
		return J->TryGetArrayField(Nama, A) ? *A : Kosong;
	}
	FObj Isian(const TCHAR* Nama, int32 I) const { const FArr& A = Daftar(Nama); return A.IsValidIndex(I) ? A[I]->AsObject() : nullptr; }
	static int32 Int(const FObj& O, const TCHAR* Nama, int32 Kalau) { int32 X = Kalau; if (O.IsValid()) O->TryGetNumberField(Nama, X); return X; }
	static FObj Anak(const FObj& O, const TCHAR* Nama) { const FObj* A = nullptr; return O.IsValid() && O->TryGetObjectField(Nama, A) ? *A : nullptr; }

	bool Buka(const FString& Jalur)
	{
		if (!FFileHelper::LoadFileToArray(Isi, *Jalur) || Isi.Num() < 28) return false;
		uint32 Kepala[5];
		FMemory::Memcpy(Kepala, Isi.GetData(), 20);
		const int64 Bin = 28 + (int64)Kepala[3];
		if (Kepala[0] != 0x46546C67 || Bin > Isi.Num()) return false;
		const FUTF8ToTCHAR Teks((const ANSICHAR*)Isi.GetData() + 20, Kepala[3]);
		if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(FString(Teks.Length(), Teks.Get())), J) || !J.IsValid()) return false;
		for (const TSharedPtr<FJsonValue>& V : Daftar(TEXT("bufferViews")))
		{
			const FObj O = V->AsObject();
			FView W;
			W.Awal = Bin + Int(O, TEXT("byteOffset"), 0);
			W.Panjang = Int(O, TEXT("byteLength"), 0);
			W.Jarak = Int(O, TEXT("byteStride"), 0);
			if (W.Awal < Bin || W.Panjang < 0 || W.Awal + W.Panjang > Isi.Num()) return false;
			View.Add(W);
		}
		for (const TSharedPtr<FJsonValue>& V : Daftar(TEXT("accessors")))
		{
			const FObj O = V->AsObject();
			FAkses A;
			A.View = Int(O, TEXT("bufferView"), -1);
			A.Jenis = Int(O, TEXT("componentType"), 0);
			A.Banyak = Int(O, TEXT("count"), 0);
			A.Geser = Int(O, TEXT("byteOffset"), 0);
			O->TryGetBoolField(TEXT("normalized"), A.bNormal);
			Akses.Add(A);
		}
		return true;
	}
	// Semua angka sebuah accessor sebagai double, N angka per titik. false kalau tidak ada atau keluar dari file
	bool Angka(int32 Nomor, int32 N, TArray<double>& O) const
	{
		if (!Akses.IsValidIndex(Nomor) || !View.IsValidIndex(Akses[Nomor].View)) return false;
		const FAkses& A = Akses[Nomor];
		const FView& V = View[A.View];
		const int32 B = A.Jenis == 5126 || A.Jenis == 5125 ? 4 : A.Jenis == 5123 ? 2 : 1, Jarak = FMath::Max(V.Jarak, B * N);
		if (A.Banyak < 1 || A.Geser < 0 || A.Geser + (int64)Jarak * (A.Banyak - 1) + B * N > V.Panjang) return false;
		const uint8* D = Isi.GetData() + V.Awal + A.Geser;
		O.SetNumUninitialized(A.Banyak * N);
		for (int32 I = 0; I < A.Banyak; I++) for (int32 K = 0; K < N; K++)
		{
			const uint8* Q = D + (int64)I * Jarak + K * B;
			double X;
			if (A.Jenis == 5126) { float F; FMemory::Memcpy(&F, Q, 4); X = F; }
			else if (A.Jenis == 5125) { uint32 U; FMemory::Memcpy(&U, Q, 4); X = U; }
			else if (A.Jenis == 5123) { uint16 U; FMemory::Memcpy(&U, Q, 2); X = A.bNormal ? U / 65535. : U; }
			else X = A.bNormal ? *Q / 255. : *Q;
			O[I * N + K] = X;
		}
		return true;
	}
};

struct FKunci
{
	int32 A[8];
	bool operator==(const FKunci& B) const { return FMemory::Memcmp(A, B.A, sizeof(A)) == 0; }
	friend uint32 GetTypeHash(const FKunci& K) { return FCrc::MemCrc32(K.A, sizeof(K.A)); }
};

// Segitiga lepas jadi titik bersama, lengkap dengan arah tekstur untuk peta timbul
void Susun(const std::vector<Halus::Segitiga>& S, FGlbBagian& B)
{
	TMap<FKunci, int32> Nomor;
	Nomor.Reserve((int32)S.size());
	TArray<FVector> TX, TY;
	B.I.Reserve((int32)S.size() * 3);
	for (const Halus::Segitiga& T : S)
	{
		int32 Id[3];
		for (int32 K = 0; K < 3; K++)
		{
			const Halus::Titik& Q = T[K];
			const FKunci Kunci = {{FMath::RoundToInt((float)(Q.p.x * 1e4)), FMath::RoundToInt((float)(Q.p.y * 1e4)), FMath::RoundToInt((float)(Q.p.z * 1e4)), FMath::RoundToInt((float)(Q.n.x * 500)), FMath::RoundToInt((float)(Q.n.y * 500)), FMath::RoundToInt((float)(Q.n.z * 500)), FMath::RoundToInt((float)(Q.u * 65536)), FMath::RoundToInt((float)(Q.v * 65536))}};
			if (const int32* Ada = Nomor.Find(Kunci)) Id[K] = *Ada;
			else
			{
				Id[K] = B.P.Add(KeUe(Q.p) * 100);
				Nomor.Add(Kunci, Id[K]);
				B.N.Add(KeUe(Q.n));
				B.UV.Add(FVector2D((float)Q.u, (float)Q.v));
				TX.Add(FVector::ZeroVector);
				TY.Add(FVector::ZeroVector);
			}
		}
		if (Id[0] == Id[1] || Id[1] == Id[2] || Id[0] == Id[2]) continue;
		const FVector E1 = B.P[Id[1]] - B.P[Id[0]], E2 = B.P[Id[2]] - B.P[Id[0]];
		const FVector2D U1 = B.UV[Id[1]] - B.UV[Id[0]], U2 = B.UV[Id[2]] - B.UV[Id[0]];
		const float D = U1.X * U2.Y - U2.X * U1.Y;
		const FVector X = (E1 * U2.Y - E2 * U1.Y) * FMath::Sign(D), Y = (E2 * U1.X - E1 * U2.X) * FMath::Sign(D);
		for (const int32 K : Id) { B.I.Add(K); TX[K] += X; TY[K] += Y; }
	}
	B.T.Reserve(B.P.Num());
	for (int32 K = 0; K < B.P.Num(); K++)
	{
		FVector X = TX[K] - B.N[K] * FVector::DotProduct(TX[K], B.N[K]);
		if (!X.Normalize()) { FVector Y; B.N[K].FindBestAxisVectors(X, Y); }
		B.T.Add(FProcMeshTangent(X, FVector::DotProduct(FVector::CrossProduct(B.N[K], X), TY[K]) < 0));
	}
}

struct FGambar { int32 W = 0, H = 0; TArray64<uint8> Piksel; };
}

bool AdaGlb(const FString& File) { return !Cari(File).IsEmpty(); }

UMaterialInterface* AmbilBahan(const TCHAR* Nama)
{
	UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Bahan/%s.%s"), Nama, Nama));
	if (!M) UE_LOG(LogGlb, Error, TEXT("Bahan %s belum ada. Jalankan Content/Python/bahan.py"), Nama);
	return M ? M : UMaterial::GetDefaultMaterial(MD_Surface);
}

UTexture2D* BuatTekstur(int32 W, int32 H, const uint8* Piksel, bool bWarna, bool bMip)
{
	UTexture2D* T = NewObject<UTexture2D>(GetTransientPackage(), NAME_None, RF_Transient);
	T->PlatformData = new FTexturePlatformData();
	T->PlatformData->SizeX = W;
	T->PlatformData->SizeY = H;
	T->PlatformData->PixelFormat = PF_B8G8R8A8;
	TArray64<uint8> Lama, Baru;
	const uint8* Dari = Piksel;
	for (;;)
	{
		FTexture2DMipMap* M = new FTexture2DMipMap();
		M->SizeX = W;
		M->SizeY = H;
		T->PlatformData->Mips.Add(M);
		M->BulkData.Lock(LOCK_READ_WRITE);
		FMemory::Memcpy(M->BulkData.Realloc((int64)W * H * 4), Dari, (int64)W * H * 4);
		M->BulkData.Unlock();
		if (!bMip || (W == 1 && H == 1)) break;
		// versi setengah ukuran: rata-rata 2 x 2 piksel
		const int32 W2 = FMath::Max(1, W / 2), H2 = FMath::Max(1, H / 2);
		Baru.SetNumUninitialized((int64)W2 * H2 * 4);
		ParallelFor(H2, [&](int32 Y) {
			const uint8* A = Dari + (int64)FMath::Min(Y * 2, H - 1) * W * 4;
			const uint8* B = Dari + (int64)FMath::Min(Y * 2 + 1, H - 1) * W * 4;
			uint8* O = Baru.GetData() + (int64)Y * W2 * 4;
			for (int32 X = 0; X < W2; X++) for (int32 K = 0; K < 4; K++)
			{
				const int32 P = FMath::Min(X * 2, W - 1) * 4 + K, Q = FMath::Min(X * 2 + 1, W - 1) * 4 + K;
				O[X * 4 + K] = (uint8)((A[P] + A[Q] + B[P] + B[Q] + 2) / 4);
			}
		});
		Swap(Lama, Baru);
		Dari = Lama.GetData();
		W = W2;
		H = H2;
	}
	T->SRGB = bWarna;
	T->Filter = bMip ? TF_Trilinear : TF_Bilinear;
	T->AddressX = bMip ? TA_Wrap : TA_Clamp;
	T->AddressY = bMip ? TA_Wrap : TA_Clamp;
	T->NeverStream = true;
	T->UpdateResource();
	return T;
}

bool MuatGlb(const FString& File, UObject* Pemilik, FGlb& Hasil)
{
	FBaca B;
	const FString Jalur = Cari(File);
	if (Jalur.IsEmpty() || !B.Buka(Jalur)) { UE_LOG(LogGlb, Error, TEXT("Model %s tidak terbaca"), *File); return false; }
	const double Mulai = FPlatformTime::Seconds();

	// ---------- bentuk
	const FArr& NodeJ = B.Daftar(TEXT("nodes"));
	Hasil.Node.SetNum(NodeJ.Num());
	struct FKerja { int32 Node, Bagian, Titik, UV, Urut, Bahan; };
	TArray<FKerja> Kerja;
	for (int32 I = 0; I < NodeJ.Num(); I++)
	{
		const FObj N = NodeJ[I]->AsObject();
		FGlbNode& O = Hasil.Node[I];
		O.Nama = FName(*N->GetStringField(TEXT("name")));
		const FArr* A = nullptr;
		if (N->TryGetArrayField(TEXT("translation"), A) && A->Num() == 3) O.Asal.SetLocation(KeUe({(*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber()}) * 100);
		// sumbu putar ikut ditukar; arah putarnya berbalik karena Unreal bertangan kiri
		if (N->TryGetArrayField(TEXT("rotation"), A) && A->Num() == 4) O.Asal.SetRotation(FQuat((float)-(*A)[2]->AsNumber(), (float)(*A)[0]->AsNumber(), (float)-(*A)[1]->AsNumber(), (float)(*A)[3]->AsNumber()).GetNormalized());
		const FObj Jaring = B.Isian(TEXT("meshes"), FBaca::Int(N, TEXT("mesh"), -1));
		if (!Jaring.IsValid()) continue;
		for (const TSharedPtr<FJsonValue>& P : Jaring->GetArrayField(TEXT("primitives")))
		{
			const FObj Prim = P->AsObject(), At = FBaca::Anak(Prim, TEXT("attributes"));
			Kerja.Add({I, O.Bagian.AddDefaulted(), FBaca::Int(At, TEXT("POSITION"), -1), FBaca::Int(At, TEXT("TEXCOORD_0"), -1), FBaca::Int(Prim, TEXT("indices"), -1), FBaca::Int(Prim, TEXT("material"), -1)});
		}
	}
	for (int32 I = 0; I < NodeJ.Num(); I++)
	{
		const FArr* A = nullptr;
		if (NodeJ[I]->AsObject()->TryGetArrayField(TEXT("children"), A)) for (const TSharedPtr<FJsonValue>& C : *A)
		{
			const int32 K = (int32)C->AsNumber();
			if (Hasil.Node.IsValidIndex(K)) Hasil.Node[K].Induk = I;
		}
	}
	const std::string Nama = TCHAR_TO_UTF8(*File);
	// model yang segitiganya sudah rapat (F-15) cukup dibagi dua: dibagi empat jadi 1,8 juta segitiga tanpa beda yang kelihatan
	int32 Rapat = 0;
	for (const FKerja& Q : Kerja) if (B.Akses.IsValidIndex(Q.Urut)) Rapat += B.Akses[Q.Urut].Banyak / 3;
	const int32 Bagi = Rapat > 150000 ? 2 : 4;
	TArray<FGlbBagian> Ban;
	Ban.SetNum(Kerja.Num());
	ParallelFor(Kerja.Num(), [&](int32 W) {
		const FKerja& Q0 = Kerja[W];
		FGlbNode& N = Hasil.Node[Q0.Node];
		FGlbBagian& O = N.Bagian[Q0.Bagian];
		TArray<double> P, UV, Urut;
		if (!B.Angka(Q0.Titik, 3, P)) return;
		const bool bUV = B.Angka(Q0.UV, 2, UV), bUrut = B.Angka(Q0.Urut, 1, Urut);
		O.Bahan = Q0.Bahan;
		const int32 Titik = P.Num() / 3, Sudut = bUrut ? Urut.Num() : Titik;
		const FString NamaNode = N.Nama.ToString();
		const bool bBadan = NamaNode == TEXT("body") || NamaNode == TEXT("nozzle"), bApi = NamaNode.StartsWith(TEXT("flame"));
		std::vector<Halus::Segitiga> S;
		S.reserve(Sudut / 3);
		for (int32 I = 0; I + 2 < Sudut; I += 3)
		{
			Halus::Segitiga T;
			bool bBenar = true;
			for (int32 K = 0; K < 3; K++)
			{
				const int32 Q = bUrut ? (int32)Urut[I + K] : I + K;
				if (Q < 0 || Q >= Titik) { bBenar = false; break; }
				T[K].p = {P[Q * 3], P[Q * 3 + 1], P[Q * 3 + 2]};
				if (bUV && Q * 2 + 1 < UV.Num()) { T[K].u = UV[Q * 2]; T[K].v = UV[Q * 2 + 1]; }
			}
			if (bBenar && !(bBadan && Rinci::Dibuang(Nama.c_str(), T))) S.push_back(T);
		}
		if (!bUV && NamaNode == TEXT("gearDown")) { Ban[W].Bahan = -2 - Rinci::Karet; Susun(Halus::Haluskan(Rinci::Ban(S)), Ban[W]); }
		Susun(bApi ? S : Halus::Haluskan(std::move(S), 34, Bagi), O);
	});
	for (int32 W = 0; W < Kerja.Num(); W++) if (Ban[W].I.Num()) Hasil.Node[Kerja[W].Node].Bagian.Add(MoveTemp(Ban[W]));
	// nosel baru jadi satu node sendiri
	const Rinci::Hasil R = Rinci::Buat(Nama.c_str());
	FGlbNode Nosel;
	Nosel.Nama = TEXT("rinci");
	for (int32 I = 0; I < Rinci::BanyakBahan; I++) if (!R.Bagian[I].empty())
	{
		FGlbBagian& O = Nosel.Bagian[Nosel.Bagian.AddDefaulted()];
		O.Bahan = -2 - I;
		Susun(Halus::Haluskan(R.Bagian[I], 40, 1), O);
	}
	if (Nosel.Bagian.Num()) Hasil.Node.Add(MoveTemp(Nosel));

	// ---------- gambar: warna apa adanya, lainnya sebagai angka biasa
	const FArr& BahanJ = B.Daftar(TEXT("materials"));
	const auto Gambar = [&](const FObj& T) { return T.IsValid() ? FBaca::Int(B.Isian(TEXT("textures"), FBaca::Int(T, TEXT("index"), -1)), TEXT("source"), -1) : -1; };
	TMap<TPair<int32, bool>, UTexture2D*> Jadi;
	TArray<int32> Perlu;
	const auto Catat = [&](const FObj& T) { const int32 G = Gambar(T); if (G >= 0) Perlu.AddUnique(G); };
	for (const TSharedPtr<FJsonValue>& V : BahanJ)
	{
		const FObj Pbr = FBaca::Anak(V->AsObject(), TEXT("pbrMetallicRoughness"));
		Catat(FBaca::Anak(Pbr, TEXT("baseColorTexture")));
		Catat(FBaca::Anak(Pbr, TEXT("metallicRoughnessTexture")));
		Catat(FBaca::Anak(V->AsObject(), TEXT("normalTexture")));
	}
	IImageWrapperModule& Modul = FModuleManager::LoadModuleChecked<IImageWrapperModule>(TEXT("ImageWrapper"));
	TArray<FGambar> Isi;
	Isi.SetNum(Perlu.Num());
	TArray<int32> Letak;
	for (const int32 G : Perlu) Letak.Add(FBaca::Int(B.Isian(TEXT("images"), G), TEXT("bufferView"), -1));
	ParallelFor(Perlu.Num(), [&](int32 I) {
		if (!B.View.IsValidIndex(Letak[I])) return;
		const uint8* D = B.Isi.GetData() + B.View[Letak[I]].Awal;
		const int64 L = B.View[Letak[I]].Panjang;
		const TSharedPtr<IImageWrapper> W = Modul.CreateImageWrapper(Modul.DetectImageFormat(D, L));
		if (W.IsValid() && W->SetCompressed(D, L) && W->GetRaw(ERGBFormat::BGRA, 8, Isi[I].Piksel)) { Isi[I].W = W->GetWidth(); Isi[I].H = W->GetHeight(); }
	});
	const auto Tekstur = [&](const FObj& T, bool bWarna) -> UTexture2D* {
		const int32 G = Gambar(T), I = Perlu.Find(G);
		if (G < 0 || I == INDEX_NONE || !Isi[I].W) return nullptr;
		UTexture2D*& O = Jadi.FindOrAdd(TPair<int32, bool>(G, bWarna));
		if (!O) O = BuatTekstur(Isi[I].W, Isi[I].H, Isi[I].Piksel.GetData(), bWarna, true);
		return O;
	};

	// ---------- bahan
	static const uint8 PutihBgra[4] = {255, 255, 255, 255}, DatarBgra[4] = {255, 128, 128, 255};
	UTexture2D* Putih = BuatTekstur(1, 1, PutihBgra, false, false);
	UTexture2D* Datar = BuatTekstur(1, 1, DatarBgra, false, false);
	for (const TSharedPtr<FJsonValue>& V : BahanJ)
	{
		const FObj M = V->AsObject(), Pbr = FBaca::Anak(M, TEXT("pbrMetallicRoughness")), Ao = FBaca::Anak(M, TEXT("occlusionTexture")), Orm = FBaca::Anak(Pbr, TEXT("metallicRoughnessTexture"));
		FString Tembus;
		M->TryGetStringField(TEXT("alphaMode"), Tembus);
		FLinearColor Warna = FLinearColor::White;
		double Logam = 1, Kasar = 1;
		const FArr* A = nullptr;
		if (Pbr.IsValid())
		{
			if (Pbr->TryGetArrayField(TEXT("baseColorFactor"), A) && A->Num() == 4) Warna = FLinearColor((float)(*A)[0]->AsNumber(), (float)(*A)[1]->AsNumber(), (float)(*A)[2]->AsNumber(), (float)(*A)[3]->AsNumber());
			Pbr->TryGetNumberField(TEXT("metallicFactor"), Logam);
			Pbr->TryGetNumberField(TEXT("roughnessFactor"), Kasar);
		}
		UMaterialInstanceDynamic* I = UMaterialInstanceDynamic::Create(AmbilBahan(Tembus == TEXT("BLEND") ? TEXT("M_Kaca") : Tembus == TEXT("MASK") ? TEXT("M_PesawatBolong") : TEXT("M_Pesawat")), Pemilik);
		const auto Pasang = [&](const TCHAR* Nama2, UTexture2D* T, UTexture2D* Kalau) { I->SetTextureParameterValue(Nama2, T ? T : Kalau); };
		Pasang(TEXT("Warna"), Tekstur(FBaca::Anak(Pbr, TEXT("baseColorTexture")), true), Putih);
		Pasang(TEXT("Timbul"), Tekstur(FBaca::Anak(M, TEXT("normalTexture")), false), Datar);
		Pasang(TEXT("Orm"), Tekstur(Orm, false), Putih);
		I->SetVectorParameterValue(TEXT("Faktor"), Warna);
		I->SetScalarParameterValue(TEXT("Alfa"), Warna.A);
		I->SetScalarParameterValue(TEXT("Logam"), (float)Logam);
		I->SetScalarParameterValue(TEXT("Kasar"), (float)Kasar);
		// celah gelap hanya dipakai kalau gambarnya memang sama dengan gambar kasar dan logam
		I->SetScalarParameterValue(TEXT("PakaiCelah"), Gambar(Ao) >= 0 && Gambar(Ao) == Gambar(Orm) ? 1.f : 0.f);
		Hasil.Bahan.Add(I);
	}
	UE_LOG(LogGlb, Log, TEXT("%s: %d gambar, %.1f detik"), *Jalur, Perlu.Num(), FPlatformTime::Seconds() - Mulai);
	return true;
}
