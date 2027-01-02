// Menghaluskan model: arah permukaan dihitung ulang, lalu segitiga di bagian melengkung dibagi-bagi dan dilengkungkan (PN triangles).
// Tepi yang tajam tetap tajam dan tetap lurus, jadi tidak ada celah. Tanpa Unreal supaya bisa diuji sendiri: node arcade/uji/uji.js
#pragma once
#include "Fisika.h"
#include <array>
#include <cstdint>
#include <map>
#include <unordered_map>
#include <utility>
#include <vector>

namespace Halus
{
using Fisika::Cross; using Fisika::Dot; using Fisika::Len; using Fisika::Norm; using Fisika::Vek;
struct Titik { Vek p, n; double u = 0, v = 0; };
using Segitiga = std::array<Titik, 3>;

// tajam: sudut lipatan (derajat) yang dianggap tepi sungguhan. bagi: tiap sisi melengkung dibagi jadi berapa
inline std::vector<Segitiga> Haluskan(std::vector<Segitiga> T, double tajam = 34, int bagi = 4)
{
	const int n = (int)T.size();
	const double batas = std::cos(tajam * 3.14159265358979323846 / 180);
	// titik yang sama posisinya (0,5 mm) diberi nomor yang sama
	std::map<std::array<int64_t, 3>, int> nomor;
	std::vector<std::array<int, 3>> id(n);
	std::vector<Vek> muka(n);
	std::vector<double> luas(n);
	for (int i = 0; i < n; i++)
	{
		for (int k = 0; k < 3; k++)
		{
			const Vek& p = T[i][k].p;
			id[i][k] = nomor.insert({{std::llround(p.x * 2000), std::llround(p.y * 2000), std::llround(p.z * 2000)}, (int)nomor.size()}).first->second;
		}
		const Vek c = Cross(T[i][1].p - T[i][0].p, T[i][2].p - T[i][0].p);
		luas[i] = Len(c);
		muka[i] = luas[i] > 1e-10 ? c * (1 / luas[i]) : Vek();
	}
	// sisi halus: dipakai tepat dua segitiga yang hampir searah
	std::unordered_map<uint64_t, std::vector<int>> sisi; // nomor segitiga * 3 + sisi
	const auto kunci = [](int a, int b) { return (uint64_t)std::min(a, b) << 32 | (uint32_t)std::max(a, b); };
	for (int i = 0; i < n; i++) for (int k = 0; k < 3; k++) if (luas[i] > 1e-10) sisi[kunci(id[i][k], id[i][(k + 1) % 3])].push_back(i * 3 + k);
	std::vector<char> halus(n * 3, 0);
	std::vector<int> induk(n * 3); // sudut-sudut segitiga yang berbagi arah permukaan
	for (int i = 0; i < n * 3; i++) induk[i] = i;
	const auto akar = [&](int i) { while (induk[i] != i) i = induk[i] = induk[induk[i]]; return i; };
	const auto sudut = [&](int i, int t) { for (int k = 0; k < 3; k++) if (id[i][k] == t) return i * 3 + k; return -1; };
	for (const auto& s : sisi)
	{
		if (s.second.size() != 2) continue;
		const int a = s.second[0], b = s.second[1];
		if (a / 3 == b / 3 || Dot(muka[a / 3], muka[b / 3]) < batas) continue;
		halus[a] = halus[b] = 1;
		for (const int t : {(int)(s.first >> 32), (int)(uint32_t)s.first}) induk[akar(sudut(a / 3, t))] = akar(sudut(b / 3, t));
	}
	// bobot luas: bidang besar yang datar tetap datar, lengkungnya ditanggung segitiga kecil di tepinya
	std::vector<Vek> arah(n * 3);
	for (int i = 0; i < n; i++) for (int k = 0; k < 3; k++)
	{
		const Vek a = Norm(T[i][(k + 1) % 3].p - T[i][k].p), b = Norm(T[i][(k + 2) % 3].p - T[i][k].p);
		const int r = akar(i * 3 + k);
		arah[r] = arah[r] + muka[i] * (luas[i] * std::acos(Fisika::Jepit(Dot(a, b), -1, 1)));
	}
	std::vector<Segitiga> hasil;
	hasil.reserve(n * 4);
	for (int i = 0; i < n; i++)
	{
		if (luas[i] <= 1e-10) continue;
		Segitiga& t = T[i];
		for (int k = 0; k < 3; k++) { const Vek a = arah[akar(i * 3 + k)]; t[k].n = Len(a) > 1e-12 && Dot(a, muka[i]) > 0 ? Norm(a) : muka[i]; }
		Vek b[3][2]; // dua titik kendali di tiap sisi
		bool lengkung = false;
		for (int k = 0; k < 3; k++)
		{
			const Titik &P = t[k], &Q = t[(k + 1) % 3];
			const Vek d = Q.p - P.p;
			const double w1 = halus[i * 3 + k] ? Dot(d, P.n) : 0, w2 = halus[i * 3 + k] ? -Dot(d, Q.n) : 0;
			b[k][0] = P.p + (d - P.n * w1) * (1 / 3.);
			b[k][1] = Q.p - (d + Q.n * w2) * (1 / 3.);
			if (std::abs(w1) + std::abs(w2) > .002) lengkung = true; // kurang dari 1 mm tidak kelihatan
		}
		if (!lengkung) { hasil.push_back(t); continue; }
		const Vek V = (t[0].p + t[1].p + t[2].p) * (1 / 3.);
		Vek E; for (int k = 0; k < 3; k++) E = E + (b[k][0] + b[k][1]) * (1 / 6.);
		const Vek tengah = E + (E - V) * .5;
		const auto titik = [&](int x, int y) {
			const double u = (double)x / bagi, v = (double)y / bagi, w = 1 - u - v; // w, u, v untuk sudut 0, 1, 2
			Titik o;
			o.p = t[0].p * (w * w * w) + t[1].p * (u * u * u) + t[2].p * (v * v * v) + b[0][0] * (3 * w * w * u) + b[0][1] * (3 * w * u * u) + b[1][0] * (3 * u * u * v) + b[1][1] * (3 * u * v * v) + b[2][0] * (3 * v * v * w) + b[2][1] * (3 * v * w * w) + tengah * (6 * u * v * w);
			o.n = Norm(t[0].n * w + t[1].n * u + t[2].n * v);
			o.u = t[0].u * w + t[1].u * u + t[2].u * v;
			o.v = t[0].v * w + t[1].v * u + t[2].v * v;
			return o;
		};
		for (int y = 0; y < bagi; y++) for (int x = 0; x < bagi - y; x++)
		{
			hasil.push_back({{titik(x, y), titik(x + 1, y), titik(x, y + 1)}});
			if (x + y < bagi - 1) hasil.push_back({{titik(x + 1, y), titik(x + 1, y + 1), titik(x, y + 1)}});
		}
	}
	return hasil;
}
}
