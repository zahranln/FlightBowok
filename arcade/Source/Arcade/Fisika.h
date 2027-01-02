// Fisika jet: salinan step() di src/game.html untuk dunia datar. Satuan SI, x depan, y kiri, z atas (tangan kanan).
// Sengaja tanpa Unreal supaya bisa diuji sendiri: node arcade/uji/uji.js
#pragma once
#include <algorithm>
#include <cmath>

namespace Fisika
{
struct Vek
{
	double x = 0, y = 0, z = 0;
	Vek operator+(const Vek& b) const { return {x + b.x, y + b.y, z + b.z}; }
	Vek operator-(const Vek& b) const { return {x - b.x, y - b.y, z - b.z}; }
	Vek operator*(double s) const { return {x * s, y * s, z * s}; }
};
inline double Dot(const Vek& a, const Vek& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline Vek Cross(const Vek& a, const Vek& b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
inline double Len(const Vek& a) { return std::sqrt(Dot(a, a)); }
inline Vek Norm(const Vek& a) { const double l = Len(a); return a * (1 / (l > 0 ? l : 1)); }
inline Vek Rot(const Vek& v, const Vek& k, double t) { return v * std::cos(t) + Cross(k, v) * std::sin(t) + k * (Dot(k, v) * (1 - std::cos(t))); }
inline double Jepit(double x, double a, double b) { return std::min(b, std::max(a, x)); }

// Urutannya sama dengan data.js
struct Pesawat
{
	const char* Nama;
	const char* File;
	double hg, A, m, dry, ab, puncak, naik, kd, kt, cd, wv, gm, rr, am, tv, lipat, mataDepan, mataAtas, jauh;
};
static const Pesawat Semua[] = {
#include "Data.inl"
};
static const int Banyak = sizeof(Semua) / sizeof(Semua[0]);

struct Kendali { double pitch = 0, roll = 0, yaw = 0, thr = 0, ab = 0, brake = 0, man = 0; };
enum class Tabrak { Tidak, RodaDitarik, TanpaRoda, TerlaluCepat, Miring, Menukik };

struct Jet
{
	Vek p, v, f{1, 0, 0}, u{0, 0, 1};
	double q = 0, r = 0, y = 0, thr = 0, ab = 0, gear = 0, gearPos = 0, g = 1, a = 0, V = 0, mach = 0, h = 0, agl = 0, sink = 0, t = 0, sweep = 0, hold = 0, touch = 0, goyang = 0;
	int wing = 0; // F-14: 0 otomatis, 1 dilipat, 2 dibuka
	bool ground = false, man = false, adaHold = false;
};

inline double Suara(double h) { return std::max(295., 340 - h * .0041); }
inline double Udara(double h) { return 1.225 * std::exp(-h / 8600); }
inline double LipatOtomatis(double M) { return Jepit((M - .6) / .4, 0, 1); }
inline double Hambat(const Pesawat& P, double M, double CL, double sweep) { return .019 * P.cd + .115 * CL * CL + P.wv * (1 - .35 * sweep) * Jepit((M - .9) / .2, 0, 1); }
inline double Dorong(const Pesawat& P, double M, double rho, double thr, double ab)
{
	const double x = std::max(0., M - .9);
	return std::pow(rho / 1.225, P.naik) * (thr * P.dry * std::max(.4, 1 + P.kd * x) * (1 - ab) + ab * (thr * P.dry + P.ab) * (1 + P.kt * x)) * Jepit((P.puncak + .15 - M) / .1, 0, 1);
}

// tanah: tinggi permukaan di bawah jet (m). Penjelasan tiap rumus ada di step() di game.html
inline Tabrak Langkah(Jet& j, const Kendali& c, double dt, double tanah, const Pesawat& P)
{
	const Vek U{0, 0, 1};
	const double h = j.p.z, rho = Udara(h), V = Len(j.v), mach = V / Suara(h);
	const Vek L = Cross(j.u, j.f); // kiri
	const double vf = Dot(j.v, j.f), vu = Dot(j.v, j.u), vl = Dot(j.v, L);
	const double a = V > 3 ? std::atan2(-vu, std::max(.1, vf)) : 0, b = V > 3 ? std::asin(Jepit(vl / V, -1, 1)) : 0, Q = .5 * rho * V * V, A = P.A, m = P.m, as = .45;
	if (P.lipat > 0) j.sweep += Jepit((j.wing == 0 ? LipatOtomatis(mach) : j.wing == 1 ? 1 : 0) - j.sweep, -dt * .2, dt * .2);
	double CL = (a >= 0 ? std::min(a, as) : std::max(a, -as)) * 3.7 + j.gearPos * .35;
	const double lewat = std::abs(a) - as;
	if (lewat > 0) CL *= std::max(.35, 1 - lewat * 1.4);
	CL *= 1 - .35 * j.sweep;
	const double CD = Hambat(P, mach, CL, j.sweep) + .03 * j.gearPos + .07 * c.brake * (j.ground ? 0 : 1) + (lewat > 0 ? .6 * lewat + 1.2 * lewat * lewat : 0);
	const Vek vd = V > .5 ? j.v * (1 / V) : j.f, ld = Norm(Cross(vd, L));
	j.thr = Jepit(j.thr + c.thr * .45 * dt, 0, 1);
	j.ab += ((c.ab > 0 && j.thr > .5 ? 1 : 0) - j.ab) * std::min(1., dt * 3);
	if (c.ab > 0) j.thr = std::min(1., j.thr + dt * .8);

	j.man = c.man > 0 && P.am > .5 && !j.ground;
	const double man = j.man ? 1 : 0, rem = man * Jepit((a - .15) / .5, 0, 1), W = m * 9.81, pitch = j.man && c.pitch == 0 ? 1 : c.pitch;
	Vek F = j.f * Dorong(P, mach, rho, j.thr, j.ab);
	F = F + vd * -std::max(std::min(Q * A * CD, 6 * W), rem * m * Jepit((V - 60) * .6, 0, 88));
	F = F + ld * (Jepit(Q * A * CL, -1.1 * P.gm * W, 1.1 * P.gm * W) * (1 - .8 * rem));
	F = F + L * (-Q * A * 1.1 * b);
	j.g = Dot(F, j.u) / W;
	F = F + U * -W;

	const double lim = .5 + (P.am - .5) * man, qa = Jepit(Q / 4500, 0, 1), nos = j.ground ? 0 : P.tv * j.thr, ns = P.tv < 1 ? man * nos : nos, up = Dot(j.u, U); // nos: nosel untuk naik turun, ns: untuk miring dan belok
	const double au = std::max(qa, nos), as2 = std::max(qa, ns), ar = std::max(qa, ns * (.5 + .5 * man)), gmax = std::max(1.2 * man, std::min(1.05, (P.gm - up) * 9.81 / std::max(V, 40.)));
	// kehabisan laju: hidung jatuh mengikuti arah terbangnya seperti anak panah, ke mana pun jetnya sedang miring
	const double jatuh = j.ground ? 0 : (1 - nos) * Jepit((70 - V) / 35, 0, 1);
	// goyang: 0 terbang biasa, .5 daya angkat terbesarnya pas menahan berat jet (stall), 1 jauh di bawah itu. Udaranya lepas dari sayap, jadi jetnya oleng dan mengangguk
	j.goyang = j.ground || j.man ? 0 : Jepit(2.5 - 2 * Q * A * (1.665 + j.gearPos * .35) * (1 - .35 * j.sweep) / W, 0, 1);
	const double go = j.goyang * Jepit(V / 40, 0, 1) * (.4 + .6 * std::min(1., std::abs(a) / .3)), t = j.t;
	double q = pitch * (pitch > 0 ? gmax : gmax * .45) * au;
	if (q > 0) q *= Jepit((lim - a) / .15, 0, 1);
	if (q < 0) q *= Jepit((a + .2) / .1, 0, 1);
	if (!j.ground)
	{
		q += std::min(1.2, std::max(0., -a - .27) * 2.5) - std::min(1.2, std::max(0., a - lim + .08) * 2.5);
		if (V > 3) q -= jatuh * Jepit(std::atan2(-vu, vf) * 2, -.9, .9);
	}
	const double gam = V > 5 ? std::asin(Jepit(Dot(j.v, U) / V, -1, 1)) : 0;
	if (pitch != 0 || j.ground || std::abs(j.q) > .12 || !j.adaHold) { j.hold = gam; j.adaHold = true; }
	else if (up > .25 && a < .3) q += Jepit((j.hold - gam) * 1.1, -.12, .12) * au;
	const double hi = Jepit((a - .5) / .2, 0, 1), rs = c.roll * 3.4 * P.rr * ar * (1 - .7 * hi), r = rs * (1 - hi + hi * std::cos(a)), y = c.yaw * (.28 + .5 * ns * std::max(man, 1 - qa)) * as2 + b * 1.6 * std::max(as2, jatuh) - rs * hi * std::sin(a);
	q += go * (.16 * std::sin(t * 5.3) + .1 * std::sin(t * 8.9));
	j.q += (q - j.q) * std::min(1., dt * 6);
	j.r += (r + go * (.75 * std::sin(t * 3.1) + .5 * std::sin(t * 7.3)) - j.r) * std::min(1., dt * 7);
	j.y += (y + go * .14 * std::sin(t * 4.3) - j.y) * std::min(1., dt * 5);
	if (!j.ground)
	{
		Vek f = Rot(j.f, L, -j.q * dt), u = Rot(j.u, L, -j.q * dt);
		u = Rot(u, f, j.r * dt);
		f = Rot(f, u, j.y * dt);
		j.f = Norm(f);
		j.u = Norm(u - j.f * Dot(u, j.f));
	}
	j.v = j.v + F * (dt / m);
	j.a = a; j.V = Len(j.v); j.mach = mach; j.h = h; j.agl = h - tanah; j.sink = -Dot(j.v, U);
	j.gearPos += Jepit(j.gear - j.gearPos, -dt * .6, dt * .6);

	Vek hf = Norm(j.f - U * Dot(j.f, U));
	if (j.ground)
	{
		double pit = std::asin(Jepit(Dot(j.f, U), -1, 1));
		pit = Jepit(pit + (j.q - .09 * (1 - Jepit((c.pitch > 0 ? V : 0) / 62, 0, 1))) * dt, 0, 12 * 3.14159265358979323846 / 180);
		hf = Norm(Rot(hf, U, (c.yaw - c.roll * .6) * Jepit(V / 6, 0, 1) * .55 / (1 + V / 14) * dt));
		Vek v = j.v - U * std::min(0., Dot(j.v, U));
		const Vek l2 = Cross(U, hf);
		v = v - l2 * (Dot(v, l2) * std::min(1., dt * 8));
		const double s = Len(v), dec = (.25 + c.brake * 6.5) * dt + (j.thr < .02 && s < 1 ? .1 : 0);
		j.v = s > dec ? v * (1 - dec / s) : Vek();
		j.f = hf * std::cos(pit) + U * std::sin(pit);
		j.u = U * std::cos(pit) - hf * std::sin(pit);
		if (Dot(j.v, U) > .6 || h - tanah > P.hg + 1) j.ground = false;
		else j.p = j.p + U * (tanah + P.hg - h);
		j.V = Len(j.v);
		if (j.gearPos < .5) return Tabrak::RodaDitarik;
	}
	else if (h - tanah < (j.gearPos > .9 ? P.hg : 1))
	{
		if (j.gearPos < .9) return Tabrak::TanpaRoda;
		if (j.sink > 7) return Tabrak::TerlaluCepat;
		if (std::abs(Dot(L, U)) > .3) return Tabrak::Miring;
		if (Dot(j.f, U) < -.06) return Tabrak::Menukik;
		j.touch = j.sink; j.ground = true; j.q = j.r = j.y = 0;
	}
	j.p = j.p + j.v * dt;
	j.t += dt;
	return Tabrak::Tidak;
}
}
