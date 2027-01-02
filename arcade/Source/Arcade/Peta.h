// Peta arcade: kepulauan karangan sendiri, 48 x 48 km. Sumbu sama dengan Fisika.h: x timur, y utara, z atas (m). Laut di z = 0.
// Tanpa Unreal supaya bisa diuji sendiri: node arcade/uji/uji.js
#pragma once
#include "Fisika.h"
#include <cstdint>
#include <vector>

namespace Peta
{
using Fisika::Jepit;
static const double Lebar = 48000, DasarLaut = -60;
// landasan pangkalan: tengahnya di (0, 0), memanjang ke x
static const double LandasanPanjang = 3200, LandasanLebar = 60, LandasanTinggi = 14;

// x, y, jari-jari, tinggi puncak (m). kawah > 0: gunung api dengan kawah selebar itu
struct Pulau { double x, y, r, tinggi, kawah; };
static const Pulau Semua[] = {
	{600, -400, 5200, 260, 0}, {2500, 9800, 5600, 1900, 520}, {-9800, 5200, 4200, 950, 0}, {-12500, -7800, 5000, 1250, 0},
	{9800, -8600, 4600, 800, 0}, {14500, 3500, 3600, 1500, 380}, {-3500, -13500, 3000, 420, 0}, {5200, -17000, 2600, 600, 0},
	{-17500, 13800, 3800, 1100, 0}, {12800, 15800, 3200, 700, 0}, {-3800, 17800, 2400, 380, 0}, {18800, -15500, 2500, 520, 0},
	{-6600, -3200, 900, 120, 0}, {5400, 2900, 800, 90, 0}, {-15800, 1800, 1100, 210, 0}, {8200, 6400, 700, 140, 0},
};

inline double Halus01(double x) { x = Jepit(x, 0, 1); return x * x * (3 - 2 * x); }
inline double Acak(int x, int y)
{
	uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u;
	h = (h ^ (h >> 13)) * 1274126177u;
	return ((h ^ (h >> 16)) & 0xffffff) / (double)0xffffff;
}
inline double Bising(double x, double y) // 0 sampai 1
{
	const double fx = std::floor(x), fy = std::floor(y), u = x - fx, v = y - fy, a = u * u * u * (u * (u * 6 - 15) + 10), b = v * v * v * (v * (v * 6 - 15) + 10);
	const int i = (int)fx, j = (int)fy;
	return (Acak(i, j) * (1 - a) + Acak(i + 1, j) * a) * (1 - b) + (Acak(i, j + 1) * (1 - a) + Acak(i + 1, j + 1) * a) * b;
}
// punggung: 1 = bentuk punggung gunung yang tajam, 0 = bukit membulat. Hasil 0 sampai 1
inline double Lapis(double x, double y, int n, bool punggung)
{
	double s = 0, w = .5, total = 0, lalu = 1;
	const double t0 = x * .83 + y * .56; y = y * .83 - x * .56; x = t0;
	for (int i = 0; i < n; i++)
	{
		double b = Bising(x, y);
		if (punggung) { b = 1 - std::abs(2 * b - 1); b *= b; const double k = b; b *= .35 + .65 * lalu; lalu = k; }
		s += b * w; total += w; w *= .5;
		const double t = x * 1.6 + y * 1.2; y = y * 1.6 - x * 1.2; x = t + 17.3; // diputar tiap lapis supaya tidak berkotak
	}
	return s / total;
}

// seberapa dekat ke landasan: 1 di atasnya, 0 di luar
inline double DiLandasan(double x, double y)
{
	const double dx = std::max(0., std::abs(x) - LandasanPanjang / 2 - 250), dy = std::max(0., std::abs(y) - 320);
	return 1 - Halus01(std::hypot(dx, dy) / 900);
}

inline double Tinggi(double x, double y)
{
	double h = DasarLaut;
	// garis pantai dibuat berliku
	const double bx = x + (Bising(x / 4300 + 7, y / 4300) - .5) * 4200 + (Lapis(x / 1500 + 40, y / 1500, 5, false) - .5) * 2400;
	const double by = y + (Bising(x / 4300, y / 4300 + 31) - .5) * 4200 + (Lapis(x / 1500, y / 1500 + 90, 5, false) - .5) * 2400;
	for (const Pulau& P : Semua)
	{
		const double d = std::hypot(bx - P.x, by - P.y) / P.r;
		if (d >= 1.25) continue;
		const double pantai = Halus01((1.25 - d) / .45), dalam = Jepit(1 - d, 0, 1);
		double g = DasarLaut + pantai * (-DasarLaut + 10);
		if (dalam > 0)
		{
			const double rupa = Lapis(bx / 2900 + P.r, by / 2900, 8, true), bukit = Lapis(x / 700, y / 700 + P.r, 4, false);
			double puncak = std::pow(dalam, P.kawah > 0 ? 1.7 : .9) * P.tinggi * (P.kawah > 0 ? .55 + 1.1 * rupa : .15 + 2.1 * rupa);
			if (P.kawah > 0) { const double r = d * P.r, q = Halus01(1 - r / P.kawah); puncak -= q * P.tinggi * .22; }
			g += puncak + bukit * 45 * Halus01(dalam * 5);
		}
		h = std::max(h, g);
	}
	const double k = DiLandasan(x, y);
	return h + (LandasanTinggi - h) * k;
}
// Yang dipijak jet: daratan atau permukaan laut
inline double Permukaan(double x, double y) { return std::max(0., Tinggi(x, y)); }

// Bayangan gunung: di tiap titik kisi L x L, di bawah ketinggian berapa (m) matahari tertutup gunung. sx, sy: arah mendatar ke matahari (panjang 1), turun: tan sudut matahari
inline std::vector<float> Bayangan(const float* H, int L, double kotak, double sx, double sy, double turun)
{
	std::vector<float> S((size_t)L * L, -1000.f);
	const bool bx = std::abs(sx) >= std::abs(sy); // berjalan sebaris demi sebaris menjauhi matahari, di sumbu yang paling searah
	const double a = bx ? sx : sy, b = (bx ? sy : sx) / std::abs(a), jatuh = kotak / std::abs(a) * turun;
	const int arah = a > 0 ? 1 : -1;
	const auto Q = [&](int i, int j) { return bx ? (size_t)j * L + i : (size_t)i * L + j; };
	for (int n = 1; n < L; n++) for (int j = 0; j < L; j++)
	{
		const int i = arah > 0 ? L - 1 - n : n;
		const double t = Jepit(j + b, 0, L - 1);
		const int j0 = std::min((int)t, L - 2);
		const auto Atas = [&](int k) { const size_t q = Q(i + arah, k); return (double)std::max(H[q], S[q]); };
		S[Q(i, j)] = (float)(Atas(j0) * (1 - (t - j0)) + Atas(j0 + 1) * (t - j0) - jatuh);
	}
	return S;
}
}
