// Mengambil fisika dan angka pesawat dari src/game.html, supaya mode arcade dan mode bumi selalu sama.
// node arcade/data.js  -> menulis ulang Source/Arcade/Data.inl. Jalankan sesudah mengubah JETS atau setel() di game.html
const fs=require('fs'),path=require('path'),s=fs.readFileSync(path.join(__dirname,'../src/game.html'),'utf8').replace(/\r/g,'');
const ambil=(a,b)=>{const i=s.indexOf(a),j=s.indexOf(b,i);if(i<0||j<0)throw Error('tidak ketemu di game.html: '+a);return s.slice(i,j)};
// dunia datar: atas selalu +z, tinggi = z
const js=`const rad=Math.PI/180,clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
${ambil('const add=(a,b','const c3=')}
const geo=p=>({height:p[2],longitude:0,latitude:0}),enu=()=>({u:[0,0,1]});
${ambil("const SF='https","for(const k in JETS)if(")}
${ambil('const suara=','let jet=JETS')}
${ambil('const autoSweep=','for(const k in JETS)setel')}
for(const k in JETS)setel(JETS[k]);let jet;
${ambil('function step(','function groundAt(')}
return{JETS,step:(j,c,dt,g,J)=>{jet=J;return step(j,c,dt,g)}}`;
const game=new Function(js)();
const n=x=>{const t=String(x);return/[.e]/.test(t)?t:t+'.'};
const isi='// Hasil node arcade/data.js, jangan diedit tangan\n'+Object.entries(game.JETS).map(([k,j])=>`{"${k}","${j.file}",${[j.hg,j.A,j.m,j.dry,j.ab,j.asli[0],j.naik??.7,j.kd,j.kt,j.cd??1,j.wv??.03*(j.cd??1),j.gm??8,j.rr??1,j.am??.5,j.tv??0,j.lipat??0,...j.eye,j.jauh??1].map(n).join(',')}},`).join('\n')+'\n';
const F=path.join(__dirname,'Source/Arcade/Data.inl');
module.exports={game,isi,F};
if(require.main==module)fs.writeFileSync(F,isi);
