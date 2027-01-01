# FlightBowok

Simulator F-22 di atas bumi skala 1:1. Butuh internet untuk foto satelit yang tajam, dan untuk semua peta di luar Jawa.

```
npm install
npm start      # jalankan
npm test       # uji fisika
npm run exe    # bikin dist/Raptor-win32-x64/Raptor.exe
```

Butuh Node.js 22 atau lebih baru.

## Kredit

- Model F-22: [Fighter Jet Collection](https://sketchfab.com/3d-models/free-fighter-jet-collection-low-poly-cb5966c988d9403895be89b364c2252f) oleh bohmerang, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Dipisah dari koleksi, dicat ulang, dan bagian geraknya dipisah.
- Citra satelit: Esri, Maxar, Earthstar Geographics. Cek syarat pakai Esri sebelum game ini disebar ke publik.
- Foto Jawa yang ikut disimpan di `src/foto/`: © ESA WorldCover project 2021, berisi data Copernicus Sentinel (2021) yang diolah konsorsium ESA WorldCover, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Warnanya disesuaikan.
- Medan: [Terrain Tiles](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) (AWS Open Data, Mapzen). Medan Jawa ikut disimpan di `src/medan/`.
- Bola dunia: CesiumJS, Apache 2.0.
