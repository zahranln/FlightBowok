// src/ -> build/ (aplikasi Electron) dan FlightBowok.html (satu file untuk browser)
const fs=require('fs'),path=require('path');
const V=require('./package.json').dependencies.cesium,CDN=`https://cdn.jsdelivr.net/npm/cesium@${V}/Build/Cesium/`;
const src=fs.readFileSync('src/game.html','utf8'),tag='<script>window.CESIUM_BASE_URL';
if(src.split(CDN).length!=4||src.split(tag).length!=2)throw Error('src/game.html: alamat Cesium '+V+' atau tag CESIUM_BASE_URL tidak cocok');
// model ditanam di FlightBowok.html; di aplikasi tagnya kosong dan filenya dibaca lewat medan://, supaya game cepat terbuka
const GLB=fs.readdirSync('src').filter(f=>f.endsWith('.glb')),html=isi=>src.replace(tag,()=>GLB.map(f=>`<script type="text/plain" id="${f.slice(0,-4)}">${isi(f)}</script>\n`).join('')+tag);
// sr71.glb tidak boleh disebar (lisensi Sketchfab Standard), jadi tidak ikut ditanam di FlightBowok.html
fs.writeFileSync('FlightBowok.html',html(f=>fs.readFileSync('src/'+f,'base64')).replace(/<script type="text\/plain" id="sr71">[^<]*<\/script>\n/,''));
fs.mkdirSync('build/cesium',{recursive:true});
fs.writeFileSync('build/index.html',html(()=>'').replaceAll(CDN,'cesium/'));
for(const f of fs.readdirSync('build'))if(f.endsWith('.glb'))fs.rmSync('build/'+f);
for(const f of['main.js','icon.png',...GLB])fs.copyFileSync('src/'+f,'build/'+f);
fs.writeFileSync('build/package.json',JSON.stringify({name:'flightbowok',productName:'FlightBowok',version:require('./package.json').version,main:'main.js'}));
fs.rmSync('build/medan',{recursive:true,force:true});fs.cpSync('src/medan','build/medan',{recursive:true});
const ce=path.join('node_modules','cesium');
for(const f of['Cesium.js','Assets','ThirdParty','Widgets'])fs.cpSync(path.join(ce,'Build','Cesium',f),'build/cesium/'+f,{recursive:true});
fs.copyFileSync(path.join(ce,'LICENSE.md'),'build/cesium/LICENSE.md');
