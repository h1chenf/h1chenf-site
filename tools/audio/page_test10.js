// 水边：多出来的那个地方点得动，雨小一点、水面的声音起来；“一直响着的”里那一条先放空地上的雨、再走到水边，放完回原处；窄屏不横着冒出去。page_test10.js 网页文件夹
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');
(async()=>{const root=process.argv[2]||'/home/user/sfx-page';const TY={'.mp3':'audio/mpeg','.mp4':'video/mp4','.jpg':'image/jpeg','.html':'text/html'};
const srv=http.createServer((q,r)=>{const f=path.join(root,decodeURI(q.url.split('?')[0]==='/'?'/index.html':q.url));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'content-type':TY[path.extname(f)]||'application/octet-stream'});r.end(d)})}).listen(0);await new Promise(q=>srv.on('listening',q));
const b=await chromium.launch({args:['--autoplay-policy=document-user-activation-required']});const bad=[];const ok=(c,w,g)=>{console.log((c?'过 ':'没过 ')+w+(g===undefined?'':'　'+JSON.stringify(g)));if(!c)bad.push(w)};
await Promise.all([[1360,900],[390,844]].map(async([w,h])=>{const p=await b.newPage({viewport:{width:w,height:h}});const err=[];p.on('pageerror',e=>err.push(String(e)));p.on('console',m=>m.type()==='error'&&err.push(m.text()));
await p.goto('http://localhost:'+srv.address().port);await p.waitForFunction(()=>/^点“/.test(document.getElementById('now').textContent),null,{timeout:30000});
const chip=p.locator('button',{hasText:'水边'}).first();await chip.scrollIntoViewIfNeeded();await chip.click();await p.waitForTimeout(2600);
const G=()=>p.evaluate(()=>({g:+zcAudio.rainG.gain.value.toFixed(3),now:document.getElementById('now').textContent,beds:Object.keys(zcAudio.buf).filter(k=>k.startsWith('bed'))}));
let x=await G();ok(Math.abs(x.g-10**(-3.5/20))<.01&&/水边/.test(x.now)&&x.beds.includes('bed_water'),w+' 宽：站到水边，雨小三分半，水面的声音在放',x);await p.screenshot({path:`/tmp/sfx/scratch/water/p10_${w}_a.png`});
await p.click('#stop');const row=p.locator('[data-f=water]');await row.scrollIntoViewIfNeeded();await row.click();await p.waitForTimeout(1800);x=await G();ok(Math.abs(x.g-1)<.02,w+' 宽：先放空地上的雨',x);await p.waitForTimeout(3200);x=await G();ok(Math.abs(x.g-10**(-3.5/20))<.02,w+' 宽：再走到水边',x);await p.screenshot({path:`/tmp/sfx/scratch/water/p10_${w}_b.png`});
await p.waitForTimeout(11500);x=await G();ok(/^点“|水边/.test(x.now),w+' 宽：放完了',x);const wide=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth);ok(wide<=0,w+' 宽：不横着冒出去',wide);ok(!err.length,w+' 宽：没报错',err.slice(0,4));await p.close()}));
console.log(bad.length?'没过 '+bad.length:'全过');await b.close();srv.close()})();
