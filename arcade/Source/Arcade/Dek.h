// Kapal induk: tempatnya di peta, dek yang bisa diinjak, katapel, penahan semburan, dan kawat penahan. Gambarnya diurus Kapal.cpp.
// Kapalnya diam dan haluannya ke timur, jadi sumbu kapal sama dengan sumbu Fisika.h. Tanpa Unreal supaya bisa diuji sendiri: node arcade/uji/uji.js
#pragma once
#include "Peta.h"

namespace Dek
{
using namespace Fisika;
#include "Kapal.inl"
static const double X = -2500, Y = -6500; // tengah kapal di peta
static const double Dorongan = 95, Berhenti = 95, Tali = 5; // panjang dorongan katapel, jarak berhenti di kawat, kait ekor di belakang tengah jet (m)
static const double RodaDepan[] = {6.1, 6.9, 5.5, 4, 5.5, 5.5, 3.6, 6, 12.3}; // dari tengah jet, urutannya sama dengan Semua di Fisika.h
static_assert(sizeof(RodaDepan) / sizeof(double) == Banyak, "isi RodaDepan untuk tiap pesawat");

enum class Tahap { Bebas, Siap, Tegang, Luncur, Ditahan };
struct Alat
{
	Tahap tahap = Tahap::Bebas;
	int nomor = 0; // katapel atau kawat yang sedang dipakai
	double lama = 0, laju = 0, henti = 0, lepas = 0; // lama di tahap ini, laju jet yang diatur kapal, rem kawat (m/s2), sisa waktu dibantu mendongak
	double tahan[2] = {0, 0}, kait[2] = {0, 0}; // penahan semburan: 0 rata dengan dek, 1 berdiri. Pengait: meter dari tempat menunggu
};

inline bool DiDek(double x, double y)
{
	x -= X; y -= Y;
	if (std::abs(x) > 170 || std::abs(y) > 40) return false;
	bool b = false;
	const int n = sizeof(Tepi) / sizeof(Tepi[0]);
	for (int i = 0, j = n - 1; i < n; j = i++)
		if ((Tepi[i][1] > y) != (Tepi[j][1] > y) && x < (Tepi[j][0] - Tepi[i][0]) * (y - Tepi[i][1]) / (Tepi[j][1] - Tepi[i][1]) + Tepi[i][0]) b = !b;
	return b;
}
// Yang dipijak jet: daratan, laut, atau dek
inline double Permukaan(double x, double y) { return DiDek(x, y) ? Tinggi : Peta::Permukaan(x, y); }

// Menabrak menara, atau masuk ke lambung dari samping dan dari belakang (roda sudah jauh di bawah dek)
inline bool Nabrak(const Jet& j, const Pesawat& P)
{
	const double x = j.p.x - X, y = j.p.y - Y;
	for (const auto& M : Menara) if (x > M[0] && y > M[1] && j.p.z > M[2] && x < M[3] && y < M[4] && j.p.z < M[5]) return true;
	return !j.ground && j.p.z < Tinggi + (j.gearPos > .9 ? P.hg : 1) - 1.2 && DiDek(j.p.x, j.p.y);
}

inline Vek Arah(int katapel) { return {Katapel[katapel][2], Katapel[katapel][3], 0}; }
inline Vek Tunggu(int katapel, double hg) { return {X + Katapel[katapel][0], Y + Katapel[katapel][1], Tinggi + hg}; }
// Jauh dari ujung buritan landasan miring dan jarak ke kiri dari garis tengahnya
inline void DiMiring(const Vek& p, double& maju, double& kiri)
{
	const double x = p.x - X - Miring[0], y = p.y - Y - Miring[1];
	maju = x * Miring[2] + y * Miring[3]; kiri = y * Miring[2] - x * Miring[3];
}
inline Vek TitikMiring(double maju, double kiri, double z) { return {X + Miring[0] + maju * Miring[2] - kiri * Miring[3], Y + Miring[1] + maju * Miring[3] + kiri * Miring[2], z}; }
// Laju di ujung katapel: 10% di atas laju terpelan yang bisa menahan berat jet
inline double LajuLuncur(const Pesawat& P) { return 1.1 * std::sqrt(2 * P.m * 9.81 / (1.225 * P.A * 1.09)); }

inline void Mulai(Alat& A, Jet& j, const Pesawat& P, int katapel)
{
	A = Alat(); A.tahap = Tahap::Siap; A.nomor = katapel;
	j.p = Tunggu(katapel, P.hg); j.f = Arah(katapel); j.u = {0, 0, 1}; j.v = Vek();
}

// Dipanggil sesudah Langkah() di tiap langkah. lalu: letak jet sebelum langkah itu
inline void Atur(Alat& A, Jet& j, const Kendali& c, const Vek& lalu, double dt, const Pesawat& P)
{
	A.lama += dt;
	const auto ganti = [&](Tahap t) { A.tahap = t; A.lama = 0; };
	const auto pegang = [&](const Vek& arah) { // jet tetap di garis katapel, sudut dongaknya dibiarkan
		const double s = Jepit(j.f.z, 0, .3);
		j.f = arah * std::sqrt(1 - s * s) + Vek{0, 0, s}; j.u = Norm(Vek{0, 0, 1} - j.f * j.f.z);
		j.v = arah * A.laju; j.V = A.laju;
	};
	if (A.tahap == Tahap::Bebas)
	{
		if (j.ground && DiDek(j.p.x, j.p.y))
		{
			double d0, d1, k;
			DiMiring(lalu, d0, k); DiMiring(j.p, d1, k);
			const Vek arah = Norm(j.v);
			if (j.V > 25 && j.V < 105 && std::abs(k) < LebarKawat - 1.5 && arah.x * Miring[2] + arah.y * Miring[3] > .94)
				for (int i = 0; i < 4; i++) if (d0 - Tali < Kawat[i] && d1 - Tali >= Kawat[i]) { ganti(Tahap::Ditahan); A.nomor = i; A.laju = j.V; A.henti = j.V * j.V / (2 * Berhenti); break; }
			// menggelinding pelan ke katapel: terkait sendiri
			if (j.V < 7) for (int i = 0; i < 2; i++)
			{
				const Vek a = Arah(i), q = j.p - Tunggu(i, P.hg);
				if (std::abs(Dot(q, a) + 2) < 6 && std::abs(Cross(a, q).z) < 4 && Dot(j.f, a) > .9) { ganti(Tahap::Siap); A.nomor = i; A.laju = 0; break; }
			}
		}
	}
	else if (A.tahap == Tahap::Siap || A.tahap == Tahap::Tegang)
	{
		const Vek a = Arah(A.nomor);
		j.p = j.p + (Tunggu(A.nomor, P.hg) - j.p) * std::min(1., dt * 3);
		j.f = Norm(j.f + (a - j.f) * std::min(1., dt * 3));
		A.laju = 0; pegang(Norm({j.f.x, j.f.y, 0}));
		const bool gas = j.thr > .9 || j.ab > .5;
		if (A.tahap == Tahap::Siap) { if (gas && A.tahan[A.nomor] >= 1) ganti(Tahap::Tegang); }
		else if (!gas) ganti(Tahap::Siap);
		else if (A.lama > 1.2) ganti(Tahap::Luncur);
	}
	else if (A.tahap == Tahap::Luncur)
	{
		const Vek a = Arah(A.nomor), q = Tunggu(A.nomor, P.hg);
		const double e = LajuLuncur(P);
		A.laju += e * e / (2 * Dorongan) * dt;
		pegang(a);
		const double d = Dot(j.p - q, a);
		j.p = q + a * d;
		A.kait[A.nomor] = d;
		if (d >= Dorongan) { ganti(Tahap::Bebas); A.lepas = 2.5; }
	}
	else
	{
		A.laju = std::max(0., A.laju - A.henti * dt);
		if (j.V > A.laju) { j.v = Norm(j.v) * A.laju; j.V = A.laju; }
		if (A.laju > 0) A.lama = 0;
		j.thr = std::max(0., j.thr - dt * 1.5); j.ab = 0; // gasnya ditutup sendiri, kalau tidak jet lari lagi waktu kawatnya lepas
		if (A.lama > 1.5 || !j.ground) ganti(Tahap::Bebas);
	}
	// sesudah lepas dari katapel hidungnya naik sendiri pelan-pelan, kecuali pemain memegang stik
	if (A.lepas > 0) { A.lepas -= dt; if (!j.ground && c.pitch == 0) { j.hold = .1; j.adaHold = true; } }
	for (int i = 0; i < 2; i++)
	{
		const bool dipakai = A.nomor == i && (A.tahap == Tahap::Siap || A.tahap == Tahap::Tegang || (A.tahap == Tahap::Luncur && A.lama < 2));
		A.tahan[i] = Jepit(A.tahan[i] + (dipakai ? dt : -dt) / 2.5, 0, 1);
		if (!(A.nomor == i && A.tahap == Tahap::Luncur)) A.kait[i] = std::max(0., A.kait[i] - dt * 12);
	}
}
}
