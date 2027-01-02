// Rincian yang tidak ada di model aslinya: nosel berkelopak, ruang bakar, cincin afterburner, dan turbin.
// Sumbu sama dengan file GLB: x kiri, y atas, z depan (m). Tanpa Unreal supaya bisa diuji sendiri: node arcade/uji/uji.js
#pragma once
#include "Halus.h"
#include <cstring>
#include <map>
#include <tuple>

namespace Rinci
{
using Halus::Segitiga; using Halus::Titik; using namespace Fisika;
enum Bahan { Kelopak, Dalam, Cincin, Turbin, Karet, BanyakBahan }; // logam terbakar, keramik berjelaga, penyala afterburner, baling turbin, ban

// ujung: z bibir nosel, r jari-jarinya. pangkal: z dan jari-jari tempat kelopak keluar dari badan. daun 0 = kelopak aslinya sudah bagus, cukup isi dalamnya.
// kotak: F-22, lubangnya persegi (setengah lebar, setengah tinggi). Ujungnya cukup di dalam supaya tidak menyembul waktu noselnya membelok
struct Nosel { const char* File; double x, y, ujung, r, pangkal, rp; int daun; double kotakX, kotakY; };
static const Nosel Semua[] = {
	{"jet", .64, 0, -4.5, .4, -4.2, .42, 0, .44, .145},
	{"f14", 1.441, -.414, -6.06, .415, -5.42, .585, 12, 0, 0},
	{"f16", 0, 0, -5.16, .425, -4.5, .548, 15, 0, 0},
	{"f18", .48, .132, -6.3, .34, -5.52, .455, 12, 0, 0},
	{"f35", 0, -.17, -4.3, .4, -3.9, .46, 0, 0, 0},
};

struct Hasil { std::vector<Segitiga> Bagian[BanyakBahan]; };

inline double Campur(double a, double b, double t) { return a + (b - a) * t; }

// Kisi (n + 1) x (m + 1) titik jadi segitiga
template <class F> void Kisi(std::vector<Segitiga>& T, int n, int m, F f, bool balik = false)
{
	const auto titik = [&](int i, int j) { Titik t; t.p = f(i, j); t.u = (double)j / m; t.v = (double)i / n; return t; };
	for (int i = 0; i < n; i++) for (int j = 0; j < m; j++)
	{
		Titik a = titik(i, j), b = titik(i, j + 1), c = titik(i + 1, j), d = titik(i + 1, j + 1);
		if (balik) std::swap(b, c);
		for (const Segitiga& s : {Segitiga{{a, b, c}}, Segitiga{{b, d, c}}}) if (Len(Cross(s[1].p - s[0].p, s[2].p - s[0].p)) > 1e-9) T.push_back(s);
	}
}

inline void Satu(Hasil& H, const Nosel& N, double sisi)
{
	const double Pi = 3.14159265358979323846;
	const auto putar = [&](double r, double a, double z) { return Vek{sisi * N.x + r * std::cos(a), N.y + r * std::sin(a), z}; };
	const double leher = N.r * .8, zl = N.ujung + (N.daun ? .42 : .3), zr = N.pangkal + .15, zc = zr + .75, rb = N.rp * .9; // leher, mulai ruang bakar, letak cincin
	if (N.daun)
	{
		// Tiap kelopak: pelat lebar, lalu sela yang lebih rendah. Pola sudut: 0 tepi pelat, 1 tengah, 2 tepi pelat, 3 dan 4 dasar sela
		const int per = 7, m = N.daun * per;
		const double letak[per] = {.02, .25, .5, .75, .8, .82, 1.}, tinggi[per] = {1, 1, 1, 1, 1, 0, 0};
		const auto sudut = [&](int j) { return 2 * Pi * (j / per + letak[j % per]) / N.daun; };
		const auto pelat = [&](int j) { return tinggi[j % per]; };
		const int n = 10;
		Kisi(H.Bagian[Kelopak], n, m, [&](int i, int j) {
			const double t = (double)i / n, r = Campur(N.rp, N.r, t * t * .55 + t * .45) - (1 - pelat(j)) * (.008 + .010 * t) - (t > .97 ? .004 : 0);
			return putar(r, sudut(j), Campur(N.pangkal, N.ujung, t) + (1 - pelat(j)) * .03 * t);
		});
		// bibir: tebal pelat 1,5 cm
		Kisi(H.Bagian[Kelopak], 1, m, [&](int i, int j) { return putar(N.r - .004 - (1 - pelat(j)) * .018 - i * .015 * pelat(j), sudut(j), N.ujung + (1 - pelat(j)) * .03); });
		// sisi dalam: mengecil ke leher, kelopaknya masih terbaca
		Kisi(H.Bagian[Dalam], 8, m, [&](int i, int j) {
			const double t = i / 8.;
			return putar(Campur(N.r - .019, leher, t * (2 - t)) + (1 - pelat(j)) * .01 * (1 - t) * (i ? 1 : 0), sudut(j), Campur(N.ujung + (1 - pelat(j)) * .03, zl, t));
		});
	}
	else if (N.kotakX > 0)
		// saluran F-22: dari lubang persegi ke ruang bakar bulat
		Kisi(H.Bagian[Dalam], 10, 48, [&](int i, int j) {
			const double a = 2 * Pi * j / 48, c = std::cos(a), s = std::sin(a), t = i / 10., k = t * t * (3 - 2 * t);
			const double q = std::min(N.kotakX / std::max(1e-9, std::abs(c)), N.kotakY / std::max(1e-9, std::abs(s)));
			return putar(Campur(q, leher, k), a, Campur(N.ujung, zl, t));
		});
	else Kisi(H.Bagian[Dalam], 4, 60, [&](int i, int j) { return putar(Campur(N.r, leher, i / 4.), 2 * Pi * j / 60, Campur(N.ujung, zl, i / 4.)); });
	// leher melebar ke ruang bakar; dindingnya bergelang
	Kisi(H.Bagian[Dalam], 4, 60, [&](int i, int j) { const double t = i / 4.; return putar(Campur(leher, rb, t * t * (3 - 2 * t)), 2 * Pi * j / 60, Campur(zl, zr, t)); });
	const int gelang = 9;
	Kisi(H.Bagian[Dalam], gelang * 2, 60, [&](int i, int j) { return putar(rb - (i % 2 ? .012 : 0), 2 * Pi * j / 60, Campur(zr, zc + .35, i / (gelang * 2.))); });
	// penyala afterburner: dua cincin berpenampang V dan jari-jari yang menyambungnya
	for (const double q : {.42, .74}) Kisi(H.Bagian[Cincin], 3, 60, [&](int i, int j) {
		const double dr[4] = {-.022, 0, .022, -.022}, dz[4] = {0, .05, 0, 0};
		return putar(rb * q + dr[i], 2 * Pi * j / 60, zc + dz[i]);
	});
	for (int k = 0; k < 10; k++)
	{
		const double a = 2 * Pi * k / 10, c = std::cos(a), s = std::sin(a);
		Kisi(H.Bagian[Cincin], 3, 1, [&](int i, int j) {
			const double w[4] = {-.012, 0, .012, -.012}, dz[4] = {.005, .04, .005, .005}, r = rb * (j ? .97 : .3);
			return Vek{sisi * N.x + r * c - w[i] * s, N.y + r * s + w[i] * c, zc + dz[i]};
		});
	}
	// kerucut dan sudu turbin di ujung
	const double zt = zc + .3;
	Kisi(H.Bagian[Turbin], 8, 40, [&](int i, int j) { const double t = i / 8.; return putar(rb * .34 * std::sqrt(t), 2 * Pi * j / 40, zt - .28 * (1 - t)); }, true);
	for (int k = 0; k < 36; k++) Kisi(H.Bagian[Turbin], 4, 1, [&](int i, int j) {
		const double r = rb * Campur(.3, 1, i / 4.), a = 2 * Pi * (k + (j ? 1.15 : 0)) / 36 + .1 * i / 4;
		return putar(r, a, zt + (j ? .05 : 0));
	});
	Kisi(H.Bagian[Dalam], 1, 40, [&](int i, int j) { return putar(rb * i, 2 * Pi * j / 40, zt + .06); });
}

inline const Nosel* Cari(const char* file)
{
	for (const Nosel& N : Semua) if (!std::strcmp(N.File, file)) return &N;
	return nullptr;
}

// Segitiga asli yang tempatnya dipakai nosel baru. Hanya berlaku untuk node body dan nozzle
inline bool Dibuang(const char* file, const Segitiga& t)
{
	const Nosel* N = Cari(file);
	if (!N || N->kotakX > 0) return false;
	double dekat = 1e9;
	const bool sekat = std::abs(Norm(Cross(t[1].p - t[0].p, t[2].p - t[0].p)).z) > .8; // dinding melintang di dalam mesin
	for (const Titik& q : t)
	{
		dekat = std::min(dekat, q.p.z);
		const double d = std::hypot(std::abs(q.p.x) - N->x, q.p.y - N->y), z = q.p.z;
		const double r = z > N->pangkal ? N->rp * (sekat ? 1.08 : .97) : N->daun ? N->rp + .02 : N->r * .98;
		if (d > r || z > N->pangkal + 6 || (!N->daun && z < N->ujung + .02)) return false;
	}
	return dekat < N->pangkal + 1.5;
}

// Memisahkan karet ban dari roda pendaratan yang modelnya cuma satu warna. Ban = potongan bulat yang menyentuh tanah, bagian luarnya saja
inline std::vector<Segitiga> Ban(std::vector<Segitiga>& S)
{
	std::map<std::tuple<long, long, long>, int> Kunci;
	std::vector<int> Induk;
	const auto akar = [&](int i) { while (Induk[i] != i) i = Induk[i] = Induk[Induk[i]]; return i; };
	const auto nomor = [&](const Vek& p) {
		const auto r = Kunci.insert({std::make_tuple(std::lround(p.x * 1000), std::lround(p.y * 1000), std::lround(p.z * 1000)), (int)Induk.size()});
		if (r.second) Induk.push_back((int)Induk.size());
		return r.first->second;
	};
	double tanah = 1e9;
	std::vector<int> Milik;
	for (const Segitiga& t : S)
	{
		const int a = nomor(t[0].p);
		for (int k = 1; k < 3; k++) { const int b = akar(nomor(t[k].p)); Induk[b] = akar(a); }
		Milik.push_back(a);
		for (const Titik& q : t) tanah = std::min(tanah, q.p.y);
	}
	struct Kotak { Vek a{1e9, 1e9, 1e9}, b{-1e9, -1e9, -1e9}; };
	std::map<int, Kotak> K;
	for (size_t i = 0; i < S.size(); i++) for (const Titik& q : S[i])
	{
		Kotak& k = K[akar(Milik[i])];
		k.a = {std::min(k.a.x, q.p.x), std::min(k.a.y, q.p.y), std::min(k.a.z, q.p.z)};
		k.b = {std::max(k.b.x, q.p.x), std::max(k.b.y, q.p.y), std::max(k.b.z, q.p.z)};
	}
	std::vector<Segitiga> Karet, Sisa;
	for (size_t i = 0; i < S.size(); i++)
	{
		const Kotak& k = K[akar(Milik[i])];
		const Vek u = k.b - k.a, c = (k.a + k.b) * .5;
		bool ban = u.y > .4 && std::abs(u.y - u.z) < .03 && u.x < u.y * .7 && k.a.y < tanah + .12;
		for (const Titik& q : S[i]) ban = ban && std::hypot(q.p.y - c.y, q.p.z - c.z) > u.y * .275;
		(ban ? Karet : Sisa).push_back(S[i]);
	}
	S = std::move(Sisa);
	return Karet;
}

inline Hasil Buat(const char* file)
{
	Hasil H;
	if (const Nosel* N = Cari(file)) { Satu(H, *N, 1); if (N->x > 0) Satu(H, *N, -1); }
	return H;
}
}
