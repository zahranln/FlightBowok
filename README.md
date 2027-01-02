# FlightBowok

Simulator jet tempur (F-22, F-14, F-15, F-16, F-18, F-35, MiG-29, Su-57, SR-71) di atas bumi skala 1:1. Butuh internet untuk foto satelit dan medan di luar Jawa.

```
npm install
npm start      # jalankan
npm test       # uji fisika
npm run exe    # bikin dist/FlightBowok-win32-x64/FlightBowok.exe
```

Butuh Node.js 22 atau lebih baru.

## Kredit

- Model F-22, F-14, F-16, F-18, F-35: [Fighter Jet Collection](https://sketchfab.com/3d-models/free-fighter-jet-collection-low-poly-cb5966c988d9403895be89b364c2252f) oleh bohmerang, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Dipisah dari koleksi, dicat ulang, dan bagian geraknya dipisah.
- Model F-15: [McDonnell Douglas F-15 Eagle](https://sketchfab.com/3d-models/mcdonnell-douglas-f-15-eagle-fighter-jet-703a300c4e0546429a9f9038b3344a5d) oleh Muhamad Mirza Arrafi, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Tekstur dikecilkan, bagian geraknya dipisah.
- Model [MiG-29](https://sketchfab.com/3d-models/mig-29-fighter-jet-free-0a21787096244220b246ec8747e7b09c) dan [Su-57](https://sketchfab.com/3d-models/sukhoi-su-57-felon-fighter-jet-free-59995d6f34ba4bb7990195be3a745fc5) oleh bohmerang, [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): tidak boleh dipakai untuk jualan. `src/mig29.glb` dan `src/su57.glb` memakai lisensi yang sama. Tekstur dikecilkan, bagian geraknya dipisah.
- Model SR-71: [Lockheed SR-71 Blackbird](https://sketchfab.com/3d-models/lockheed-sr-71-blackbird-1850c7bb7ac54902bd9868381ff8b652) oleh helijah, lisensi Sketchfab Standard. Filenya tidak boleh disebar, jadi tidak ada di repo ini. Unduh sendiri ke `jet/`, lalu jalankan `python jet/build_unduhan.py sr71`.
- Model kapal induk (mode arcade): [USS Nimitz class aircraft carrier](https://sketchfab.com/3d-models/uss-nimitz-class-aircraft-carrier-e9f23bab3bd14f34ba9e54ccd082f46d) oleh k26_k29, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Diskalakan, cat dek digambar ulang, ditambah katapel, penahan semburan, dan kawat penahan.
- Citra satelit: Esri, Maxar, Earthstar Geographics. Cek syarat pakai Esri sebelum game ini disebar ke publik.
- Medan: [Terrain Tiles](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) (AWS Open Data, Mapzen). Medan Jawa ikut disimpan di `src/medan/`.
- Lampu kota waktu malam: [NASA EOSDIS GIBS](https://earthdata.nasa.gov/gibs), Black Marble 2012.
- Bola dunia: CesiumJS, Apache 2.0.
