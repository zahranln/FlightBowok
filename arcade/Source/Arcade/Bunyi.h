// Semua suara jet dihitung langsung, tanpa file rekaman. Sengaja tanpa Unreal supaya bisa diuji sendiri: node arcade/uji/uji.js
// SuaraJet.cpp mengisi Mau dan Kejadian dari game, Isi() dipanggil dari benang suara.
#pragma once
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>

namespace Bunyi
{
// Keadaan yang mengalir terus, 0 sampai 1. Hidup: mesinnya jalan. Yang bukan 0 sampai 1: Besar (1 mesin biasa, lebih besar = suaranya lebih rendah), Belakang (-1 kamera di depan jet, 1 di belakangnya)
enum { Hidup, Gas, Api, Angin, Getar, GerakRoda, Gelinding, Dalam, AwasTanah, AwasStall, Kembar, Besar, Belakang, Keras, BanyakMau };
// Yang terjadi sekali: tambah satu untuk membunyikannya
enum { ApiNyala, Mendarat, RodaPas, Dentum, Hancur, BanyakKejadian };

static const float Pi = 3.14159265f, Lewat = 9; // Lewat: detik, kejadian setua ini sudah tidak berbunyi

// Pilihan jenis suara di menu: pengali tiap lapisan
enum { Gemuruh, Deru, Serak, Retak, Siul, Desis, TinggiSiul, BanyakLapis };
struct Gaya { const char* Nama; float Lapis[BanyakLapis]; };
static const Gaya SemuaGaya[] = {
	{"Asli", {1, 1, 1, 1, 1, 1, 1}},
	{"Berat", {2.6f, .75f, .3f, .8f, .3f, .6f, .72f}},
	{"Melengking", {.4f, .7f, 1.5f, .6f, 3.4f, 1, 1.12f}},
	{"Garang", {1, .75f, 2.2f, 1.7f, .7f, 1, .9f}},
};
static const int BanyakGaya = sizeof(SemuaGaya) / sizeof(SemuaGaya[0]);

// Penyaring nada rendah (R), tengah (T), dan tinggi (H)
struct Saring
{
	float a = 0, b = 0, g = 0, k = 1, n = 1;
	void Setel(float hz, float q, float laju) { g = std::tan(Pi * std::min(std::max(hz, .1f), laju * .45f) / laju); k = 1 / q; n = 1 / (1 + g * (g + k)); }
	void Jalan(float x, float& r, float& t, float& h) { h = (x - a * (g + k) - b) * n; t = g * h + a; a = g * h + t; r = g * t + b; b = g * t + r; }
	float R(float x) { float r, t, h; Jalan(x, r, t, h); return r; }
	float T(float x) { float r, t, h; Jalan(x, r, t, h); return t * k; }
	float H(float x) { float r, t, h; Jalan(x, r, t, h); return h; }
};

struct Mesin
{
	std::atomic<float> Mau[BanyakMau];
	std::atomic<int> Kejadian[BanyakKejadian];
	std::atomic<int> Jenis; // nomor di SemuaGaya
	std::atomic<float> Puncak; // suara terkeras sejak terakhir dinolkan, sebelum dikali Keras: dipakai -uji yang selalu bisu

	Mesin()
	{
		for (auto& m : Mau) m = 0;
		for (auto& k : Kejadian) k = 0;
		for (float& u : umur) u = Lewat;
		Puncak = 0;
		Jenis = 0;
		for (float& l : lapis) l = 1;
		Mau[Hidup] = kini[Hidup] = Mau[Besar] = kini[Besar] = Mau[Belakang] = kini[Belakang] = Mau[Kembar] = kini[Kembar] = 1;
	}

	// dua saluran berselang-seling: kiri, kanan
	void Isi(float* keluar, int pasang, float laju)
	{
		for (int i = 0; i < pasang; i += Potong) Satu(keluar + i * 2, std::min((int)Potong, pasang - i), laju);
	}

private:
	enum { Potong = 64 }; // penyaring disetel ulang tiap 64 contoh
	uint32_t benih = 2463534242u;
	float kini[BanyakMau] = {}, umur[BanyakKejadian], fase[8] = {}, lapis[BanyakLapis], letup[2] = {}, ombak = 0;
	int lihat[BanyakKejadian] = {};
	Saring deru[2], gemuruh[2], serak[2], retak[2], desis[2], dentum[2], hancur[2], kabin[2], gelinding[2], guncang, decit, motor, alun;

	float Acak() { benih ^= benih << 13; benih ^= benih >> 17; benih ^= benih << 5; return (int32_t)benih / 2147483648.f; }
	float Nada(int i, float hz, float laju) { fase[i] += hz / laju; fase[i] -= std::floor(fase[i]); return std::sin(2 * Pi * fase[i]); }
	static float Ledak(float t, float cepat) { return t < 0 ? 0 : std::exp(-t * cepat) * std::min(1.f, t * 900); }

	void Satu(float* o, int n, float laju)
	{
		const float dt = n / laju;
		for (int i = 0; i < BanyakMau; i++)
		{
			const float susul = i == Gas ? .45f : i == Keras ? .05f : i == AwasTanah || i == AwasStall ? .01f : .12f; // putaran mesin menyusul gas pelan-pelan
			kini[i] += (Mau[i].load(std::memory_order_relaxed) - kini[i]) * (1 - std::exp(-dt / susul));
		}
		for (int i = 0; i < BanyakKejadian; i++)
		{
			const int k = Kejadian[i].load(std::memory_order_relaxed);
			if (k != lihat[i]) { lihat[i] = k; umur[i] = 0; }
		}
		const Gaya& G = SemuaGaya[std::min(std::max(Jenis.load(std::memory_order_relaxed), 0), BanyakGaya - 1)];
		for (int i = 0; i < BanyakLapis; i++) lapis[i] += (G.Lapis[i] - lapis[i]) * (1 - std::exp(-dt / .1f));
		const float gas = kini[Gas], api = kini[Api], angin = kini[Angin], dalam = kini[Dalam], rendah = 1 / std::sqrt(std::max(.3f, kini[Besar]));
		const float blk = .5f + .5f * kini[Belakang]; // semburannya berisik ke belakang, kipas mesinnya nyaring ke depan
		const float semburan = .55f + .45f * blk, kipas = 1 - .6f * blk;
		for (int s = 0; s < 2; s++)
		{
			const float beda = s ? 1.04f : .97f; // kiri dan kanan sedikit beda supaya terasa lebar
			gemuruh[s].Setel((105 + gas * 25 + api * 15) * rendah * beda, .5f, laju);
			deru[s].Setel((190 + gas * 190 + api * 60) * rendah * beda, .55f, laju);
			serak[s].Setel((900 + gas * 900) * rendah * beda, .5f, laju);
			retak[s].Setel(170 * rendah, .7f, laju);
			desis[s].Setel((700 + angin * 2300) * beda, .45f, laju);
			gelinding[s].Setel(95, 1, laju);
			dentum[s].Setel(150, .8f, laju);
			hancur[s].Setel(90 + 1900 * std::exp(-umur[Hancur] * 2.2f), .6f, laju);
			kabin[s].Setel(17000 * std::pow(.06f, dalam), .6f, laju); // dari hidung suara luar teredam
		}
		guncang.Setel(65, .8f, laju);
		decit.Setel(1250 - std::min(umur[Mendarat], 1.f) * 500, 6, laju);
		motor.Setel(640, 2.5f, laju);
		alun.Setel(.5f, .6f, laju);
		const float pudar = std::exp(-1 / (.0016f * laju)), peluang = api * 1800 / laju;
		float puncak = 0;
		for (int i = 0; i < n; i++)
		{
			const float t = i / laju;
			// kerasnya mengalun pelan dan tipis. Lebih cepat atau lebih dalam dari ini terdengar brebet
			ombak = 1 + std::max(-.1f, std::min(.1f, alun.R(Acak()) * 15));
			// kipas mesin: dua mesin tidak pernah persis sama putarannya, jadi dengungnya berayun pelan. Yang kedua harus lebih lirih, kalau sama keras ayunannya jadi putus-putus
			const float baling = (1350 + gas * 2500) * rendah * lapis[TinggiSiul] * (1 + (ombak - 1) * .02f);
			const float siul = (Nada(0, baling, laju) + .2f * kini[Kembar] * Nada(1, baling * 1.0011f, laju) + .4f * Nada(2, baling * 1.618f, laju) + .5f * Nada(3, baling * .5f, laju)) * (.012f + .014f * gas) * (1 - .55f * api) * kipas * lapis[Siul];
			// badan jet bergetar waktu stall dan belok tajam
			const float guncangan = guncang.R(Acak()) * (.85f + .15f * Nada(4, 11.3f, laju)) * kini[Getar] * 2.6f;
			// letupan khas afterburner: gelombang kejut yang naik mendadak lalu pudar. Harus rapat, kalau jarang terdengar seperti mesin brebet
			for (float& l : letup) l = api > .01f ? l * pudar : 0;
			if (.5f + .5f * Acak() < peluang) { const float r = .5f + .5f * Acak(), besar = .12f + .3f * r * r * r, sisi = Acak() * .35f; letup[0] += besar * (1 - sisi); letup[1] += besar * (1 + sisi); }
			const float un = umur[ApiNyala] + t, um = umur[Mendarat] + t, ur = umur[RodaPas] + t, ud = umur[Dentum] + t, uh = umur[Hancur] + t;
			const float ban = decit.T(Acak()) * std::exp(-um * 9) * 1.1f;
			const float ketuk = std::sin(2 * Pi * 70 * ur) * std::exp(-ur * 28) * .45f + std::sin(2 * Pi * 48 * um) * std::exp(-um * 14) * .8f;
			const float whum = std::sin(2 * Pi * (38 * un + 3 * (1 - std::exp(-un * 9)))) * Ledak(un, 6) * .7f; // afterburner menyala
			const float putar = (motor.T(Acak()) * .25f + Nada(5, 310, laju) * .05f) * kini[GerakRoda];
			// peringatan: tanah = nada tinggi berulang, stall = nada rendah cepat
			fase[6] += 4 / laju; fase[6] -= std::floor(fase[6]);
			fase[7] += 7 / laju; fase[7] -= std::floor(fase[7]);
			const auto pip = [](float f, float selang, float hz) { const float d = f * selang; return f > .5f ? 0 : (std::sin(2 * Pi * hz * d) + .35f * std::sin(6 * Pi * hz * d)) * std::min(1.f, std::min(d, selang * .5f - d) * 300); };
			const float awas = (pip(fase[6], .25f, 1000) * kini[AwasTanah] + pip(fase[7], 1 / 7.f, 420) * kini[AwasStall] * 1.3f) * .17f;
			const float dor = Ledak(ud, 15) + Ledak(ud - .14f, 15), ledakan = Ledak(uh, 1.6f);
			const bool bDor = ud < 2, bHancur = uh < Lewat;
			for (int s = 0; s < 2; s++)
			{
				const float x = Acak(), y = Acak();
				float luar = gemuruh[s].T(x) * (.10f + gas * .32f + api * .42f) * lapis[Gemuruh];
				luar += deru[s].R(y) * (.26f + gas * .95f + api * .95f) * lapis[Deru];
				luar += serak[s].T(x) * (.025f + gas * .09f + api * .09f) * lapis[Serak];
				luar = ((luar * ombak + retak[s].H(letup[s]) * .85f * lapis[Retak]) * semburan * .8f + siul) * kini[Hidup];
				luar += desis[s].T(y) * angin * angin * .26f * lapis[Desis] + guncangan + gelinding[s].R(x) * kini[Gelinding] * 1.1f;
				if (bDor) luar += dentum[s].R(x) * dor * 9;
				if (bHancur) luar += hancur[s].R(y) * ledakan * 3.5f;
				float d = kabin[s].R(luar) * (1 - .3f * dalam) + desis[s].b * dalam * (.03f + angin * .05f) + whum + putar + ketuk + ban + awas;
				d /= std::sqrt(1 + d * d); // tidak pernah pecah
				puncak = std::max(puncak, std::abs(d));
				o[i * 2 + s] = d * kini[Keras];
			}
		}
		if (puncak > Puncak.load(std::memory_order_relaxed)) Puncak = puncak;
		for (float& u : umur) u = std::min(u + dt, Lewat);
	}
};
}
