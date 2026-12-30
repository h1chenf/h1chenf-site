// 把页面真正放出来的声音录下来看：一秒一秒的最高峰，过没过线
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');
(async()=>{const root='/home/user/sfx-page';const srv=http.createServer((q,r)=>{const f=path.join(root,decodeURI(q.url.split('?')[0]==='/'?'/index.html':q.url));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'content-type':f.endsWith('.mp3')?'audio/mpeg':'text/html'});r.end(d)})}).listen(0);
const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});const p=await b.newPage({viewport:{width:1360,height:900}});
await p.goto('http://localhost:'+srv.address().port);await p.waitForFunction(()=>/点“打一段”/.test(document.getElementById('now').textContent),{timeout:20000});
await p.evaluate(()=>{const C=window.AudioContext;window.__pk=[];window.AudioContext=function(o){const c=new C(o);window.__c=c;return c};});
const sel=process.argv[2]||'#tour',ms=+(process.argv[3]||20000);
await p.click(sel);await p.evaluate(()=>{const z=zcAudio,sp=z.ctx.createScriptProcessor(4096,2,2);z.master.connect(sp);sp.connect(z.ctx.destination);window.__T=[];window.__R=[];sp.onaudioprocess=e=>{const a=e.inputBuffer.getChannelData(0),b=e.inputBuffer.getChannelData(1);let m=0;for(let i=0;i<a.length;i++)m=Math.max(m,Math.abs(a[i]),Math.abs(b[i]));__T.push([+e.playbackTime.toFixed(2),+(20*Math.log10(m+1e-9)).toFixed(1),+0,Math.round(z.rainF.frequency.value)])}});
await p.waitForTimeout(ms);const T=await p.evaluate(()=>__T);const hot=T.filter(x=>x[1]>-1||x[2]<-.5);console.log(sel,'块数',T.length,'最高峰',Math.max(...T.map(x=>x[1])),'过线的',JSON.stringify(hot.slice(0,20)));console.log('每半秒最高峰',T.filter((_,i)=>i%6===0).map(x=>x[1]).join(' '));await b.close();srv.close()})();
