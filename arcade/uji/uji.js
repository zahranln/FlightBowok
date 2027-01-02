// node arcade/uji/uji.js: terbangkan skenario yang sama di JavaScript (src/game.html) dan C++ (Fisika.h), hasilnya harus sama. Lalu cek Halus.h, Rinci.h, dan Peta.h. Butuh g++
const fs=require('fs'),path=require('path'),os=require('os'),{execFileSync:run}=require('child_process'),{game,isi,F}=require('../data.js');
const gagal=[];if(fs.readFileSync(F,'utf8').replace(/\r/g,'')!=isi)gagal.push('Data.inl basi, jalankan node arcade/data.js');
const KODE=[undefined,'Rodanya','Menyentuh','Turun','Sayap','Hidung'];
// [detik, hidung, miring, ekor, gas, afterburner, rem, manuver, roda]
const S={lepas:[[0,0,2.04,0,1,1],[20,0,0,0,1,1,0,0,1],[6,.6,0,0,1,1,0,0,1],[20,0,0,0,0,1,0,0,0],[3,0,1,0,0,0,0,0,0],[6,1,0,0,0,1,0,0,0]],
 belok:[[0,0,3000,250,0,0],[1,0,.7,0,1,0,0,0,0],[5,1,0,0,0,1,0,0,0],[2,-1,0,1,0,0,1,0,0],[30,0,0,0,0,1,0,0,0]],
 manuver:[[0,0,3000,220,0,0],[4,0,0,0,1,0,0,1,0],[3,0,1,0,0,0,0,1,0],[8,0,0,-1,1,1,0,0,0],[30,1,0,0,-1,0,0,0,0]],
 mendarat:[[0,0,30,80,1,0],[2,.25,0,0,0,0,0,0,1],[20,0,0,0,-1,0,0,0,1],[20,0,.2,0,-1,0,1,0,1]],
 pelan:[[0,0,3000,60,0,0],[4,1,0,0,1,0,0,0,0],[3,.5,1,1,0,1,0,0,0],[6,0,0,-1,0,1,0,0,0]],
 nabrak:[[0,0,300,200,0,0],[30,-1,0,0,0,0,0,0,0]],tarikRoda:[[0,0,2.04,0,1,1],[3,0,0,0,1,1,0,0,1],[3,0,0,0,0,0,0,0,0]]};
const masuk=[],harap=[],label=[];
Object.entries(game.JETS).forEach(([k,jet],n)=>{for(const s in S){const[a,...c]=S[s],[x,y,z,V,g,tanah]=a;
  const j={p:[x,y,z],v:[V,0,0],f:[1,0,0],u:[0,0,1],q:0,r:0,y:0,thr:0,ab:0,gear:g,gearPos:g,ground:!!tanah,wing:0,sweep:jet.lipat?Math.min(1,Math.max(0,(V/340-.6)/.4)):0};
  masuk.push('J '+[n,...a].join(' '));
  for(const[d,pitch,roll,yaw,thr,ab,brake,man,roda]of c){j.gear=roda;let w;for(let i=0;i<d*100&&!w;i++)w=game.step(j,{pitch,roll,yaw,thr,ab,brake,man},.01,0,jet);
    masuk.push('C '+[d,pitch,roll,yaw,thr,ab,brake,man,roda].join(' '));label.push(`${k} ${s} ${d} dtk`);harap.push([w?KODE.findIndex(x=>x&&w.startsWith(x)):0,...j.p,...j.v,...j.f,j.g,j.a,j.ab,j.sweep,+j.ground])}}});
const exe=path.join(os.tmpdir(),'uji-arcade-'+process.pid);run('g++',['-std=c++14','-Wall','-Wextra','-Werror','-O1','-ffp-contract=off',path.join(__dirname,'uji.cpp'),'-o',exe],{stdio:'inherit'});
try{run(exe,['bentuk'],{encoding:'utf8'})}catch(e){gagal.push('bentuk: '+(e.stdout||e.message).trim())}
const dapat=run(exe,{input:masuk.join('\n'),encoding:'utf8'}).trim().split('\n').map(l=>l.split(' ').map(Number));fs.rmSync(exe);
harap.forEach((h,i)=>{const b=h.findIndex((x,k)=>!(Math.abs(x-dapat[i]?.[k])<=1e-4*Math.max(1,Math.abs(x))));if(b>=0)gagal.push(`${label[i]}: kolom ${b}, JS ${h[b]}, C++ ${dapat[i]?.[b]}`)});
const jenis=new Set(harap.map(h=>h[0]));
console.log(gagal.length?'GAGAL\n'+gagal.join('\n'):`ok, ${harap.length} keadaan sama di JavaScript dan C++ (${Object.keys(game.JETS).length} pesawat, jenis tabrakan ${[...jenis].join()}), penghalus, nosel, ban, awan, dan peta benar`);process.exit(gagal.length?1:0);
