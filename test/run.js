const r=require('child_process').spawnSync(require('electron'),['build','--uji',...process.argv.slice(2)],{stdio:'inherit',env:{...process.env,UJI_FILE:require('path').join(__dirname,'uji.js')}});
process.exit(r.status??1);
