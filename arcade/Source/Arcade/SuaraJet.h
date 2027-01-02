// Menyalurkan Bunyi.h ke pengeras suara lewat Unreal
#pragma once
#include "CoreMinimal.h"
#include "Bunyi.h"
#include "Components/SynthComponent.h"
#include "SuaraJet.generated.h"

UCLASS()
class USuaraJet : public USynthComponent
{
	GENERATED_BODY()

public:
	Bunyi::Mesin M;
	int32 Terisi() const { return Jumlah; } // banyaknya contoh yang sudah diminta Unreal

protected:
	virtual bool Init(int32& Laju) override { NumChannels = 2; LajuKini = Laju; return true; }
	virtual int32 OnGenerateAudio(float* Keluar, int32 N) override { M.Isi(Keluar, N / 2, LajuKini); Jumlah += N; return N; }

private:
	float LajuKini = 48000;
	std::atomic<int32> Jumlah{0};
};
