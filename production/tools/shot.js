// HTML ← PNG/PDF بـ Chromium. الاستخدام: node shot.js jobs.json
const {chromium}=require('playwright');const fs=require('fs');
const jobs=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
(async()=>{const b=await chromium.launch();const p=await b.newPage();
for(const j of jobs){await p.setViewportSize({width:j.w||1240,height:j.h||1754});
await p.goto('file://'+j.html);await p.evaluate(()=>document.fonts.ready);
if(j.pdf){await p.pdf({path:j.out,format:'A4',printBackground:true,margin:{top:'18mm',bottom:'18mm',left:'16mm',right:'16mm'}});}
else{await p.screenshot({path:j.out});}}
await b.close();})();
