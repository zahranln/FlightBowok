// Pola gumpalan awan 3D yang bisa diulang ke segala arah tanpa sambungan. Tanpa Unreal supaya bisa diuji sendiri: node arcade/uji/uji.js
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace Awan
{
static const int Sisi = 128, SisiLetak = 1024; // SisiLetak: peta letak awan, satu ulangan 120 km

inline uint32_t Acak(int x, int y, int z, int benih)
{
	uint32_t h = (uint32_t)x * 73856093u ^ (uint32_t)y * 19349663u ^ (uint32_t)z * 83492791u ^ (uint32_t)benih * 2654435761u;
	h ^= h >> 15; h *= 2246822519u; h ^= h >> 13; h *= 3266489917u; return h ^ h >> 16;
}
inline int Lipat(int a, int n) { return ((a % n) + n) % n; }

// Gelembung: 1 di tengah gumpalan, 0 di celahnya. n gelembung per ulangan
inline float Gelembung(float x, float y, float z, int n, int benih)
{
	x *= n; y *= n; z *= n;
	const int i = (int)std::floor(x), j = (int)std::floor(y), k = (int)std::floor(z);
	float dekat = 9;
	for (int c = k - 1; c <= k + 1; c++) for (int b = j - 1; b <= j + 1; b++) for (int a = i - 1; a <= i + 1; a++)
	{
		const uint32_t h = Acak(Lipat(a, n), Lipat(b, n), Lipat(c, n), benih);
		const float dx = a + (h & 1023) / 1023.f - x, dy = b + (h >> 10 & 1023) / 1023.f - y, dz = c + (h >> 20 & 1023) / 1023.f - z;
		dekat = std::min(dekat, dx * dx + dy * dy + dz * dz);
	}
	return std::max(0.f, 1 - std::sqrt(dekat));
}
// Bising halus 0..1
inline float Halus(float x, float y, float z, int n, int benih)
{
	x *= n; y *= n; z *= n;
	const int i = (int)std::floor(x), j = (int)std::floor(y), k = (int)std::floor(z);
	const auto f = [](float t) { return t * t * (3 - 2 * t); };
	const float u = f(x - i), v = f(y - j), w = f(z - k);
	float s = 0;
	for (int q = 0; q < 8; q++) s += (Acak(Lipat(i + (q & 1), n), Lipat(j + (q >> 1 & 1), n), Lipat(k + (q >> 2), n), benih) & 65535) / 65535.f * (q & 1 ? u : 1 - u) * (q & 2 ? v : 1 - v) * (q & 4 ? w : 1 - w);
	return s;
}

// Satu titik, urutan BGRA. R: bentuk besar. G: rincian bergumpal
inline void Titik(int x, int y, int z, uint8_t* bgra)
{
	const float X = (x + .5f) / Sisi, Y = (y + .5f) / Sisi, Z = (z + .5f) / Sisi;
	const float g = Gelembung(X, Y, Z, 4, 1) * .625f + Gelembung(X, Y, Z, 9, 2) * .25f + Gelembung(X, Y, Z, 18, 3) * .125f;
	const float h = Halus(X, Y, Z, 4, 4) * .5f + Halus(X, Y, Z, 8, 5) * .3f + Halus(X, Y, Z, 16, 6) * .2f;
	const float r = g * .75f + h * .45f, d = Gelembung(X, Y, Z, 7, 7) * .6f + Gelembung(X, Y, Z, 14, 8) * .28f + Gelembung(X, Y, Z, 28, 9) * .12f;
	const auto b = [](float t) { return (uint8_t)std::lround(std::min(1.f, std::max(0.f, t)) * 255); };
	bgra[0] = 0; bgra[1] = b((d - .15f) / .65f); bgra[2] = b((r - .2f) / .7f); bgra[3] = 255;
}

// Letak awan dilihat dari atas: 0 langit kosong, 255 tengah gumpalan besar
inline uint8_t Letak(int x, int y)
{
	float X = (x + .5f) / SisiLetak, Y = (y + .5f) / SisiLetak;
	const auto lapis = [](float x, float y, int n, int b) { return (Halus(x, y, .37f, n, b) * 8 + Halus(x, y, .37f, n * 2, b + 1) * 4 + Halus(x, y, .37f, n * 4, b + 2) * 2 + Halus(x, y, .37f, n * 8, b + 3)) / 15; };
	const float dx = lapis(X, Y, 20, 20) - .5f, dy = lapis(X, Y, 20, 30) - .5f;
	X += dx * .03f; Y += dy * .03f;
	const float c = lapis(X, Y, 8, 40) * .58f + Halus(X, Y, .37f, 33, 50) * .30f + Halus(X, Y, .37f, 92, 51) * .12f;
	const float t = std::min(1.f, std::max(0.f, (c - .495f) / .215f));
	return (uint8_t)std::lround(t * t * (3 - 2 * t) * 255);
}
}
