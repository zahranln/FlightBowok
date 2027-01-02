// Dipanggil uji.js. Dengan argumen: uji Halus.h, Rinci.h, Bunyi.h, Peta.h, dan Dek.h. Tanpa argumen: masukan per baris: J <nomor pesawat> <x y z V gear ground> lalu C <detik> <7 kendali> <roda>. Keluaran: keadaan jet tiap detik
#include "../Source/Arcade/Dek.h"
#include "../Source/Arcade/Awan.h"
#include "../Source/Arcade/Bunyi.h"
#include "../Source/Arcade/Rinci.h"
#include <cstdio>
using namespace Fisika;
using Halus::Segitiga;

// Bola kasar harus jadi bulat dan tertutup rapat, kubus tidak boleh berubah
static bool UjiHalus()
{
	const double Pi = 3.14159265358979323846; std::vector<Segitiga> T, K;
	Rinci::Kisi(T, 8, 16, [&](int i, int j) { const double a = Pi * i / 8, b = 2 * Pi * (j % 16) / 16; return Vek{std::sin(a) * std::cos(b), std::sin(a) * std::sin(b), std::cos(a)}; });
	double kasar = 0, mulus = 0;
	const auto cekung = [](const std::vector<Segitiga>& S) { double e = 0; for (const auto& t : S) e = std::max(e, 1 - Len((t[0].p + t[1].p + t[2].p) * (1 / 3.))); return e; };
	kasar = cekung(T); const auto H = Halus::Haluskan(T); mulus = cekung(H);
	std::map<std::array<long long, 6>, int> sisi;
	for (const auto& t : H) for (int k = 0; k < 3; k++)
	{
		std::array<long long, 3> q[2]; for (int e = 0; e < 2; e++) { const Vek& p = t[(k + e) % 3].p; q[e] = {{std::llround(p.x * 1e5), std::llround(p.y * 1e5), std::llround(p.z * 1e5)}}; }
		if (q[1] < q[0]) std::swap(q[0], q[1]);
		if (q[0] != q[1]) sisi[{{q[0][0], q[0][1], q[0][2], q[1][0], q[1][1], q[1][2]}}]++;
	}
	for (const auto& s : sisi) if (s.second != 2) { std::printf("bola bocor\n"); return false; }
	if (mulus > kasar / 4) { std::printf("bola tidak lebih bulat: %g -> %g\n", kasar, mulus); return false; }
	for (int s = 0; s < 3; s++) for (const double d : {-1., 1.}) Rinci::Kisi(K, 1, 1, [&](int i, int j) { const double a[3] = {d, i * 2. - 1, j * 2. - 1}; return Vek{a[s], a[(s + 1) % 3], a[(s + 2) % 3]}; });
	if (Halus::Haluskan(K).size() != 12) { std::printf("kubus berubah\n"); return false; }
	return true;
}
// Nosel baru: di belakang badan, tidak keluar dari jari-jarinya, dan tidak membuang dirinya sendiri
static bool UjiRinci()
{
	for (const auto& N : Rinci::Semua)
	{
		const auto H = Rinci::Buat(N.File); int n = 0;
		for (const auto& B : H.Bagian) for (const auto& t : B) for (const auto& q : t)
		{
			n++; const double d = std::hypot(std::abs(q.p.x) - N.x, q.p.y - N.y), batas = std::max(N.rp, std::hypot(N.kotakX, N.kotakY)) + .001;
			if (!(d <= batas && q.p.z >= N.ujung - .001 && q.p.z < N.pangkal + 1.5)) { std::printf("nosel %s keluar batas\n", N.File); return false; }
		}
		if (n < 3000) { std::printf("nosel %s kosong\n", N.File); return false; }
	}
	return !Rinci::Cari("f15") && Rinci::Buat("f15").Bagian[0].empty();
}
// Ban: cuma bagian luar roda yang menyentuh tanah; pelek dan kaki roda tetap
static bool UjiBan()
{
	const double Pi = 3.14159265358979; std::vector<Halus::Segitiga> T;
	const auto roda = [&](double y, double x) { Rinci::Kisi(T, 4, 24, [&](int i, int j) { const double r[5] = {.1, .3, .44, .44, .1}, l[5] = {-.15, -.15, -.15, .15, .15}, a = 2 * Pi * (j % 24) / 24; return Vek{x + l[i], y + r[i] * std::cos(a), r[i] * std::sin(a)}; }); };
	roda(0, 0); roda(3, 2); Rinci::Kisi(T, 4, 8, [&](int i, int j) { return Vek{.5 + .05 * std::cos(j * Pi / 4), i * .5, .05 * std::sin(j * Pi / 4)}; });
	const size_t n = T.size(); const auto K = Rinci::Ban(T);
	const bool b = K.size() == 96 && K.size() + T.size() == n;
	if (!b) std::printf("ban salah: %zu dari %zu\n", K.size(), n);
	return b;
}
// Pola awan: bersambung di tepinya, dan isinya tidak rata
static bool UjiAwan()
{
	double pinggir = 0, dalam = 0, rata = 0, kuadrat = 0; int n = 0; const int L = Awan::Sisi;
	const auto r = [](int x, int y, int z) { uint8_t p[4]; Awan::Titik(x, y, z, p); return (double)p[2]; };
	for (int a = 0; a < L; a += 5) for (int b = 0; b < L; b += 5)
	{
		pinggir = std::max({pinggir, std::abs(r(0, a, b) - r(L - 1, a, b)), std::abs(r(a, 0, b) - r(a, L - 1, b)), std::abs(r(a, b, 0) - r(a, b, L - 1))});
		dalam = std::max({dalam, std::abs(r(60, a, b) - r(61, a, b)), std::abs(r(a, 60, b) - r(a, 61, b)), std::abs(r(a, b, 60) - r(a, b, 61))});
		const double v = r(a, b, 33); rata += v; kuadrat += v * v; n++;
	}
	rata /= n; const double sebar = std::sqrt(kuadrat / n - rata * rata);
	const bool b = pinggir < dalam * 1.5 + 2 && rata > 90 && rata < 190 && sebar > 20;
	if (!b) std::printf("pola awan salah: tepi %g, dalam %g, rata %g, sebar %g\n", pinggir, dalam, rata, sebar);
	return b;
}
// Suara: tidak pernah rusak, pecah, atau brebet (keras desisnya harus rata dari waktu ke waktu), mengikuti keadaan jet, tiap kejadian terdengar, dan bisa bisu
static bool UjiBunyi()
{
	using namespace Bunyi;
	for (const float laju : {48000.f, 44100.f}) for (int g = 0; g < BanyakGaya; g++)
	{
		Mesin m; m.Jenis = g; m.Mau[Keras] = 1; bool rusak = false; std::vector<float> o;
		// keras rata-rata dalam dB; keadaannya ditunggu mapan dulu kalau lewati
		const auto dB = [&](double detik, double lewati) {
			double j = 0; for (const double d : {lewati, detik}) { o.assign((size_t)(d * laju) * 2, 0); m.Isi(o.data(), (int)o.size() / 2, laju); j = 0; for (const float x : o) { j += x * x; if (!(std::abs(x) < 1)) rusak = true; } }
			return 10 * std::log10(j / std::max<size_t>(1, o.size()) + 1e-12);
		};
		// simpangan baku keras desis (selisih contoh bersebelahan) antar potongan 40 ms, dalam dB
		const auto brebet = [&]() {
			const size_t n = (size_t)(laju * .04) * 2; double a = 0, b = 0; int k = 0;
			for (size_t i = 0; i + n <= o.size(); i += n, k++) { double e = 0; for (size_t q = i + 2; q < i + n; q++) { const double d = o[q] - o[q - 2]; e += d * d; } e = 10 * std::log10(e + 1e-12); a += e; b += e * e; }
			return std::sqrt(std::max(0., b / k - a * a / k / k));
		};
		const double diam = dB(2, 11), b0 = brebet(); m.Mau[Gas] = 1; const double penuh = dB(2, 2), b1 = brebet(); m.Mau[Api] = 1; const double api = dB(2, 1), b2 = brebet();
		if (std::max({b0, b1, b2}) > .8) { std::printf("suara %s brebet: diam %g, penuh %g, api %g dB\n", SemuaGaya[g].Nama, b0, b1, b2); return false; }
		m.Mau[Api] = 0; m.Mau[Gas] = 0; m.Mau[Dalam] = 1; const double hidung = dB(2, 3); m.Mau[Dalam] = 0;
		bool sunyi = false;
		for (int k = 0; k < BanyakKejadian; k++) { const double a = dB(.25, 3); m.Kejadian[k]++; if (dB(.25, 0) < a + 3) { std::printf("kejadian %d tidak terdengar\n", k); sunyi = true; } }
		m.Mau[Hidup] = 0; const double mati = dB(1, 11); m.Mau[Hidup] = 1;
		// semua sekaligus di nilai terbesarnya
		for (int i = 0; i < BanyakMau; i++) m.Mau[i] = 1;
		m.Mau[Besar] = .3f; for (auto& k : m.Kejadian) k++;
		dB(2, 1); m.Mau[Keras] = 0; const double bisu = dB(.5, 1);
		if (rusak || sunyi || penuh < diam + 8 || api < penuh + 4 || hidung > diam - 1 || mati > -60 || bisu > -80) { std::printf("suara %s salah: diam %g, penuh %g, api %g, hidung %g, mati %g, bisu %g dB%s\n", SemuaGaya[g].Nama, diam, penuh, api, hidung, mati, bisu, rusak ? ", pecah" : ""); return false; }
	}
	return true;
}
// Landasan rata, laut di tepi peta, dan tanahnya tidak meloncat
static bool UjiPeta()
{
	for (double x = -1600; x <= 1600; x += 50) for (double y = -250; y <= 250; y += 50) if (std::abs(Peta::Tinggi(x, y) - Peta::LandasanTinggi) > 1e-9) { std::printf("landasan tidak rata\n"); return false; }
	double darat = 0, loncat = 0; int n = 0;
	for (double x = -24000; x <= 24000; x += 200) for (double y = -24000; y <= 24000; y += 200)
	{
		const double h = Peta::Tinggi(x, y); n++; darat += h > 0; loncat = std::max(loncat, std::abs(Peta::Tinggi(x + .01, y) - h));
		if (std::max(std::abs(x), std::abs(y)) > 23900 && h > 0) { std::printf("pulau terpotong tepi peta\n"); return false; }
	}
	if (darat / n < .15 || darat / n > .35 || loncat > .2) { std::printf("peta aneh: darat %g, loncat %g\n", darat / n, loncat); return false; }
	return true;
}
// Kapal induk: tiap jet lepas dari katapel tanpa memegang stik dan berhenti di kawat; yang kejauhan terbang lagi; yang kependekan menabrak lambung
static bool UjiKapal()
{
	const auto salah = [](const char* a, const char* b, double x) { std::printf("kapal: %s %s %g\n", a, b, x); return false; };
	for (double x = -3500; x <= 4000; x += 50) for (double y = -150; y <= 150; y += 50) if (Peta::Tinggi(Dek::X + x, Dek::Y + y) > -20) return salah("lautnya dangkal di", "", x);
	double d, k; Dek::DiMiring(Dek::TitikMiring(70, 3, 0), d, k); if (std::abs(d - 70) + std::abs(k - 3) > .01) return salah("garis miring", "", d);
	for (const auto& M : Dek::Kawat) for (const double s : {-1., 1.}) { const Vek q = Dek::TitikMiring(M, s * Dek::LebarKawat, 0); if (!Dek::DiDek(q.x, q.y)) return salah("rumah kawat di luar dek", "", M); }
	for (const auto& P : Semua)
	{
		Jet j; Dek::Alat A; Kendali c; double rendah = 1e9, sumbu = 0;
		// 0 selesai dengan baik, 1 menabrak kapal, 2 dan seterusnya Tabrak
		const auto maju = [&](double detik) { for (int i = 0; i < detik * 100; i++) { const Vek l = j.p; if (Dek::Nabrak(j, P)) return 1; const int t = (int)Langkah(j, c, .01, Dek::Permukaan(j.p.x, j.p.y), P); if (t) return t + 1; Dek::Atur(A, j, c, l, .01, P); rendah = std::min(rendah, j.p.z); } return 0; };
		for (int n = 0; n < 2; n++)
		{
			j = Jet(); j.gear = j.gearPos = 1; j.ground = true; Dek::Mulai(A, j, P, n); c = Kendali(); rendah = 1e9;
			if (maju(4) || Len(j.p - Dek::Tunggu(n, P.hg)) > .05 || A.tahan[n] < 1 || A.tahan[1 - n] > 0) return salah(P.Nama, "tidak diam di katapel", A.tahan[n]);
			c.ab = 1; c.thr = 1; int t = maju(1.2); if (t || j.V > 1) return salah(P.Nama, "lepas sebelum gas penuh", j.V);
			while (!t && A.tahap != Dek::Tahap::Bebas) { t = maju(.01); sumbu = std::max(sumbu, std::abs(Cross(Dek::Arah(n), j.p - Dek::Tunggu(n, P.hg)).z)); }
			const double e = Dek::LajuLuncur(P); if (t || std::abs(j.V - e) > 3 || sumbu > .01) return salah(P.Nama, "laju ujung katapel", j.V);
			t = maju(8); if (t || j.ground || rendah < 12 || j.v.z < 1) return salah(P.Nama, t ? "jatuh sesudah katapel" : "merosot sesudah katapel sampai", rendah);
			if (A.tahan[n] > 0 || A.kait[n] > 0) return salah(P.Nama, "katapel tidak kembali", A.kait[n]);
		}
		const auto datang = [&](double maju0, double tinggi, double laju, double turun) { A = Dek::Alat(); j = Jet(); c = Kendali(); j.gear = j.gearPos = 1; j.p = Dek::TitikMiring(maju0, 1, Dek::Tinggi + P.hg + tinggi); j.f = {Dek::Miring[2], Dek::Miring[3], 0}; j.v = j.f * laju - Vek{0, 0, turun}; j.thr = .8; };
		const double V = Dek::LajuLuncur(P) * .95;
		datang(35, 1, V, 3.5); int t = maju(12); Dek::DiMiring(j.p, d, k);
		if (t || !j.ground || j.V > .1 || A.tahap != Dek::Tahap::Bebas || d < 130 || d > 195 || std::abs(k) > 6) return salah(P.Nama, t ? "celaka waktu mendarat" : "berhentinya di", t ? t : d);
		datang(95, .5, V, 2); c.ab = c.thr = 1; t = maju(4); if (t || j.V < V || j.ground) return salah(P.Nama, "seharusnya terbang lagi", j.V);
		datang(-60, -3, V, 0); if (maju(3) != 1) return salah(P.Nama, "menembus buritan", j.p.x);
		datang(100, 15, V, 0); j.p = {Dek::X - 120, Dek::Y - 25, Dek::Tinggi + 10}; j.f = {1, 0, 0}; j.v = j.f * V; if (maju(3) != 1) return salah(P.Nama, "menembus menara", j.p.x);
	}
	return true;
}
// Dinding 500 m di tengah dataran, matahari 45 derajat: bayangannya turun 1 m tiap meter menjauhi matahari, sisi yang terang tidak teduh
static bool UjiBayangan()
{
	const int L = 101; const double k = 25;
	for (int arah = 0; arah < 4; arah++)
	{
		const int dx = arah == 0 ? 1 : arah == 1 ? -1 : 0, dy = arah == 2 ? 1 : arah == 3 ? -1 : 0; std::vector<float> H(L * L, 0.f);
		for (int j = 0; j < L; j++) H[dx ? j * L + 50 : 50 * L + j] = 500;
		for (const double miring : {0., .6})
		{
			const double a = std::sqrt(1 - miring * miring); const auto S = Peta::Bayangan(H.data(), L, k, dx ? dx * a : miring, dx ? miring : dy * a, 1);
			const auto di = [&](int n) { return (double)S[(50 - dy * n) * L + 50 - dx * n]; };
			if (std::abs(di(8) - (500 - 200 / a)) > .1 || di(30) > 0 || di(-8) > 0) { std::printf("bayangan gunung salah: arah %d, %g %g %g\n", arah, di(8), di(30), di(-8)); return false; }
		}
	}
	return true;
}
int main(int banyak, char**)
{
	if (banyak > 1) return UjiHalus() && UjiRinci() && UjiBan() && UjiAwan() && UjiBunyi() && UjiPeta() && UjiKapal() && UjiBayangan() ? 0 : 1;
	char k; const Pesawat* P = nullptr; Jet j;
	while (std::scanf(" %c", &k) == 1)
	{
		if (k == 'J') { int n, g; double v, r; j = Jet(); if (std::scanf("%d%lf%lf%lf%lf%lf%d", &n, &j.p.x, &j.p.y, &j.p.z, &v, &r, &g) != 7) return 1; P = &Semua[n]; j.v = {v, 0, 0}; j.gear = j.gearPos = r; j.ground = g; j.sweep = P->lipat > 0 ? LipatOtomatis(v / 340) : 0; continue; }
		double s, r; Kendali c; if (std::scanf("%lf%lf%lf%lf%lf%lf%lf%lf%lf", &s, &c.pitch, &c.roll, &c.yaw, &c.thr, &c.ab, &c.brake, &c.man, &r) != 9) return 1;
		j.gear = r; int t = 0;
		for (int i = 0; i < s * 100; i++) { t = (int)Langkah(j, c, .01, 0, *P); if (t) break; }
		std::printf("%d %.9g %.9g %.9g %.9g %.9g %.9g %.9g %.9g %.9g %.9g %.9g %.9g %.9g %d\n", t, j.p.x, j.p.y, j.p.z, j.v.x, j.v.y, j.v.z, j.f.x, j.f.y, j.f.z, j.g, j.a, j.ab, j.sweep, j.ground);
	}
}
