# FlightBowok

Simulator jet tempur (F-22, F-14, F-15, F-16, F-18, F-35, MiG-29, Su-57, SR-71) di bumi skala 1:1 (CesiumJS + Electron). Bahasa di layar dan komentar: Indonesia santai.

## Peta file
- `src/game.html`: seluruh game (HUD, fisika, kamera, medan, suara, menu).
- `src/main.js`: jendela Electron, minta GPU kencang, mode `--uji`.
- `src/jet.glb`: model jadi. Jangan diedit tangan, hasil `python jet/build_jet.py` (butuh numpy, scipy, pillow).
- `src/f14.glb`, f16, f18, f35: hasil `python jet/build_lain.py`. `src/f15.glb`, mig29, su57, sr71: hasil `python jet/build_unduhan.py` dari unduhan Sketchfab di `jet/` (tidak ikut di repo). Angka terbangnya di `JETS` di `game.html`; `hg` dan `eye` disalin dari keluaran skrip itu.
- `src/kokpit.glb`: kokpit semua pesawat, hasil `python jet/build_kokpit.py`. Titik nol = mata pilot. Skrip yang sama (sekitar 2 menit, Linux atau Mac, huruf Liberation Sans atau `HURUF_KOKPIT`) menulis `src/layar.glb`: layar, jam, dan kaca HUD, terpisah supaya bayangan di kokpit tidak menggelapkannya. Isi layarnya digambar `layar()` di `game.html` (kanvas 1536x1024, letak petak harus sama dengan `SEL`).
- `jet/cat.py`: cat F-22, F-14, F-16, F-18, F-35 (warna 4096, peta timbul, peta kilap), dipakai `build_jet.py` dan `build_lain.py`. Jalankan skrip build satu-satu: tiap pesawat butuh memori besar.
- `jet/cat_arcade.py`: cat pesawat mode arcade UE4, menulis `arcade/Model/*.glb` dari `src/*.glb`. Bentuknya sama persis (`periksa()`), cuma UV dan gambarnya baru: warna 8192, timbul dan ORM 4096. Sekitar 3 menit dan memori 9,5 GB per pesawat, jadi satu-satu; `UKURAN=4096` untuk coba cepat. Garis panel dan tulisan di `pola_*`, warna di `cat_*`, koordinat meter sama dengan GLB-nya. MiG-29, Su-57, F-15 mempertahankan gambar lamanya (`rawat()`); semua bahannya digabung jadi satu atlas, kecuali yang menyala dan tembus pandang. Kalau `src/*.glb` berubah, jalankan ulang.
- `jet/sirip.py`: memotong flap, aileron, dan kemudi ekor tegak jadi node sendiri. Dipanggil otomatis di akhir ketiga skrip build; garis engselnya di `S`.
- `src/medan/`: bentuk tanah Jawa (36 MB PNG), dibaca lewat `medan://` di `src/main.js`. Hasil `node unduh-medan.js`. Tingkatnya harus sama dengan `up()` di `game.html`.
- `arcade/`: mode arcade di Unreal Engine 4.27 (C++), peta kepulauan karangan sendiri. Lihat bagian Arcade.
- `test/uji.js`: uji fisika. `rakit.js`: merakit `build/` dan `FlightBowok.html`.

Jangan baca `FlightBowok.html`, `build/`, atau file `.glb`: isinya jutaan karakter.

## Perintah
`npm start`, `npm test`, `npm run exe`. Jalankan `npm test` sesudah mengubah fisika.

## Arcade (`arcade/`, UE 4.27)
- `Fisika.h` = salinan `step()`, `Data.inl` = salinan `JETS`. Sesudah mengubah salah satunya di `game.html`: samakan `Fisika.h`, jalankan `node arcade/data.js`, lalu `node arcade/uji/uji.js` (butuh g++).
- `Halus.h` (menghaluskan model), `Rinci.h` (nosel baru), `Peta.h` (bentuk pulau), `Awan.h` (pola gumpalan awan), `Bunyi.h` (suara), `Dek.h` (kapal induk), dan `Fisika.h` sengaja tanpa Unreal supaya bisa diuji di cloud. Sisanya hanya bisa dikompilasi di PC yang ada Unreal.
- Model dibaca langsung dari `arcade/Model/<file>.glb` kalau ada, kalau tidak dari `src/`, lalu dihaluskan waktu dimuat (`Glb.cpp`). Tidak ada import `.uasset`.
- Bahan (material) ditulis di `Content/Python/bahan.py`, dibuat Unreal sendiri waktu editor dibuka. Cek HLSL-nya: `python3 arcade/uji/bahan.py` (butuh glslang-tools).
- Awan dimatikan dulu lewat `bPakaiAwan` di `Dunia.cpp` (permintaan pemilik, digarap lagi paling akhir). `Awan.h` dan `M_Awan` sengaja dibiarkan: `Main.cmd` mengecek `M_Awan.uasset`.
- Main: klik dua kali `arcade/Main.cmd` (merakit, membuat bahan, lalu membuka game; butuh Unreal di `D:\UE_4.27` atau `UE`).
- Uji di Unreal: `UE4Editor.exe Arcade.uproject -game -uji -RenderOffScreen -nosplash -unattended -log`. Gambarnya di `arcade/Saved/Uji`, fps dan waktu GPU/CPU-nya di `arcade/Saved/Logs`. Tambah `-adegan=f15+menu` untuk beberapa adegan saja, `-rinci` untuk waktu GPU tiap tahap; pakai itu untuk membandingkan, karena waktu GPU di baris `LogUji` mentok 16,7 ms waktu fps dibatasi.
- Fps dibatasi 60 supaya kipas laptop pelan, juga waktu uji; pilihan tanpa batas ada di menu Esc (`Menu()` di `JetPawn.cpp`). `-tanpabatas` hanya kalau pemilik mengizinkan uji yang berisik.
- Bagian yang digerakkan tiap gambar: isi ulang letak dan putarannya sekaligus (`SetRelativeLocationAndRotation`). `SetRelativeRotation` saja menumpuk sisa pembulatan sampai bagiannya lepas. `-uji` mencatatnya sebagai `sirip bergeser`.
- Cahaya arcade (`Dunia.cpp`): pemilik mau gaya dramatis, tidak harus realistis. Suasananya (senja, sore, siang) ada di tabel `Semua`, dipilih di menu Esc dan diingat; uji dengan `-suasana=0` sampai `2`. Bayangan gunung tiap suasana dihitung sekali waktu mulai (`Peta::Bayangan`) dan dipasang sebagai saringan cahaya matahari (`M_Bayangan`), jadi pulau sengaja tidak ikut peta bayangan Unreal. Ukuran kisinya (1923) juga tertulis di `bahan.py`.
- Stall (`j.goyang` di `step()` dan `Fisika.h`, 0 sampai 1, .5 = mulai stall): hidung jatuh mengikuti arah terbang (`jatuh`), sayap oleng, badan dan kamera bergetar. Permintaan pemilik. `uji.js` memeriksa hidungnya, adegan uji `stall` memeriksa olengnya.
- Menukik: hidung turun .8 kali kecepatan naiknya (`gmax*.8`, permintaan pemilik). Di arcade ditambah `Tukik` (pandangan melebar, garis angin) dan `Ringan` (kamera tertinggal di atas) di `Kamera()`.
- Suara arcade dihitung langsung di `Bunyi.h`, tanpa file rekaman. `SuaraJet.h` menyalurkannya ke Unreal, `Bunyikan()` di `JetPawn.cpp` mengisi keadaan jetnya. Jenis suara baru: tambah baris di `SemuaGaya`, otomatis muncul di menu Esc. `-uji` selalu bisu walau tanpa `-nosound`, dan tanpa `-nosound` log mencatat suara terkeras tiap adegan.
- Kapal induk: `arcade/Model/kapal.glb` dan `Kapal.inl` hasil `python jet/build_kapal.py <unduhan Nimitz>` (sekitar 25 detik, unduhannya tidak ikut di repo). `Dek.h` = letak di peta, dek yang dipijak, katapel, penahan semburan (JBD), kawat penahan; `Kapal.cpp` cuma menggerakkan modelnya. Kapalnya diam dan menghadap timur. Tinggi tanah selalu lewat `Dek::Permukaan()`, bukan `Peta::Permukaan()`. Pesawat baru: isi juga `RodaDepan`.
- Kamera arcade: stik kanan atau mouse ke atas = kamera naik (pandangan hidung: melihat ke atas), diam di arah terakhir, kembali lurus cuma lewat tekan stik kanan atau P. Ini permintaan pemilik. Adegan uji `kamera` memeriksanya; `GAGAL` di log berarti rusak.
- Sumbu: fisika x timur, y utara, z atas (m). Unreal y dibalik dan cm: `KeUnreal()`. GLB ke Unreal: (z, -x, y).

## Yang gampang bikin salah
- Vektor pesawat di koordinat ECEF: `f` depan, `u` atas, kiri = `cross(u,f)`. Satuan SI.
- Node di `jet.glb`: body, stabL, stabR, nozzle, canopy, cockpit, glass, gearUp, gearDown, flameL, flameR. F-14 punya tambahan wingL, wingR; F-16 dan F-35 cuma flameL. Hasil `build_unduhan.py` tidak punya nozzle, canopy, cockpit, glass (semua di body); F-15 dan SR-71 juga tidak punya gearUp. Sirip hasil `sirip.py`: flapL/R, ailL/R, rudL/R (F-16: `rud`; F-16 tanpa flap, F-14 tanpa aileron dan flapnya anak wingL/R, SR-71: elevL/R), sumbu X node = garis engsel. F-22 dan Su-57: nozL/R, dengan flameL/R sebagai anaknya. Hidung ke +Z, atas +Y.
- Repo ini publik. `src/sr71.glb`, `arcade/Model/sr71.glb`, dan semua `jet/*.glb` unduhan jangan pernah di-commit: lisensi SR-71 melarang filenya disebar. Hasil `npm run exe` ikut membawa SR-71, jadi jangan dibagikan sebelum `src/sr71.glb` dihapus.
- Tekstur kokpit: satu atlas 4096 berisi 16 petak (`Petak`), ditambah butir cat dari shader `KS` di `game.html`. Alpha warna titik = bahan (1 cat, .75 logam, .5 plastik, .25 tekstur lengkap), merah tekstur ketiga = tulisan yang menyala malam. Di `layar.glb`, uv +2 = layar menyala, +4 = jam bulat yang kena cahaya.
- Di kamera kokpit, badan pesawat di sekitar pilot dibuang lewat shader `lubang()` (ukurannya `kokpit` di `JETS`, dua angka pertama = `W` dan `zb` di `build_kokpit.py`). Kalau `eye` atau `W` diubah, cek dengan menoleh ke samping: sisa badan asli bisa menonjol.
- `basePath` di `getModel()` harus beda tiap pesawat. Kalau sama, Cesium menampilkan model pertama terus.
- Landasan Halim diukur dari foto satelit dan medan di sekitarnya diratakan di `heights()`. `groundAt()` harus memakai tinggi yang sama (`RH`).
- Blok `location.protocol=='file:'` memperbaiki worker Cesium yang diblokir Chrome. Kalau dihapus, bumi tidak muncul.
- Ganti versi Cesium: ubah di `package.json` dan tiga alamat CDN di `src/game.html`.
- Bintik tanah dekat (`grain` di `game.html`) cuma nyala di mutu Tinggi dan Sedang. Ukuran ulangannya harus membagi habis 32 m, kalau tidak polanya loncat waktu terbang. Kalau `G.material` diganti saat bayangan tetap menyala, isi `S.shadowMap.dirty=true` sesudah `pose()`, kalau tidak sebagian petak tanah bolong.
- Kecepatan dan panjat tiap jet datang dari `asli` di `JETS`, yang juga tampil di tabel bantuan. `setel()` menghitung ulang `dry`, `ab`, `wv`, `kd`, `kt` dari situ, jadi ubah `asli`, bukan angka itu. `hambat()` dan `dorong()` dipakai `step()` dan `setel()`.
- Manuver ekstrem (tahan T atau LT+RT, `c.man` di `step()`): hidung mendongak sendiri sampai `am` di `JETS` dan jet mengerem sampai 9 G, dari kecepatan berapa pun. `tv` = nosel membelok (1: segala arah, kurang dari 1: cuma naik turun), juga bekerja tanpa T waktu pelan. Daya angkat dan hambatan dibatasi supaya G tidak jauh melewati `gm`.
- Cuaca (tombol U, `CUACA` di `game.html`): awan dihitung per piksel di setengah resolusi (`GAMBAR_AWAN`), lalu ditempel bersama bayangan awan, hujan, tetes kaca kokpit, kilat, dan kabut Mach 1 (`TEMPEL`). Jumlah langkahnya ikut mutu gambar. Ukuran ulangan pola harus membagi habis `LIPAT`, kalau tidak awannya loncat. Di Cerah tahap ini mati, kecuali waktu memuat peta dan dekat Mach 1.
- Siang dan malam ikut jam sungguhan di bujur pesawat (`gelap()`), kecuali `pilihan` diisi tombol N. Uji memalsukan `Date.now`.
- Kolom koordinat di menu (`goTo()`) mengisi `PLACES[FREE]`, petak terakhir yang tidak punya tombol. Tombol game diabaikan selama mengetik di `#coord`.
- Malam (`setMalam()`): `G.enableLighting` harus nyala, kalau tidak langit dan kabut tetap terang. Lampu kota (`lamps()`) digambar sendiri di kanvas, kepadatannya dari NASA tingkat 8.
- Kredit bohmerang, Esri, NASA, dan Mapzen di layar wajib tetap ada.
- Jangan bikin `build.js` di akar repo: Electron akan menjalankannya sebagai ganti folder `build/`.
