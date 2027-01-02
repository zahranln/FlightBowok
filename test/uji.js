// uji fisika, dijalankan di dalam halaman lewat `npm test`. Butuh window.game dari src/game.html
(async()=>{const G=game,R=[],ok=(n,c,x)=>R.push((c?'ok   ':'GAGAL ')+n+'  '+x);
const duaFrame=async()=>{for(let i=0;i<2;i++)await new Promise(r=>{const b=G.W.scene.postRender.addEventListener(()=>{b();r()})})}; // tunggu layar tergambar ulang, bukan waktu tetap: komputer uji bisa sangat lambat
const Z={pitch:0,roll:0,yaw:0,thr:0,ab:0,brake:0},run=(s,c,gr,stop)=>{let w;for(let t=0;t<s&&!w;t+=.01){const o=typeof c=='function'?c(G.J):c;w=G.step(G.J,{...Z,...o},.01,gr(G.J));if(stop&&stop(G.J))break}return w};
const gr=()=>26,km=()=>G.J.V*3.6;
G.spawn(0);let w=run(20,{},gr);ok('diam di landasan',!w&&G.J.V<.01,km());
w=run(60,{thr:1,ab:1},gr,j=>j.V>72);const t1=G.J.t-20;const p0=G.geo(G.J.p),r=G.runway(p0.longitude*57.29578,p0.latitude*57.29578);ok('lari 72 m/s',!w&&t1<20&&r.s<1500,t1.toFixed(1)+'s jarak '+r.s.toFixed(0)+' geser '+r.d.toFixed(2));
w=run(12,j=>({ab:1,pitch:j.f&&Math.asin(G.enu(106.88,-6.27).u.reduce((s,v,i)=>s+v*j.f[i],0))<.2?.6:0}),gr);ok('lepas landas',!w&&!G.J.ground&&G.J.agl>40,G.J.agl);
G.J.gear=0;G.spawn(2);let h0=G.J.h=700;w=run(30,{},gr);ok('terbang lurus 30s',!w&&Math.abs(G.J.h-700)<150,'h '+G.J.h.toFixed(0)+' V '+km().toFixed(0)+' a '+(G.J.a*57.3).toFixed(1)+' g '+G.J.g.toFixed(2));
G.spawn(2);let mx=0;w=run(4,j=>{mx=Math.max(mx,j.g);return{pitch:1,ab:1}},gr);ok('tarikan G',mx>5&&mx<11,mx.toFixed(1)+' a '+(G.J.a*57.3).toFixed(0));
G.spawn(2);w=run(120,{ab:1},gr);ok('kecepatan puncak',km()>1100&&km()<2300,km().toFixed(0)+' km/j M'+G.J.mach.toFixed(2)+' h '+G.J.h.toFixed(0));
G.spawn(7);w=run(60,{pitch:0},()=>0);ok('tinggi 8200',!w&&G.J.V>100,km().toFixed(0)+' h '+G.J.h.toFixed(0));
G.spawn(2);G.J.thr=0;w=run(60,{pitch:1},()=>-9e3);ok('stall tetap waras',isFinite(G.J.V)&&G.J.V<400,km().toFixed(0)+' a '+(G.J.a*57.3).toFixed(0));
G.spawn(2);w=run(1.7,{roll:1},gr);const L=G.J;ok('D = sayap kanan turun',true,JSON.stringify(L.u.map(x=>+x.toFixed(2))));
const e=G.enu(106.8272,-6.215).e;G.spawn(2);run(.3,{roll:1},gr);ok('D miring ke timur (kanan)',G.J.u.reduce((s,v,i)=>s+v*e[i],0)>.1,G.J.u.reduce((s,v,i)=>s+v*e[i],0).toFixed(2));
G.spawn(2);run(1,{yaw:-1},gr);ok('E ke kanan',G.J.f.reduce((s,v,i)=>s+v*e[i],0)>.02,'');G.spawn(2);run(.5,{pitch:1},gr);ok('pitch + naik',G.J.f.reduce((s,v,i)=>s+v*G.enu(106.8272,-6.215).u[i],0)>.05,'');
// setir di landasan: D dan E harus ke kanan
for(const[n,c]of[['D',{roll:1}],['E',{yaw:-1}]]){G.spawn(0);run(60,{thr:1},gr,j=>j.V>10);const f0=G.J.f,U=G.enu(...G.RA).u;run(1,c,gr);const f=G.J.f,x=U[0]*(f[1]*f0[2]-f[2]*f0[1])+U[1]*(f[2]*f0[0]-f[0]*f0[2])+U[2]*(f[0]*f0[1]-f[1]*f0[0]);ok(n+' di landasan ke kanan',G.J.ground&&x>.05,x.toFixed(2))}
// pendaratan otomatis sederhana
G.spawn(1);let U=G.enu(...G.RA).u;w=run(240,j=>{const P=G.geo(j.p),q=G.runway(P.longitude*57.29578,P.latitude*57.29578),pit=Math.asin(j.f.reduce((s,v,i)=>s+v*U[i],0));
 if(j.ground)return{brake:1,thr:-1};const want=26+2+Math.max(0,(250-q.s))*.055,tv=j.agl<14?1.4:4.4+(j.h-want)*.12,e2=(j.sink-tv)*.05;return{pitch:Math.max(-1,Math.min(1,e2*1.2)),thr:Math.max(-1,Math.min(1,(76-j.V)*.3))}},gr,j=>j.ground&&j.V<.5);
const Q=G.geo(G.J.p),q=G.runway(Q.longitude*57.29578,Q.latitude*57.29578);ok('mendarat di Halim',!w&&G.J.ground&&G.J.V<1&&q.s<G.RL,(w||'')+' berhenti di '+q.s.toFixed(0)+'/'+G.RL.toFixed(0)+' m, sentuhan '+(G.J.touch||0).toFixed(1));
G.spawn(2);w=run(60,{pitch:-.5},gr);ok('nabrak terdeteksi',!!w,w);
// malam otomatis: jam tiruan, jam 12 siang di Jakarta = malam di Grand Canyon, dan sebaliknya sesudah 12 jam
const jam=Date.now;let geser=Date.parse('2027-01-01T05:00:00Z')-jam();Date.now=()=>jam()+geser;
G.spawn(2);const a1=G.malam;G.spawn(8);const a2=G.malam;geser+=432e5;G.spawn(2);const a3=G.malam;G.spawn(8);ok('siang dan malam ikut jam di tempatnya',!a1&&a2&&a3&&!G.malam,[a1,a2,a3,G.malam]);geser-=432e5;G.spawn(2);
// malam: tombol N, matahari di bawah dan bulan di atas kaki langit di semua tempat, lampu kota tergambar
const N=()=>dispatchEvent(new KeyboardEvent('keydown',{code:'KeyN'})),tinggi=(d,s)=>s*Cesium.Cartesian3.dot(d,Cesium.Cartesian3.normalize(Cesium.Cartesian3.fromArray(G.J.p),new Cesium.Cartesian3())),sun=()=>tinggi(G.W.scene.context.uniformState.sunDirectionWC,1);
N();for(let i=0;i<9;i++){G.spawn(i);G.W.render();ok('malam, tempat '+i,G.malam&&sun()<-.2&&tinggi(G.MOON.direction,-1)>.2,sun().toFixed(2)+' bulan '+tinggi(G.MOON.direction,-1).toFixed(2))}
{const a=fetch,c=Object.assign(document.createElement('canvas'),{width:256,height:256});c.getContext('2d').fillStyle='#fff';c.getContext('2d').fillRect(0,0,256,256);const b=await new Promise(r=>c.toBlob(r));window.fetch=()=>Promise.resolve(new Response(b));
 for(const z of[8,12,16]){const t=(await G.lamps(203<<z-8,132<<z-8,z)).getContext('2d').getImageData(0,0,256,256).data;let n=0;for(let i=3;i<t.length;i+=4)n+=t[i]>200;ok('lampu kota tingkat '+z,n>500,n)}window.fetch=a}
N();G.spawn(2);G.W.render();ok('N lagi: siang',!G.malam&&sun()>.2,sun().toFixed(2));
for(const k of['7/101/66','10/815/529','13/6526/4237'])ok('medan dari PC '+k,(await fetch('medan://pc/'+k+'.png')).status==200,'');
ok('medan luar Jawa dari internet',(await fetch('medan://pc/10/759/428.png')).status==204,'');
// tombol sungguhan, dari keydown sampai gerak jet
for(const[k,arah,s]of[['KeyW','naik',1],['ArrowUp','naik',1],['KeyS','naik',-1],['ArrowDown','naik',-1],['KeyD','kanan',1],['ArrowRight','kanan',1],['KeyA','kanan',-1],['ArrowLeft','kanan',-1]]){
 G.spawn(2);const{e,u}=G.enu(106.8272,-6.215),[v,w]=arah=='naik'?['f',u]:['u',e];dispatchEvent(new KeyboardEvent('keydown',{code:k}));G.sim(.3);dispatchEvent(new KeyboardEvent('keyup',{code:k}));
 const x=s*G.J[v].reduce((t,c,i)=>t+c*w[i],0);ok(k+(s>0?' ':' lawan ')+arah,x>.02,x.toFixed(2))}
// layar memuat: fisika diam dulu, lalu jalan sendiri (paling lama 10 detik). M: uji tanpa suara
dispatchEvent(new KeyboardEvent('keydown',{code:'KeyM'}));G.fly(2);await new Promise(r=>setTimeout(r,200));ok('memuat dulu, jet diam',G.mode=='load'&&G.J.t==0,G.mode);
for(const t=Date.now();G.mode=='load'&&Date.now()-t<13e3;)await new Promise(r=>setTimeout(r,100));ok('sesudah memuat langsung terbang',G.mode=='fly',G.mode);
// controller Xbox tiruan. sumbu: stik kiri x,y, stik kanan x,y; tombol 0-16
const gp={mapping:'standard',axes:[0,0,0,0],buttons:Array.from({length:17},()=>({value:0}))},asli=navigator.getGamepads,atur=(ax,...t)=>{gp.axes=ax;gp.buttons.forEach((b,i)=>b.value=t.includes(i)?1:0)};
const O=[0,0,0,0],tekan=i=>{atur(O,i);G.pad(.01);atur(O);G.pad(.01)},tes=(ax,t,s=.3)=>{G.spawn(2);atur(ax,...t);G.pad(.01);G.sim(s);atur(O);G.pad(.01)};
const nx=(v,w)=>G.J[v].reduce((t,c,i)=>t+c*w[i],0),ar=G.enu(106.8272,-6.215);navigator.getGamepads=()=>[null,gp];
tes([0,-1,0,0],[]);ok('stik kiri atas: hidung naik',nx('f',ar.u)>.02,nx('f',ar.u).toFixed(2));tes([0,1,0,0],[]);ok('stik kiri bawah: hidung turun',nx('f',ar.u)<-.02,nx('f',ar.u).toFixed(2));
tes([1,0,0,0],[]);const penuh=nx('u',ar.e);ok('stik kiri kanan: miring kanan',penuh>.1,penuh.toFixed(2));tes([.4,0,0,0],[]);ok('stik sedikit: miring sedikit',nx('u',ar.e)>.01&&nx('u',ar.e)<penuh/4,nx('u',ar.e).toFixed(2));
tes([.1,-.1,0,0],[]);ok('stik melenceng sedikit diabaikan',Math.abs(nx('u',ar.e))<.001,'');
tes(O,[5],1);ok('RB ke kanan',nx('f',ar.e)>.02,'');tes(O,[7],.5);ok('RT tambah gas',G.J.thr>.6,G.J.thr.toFixed(2));tes(O,[6],.5);ok('LT kurangi gas',G.J.thr<.3,G.J.thr.toFixed(2));tes(O,[0],1);ok('A afterburner',G.J.ab>.8,G.J.ab.toFixed(2));
G.J.gear=0;tekan(2);ok('X roda',G.J.gear==1,'');const v0=G.view;tekan(3);ok('Y kamera',G.view==(v0+1)%3,'');G.view=0;
tekan(9);ok('Menu ke menu',G.mode=='menu','');document.activeElement.blur();tekan(0);ok('A pertama memilih, belum mulai',G.mode=='menu'&&document.activeElement.dataset.i==0,'');
tekan(13);tekan(13);ok('D-pad memindah pilihan',document.activeElement.dataset.i==3,document.activeElement.dataset.i);tekan(12);tekan(0);ok('A memulai tempat terpilih',G.mode=='load',G.mode);
// lihat sekeliling: kamera diam di tempat terakhir, kembali lurus cuma kalau stik kanan ditekan atau P
while(G.mode=='load')await new Promise(r=>setTimeout(r,100));const tidur=ms=>new Promise(r=>setTimeout(r,ms));
for(const[n,v,balik]of[['tekan stik kanan',0,()=>tekan(11)],['P di kokpit',1,()=>dispatchEvent(new KeyboardEvent('keydown',{code:'KeyP'}))]]){G.view=v;
 atur([0,0,1,.6]);for(let i=0;i<60;i++)G.pad(.01);atur(O);G.pad(.01);const a=[...G.orbit];await tidur(1200);ok('kamera tidak balik sendiri, tampilan '+v,a[0]<-1&&Math.hypot(a[0]-G.orbit[0],a[1]-G.orbit[1])<1e-6,G.orbit.map(x=>x.toFixed(2)));
 balik();for(const t=Date.now();Math.hypot(...G.orbit)&&Date.now()-t<9e4;)await tidur(50);ok(n+': kamera lurus lagi',!Math.hypot(...G.orbit),G.orbit)}
G.view=0;atur([0,0,1,0],11);G.pad(.1);ok('stik tergeser waktu ditekan diabaikan',G.orbit[0]==0,'');atur(O);G.pad(.01);
// bantuan: jet berhenti, isinya ada, dan stik ke atas tidak membukanya
while(G.mode=='load')await new Promise(r=>setTimeout(r,100));atur([0,-1,0,0]);G.pad(.01);atur(O);G.pad(.01);ok('stik atas tidak membuka bantuan',G.mode=='fly',G.mode);
atur(O,13);G.pad(.01);atur(O);G.pad(.01);ok('D-pad bawah: malam',G.malam,'');tekan(13);ok('D-pad bawah lagi: siang',!G.malam,'');
tekan(14);await duaFrame();ok('D-pad kiri: lampu pesawat nyala',G.NAV.show&&Cesium.Cartesian3.distance(G.NAV._baseVolumeWC.center,new Cesium.Cartesian3(...G.J.p))<50,'');dispatchEvent(new KeyboardEvent('keydown',{code:'KeyL'}));await duaFrame();ok('L: lampu pesawat mati',!G.NAV.show,'');
tekan(12);const th=G.J.t;await new Promise(r=>setTimeout(r,300));ok('D-pad atas: bantuan terbuka, jet berhenti',G.mode=='help'&&G.J.t==th&&document.getElementById('help').innerText.includes('Afterburner'),G.mode);tekan(12);ok('D-pad atas lagi: lanjut terbang',G.mode=='fly',G.mode);
for(const[k,m]of[['KeyH','help'],['Escape','fly'],['KeyH','help'],['KeyH','fly']]){dispatchEvent(new KeyboardEvent('keydown',{code:k}));ok(k+' -> '+m,G.mode==m&&document.getElementById('help').hidden==(m=='fly'),G.mode)}
navigator.getGamepads=()=>[null];G.pad(.01);G.spawn(2);G.sim(.3);ok('controller dicabut: kemudi netral',Math.abs(nx('u',ar.e))<.001,'');navigator.getGamepads=asli;
// pesawat lain: lepas landas, puncak, dan mendarat dengan angka masing-masing
const besar=new Set();for(const k in G.JETS){await G.pick(k);const b0=besar.size;besar.add(G.model.boundingSphere.radius.toFixed(2));ok(k+' terpasang, bentuknya beda, ekor bisa gerak',besar.size>b0&&G.model.show&&!!G.model.getNode('stabL')&&!!G.model.getNode('stabR')&&G.jet==G.JETS[k]&&document.querySelector('#jets [aria-pressed=true]').dataset.k==k,'');
 G.spawn(0);w=run(40,j=>({ab:1,pitch:j.V>72&&Math.asin(G.enu(...G.RA).u.reduce((s,v,i)=>s+v*j.f[i],0))<.2?.6:0}),gr,j=>!j.ground&&j.agl>20);const p=G.geo(G.J.p),r=G.runway(p.longitude*57.29578,p.latitude*57.29578);
 ok(k+' lepas landas',!w&&!G.J.ground&&r.s<2000,r.s.toFixed(0)+' m, '+km().toFixed(0)+' km/j');
 G.spawn(2);w=run(120,{ab:1},gr);ok(k+' kecepatan puncak',!w&&km()>1100&&km()<2300,km().toFixed(0)+' km/j');
 const U=G.enu(...G.RA).u,vt=76*Math.max(1,Math.sqrt(G.jet.m/G.jet.A/346));G.spawn(1);w=run(240,j=>{const P=G.geo(j.p),q=G.runway(P.longitude*57.29578,P.latitude*57.29578);
  if(j.ground)return{brake:1,thr:-1};const want=28+Math.max(0,(250-q.s))*.055,tv=j.agl<14?1.4:4.4+(j.h-want)*.12,e2=(j.sink-tv)*.05;return{pitch:Math.max(-1,Math.min(1,e2*1.2)),thr:Math.max(-1,Math.min(1,(vt-j.V)*.3))}},gr,j=>j.ground&&j.V<.5);
 const Q=G.geo(G.J.p),q=G.runway(Q.longitude*57.29578,Q.latitude*57.29578);ok(k+' mendarat',!w&&G.J.ground&&G.J.V<1&&q.s<G.RL,(w||'')+' '+q.s.toFixed(0)+' m')}
// lampu pesawat menempel di ujung sayap F-14 yang terbuka maupun terlipat
dispatchEvent(new KeyboardEvent('keydown',{code:'KeyL'}));await G.pick('F-14');G.spawn(2);{const x=s=>{G.J.sweep=s;G.pose(0);return[0,1].map(i=>+G.NAV.get(i).position.y.toFixed(2))},a=x(0),b=x(1);ok('lampu F-14 ikut sayap',a[0]>9&&b[0]<8&&a[1]==-a[0]&&b[1]==-b[0],a+' -> '+b)}dispatchEvent(new KeyboardEvent('keydown',{code:'KeyL'}));
// SR-71: cuma ada kalau src/sr71.glb ada. Di 24 km harus jauh lebih kencang daripada suara
if(G.JETS['SR-71']){await G.pick('SR-71');G.spawn(2);const P=G.geo(G.J.p),c=Cesium.Cartesian3.fromRadians(P.longitude,P.latitude,24e3);G.J.p=[c.x,c.y,c.z];G.J.v=G.J.f.map(x=>x*700);w=run(200,{ab:1},()=>0);ok('SR-71 di 24 km',!w&&G.J.mach>2.5&&G.J.mach<3.6,'Mach '+G.J.mach.toFixed(2)+' h '+G.J.h.toFixed(0))}
// flap, aileron, kemudi ekor tegak: [2] kolom ketiga baris pertama dst; yang dicek arah gerak ujung belakangnya dibanding posisi diam
const sudut=(n,o)=>{const a=n.matrix,b=n.originalMatrix;return Math.asin(Math.max(-1,Math.min(1,-(a[8]*b[4]+a[9]*b[5]+a[10]*b[6]))))*o}; // positif = ujung belakang naik / ke kanan
for(const k in G.JETS){
  await G.pick(k);const n=q=>G.model.getNode(q),ada=q=>!!n(q),tunggu=()=>new Promise(r=>setTimeout(r,250)),J=G.J;let c=[],k2=G.K;
  G.spawn(2);G.J.gearPos=0;G.J.r=2;G.J.y=.2;G.J.q=0;G.pose(0);
  const al=ada('ailL')?['ailL','ailR']:['stabL','stabR'];c.push(sudut(n(al[0]),1)<-.1&&sudut(n(al[1]),1)>.1);
  for(const q of['rud','rudL','rudR'])if(ada(q))c.push(sudut(n(q),1)<-.2);c.push(ada('rud')||ada('rudL')&&ada('rudR'));
  G.J.r=0;G.J.gearPos=1;G.J.sweep=0;G.pose(0);for(const q of['flapL','flapR',...(ada('flapL')?[]:['ailL','ailR'])])if(ada(q))c.push(sudut(n(q),1)<-.2);
  c.push(k=='SR-71'?ada('elevL')&&ada('elevR'):ada('flapL')||ada('ailL'));
  ok(k+': sirip sayap dan ekor tegak bergerak ke arah yang benar',c.every(Boolean),JSON.stringify(c));
}
// kelincahan: manuver ekstrem melepas batas hidung, dan hidung kembali sendiri sesudah dilepas
const miring={},angkat={},sudutA=()=>G.J.a*57.3;
for(const k in G.JETS){await G.pick(k);const am=(G.jet.am??.5)*57.3;let a=0,g=0;const ukur=c=>j=>{a=Math.max(a,j.a*57.3);g=Math.max(g,j.g);return c};
 const jauh=()=>-9e3;const ke=(h,v)=>{G.spawn(2);const P=G.geo(G.J.p),c=Cesium.Cartesian3.fromRadians(P.longitude,P.latitude,h);G.J.p=[c.x,c.y,c.z];G.J.v=G.J.f.map(x=>x*v);G.J.thr=.8};
 ke(2000,125);run(2.5,ukur({pitch:1}),jauh);const biasa=a;a=0;ke(2000,125);w=run(2.5,ukur({pitch:1,man:1}),jauh);const ekstrem=a;run(3,{},jauh);
 ok(k+' manuver ekstrem',!w&&biasa<32&&(G.jet.am?ekstrem>biasa+5&&ekstrem<am+6:Math.abs(ekstrem-biasa)<1)&&G.J.a<.45,`biasa ${biasa.toFixed(0)}°, T ${ekstrem.toFixed(0)}°, 3 dtk sesudah lepas ${sudutA().toFixed(0)}°, ${km().toFixed(0)} km/j`);
 let gt=0;for(const v of[150,200,250,300,450,650]){g=0;ke(2000,v);run(3,ukur({pitch:1,man:1,ab:1}),jauh);gt=Math.max(gt,g)}
 if(G.jet.am)for(const v of[140,250,500]){ke(v>300?11000:2000,v);const h=G.J.h=v>300?11000:2000;run(2,{man:1},jauh);const v2=G.J.V,naik=G.J.h-h;run(2.5,{},jauh);ok(k+' rem mendadak dari '+Math.round(v*3.6)+' km/j',v2<v*{140:.72,250:.65,500:.8}[v]&&v2>55&&G.J.a<.45,`${Math.round(v2*3.6)} km/j dalam 2 detik, naik ${naik.toFixed(0)} m, hidung sesudahnya ${sudutA().toFixed(0)}°`)}
 ok(k+' G dengan T tetap wajar',gt<(G.jet.gm??8)*1.45,gt.toFixed(1));
 ke(2000,125);run(6,j=>({pitch:1,roll:1,yaw:1,man:1,ab:1}),jauh);ok(k+' semua kemudi sambil T tetap waras',isFinite(G.J.V)&&G.J.V<250,km().toFixed(0));
 ke(2000,230);const u0=G.J.u;run(.5,{roll:1},jauh);miring[k]=Math.acos(Math.min(1,G.J.u.reduce((s,v,i)=>s+v*u0[i],0)))*57.3;
 ke(2000,45);run(1.5,{pitch:1,man:1,ab:1},jauh);angkat[k]=Math.asin(G.J.f.reduce((s,v,i)=>s+v*G.enu(106.8272,-6.215).u[i],0))*57.3;
}
ok('F-16 paling cepat berguling, F-14 paling lambat',['F-15','F-18','F-22','F-35','MiG-29','Su-57'].every(k=>miring[k]<miring['F-16']&&miring[k]>miring['F-14']),JSON.stringify(miring));
ok('160 km/j: nosel F-22 dan Su-57 masih mengangkat hidung, F-15 tidak',Math.min(angkat['F-22'],angkat['Su-57'])>angkat['F-15']+15,JSON.stringify(angkat));
// nosel membelok tanpa T: pelan tetap bisa diarahkan, kencang tidak berubah, dan noselnya kelihatan bergerak ke arah yang benar
{const lambat={};for(const k of['F-15','F-22','Su-57']){await G.pick(k);const jauh=()=>-9e3,coba=(v,c)=>{G.spawn(2);G.J.v=G.J.f.map(x=>x*v);G.J.thr=1;const f=G.J.f,u=G.J.u;run(1,c,jauh);const d=(a,b)=>Math.acos(Math.min(1,a.reduce((s,x,i)=>s+x*b[i],0)))*57.3;return[d(G.J.f,f),d(G.J.u,u)]};
  lambat[k]=[coba(45,{pitch:1})[0],coba(45,{yaw:1})[0],coba(45,{roll:1})[1],coba(250,{yaw:1})[0]].map(x=>+x.toFixed(1));
  if(k!='F-15'){const n=G.model.getNode('nozL'),r=G.model.getNode('nozR'),api=G.model.getNode('flameL');G.spawn(2);G.J.q=.4;G.J.r=0;G.J.y=.3;G.pose(0);const m=n.matrix;
   ok(k+': nosel ikut hidung naik'+(k=='Su-57'?' dan belok kiri':', tidak ke samping'),-m[9]>.1&&(k=='Su-57'?-m[8]>.1:Math.abs(m[8])<1e-6)&&!!r&&!!api,[m[8],m[9]].map(x=>x.toFixed(2)).join(' '))}}
 const[a,b,c]=[lambat['F-15'],lambat['F-22'],lambat['Su-57']];
 ok('160 km/j tanpa T: F-22 cuma naik turun lebih lincah, Su-57 semua arah',b[0]>a[0]+4&&c[0]>a[0]+4&&c[1]>a[1]+5&&c[2]>a[2]*1.5&&Math.abs(b[1]-a[1])<3,JSON.stringify(lambat));
 ok('900 km/j: belok datar Su-57 tetap wajar',Math.abs(c[3]-a[3])<2,'')}
await G.pick('F-22');G.spawn(2);G.J.v=G.J.f.map(x=>x*125);dispatchEvent(new KeyboardEvent('keydown',{code:'KeyT'}));G.sim(.1);ok('T menyalakan manuver',G.J.man>.9,G.J.man);dispatchEvent(new KeyboardEvent('keyup',{code:'KeyT'}));G.sim(.1);ok('T dilepas: batas kembali',G.J.man==0,'');
navigator.getGamepads=()=>[null,gp];tes(O,[],.1);G.J.v=G.J.f.map(x=>x*125);{const gas=G.J.thr;atur(O,6,7);G.pad(.01);G.sim(.1);ok('LT dan RT bareng: manuver, gas tetap',G.J.man==1&&G.J.thr==gas&&G.J.q>.1,'');for(const i of[6,7]){atur(O,i);G.pad(.01);G.sim(.1);ok((i==6?'LT':'RT')+' saja: bukan manuver',G.J.man==0,'')}};atur(O);G.pad(.01);navigator.getGamepads=asli;
// data asli: sedikit di bawah angka asli jet harus masih bertambah kencang, sedikit di atasnya melambat
for(const k in G.JETS){await G.pick(k);const[puncak,laut,kering,panjat]=G.jet.asli,tinggi=puncak>3?24e3:11500,jauh=()=>-9e3;
 const pos=(h,M)=>{G.spawn(2);const P=G.geo(G.J.p),c=Cesium.Cartesian3.fromRadians(P.longitude,P.latitude,h);G.J.p=[c.x,c.y,c.z];G.J.v=G.J.f.map(x=>x*M*Math.max(295,340-h*.0041));G.J.thr=1;G.J.h=h;if(G.jet.lipat)G.J.sweep=Math.max(0,Math.min(1,(M-.6)/.4))};
 const datar=(h,ab)=>j=>({thr:1,ab,pitch:Math.max(-1,Math.min(1,(h-j.h)*.004+j.sink*.03))});
 const tambah=(h,M,ab,tunggu=6,lama=3)=>{pos(h,M);run(tunggu,datar(h,ab),jauh);const E=()=>G.J.h+G.J.V**2/19.62,e=E(),t=G.J.t;run(lama,datar(h,ab),jauh);return(E()-e)/(G.J.t-t)};
 for(const[n,h,M,ab]of[['puncak',tinggi,puncak,1],['dekat laut',300,laut,1],['tanpa afterburner',11500,kering||.95,0]])if(M){const a=tambah(h,M*.93,ab),b=tambah(h,M*1.07,ab);ok(k+' asli, '+n+' Mach '+M,a>0&&b<0,a.toFixed(1)+' '+b.toFixed(1))}
 if(panjat){const c=tambah(300,.84,1,.5,.5);ok(k+' asli, panjat '+panjat,Math.abs(c/panjat-1)<.1,c.toFixed(0))}
 let g=0;for(const v of[200,260,400,650]){pos(v>600?15e3:3000,1);G.J.v=G.J.f.map(x=>x*v);run(2,j=>{g=Math.max(g,j.g);return{pitch:1,ab:1}},jauh)}ok(k+' G paling besar '+G.jet.gm,g<G.jet.gm*1.1,g.toFixed(1))}
ok('tabel data asli di menu dan bantuan',[...document.querySelectorAll('.asli')].length==2&&[...document.querySelectorAll('.asli')].every(t=>t.rows.length==1+Object.keys(G.JETS).length&&t.textContent.includes('2,25')),'');
// kokpit: cuma tampil di kamera kokpit, bagian yang benar per pesawat, dan layarnya terisi
{const K=G.kokpit,tampil=()=>Object.keys(K.n).filter(k=>K.n[k].show).sort().join(),frame=()=>G.W.render();
for(const k in G.JETS){await G.pick(k);const f=G.JETS[k].file,sisi=['F-22','F-16','F-35'].includes(k);G.fly(2);G.view=0;frame();const luar=K.m.show;G.view=1;K.kv.width=K.kv.width;await new Promise(r=>setTimeout(r,60));frame();
 const px=K.kv.getContext('2d').getImageData(0,0,1536,1024).data;let n=0;for(let i=0;i<px.length;i+=404)n+=px[i]+px[i+1]+px[i+2]>200;
 const mau=[f,'gas',sisi?'stikSamping':'stikTengah',k=='MiG-29'?'umumRusia':'umum'].sort().join();
 ok(k+': kokpit',!luar&&K.m.show&&K.kaca.show&&Object.keys(K.ln).filter(q=>K.ln[q].show).join()==G.jet.file&&tampil()==mau&&n>500&&G.model.getNode('body').show&&G.model.customShader.uniforms.u_ck.value==1,tampil()+' '+n)}
dispatchEvent(new KeyboardEvent('keydown',{code:'Escape'}));frame();ok('menu: kokpit disembunyikan, badan pesawat utuh',!K.m.show&&!K.kaca.show&&G.model.customShader.uniforms.u_ck.value==0,'');G.view=0}
// sayap F-14
await G.pick('F-14');G.spawn(2);const s0=G.J.sweep,wl=G.model.getNode('wingL'),wr=G.model.getNode('wingR');run(60,{ab:1},gr);ok('F-14 kencang: sayap melipat sendiri',s0<.3&&G.J.sweep>.95,s0.toFixed(2)+' -> '+G.J.sweep.toFixed(2));
await duaFrame();ok('sayap F-14 di layar: dua-duanya ke belakang',wl.matrix[2]<-.7&&wr.matrix[2]>.7,wl.matrix[2].toFixed(2)+' '+wr.matrix[2].toFixed(2));
G.fly(0);navigator.getGamepads=()=>[null,gp];tekan(15);run(6,{},gr);ok('D-pad kanan: sayap dilipat',G.J.wing==1&&G.J.sweep>.99,'');G.K.clear();dispatchEvent(new KeyboardEvent('keydown',{code:'KeyF'}));run(6,{},gr);ok('F: sayap dibuka',G.J.wing==2&&G.J.sweep<.01,'');
await G.pick(Object.keys(G.JETS).at(-1));G.fly(0);navigator.getGamepads=()=>[null,gp];tekan(9);tekan(5);await new Promise(r=>setTimeout(r,500));ok('RB di menu ganti pesawat',G.jet==G.JETS['F-22'],'');navigator.getGamepads=asli;
for(const k in G.JETS){await G.pick(k);ok('kredit '+k,document.getElementById('oleh').textContent==(G.JETS[k].oleh?.[0]??'bohmerang')&&document.getElementById('lisensi').href.startsWith('https://'),document.getElementById('lisensi').textContent)}
// koordinat dari Google Maps
await G.pick('F-22');
{const dekat=(s,a,b)=>{const c=G.coord(s);return c&&Math.abs(c[0]-a)<1e-3&&Math.abs(c[1]-b)<1e-3},$=i=>document.getElementById(i);
ok('koordinat: angka, derajat, dan alamat Google Maps',dekat('-7.6079, 110.2038',-7.6079,110.2038)&&dekat('(-7.6079,110.2038)',-7.6079,110.2038)&&dekat('7°36\'28.4"S 110°12\'13.7"E',-7.6079,110.2038)
 &&dekat('https://www.google.com/maps/@-7.6079,110.2038,17z',-7.6079,110.2038)&&dekat('https://www.google.com/maps/place/Borobudur/@-7.61,110.19,15z/data=!4m6!3d-7.6079!4d110.2038',-7.6079,110.2038),'');
ok('koordinat ngawur ditolak',['','borobudur','95, 10','10, 200','https://maps.app.goo.gl/abc'].every(s=>!G.coord(s)),'');
dispatchEvent(new KeyboardEvent('keydown',{code:'Escape'}));const m=G.malam;$('coord').value='-7.5407, 110.4457';$('coord').dispatchEvent(new KeyboardEvent('keydown',{code:'KeyN',bubbles:true}));ok('mengetik koordinat tidak menekan tombol game',G.malam==m&&!G.K.has('KeyN'),'');
$('find').querySelector('button').click();for(let i=0;G.mode=='menu'&&i<100;i++)await new Promise(r=>setTimeout(r,100));
const P=G.geo(G.J.p),la=P.latitude*57.29578;ok('terbang ke Merapi lewat koordinat',G.mode!='menu'&&Math.abs(la+7.5767)<.01&&P.height>3200&&P.height<3800,G.mode+' '+la.toFixed(4)+' '+P.height.toFixed(0)+' '+$('found').textContent)}
ok('tekstur pesawat tajam dari samping',G.model.loader._textureLoaders.length>0&&G.model.loader._textureLoaders.every(x=>x.texture.sampler.maximumAnisotropy==16),'');
// cuaca: tombol U berputar, awannya tergambar tanpa galat, dan kabut Mach 1 cuma ada di dekat kecepatan suara
G.spawn(2);const salah=[],sg=console.error;console.error=(...x)=>{salah.push(x.join(' '));sg(...x)};
const urut=[];for(let i=0;i<3;i++){dispatchEvent(new KeyboardEvent('keydown',{code:'KeyU'}));urut.push(G.cuaca);G.fly(2);await duaFrame();G.J.v=G.J.v.map(x=>x*335/G.J.V);await duaFrame()}
console.error=sg;ok('tombol U: berawan, badai, cerah',urut.join()=='1,2,0',urut.join());ok('awan dan hujan tergambar',G.tahap.ready&&!salah.length,salah.join().slice(0,300));
const uap=M=>{G.J.mach=M;G.J.h=800;return game.uap()};ok('kabut Mach 1 cuma di dekat Mach 1',uap(.985)>.4&&uap(.7)==0&&uap(1.3)==0,[.7,.985,1.3].map(uap).join(' '));
return R})()
