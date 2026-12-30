const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const root='/home/user/sfx-page';
const s=http.createServer((q,r)=>{const f=path.join(root,decodeURIComponent(q.url.split('?')[0]==='/'?'/index.html':q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'content-type':f.endsWith('.html')?'text/html; charset=utf-8':'audio/mpeg'});r.end(d)})}).listen(0,async()=>{
 const b=await chromium.launch();const u='http://127.0.0.1:'+s.address().port+'/';
 const p=await b.newPage({viewport:{width:1100,height:800}});await p.goto(u);await p.waitForTimeout(2500);await p.screenshot({path:'/tmp/sfx/out/pg_desk.png',fullPage:true});
 const m=await b.newPage({viewport:{width:390,height:844}});await m.goto(u);await m.waitForTimeout(2500);await m.screenshot({path:'/tmp/sfx/out/pg_phone.png',fullPage:true});
 console.log(await p.evaluate(()=>[document.documentElement.scrollHeight,document.documentElement.scrollWidth]),await m.evaluate(()=>[document.documentElement.scrollHeight,document.documentElement.scrollWidth]));
 await b.close();s.close()});
