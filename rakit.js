// src/ -> build/ (aplikasi Electron) dan Raptor.html (satu file untuk browser)
const fs=require('fs'),path=require('path');
const V=require('./package.json').dependencies.cesium,CDN=`https://cdn.jsdelivr.net/npm/cesium@${V}/Build/Cesium/`;
const src=fs.readFileSync('src/game.html','utf8'),tag='<script>window.CESIUM_BASE_URL';
if(src.split(CDN).length!=4||src.split(tag).length!=2)throw Error('src/game.html: alamat Cesium '+V+' atau tag CESIUM_BASE_URL tidak cocok');
const html=src.replace(tag,()=>`<script type="text/plain" id="jet">${fs.readFileSync('src/jet.glb','base64')}</script>\n${tag}`);
fs.writeFileSync('Raptor.html',html);
fs.mkdirSync('build/cesium',{recursive:true});
fs.writeFileSync('build/index.html',html.replaceAll(CDN,'cesium/'));
for(const f of['main.js','icon.png'])fs.copyFileSync('src/'+f,'build/'+f);
fs.writeFileSync('build/package.json',JSON.stringify({name:'raptor',productName:'Raptor',version:require('./package.json').version,main:'main.js'}));
for(const d of['medan','foto']){fs.rmSync('build/'+d,{recursive:true,force:true});fs.cpSync('src/'+d,'build/'+d,{recursive:true})}
const ce=path.join('node_modules','cesium');
for(const f of['Cesium.js','Assets','ThirdParty','Widgets'])fs.cpSync(path.join(ce,'Build','Cesium',f),'build/cesium/'+f,{recursive:true});
fs.copyFileSync(path.join(ce,'LICENSE.md'),'build/cesium/LICENSE.md');
