# FlightBowok

Simulator jet tempur (F-22, F-14, F-15, F-16, F-18, F-35) di atas bumi skala 1:1. Butuh internet untuk foto satelit dan medan di luar Jawa.

```
npm install
npm start      # jalankan
npm test       # uji fisika
npm run exe    # bikin dist/Raptor-win32-x64/Raptor.exe
```

Butuh Node.js 22 atau lebih baru.

## Kredit

- Model semua pesawat: [Fighter Jet Collection](https://sketchfab.com/3d-models/free-fighter-jet-collection-low-poly-cb5966c988d9403895be89b364c2252f) oleh bohmerang, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Dipisah dari koleksi, dicat ulang, dan bagian geraknya dipisah.
- Citra satelit: Esri, Maxar, Earthstar Geographics. Cek syarat pakai Esri sebelum game ini disebar ke publik.
- Medan: [Terrain Tiles](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) (AWS Open Data, Mapzen). Medan Jawa ikut disimpan di `src/medan/`.
- Bola dunia: CesiumJS, Apache 2.0.
