const{app,BrowserWindow,Menu,shell,protocol}=require('electron'),fs=require('fs');
app.commandLine.appendSwitch('force_high_performance_gpu'); // laptop dua GPU: pakai yang kencang
Menu.setApplicationMenu(null);
protocol.registerSchemesAsPrivileged([{scheme:'medan',privileges:{supportFetchAPI:true,corsEnabled:true}}]);
app.whenReady().then(()=>{
  // medan Jawa yang ikut disimpan; 204 = tidak ada di sini, game mengambilnya dari internet
  protocol.handle('medan',async({url})=>{
    const k=new URL(url).pathname,h={'access-control-allow-origin':'*'},b=/^(\/\d+){3}\.png$/.test(k)&&await fs.promises.readFile(__dirname+'/medan'+k).catch(()=>null);
    return new Response(b||null,{status:b?200:204,headers:h});
  });
  const w=new BrowserWindow({width:1280,height:800,backgroundColor:'#0b1216',title:'Raptor 1:1',icon:__dirname+'/icon.png'});
  w.maximize();w.loadFile('index.html');
  w.webContents.setWindowOpenHandler(({url})=>{if(url.startsWith('https://'))shell.openExternal(url);return{action:'deny'}});
  w.webContents.on('will-navigate',e=>e.preventDefault());
  w.webContents.on('before-input-event',(e,i)=>{if(i.type=='keyDown'&&i.key=='F11')w.setFullScreen(!w.isFullScreen())});
  if(process.argv.includes('--uji'))uji(w);
});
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
