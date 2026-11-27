// بيسجّل مشهد فريم بفريم ويبعته لـ ffmpeg. node rec.js cfg.json out.mp4
const {chromium}=require('playwright');const fs=require('fs');const {spawn}=require('child_process');
const cfg=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));const out=process.argv[3];const fps=cfg.fps||30;
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:cfg.W,height:cfg.H}});
await p.goto('file://'+__dirname+'/page.html');await p.evaluate(c=>window.setup(c),cfg);await p.evaluate(()=>document.fonts.ready);
if(cfg.still!==undefined){await p.evaluate(t=>window.frame(t),cfg.still);await p.evaluate(()=>{document.getElementById('cut').style.opacity=0;});await p.screenshot({path:out,type:'png'});await b.close();return;}
const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate',String(fps),'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-r',String(fps),out],{stdio:['pipe','inherit','inherit']});
const n=Math.round(cfg.dur*fps);for(let i=0;i<n;i++){await p.evaluate(t=>window.frame(t),i/fps);const buf=await p.screenshot({type:'jpeg',quality:88});if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r));}
ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();})();
