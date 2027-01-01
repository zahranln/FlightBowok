// Isi src/medan: bentuk tanah Jawa yang ikut disimpan di game. Jalankan sekali: node unduh-medan.js
const fs=require('fs'),path=require('path');
const JAWA=[105.05,-8.85,114.65,-5.85],JAKARTA=[106.65,-6.45,107.05,-6],BROMO=[112.75,-8.2,113.15,-7.75],JOGJA=[110.25,-7.95,110.55,-7.45]; // barat, selatan, timur, utara
const tx=(lon,z)=>Math.floor((lon+180)/360*2**z),ty=(lat,z)=>Math.floor((1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2*2**z);
const list=new Set(['0/0/0','1/0/0','1/0/1','1/1/0','1/1/1']);
for(const[z,[w,s,e,n]]of[[4,JAWA],[7,JAWA],[10,JAWA],[13,JAKARTA],[13,BROMO],[13,JOGJA]]) // tingkat yang dipakai picture() di game.html
  for(let x=tx(w,z);x<=tx(e,z);x++)for(let y=ty(n,z);y<=ty(s,z);y++)list.add(`${z}/${x}/${y}`);
(async()=>{
  const q=[...list];let size=0;
  await Promise.all(Array.from({length:12},async()=>{for(let k;k=q.pop();){
    const r=await fetch(`https://s3.amazonaws.com/elevation-tiles-prod/terrarium/${k}.png`);if(!r.ok)throw Error(k+' '+r.status);
    const b=Buffer.from(await r.arrayBuffer()),f=`src/medan/${k}.png`;fs.mkdirSync(path.dirname(f),{recursive:true});fs.writeFileSync(f,b);size+=b.length}}));
  console.log(list.size+' gambar, '+(size/1e6).toFixed(1)+' MB');
})();
