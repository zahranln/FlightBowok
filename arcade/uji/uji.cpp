// Dipanggil uji.js. Masukan per baris: J <nomor pesawat> <x y z V gear ground> lalu C <detik> <7 kendali> <roda>. Keluaran: keadaan jet tiap detik
#include "../Source/Arcade/Fisika.h"
#include <cstdio>
using namespace Fisika;
int main()
{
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
