const{app,BrowserWindow,Menu,shell,protocol}=require('electron'),fs=require('fs');
app.commandLine.appendSwitch('force_high_performance_gpu'); // laptop dua GPU: pakai yang kencang
Menu.setApplicationMenu(null);
protocol.registerSchemesAsPrivileged([{scheme:'medan',privileges:{supportFetchAPI:true,corsEnabled:true}}]);
app.whenReady().then(()=>{
  // medan Jawa yang ikut disimpan; 204 = tidak ada di sini, game mengambilnya dari internet
  protocol.handle('medan',async({url})=>{
    const k=new URL(url).pathname,h={'access-control-allow-origin':'*'},t=/^\/foto\/(\d+)\/(\d+)\/(\d+)$/.exec(k);
    const b=t?await foto(+t[1],+t[2],+t[3]).catch(()=>null):/^(\/\d+){3}\.png$/.test(k)&&await fs.promises.readFile(__dirname+'/medan'+k).catch(()=>null);
    return new Response(b||null,{status:b?200:204,headers:h});
  });
  const cek=process.argv.includes('--uji'); // uji: tanpa jendela dan tanpa suara, jangan mengganggu yang punya PC
  const w=new BrowserWindow({show:!cek,webPreferences:cek?{offscreen:true,backgroundThrottling:false}:{},width:1280,height:800,backgroundColor:'#0b1216',title:'Raptor 1:1',icon:__dirname+'/icon.png'});
  if(cek)w.webContents.setAudioMuted(true);else w.maximize();
  w.loadFile('index.html');
  w.webContents.setWindowOpenHandler(({url})=>{if(url.startsWith('https://'))shell.openExternal(url);return{action:'deny'}});
  w.webContents.on('will-navigate',e=>e.preventDefault());
  w.webContents.on('before-input-event',(e,i)=>{if(i.type=='keyDown'&&i.key=='F11')w.setFullScreen(!w.isFullScreen())});
  if(cek)uji(w);
});
// Satu berkas foto/x_y.bin = satu ubin tingkat 10 beserta anaknya sampai tingkat 14: 341 panjang (uint32), lalu isi WebP berurutan
async function foto(z,x,y){
  const s=z-10,n=2**s,f=await fs.promises.open(`${__dirname}/foto/${x>>s}_${y>>s}.bin`);
  try{
    const h=Buffer.alloc(1364),i=(4**s-1)/3+y%n*n+x%n;await f.read(h,0,1364,0);
    let at=1364;for(let k=0;k<i;k++)at+=h.readUInt32LE(k*4);
    const b=Buffer.alloc(h.readUInt32LE(i*4));await f.read(b,0,b.length,at);return b.length?b:null;
  }finally{await f.close()}
}
app.on('window-all-closed',()=>app.quit());

async function uji(w){ // npm test
  const run=js=>w.webContents.executeJavaScript(js);
  try{
    await new Promise(r=>w.webContents.once('did-finish-load',r));
    for(let i=0;!await run('!!window.game?.ready');i++){if(i>120)throw Error('game tidak siap: '+await run("document.getElementById('load').textContent"));await new Promise(r=>setTimeout(r,500))}
    const h=await run(fs.readFileSync(process.env.UJI_FILE,'utf8'));
    console.log(h.join('\n'));app.exit(h.length&&h.every(x=>x.startsWith('ok'))?0:1);
  }catch(e){console.error(e);app.exit(1)}
}
