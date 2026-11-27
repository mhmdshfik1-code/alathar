const {chromium}=require('playwright');const jobs=require('./jobs.json');
(async()=>{const b=await chromium.launch();for(const [n,w,h] of jobs){const p=await b.newPage({viewport:{width:w,height:h}});await p.goto('file://'+__dirname+'/html/'+n+'.html');await p.waitForTimeout(300);await p.screenshot({path:'/mnt/project-files/identity/brand/'+n+'.png'});await p.close();}await b.close();})();
