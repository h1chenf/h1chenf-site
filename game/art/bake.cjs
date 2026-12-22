// 烛城 | Procedural pixel layers. Run "node art/bake.cjs" to rebuild, no npm modules.
// All painting is in 640-wide camera pixels. Positive Y points down.
const fs=require('node:fs'), zlib=require('node:zlib'), path=require('node:path');
const {sin,cos,floor:F,round:R,abs:A,min,max,pow,exp,sqrt}=Math;
const clamp=(n,a=0,b=1)=>min(b,max(a,n)), mix=(a,b,t)=>a+(b-a)*t;
let seed=15921;
const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
const ri=(a,b)=>F(a+rnd()*(b-a+1));
function hash(x,y){let k=Math.imul(x,374761393)+Math.imul(y,668265263);k=Math.imul(k^(k>>>13),1274126177);return ((k^(k>>>16))>>>0)/4294967296;}
const smooth=t=>t*t*(3-2*t);
function n(x,y){let a=F(x),b=F(y),u=smooth(x-a),v=smooth(y-b);return mix(mix(hash(a,b),hash(a+1,b),u),mix(hash(a,b+1),hash(a+1,b+1),u),v)}
function fb(x,y){return n(x,y)*.49+n(x*2.2+11,y*2.2)*.25+n(x*4.8,y*4.8+9)*.14+n(x*11,y*11)*.08+n(x*24,y*24)*.04}
let W,H,data;
function init(w,h){W=w;H=h;data=Buffer.alloc((4*w+1)*h)}
const hex=h=>[h>>16,h>>8&255,h&255], tint=(a,b,t)=>a.map((v,i)=>mix(v,b[i],t)), shade=(a,s)=>a.map(v=>v+s);
// mute: run a drawing call for its random numbers only (12-16: things taken out of the scene keep the
// stream of everything after them unchanged).
let mute=false;
function px(x,y,c,o=255){
 if(mute)return;
 x=R(x);y=R(y); if(x<0||x>=W||y<0||y>=H)return;
 let i=y*(W*4+1)+1+x*4;
 data[i]=clamp(R(c[0]),0,255);data[i+1]=clamp(R(c[1]),0,255);data[i+2]=clamp(R(c[2]),0,255);data[i+3]=clamp(R(o),0,255)
}
function rect(x,y,w,h,c,o){for(let a=0;a<w;a++)for(let b=0;b<h;b++)px(x+a,y+b,c,o)}
function line(x,y,u,v,c,o){let l=max(1,A(R(x)-R(u)),A(R(y)-R(v)));for(let i=0;i<=l;i++)px(mix(x,u,i/l),mix(y,v,i/l),c,o)}
function poly(p,c,o){
 let yy=p.map(q=>q[1]);
 for(let y=F(min(...yy));y<=max(...yy);y++){
  let cuts=[];
  for(let i=0;i<p.length;i++){
   let [u,v]=p[i],[x1,y1]=p[(i+1)%p.length];
   if((v>y)!=(y1>y))cuts.push(R(mix(u,x1,(y-v)/(y1-v))))
  }
  cuts.sort((a,b)=>a-b);for(let i=0;i<cuts.length;i+=2)line(cuts[i],y,cuts[i+1],y,c,o);
 }
}
function ellipse(x,y,w,h,c,o){for(let i=-h;i<=h;i++){let l=R(w*sqrt(1-i*i/h/h));line(x-l,y+i,x+l,y+i,c,o)}}
function u32(a){let b=Buffer.alloc(4);b.writeUInt32BE(a>>>0);return b}
function chunk(id,b){let d=Buffer.concat([Buffer.from(id),b]);let c=-1;for(let v of d){c^=v;for(let i=0;i<8;i++)c=(c>>>1)^((c&1)?0xedb88320:0)}return Buffer.concat([u32(b.length),d,u32(~c)])}
function save(name){
 let h=Buffer.concat([u32(W),u32(H),Buffer.from([8,6,0,0,0])]);
 fs.writeFileSync(path.join(__dirname,name+'.png'),Buffer.concat([Buffer.from('89504e470d0a1a0a','hex'),chunk("IHDR",h),chunk("IDAT",zlib.deflateSync(data,{level:9})),chunk("IEND",Buffer.alloc(0))]));
}
const mist=hex(0x88939b), slate=hex(0x50545b), ink=hex(0x22252b), warm=hex(0xfabe61);
init(800,360);
for(let x=0;x<W;x++)for(let y=0;y<H;y++){
 let v=fb(x/155+12,y/81+19),g=fb(x/110+49,(y+x*.09)/36+4);
 let light=exp(-(((x-536)/208)**2+((y-100)/110)**2));
 let strata=clamp((v-.52)*3.3+.47+light*.52+y/205);
 let z=clamp(.06+.37*strata+.36*light+.28*y/145+.72*(g-.53)-.46*(1-strata)+.1*(n(x/5,y/80)-.5),0,1);
 z=clamp(z+.19*(fb((x+y*.51)/69,32)-.43));
 px(x,y,tint(hex(0x515868),hex(0x8b9399),R(z*14)/14))
}
save('cloudlight');
init(1000,256);
for(let x=0;x<W;x++)for(let y=0;y<H;y++){
 const v=fb(x/166+71,y/30+8),k=fb(x/51+9,y/14+12);
 const mask=1-A(y-129+34*(v-.48)+14*(k-.48))/21;
 let alpha=clamp((mask+.8*(v-.61)+.5*(k-.55))*1.1)*.76;
 if(alpha>.05)px(x,y,[153,155,159],R(alpha*14)*16);
}
save('veil');
function fir(x,y,h,c){line(x,y,x,y-h,c);for(let i=1;i<h;i++){let w=R(i*(.05+rnd()*.14));line(x-w,y-h+i+1,x+w,y-h+i,c)}}
function hamlet(x,y,s=1){
 const dark=hex(0x41464d),face=hex(0x656973);
 for(let j=0;j<8;j++){
 let u=R(x+ri(-23,23)*s),v=y+ri(-2,4),k=R(ri(3,7)*s);
 rect(u-k+1,v,k*2-1,5*s,face);
 poly([[u-k-2,v],[u-k+2,v-3*s],[u+k-2,v-3*s],[u+k+2,v],[u+k,v+1],[u-k,v+1]],dark);
 rect(u-k+1,v+1,2,5*s,dark);
 if(rnd()<.45)px(u+1,v+2,hex(0xb6a083));
 }
}
function hills(id,w,profile,base,rough,trees,terraces){
 init(w,360);
 let heights=[],a=1;
 for(let x=0;x<w;x++){
  while(profile[a][0]<x)a++;
  let [x0,h0]=profile[a-1],[x1,h1]=profile[a];
  let t=(x-x0)/(x1-x0);
  let top=mix(h0,h1,mix(t,smooth(t),.46))+rough*(fb(x/48,20+id)-.5)+rough*.35*(n(x/4,id)-.5);
  heights.push(R(top));
  const b=hex(base);
  let tree=rnd()<.52?ri(2,trees):0;
  let trunkTone=tree?ri(-5,4):0;
  let fv=fb(x/96+23*id,(top+x*.16)/26),fu=fb(x/62,top/9);
  let air=(y,d)=>clamp((id==1?.40:(id==2?.15:.09))+(id<4?(y-150-id*15)/99:d/100)+.82*(fv-.5)+.15*(fu-.5),id==1?.31:.04,.88);
  if(tree)fir(x,top+2,tree,tint(shade(b,trunkTone),mist,air(top,0)));
  for(let y=R(top);y<H;y++){
   let d=y-top, v=fb(x/29+id*11,(y+x*.24)/74),a1=fb(x/96+23*id,(y+x*.16)/26);
   let fog=clamp(air(y,d)+.97*(a1-fv)+.17*(fb(x/62,y/9)-fu),id==1?.29:.04,.90);
   let rock=R(3*(v-.5)+.7*(n(x/3,y/26)-.5))*4;
   let c=shade(b,rock+R((a1-.5)*4)*3);
   if(terraces){
     let ledge=(y-3*sin(x/48+id)-.12*x+10*n(x/85,y/83))%8;
     if(ledge>=0&&ledge<1.4&&d>6&&v>.34)c=shade(c,8+5*R(v));
     if(ledge>=2&&ledge<3&&d>5)c=shade(c,-5);
   }
   px(x,y,tint(c,mist,R(fog*17)/17))
  }
 }
 if(terraces)for(let x of (id==4?[117,334,392,676,857,939]:[213,278,535,692,721,1041,1104]))hamlet(x,heights[x]+2,id==4?.74:1);
 save('karst'+id)
}
// Hand-placed negative space behind the eye of the needle and the exit view.
hills(1,760,[[0,125],[33,98],[47,103],[65,131],[80,108],[89,112],[103,157],[138,175],[152,137],[170,110],[182,112],[197,142],[213,130],[228,165],[247,158],[254,123],[267,98],[281,96],[285,112],[298,151],[326,163],[338,119],[348,121],[357,145],[383,137],[399,176],[423,172],[433,146],[445,143],[464,168],[487,151],[497,155],[520,165],[544,170],[565,135],[581,140],[589,162],[601,123],[611,109],[626,103],[652,152],[710,70],[760,88]],0x555962,19,3,false);
hills(2,830,[[0,112],[62,100],[94,154],[127,171],[151,193],[192,172],[212,133],[235,126],[253,160],[272,158],[304,195],[332,196],[357,175],[377,181],[399,153],[417,174],[438,175],[470,202],[515,208],[547,189],[587,201],[623,172],[645,163],[658,143],[666,144],[678,124],[702,135],[720,170],[742,151],[777,100],[830,140]],0x4b5159,22,6,false);
hills(3,920,[[0,130],[54,149],[100,172],[162,184],[192,203],[271,167],[308,174],[340,202],[360,191],[422,217],[476,222],[543,222],[568,180],[587,188],[622,213],[659,230],[711,213],[743,196],[775,198],[850,155],[920,103]],0x454a51,17,8,false);
hills(4,1020,[[0,219],[92,192],[177,207],[222,216],[297,191],[368,217],[432,231],[504,222],[598,243],[659,238],[731,249],[809,231],[848,207],[922,236],[1020,166]],0x494e55,11,5,true);
hills(5,1190,[[0,184],[109,202],[201,229],[257,222],[352,254],[460,262],[545,223],[642,246],[704,254],[802,282],[884,293],[945,283],[1013,231],[1066,209],[1180,185],[1190,188]],0x42484e,12,9,true);


// Walkable slate. R: value, G: puddle coverage, B: broken specular, A: cutout.
// 12-16: the cliff road now steps down at 3330 to the cliff-foot street (y=330), see blender/diaojiao/descent.py.
// STAIRS: [x0, span, fall (positive = going up to the right), step count]. Same profile as the collision in level.gd.
const STAIRS=[[1236,80,46,10],[2138,50,34,8],[3330,150,-110,22]];
const stairAt=x=>STAIRS.find(s=>x>s[0]&&x<s[0]+s[1]);
const floorY=x=>R(300-46*clamp((x-1236)/80)-34*clamp((x-2138)/50)+110*clamp((x-3330)/150));
// The upper street only (no descent). The trim pass walks it to 3460 with random draws; keeping it fixed keeps the opening identical.
const roadY=x=>R(300-46*clamp((x-1236)/80)-34*clamp((x-2138)/50));
init(4800,236);
let slabs=[];
// 12-16: the covered bridge's deck edge, x 1711..1943, rows d=1..12 under the wet line.
const BRIDGE_BOARDS=[], BRIDGE_JOINTS=[];
{let u=1711;while(u<1944){BRIDGE_BOARDS.push(u);u+=15+F(hash(u,77)*13)}
 u=1711+40+F(hash(3,91)*30);while(u<1930){BRIDGE_JOINTS.push([u,hash(u,5)<.5]);u+=72+F(hash(u,19)*40)}}
function bridgeDeck(x,d,v,k){
 if(d<=3){                                   // board ends: light end grain on top, then mid, then the lower edge
  let b=BRIDGE_BOARDS.findLast(a=>a<=x)??1711, r=x-b, shade=F(hash(b,13)*13)-6;
  if(r==0)return 22;                         // the gap between two boards
  if(r==1&&d>1)return 34;
  let base=[0,80,62,49][d]+shade+R((k-.5)*6);
  if(d==2&&(r==3||(b+r)%23==0)&&hash(b,29)<.6)base=88;   // a nail head
  return base;
 }
 if(d==4)return 23;                          // shadow under the overhanging boards
 if(d==12)return 26;                         // shadow under the edge beam
 let j=BRIDGE_JOINTS.find(a=>x>=a[0]-1&&x<=a[0]+2);
 if(j&&j[1]){                                // iron strap round the beam
  return d==5?71:d==11?20:x==j[0]+2?40:29;
 }
 let face=[0,0,0,0,0,76,60,57,49,47,41,28][d]+R((v-.5)*8)+R((k-.5)*5);
 let jj=BRIDGE_JOINTS.find(a=>!a[1]&&A(x-a[0])<=4);
 if(jj){
  if(x==jj[0])return d==5?52:30;              // butt joint: dark seam
  if(x==jj[0]-1&&d>5&&d<11)face+=8;           // its lit lip
  if((x==jj[0]-3||x==jj[0]+3)&&(d==7||d==9))return 84;  // pair of peg heads
 }
 return face;
}
// 12-16: dark coursed masonry of the road front, by image row (horizontal courses line up with the cliff road).
// Left of 3330 this is exactly what the band's deep rows already draw.
function deepAt(x,y){
 const d=y-20, v=fb(x/35,y/19), k=n(x/9,y/2.3);
 let row=clamp(F((d+6+(v-.5)*2)/12),0,6);
 let p=x+d*.36+v*3+2*k;
 let tile=slabs[row].findLast(a=>a[0]<=p)||slabs[row][0];
 let t=(x+F(d/18)*17+R(v*5))%43;
 let value=37+R((v-.5)*23)+R((k-.5)*8)+tile[2];
 if(t<2||v<.32)value-=10;
 return value;
}
for(let i=0;i<7;i++){
 let row=[],u=-ri(0,55);
 while(u<3850){row.push([u,ri(31,64),ri(-4,4)]);u+=ri(31,76)}
 slabs.push(row)
}
// 12-16: carry the slab rows on to the end of the cliff-foot street with a separate seed, so the opening stays pixel-identical.
{let keep=seed;seed=1216;
 for(const row of slabs){let u=row[row.length-1][0]+ri(31,76);while(u<4950){row.push([u,ri(31,64),ri(-4,4)]);u+=ri(31,76)}}
 seed=keep}
for(let x=0;x<W;x++){
 let h=floorY(x), steps=!!stairAt(x),bridge=x>=1711&&x<1944;
 for(let d=-5;d<94;d++){
  let y=h-200+d;
  const deep=d>29, v=fb(x/35,y/19),k=n(x/9,y/2.3),l=fb(x/51,y/5.1);
  let row=clamp(F((d+6+(v-.5)*2)/12),0,6);
  let p=x+d*.36+v*3+2*k;
  let tile=slabs[row].findLast(a=>a[0]<=p)||slabs[row][0];
  let dx=p-tile[0],dy=(d+6+(v-.5)*2)%12;
  let joint=dx<1.4||dy<1.3||dx+dy<4.2;
  let value=tile[1]+6+(v-.5)*20+R((k-.5)*2)*5;
  let wet=clamp((l*.55+v*.45-.4)*4),glint=0;
  if(joint){value=29;wet*=.16}
  if(!joint&&(dx<2.2||dy<2.4))value+=15;
  if(l>.62&&k>.45)glint=ri(55,129);
  if(deep){
   let t=(x+F(d/18)*17+R(v*5))%43;
   value=37+R((v-.5)*23)+R((k-.5)*8)+tile[2];
   if(t<2||v<.32)value-=10;
   if(x>=3330)value=deepAt(x,y);
   wet=0;glint=0;
  }
  if(d==29||d==30){value=45+k*34;glint=0;wet=0}
  if(bridge){
   if(d>12)continue;
   value=39+v*27+(x%14==0?-18:0);wet*=.29;glint=0;
   // 12-16 制作人：不要长方形色块。桥面这条带分成上面一排板头（木口浅、板缝暗）、
   // 板下一道阴影、下面一根边梁（顶棱亮、正面两档灰、底棱暗，分段处铁箍或一对木销）。
   // 只用 hash()，不动 rnd 的序列（开场其余部分不受影响）。
   if(d>0){value=bridgeDeck(x,d,v,k)}
  }
  if(steps){
    let t=(x-stairAt(x)[0])%7;
    value=R(39+v*23)+(t==0?20:0);
    wet*=.17;glint=0;
  }
  if(d<0){value=40+v*28;wet=0;glint=0}
  if(steps){
    let [x0,span,fall,count]=stairAt(x), r=x-x0;
    let dy=R(r*fall/span)-R(R(r*count/span)*fall/count);
    let st=d-dy;
    value=st<0?58:st==0?147:st<3?74:st<6?38:st<11?49:31+(st>24?-5:1);
    if(st>2 && (R(r*count/span)%2))value+=7;
    if(st>12&&k>.62)value+=6;
    if(x0==3330&&st>=11)value=deepAt(x,y);   // 12-16: down the cliff stairs the side is one wall, not 22 stripes
    if(st<0&&d<-2)continue;
    px(x,y,[value,0,0]);continue;
  }
  if(d==0){value=120+R(v*28+k*9);glint=0;wet=0}
  if(d==1){value=67+R(v*13);glint=0}
  if(x>4011&&x<4091&&d>0&&d<10){
   let puddle=((x-4050)/34)**2+((d-2)/6.5)**2+.24*(k-.5);
   if(puddle<1){
    // A dark, smooth centre receives the ink. Only the broken rim
    // and the two short arcs at the drip point catch the grey sky.
    wet=.58;value=34;
    glint=puddle>.78&&k>.30?135:0;
    let ring=((x-4050)/13)**2+((d-3)/2)**2;
    if(A(ring-1)<.32&&k>.26)glint=125;
   }
  }
  px(x,y,[value,wet*255,glint],d<0?R((d+6)*38):255);
 }
}
// 12-16: going down the cliff stairs the camera sinks and used to show the bottom of this band and the
// unfinished front wall under it. Carry the masonry down to the bottom of the image from where that
// becomes visible. At the cliff-road height the camera never sees below y=313, so the opening is unchanged.
for(let x=2900;x<W;x++){
 for(let y=floorY(x)-200+94;y<H;y++)px(x,y,[deepAt(x,y),0,0]);
}
save("paving");
// The paving loop draws per-pixel random glints, so its length changes the sequence. Pin the seed the opening was baked with.
seed=2442602479;

// Dressed timber and slate. World coordinates, in front of architecture but behind the actor.
init(4800,420);
const bark=hex(0x332a26),oak=hex(0x604437),edge=hex(0x906048), iron=hex(0x393a3a);
function cluster(x,y,r,c,lit,alpha=255){
 for(let i=0;i<r*2;i++){
  let u=x+ri(-r,r),v=y+ri(-.36*r,.36*r);
  let k=ri(1,4);rect(u,v,k,ri(1,3),shade(c,ri(-4,3)),alpha);
  if(rnd()<.4)line(u,v-1,u+ri(0,k-1),v-1,lit,alpha);
 }
}
function moss(x,y,l,amt=1){
 for(let i=0;i<l;i+=ri(2,6)){
  let k=n((x+i)/14,y/16);
  if(k<.32)continue;
  let v=R(y-k*2);
  cluster(x+i,v,ri(2,6),hex(0x434837),hex(0x626345));
  if(rnd()<.22*amt){
   let u=x+i;
   for(let j=0;j<k*ri(7,24)*amt;j++){
    u+=ri(-1,1);px(u,v+j,hex(0x343b33));
    if(rnd()<.42)rect(u-1,v+j,ri(1,4),2,hex(0x4a503a));
   }
  }
 }
}
function grass(x,y,h,dark=false){
 let c=hex(dark?0x141719:0x3e463d),hi=hex(dark?0x323737:0x686d56);
 for(let i=0;i<14;i++){
  let s=ri(-7,7),u=x+ri(-4,4),k=ri(2,h),v=y+ri(-2,2);
  let tip=u+s+R(k*.25);
  line(u,v,u+s*.4,v-k*.7,c);line(u+s*.4,v-k*.7,tip,v-k,rnd()<.27?hi:c);
  if(rnd()<.1)line(tip,v-k,tip+1,v-k-3,hi)
 }
}
function cord(x,y,u,v,d,c){
 for(let i=x;i<=u;i++){let t=(i-x)/(u-x);px(i,mix(y,v,t)+4*t*(1-t)*d,c)}
}
function lamp(x,y,s=1){
 const paper=hex(0x9a978b);
 if(x>2500){line(x-26,211,x-26,y-18,iron);line(x-26,y-17,x+2,y-20,iron);line(x,y-20,x,y-8,iron)}
 line(x,y-13,x,y-7,iron);rect(x-4,y-8,9,2,bark);
 ellipse(x,y,7,7,hex(0x484342));
 for(let i=-6;i<7;i++){
  let k=R(6*sqrt(1-i*i/55));
  line(x-k,y+i,x+k,y+i,shade(paper,-24-A(i)*3));
  line(x+1,y+i,x+k-1,y+i,shade(paper,-A(i)*3));
  if(i%3==0)line(x-k,y+i,x+k,y+i,hex(0x656160));
 }
 rect(x-3,y+7,7,2,bark);line(x,y+9,x,y+13,hex(0x8b7760));rect(x-1,y+12,3,4,hex(0x695c4f));
}
function eave(x,y,w){
 rect(x,y,w,3,hex(0x1b1a1d));line(x,y,x+w,y,hex(0x453c37));
 for(let i=x;i<x+w-3;i+=ri(6,11)){
  let k=ri(2,5);rect(i,y+1,k,ri(2,4),hex(0x242124));
  if(rnd()<.38)line(i,y,i+k,y,hex(0x62574d));
  if(rnd()<.18)line(i,y+4,i,y+ri(6,10),hex(0x81817b),152)
 }
}
for(const [x,y,w] of [[4,97,249],[698,94,240],[936,101,231],[1331,174,137],[1555,138,75],[1663,166,323],[1972,94,179],[2189,54,141],[2340,111,134]]){
 eave(x,y,w);
 for(let j=0;j<w/40;j++){
  let u=x+ri(3,w-22);
  let h=ri(4,22);
  for(let k=0;k<h;k++){
   if(rnd()<.48)line(u+R(k*.14),y-k-1,u+ri(1,4)+R(k*.14),y-k-1,hex(0x687079),ri(38,97));
  }
 }
 moss(x+ri(5,18),y-2,R(w*.29));moss(x+R(w*.72),y-2,R(w*.19));
}
for(let [x,y] of [[187,115],[877,112],[1106,116],[1195,214],[2567,133],[2867,133],[3257,133]])lamp(x,y);
for(let [x,y,w] of [[26,175,203],[730,168,176],[945,184,200],[1987,158,139]]){
 rect(x,y-2,w,5,bark);
 line(x,y-2,x+w,y-2,hex(0x796557));line(x,y+3,x+w,y+3,ink);
 for(let i=x+2;i<x+w;i+=ri(22,32)){
  rect(i,y-4,6,9,iron);rect(i,y-3,5,6,hex(0x483c31));px(i+2,y-1,edge)
 }
 moss(x+R(w*.65),y-2,34,.5);
}
// Brass oil lamp in the open half of the lattice window.
rect(104,190,43,42,bark);rect(108,193,35,33,hex(0x432c20));
for(let j=0;j<32;j++)for(let i=0;i<33;i++){
 let glow=clamp(1-Math.hypot(i-20,j-19)/26);
 px(109+i,194+j,tint(hex(0x754223),hex(0xffc567),F(glow*10)/10))
}
for(let i=0;i<3;i++){
 rect(109+i*6,194,2,33,bark);rect(109,199+i*10,13,2,bark);
}
rect(103,227,46,4,oak);line(104,227,148,227,hex(0xc48646));
rect(125,224,12,3,bark);ellipse(131,222,5,2,hex(0x8a5324));
line(128,221,134,221,warm);rect(129,218,5,3,oak);
for(let i of [-1,1]){line(131+i*4,217,131+i*3,212,warm);line(131+i*3,212,131+i*2,208,warm)}
ellipse(131,216,2,3,hex(0xffe596));line(131,212,131,217,hex(0xfff6d9));
poly([[144,193],[155,187],[155,229],[144,226]],bark);
for(let i=145;i<155;i+=4)line(i,194,i,226,oak);
line(144,192,144,227,edge);line(105,189,146,189,edge);
for(let x of [94,158,213,733,793,900,960,1057,1130]){
 let v=x<230?180:x<919?172:188;
 rect(x,v,6,62,hex(0x312824),206);line(x+5,v,x+5,v+60,x<195?edge:hex(0x5d5146));
 for(let i=0;i<6;i++){let h=ri(v,v+49);line(x+ri(1,4),h,x+3,h+ri(2,9),oak,164)}
 rect(x-1,v-2,8,6,iron);px(x+2,v,edge);
}
// Dark stains run down the back lip of the street. Moss collects at wet joints.
for(let x=0;x<3460;x++){
 let y=roadY(x);
 if(y!=220&&y!=254&&y!=300||x>1710&&x<1944)continue;
 let k=fb(x/28,50);
 line(x,y-2,x,y-2-R(k*6),hex(0x242729),70+R(k*61));
 if(x>320&&x<693||x>2496&&x<3400){
  let top=y-8-R(k*15);
  if(n(x/27,2)>.4){
   line(x,top,x,y-6,shade(hex(0x43474b),R(n(x/7,22)*9-4)),241);
   if(rnd()<.62)px(x,top,hex(0x656969));
   if(rnd()<.06)cluster(x,top,ri(2,5),hex(0x45493d),hex(0x585c48))
  }
 }
}
function trunk(x,y){
 ellipse(x+14,y-1,20,2,hex(0x313336),180);
 rect(x,y-18,29,18,hex(0x3a3531));
 rect(x+1,y-17,26,15,hex(0x614e3c));rect(x+2,y-17,24,3,hex(0x7b654b));
 for(let u=2;u<26;u+=3)line(x+u,y-13,x+u,y-3,hex(0x493e34));
 for(let v=2;v<13;v+=3)line(x+1,y-v,x+26,y-v,hex(0x57483b));
 rect(x+4,y-18,2,18,iron);rect(x+22,y-18,2,18,iron);
 for(let i of [-1,1]){let u=x+14;for(let k=0;k<2;k++)line(u-6*i+k,y-17,u+6*i+k,y-4,hex(0x9a9281))}
 moss(x+2,y-17,9,.35)
}
for(let x of [42,97,171,207,249,742,814,884,968,979,1095,2318])trunk(x,roadY(x)-5);
for(let [x,w] of [[60,39],[181,40],[236,20],[381,24],[531,42],[613,68],[744,25],[839,41],[946,57],[1115,42],[1200,21],[1469,26],[1604,29],[2000,19],[2302,32],[2444,49],[2519,69],[2632,63],[2743,60],[2881,41],[2986,37],[3034,51],[3142,30],[3272,46],[3381,52],[3450,106]]){
 let y=roadY(x);
 moss(x,y-5,w,.22);
 for(let j=0;j<w/16;j++)grass(x+ri(0,w),y-6,ri(6,17));
}
// Indigo dye cloth on the drying beam, and memorial slips hanging in the covered bridge.
cord(1454,103,1547,117,7,iron);
for(let [x,y,k] of [[1476,112,77],[1503,116,61]]){
 poly([[x,y],[x+19,y+3],[x+18,y+k],[x+1,y+k-1]],hex(0x354353));
 for(let i=0;i<19;i++){
  let u=x+i,v=y+k+R(sin(i*.45)*2);
  line(u,y+R(i*.17),u,v,shade(hex(0x354153),R(8*sin(i*.79))));
  px(u,v-6,hex(0x686c70));px(u,v-3,hex(0x686c70))
 }
}
for(let x=1719;x<=1938;x+=ri(4,8)){
 let v=ri(170,181);
 line(x,168,x,v,hex(0x39322e));rect(x-1,v,3,ri(5,12),shade(hex(0x837463),ri(-17,11)));
 line(x,v+2,x,v+4,hex(0x504036))
}
// Broken up runoff marks and creepers on the projections.
seed=55160;
for(let [x,y,h] of [[53,95,55],[203,96,33],[709,94,57],[732,94,30],[1155,101,45],[1341,172,30],[1635,140,35],[1958,167,40],[2112,92,49],[2320,54,46],[2449,108,35]]){
 for(let j=0;j<8;j++){
  let u=x+ri(-12,11),l=ri(5,h);
  for(let i=0;i<l;i++){
   u+=ri(-1,1)*.62;
   px(u,y+i,hex(0x2a302b));
   if(rnd()<.3){
    let s=rnd()<.5?-1:1;
    line(u,y+i,u+3*s,y+i+2,hex(0x4d5236));
    line(u+s,y+i+1,u+2*s,y+i+3,hex(0x393d2c));
    if(rnd()<.18)px(u+s*3,y+i+2,hex(0x7c7e53));
   }
  }
 }
}
for(let [x,y,w,h] of [[32,17,189,72],[730,12,172,76],[975,27,130,69],[1351,132,88,37],[2008,29,104,57],[2362,67,69,39]]){
 for(let i=0;i<w;i+=ri(12,22)){
  let u=x+i,v=y+ri(2,h-7);
  for(let k=0;k<ri(3,8);k++){
   let p=u+ri(-5,9),q=v+ri(-4,5);
   line(p,q,p+ri(1,5),q,hex(0x666e70),ri(45,110));
  }
 }
}
// Rain-soaked side braces beneath the lowest balconies.
for(let [x,w] of [[29,175],[732,166],[954,176]]){
 let y=245;
 rect(x,y,w,4,hex(0x473e37));
 for(let p of [x,x+R(w/2),x+w]){
  rect(p-3,y,7,43,hex(0x414142));rect(p+2,y,2,36,hex(0x5c5249));
  rect(p-6,286,13,7,hex(0x484949));
  line(p-6,286,p+5,286,hex(0x6b6b61));
  for(let s of [-1,1])if(p+s>x&&p+s<x+w){
   for(let k=0;k<4;k++)line(p,y+28+k,p+38*s,y+k,hex(0x484643))
  }
 }
}
// High rain porches. Posts terminate on stone shoes. The timber jamb at 68 is the left collision stop.
function post(x,y,b,w,glow){
 const wood=hex(0x322928);
 rect(x,y,w,b-y,wood);
 for(let i=0;i<w;i++)line(x+i,y,x+i,b,shade(wood,ri(-8,13)));
 for(let i=0;i<w*4;i++){
  let u=x+ri(1,w-1),v=ri(y,b-11);
  line(u,v,u,v+ri(1,10),glow?edge:oak,ri(51,151));
 }
 line(x+w-1,y,x+w-1,b,glow?edge:oak);
 for(let v of [y+8,b-51,b-14]){
  rect(x-3,v,w+6,8,hex(0x513b2d));rect(x-2,v+2,w+4,5,hex(0x634839));
  line(x-3,v,x+w+2,v,glow?edge:oak);
  for(let u of [x,x+w-2]){rect(u,v+3,2,2,bark);px(u,v+3,hex(0x9b7250))}
 }
 poly([[x-4,b-12],[x+w+3,b-12],[x+w+6,b],[x-6,b]],hex(0x353536));
 rect(x-4,b-12,w+6,3,hex(0x585453));
 moss(x-4,b-11,w+6,.25)
}
function porch(x,y,len,fall){
 let tip=x+len, by=y+fall;
 poly([[x,y+2],[tip-4,by+1],[tip-8,by+10],[x,y+48]],hex(0x211e20));
 for(let t=0;t<len-2;t+=12){
  let v=y+fall*t/len;
  rect(x+t,v+1,6,ri(10,15),hex(0x302828));line(x+t,v+3,x+t,v+10,oak)
 }
 for(let i=0;i<10;i++)line(x,y+95+i,x+len*.52,y+20+i,shade(bark,i*1.1));
 line(x,y+95,x+len*.52,y+20,edge);
 for(let j=0;j<=7;j++)line(x,y+43+j,tip-14,by+6+j,shade(bark,-j));
 for(let j=-4;j<=4;j++)line(x,y+j,tip,by+j,shade(oak,-13+j));
 for(let j=0;j<3;j++){
  let v=y-29+j*10,k=fall/len;
  for(let i=0;i<len-4;i+=ri(10,16)){
   let u=x+i,l=ri(10,18),b=v+i*k;
   let c=shade(hex(0x343640),ri(-8,7));
   poly([[u,b],[u+l,b+k*l],[u+l+7,b+k*l+10],[u+6,b+10]],c);
   line(u+6,b+10,u+l+8,b+10+k*l,hex(0x22232b));
   if(rnd()<.65)line(u+6,b+9,u+ri(8,16),b+10,hex(0x636570));
  }
 }
 for(let i=6;i<len;i+=ri(2,6)){
  let u=x+i,v=y+i*fall/len-2;
  if(n(i/20,6)>.47)cluster(u,v,4,hex(0x474731),hex(0x676541));
  if(rnd()<.3)px(u,v+5,hex(0x9f9d8a))
 }
}
porch(204,66,158,38);
post(198,70,298,12,true);post(50,33,298,14,true);
for(let i=0;i<6;i++)line(59,244+i,206,244+i,shade(bark,i*2));
line(60,244,206,244,edge);
porch(1141,88,96,24);
post(1136,94,296,10,false);
// 12-16: the two bridge-end posts were flat 7x17 blocks. Chamfered shaft (lit left arris, dark right one),
// a cap with its own shadow line, a peg, and a wet, darker foot.
for(let x of [1690,1944]){
 const col=[0x2c292c,0x6c6762,0x524d4f,0x484346,0x433e41,0x363235,0x262326];
 for(let a=0;a<7;a++)for(let b=0;b<17;b++){
  let c=hex(col[a]); if(b>=14)c=shade(c,-9);
  px(x+a,231+b,c);
 }
 line(x,231,x+6,231,hex(0x7a766f)); line(x,232,x+6,232,hex(0x5c5856)); line(x,233,x+6,233,hex(0x2e2b2e));
 px(x+3,238,hex(0x8a847c)); px(x+3,243,hex(0x8a847c));
}
for(let x of [2541,2841,3231]){
 rect(x-4,204,10,10,hex(0x44474a));line(x-3,204,x+4,204,hex(0x656667));moss(x-2,205,5,.2);
}
// Break down the regular parapet with slate joints.
for(let x=2510;x<3410;x+=ri(22,44)){
 if(x>3300)continue;   // 12-16: the road turns down the cliff stairs at 3330
 let y=ri(193,206);
 if(rnd()<.35)continue;
 let w=ri(10,34);
 poly([[x,y+4],[x+2,y],[x+w-3,y-1],[x+w,y+2],[x+w,214],[x,214]],hex(0x46494d));
 line(x+2,y,x+w-4,y-1,hex(0x626366));line(x+w-1,y+1,x+w,212,hex(0x36393d));
 for(let i=0;i<5;i++)rect(x+ri(2,w-4),y+ri(2,7),ri(1,4),2,hex(0x505256));
 if(rnd()<.6)moss(x+2,y+1,w-5,.35)
}
// 12-16: nothing from the old road dressing may hang over the cliff stairs and the cliff-foot street.
for(let y=0;y<H;y++)for(let x=3330;x<W;x++)data[y*(W*4+1)+1+x*4+3]=0;

// Cliff foot. Keep the opening's random stream and the rain path independent.
{
 const keep=seed;seed=4050;
 const ash=hex(0x595d60), shale=hex(0x44484d), rim=hex(0x767c80);
 function chip(x,y,w,h,c){
  let a=ri(1,max(1,F(w*.35))),b=ri(1,max(1,F(w*.28)));
  poly([[x,y],[x+a,y-h+1],[x+w-b,y-h],[x+w,y-2],[x+w-1,y+1]],c);
  line(x+a,y-h+1,x+w-b,y-h,shade(c,ri(13,27)));
  line(x+w-b,y-h+1,x+w-1,y,shade(c,-10));
 }
 function spill(x,y,r,h){
  ellipse(x,y,r+6,2,shale,175);
  for(let i=0;i<r;i++){
   let u=ri(-r,r),k=R(h*(1-A(u/r)));
   chip(x+u,y-ri(0,k),ri(3,11),ri(2,6),shade(ash,ri(-22,1)));
  }
 }
 function ivy(x,y,w,h){
  moss(x,y,w,.45);
  for(let i=0;i<w;i+=ri(3,7)){
   let u=x+i,k=R(h*(.3+.7*n(u/9,y)));
   for(let j=0;j<k;j++){
    u+=ri(-1,1)*.6;px(u,y+j,hex(0x333932));
    if(rnd()<.36){
     let s=rnd()<.5?1:-1,v=y+j;
     line(u,v,u+s*3,v+2,hex(0x52563e));
     line(u+s,v+1,u+s*2,v+3,hex(0x404433));
     if(rnd()<.25)px(u+s*3,v+2,hex(0x787851));
    }
   }
  }
 }
 // Missing mortar and damp blooms under the old road. The runoff
 // spreads at the base, leaving the central courses mostly intact.
 for(let x=3380;x<3703;x++){
  let wet=fb(x/32,4),drip=fb(x/9,12);
  for(let y=220;y<floorY(x)-5;y++){
   let d=y-220,b=floorY(x)-y,k=fb(x/37,y/23);
   let wash=clamp(1-d/(8+wet*47))+clamp(1-b/(9+wet*36));
   let stain=clamp((k-.4)*3+wash*.58+(drip-.5)*.73);
   if(stain>.17)px(x,y,hex(0x3b403f),R(125*stain));
  }
 }
 for(let [x,y] of [[3455,241],[3513,257],[3590,286],[3632,231],[3673,270]]){
  for(let j=0;j<24;j++){
   let u=x+R(31*hash(x,j)),v=y+R(11*hash(y,j));
   rect(u,v,1+F(5*hash(j,x)),1,hash(u,j)<.5?ash:rim,91);
  }
 }
 // Dark fans of runoff below fissures, merging into the retaining wall.
 for(let [x,y,w,h] of [[3440,215,35,63],[3488,216,64,95],[3598,214,36,92],[3671,215,55,103],
    ]){   // 12-16: the five fans on the karst crag went with it
  for(let i=0;i<w;i++){
   let k=fb((x+i)/8,y),len=R(h*(.15+.92*k));
   for(let j=0;j<len;j++){
    let u=x+i+R(3*n((x+i)/22,j/27)),v=y+j;
    if(v>=floorY(u)-3)break;
    let a=clamp(k*2-.37)*(1-j/len);
    px(u,v,k>.64?rim:hex(0x242b2c),R(a*83));
   }
  }
 }
 // Catch plates of moss on the broken shelves, never on the open sky.
 for(let [x,y,w,h] of [[3388,214,25,14],[3459,212,45,27],[3514,216,24,41],[3626,213,50,35],
   [3693,216,21,53]])ivy(x,y,w,h);
 // 12-16: the rockfall and the crag are gone; their moss and the chips spilling off the pile are
 // only run for their random numbers.
 mute=true;
 for(let [x,y,w,h] of [[3556,165,22,21],[3603,133,16,24],[3657,94,27,26],[3730,125,15,37],
   [3800,188,18,36],[3867,215,21,50],[3910,243,22,30]])ivy(x,y,w,h);
 for(let [x,y,w] of [[3485,209,16],[3568,211,20],[3644,210,9],[3694,213,18]])spill(x,y,w,5);
 mute=false;
 // Splintered end of the railing caught in the slide.
 for(let [x,y,u,v,w] of [[3505,320,3584,295,5],[3533,320,3545,276,6],[3532,309,3592,319,3]]){
  let dx=A(v-y)>A(u-x)?w:0,dy=dx?0:w;
  poly([[x,y],[u,v],[u+dx,v+dy],[x+dx,y+dy]],hex(0x544a41));
  line(x,y,u,v,hex(0x736454));
  line(x+dx,y+dy,u+dx,v+dy,hex(0x453e39));
 }
 cord(3548,286,3581,296,9,hex(0x534d44));
 for(let i=0;i<4;i++)line(3543,283+i*2,3550,285+i*2,hex(0x766a55));

 // The wall is opaque on trim. Cool, damp plaster sits below the mist
 // in value, with a quiet patch behind the hand and the draining shadow.
 const wallStone=hex(0x414b52),lime=hex(0x5c6466);
 for(let x=3953;x<4156;x++){
  let topY=x<4076?255:x<4086?251:x<4115?263:x<4125?284:x<4145?295:307;
  let clear=1-smooth(clamp((A(x-4050)-25)/18));
  for(let y=topY;y<=324;y++){
   let d=y-topY,foot=325-y,k=fb(x/19,y/23),rain=fb(x/6,y/53);
   let loss=min(foot*.073,d*.14,(x-3952)*.06,(4156-x)*.045);
   let erosion=loss+1.3*k+.6*rain;
   let value=R(17*(k-.5)+10*(rain-.5))-max(0,8-d)-max(0,10-foot);
   let c=shade(wallStone,value);
   if(erosion<1.46){
    // The return of the broken end exposes staggered masonry.
    let row=F(y/8),u=(x+row*9)%19;
    c=shade(wallStone,(y%8==0||u==0)?-9:y%8==1?11:R(9*hash(row,F((x+row*9)/19)))-4);
   }else if(erosion<1.53||k>.67&&rain>.43){
    c=shade(lime,R(8*(rain-.5)));
   }
   let field=shade(hex(0x48535a),R(9*(k-.5)+5*(rain-.5))-max(0,5-foot));
   px(x,y,tint(c,field,clear));
  }
 }
 // A few fractured courses project beyond the cut face. Keep their
 // top planes short so the break reads as rubble, not another stair.
 for(let [x,y,w,h] of [[4104,267,13,7],[4110,275,10,6],[4116,283,11,5],[4120,291,14,6],[4131,294,10,5]]){
  poly([[x,y+1],[x+w-3,y],[x+w,y+3],[x+w-2,y+h],[x,y+h]],wallStone);
  line(x,y+1,x+w-3,y,shade(wallStone,17));
  line(x+w-3,y+1,x+w-1,y+h-1,shade(wallStone,-8));
 }
 // Overlapping slate ends and a continuous drip course stop at the break.
 for(let x=3952;x<4072;x+=6){
  let y=245+R(1.4*sin(x/15))+ri(-1,1);
  rect(x,y,6,255-y,hex(0x353e46));
  line(x,y,x+5,y,hex(0x586169));
  line(x+1,y,x-1,251,hex(0x626a70));
  line(x+3,y,x+2,251,hex(0x303740));
  if(rnd()<.65)line(x-1,252,x+2,252,hex(0x777e81));
 }
 for(let [x,y,w] of [[4079,263,31],[4112,284,14],[4126,296,18]]){
  for(let i=0;i<w;i+=ri(4,8))chip(x+i,y,ri(6,11),ri(3,9),shade(ash,ri(-10,8)));
 }
 for(let [x,y,dx] of [[3979,255,1],[4101,265,-1],[4116,286,-1]]){
  for(let i=0;i<26;i++){
   let u=x+ri(-1,1)+dx*(i%4==0?2:0);
   line(x,y+i,u,y+i+1,shale,153);
   if(i==12)line(u,y+i,u+dx*7,y+i+4,ash);
   x=u;
  }
 }
 ivy(3953,249,22,41);ivy(3999,249,13,17);ivy(4084,262,13,29);
 // Eroded tops of the low roadside stones break up the exposed
 // horizontal strip between the distant bank and the street.
 for(let [x,w] of [[4150,68],[4280,81],[4386,62],[4634,92]]){
  for(let i=0;i<w;i+=ri(16,27)){
   let u=x+i,h=ri(6,19),v=301-h,l=ri(21,32);
   poly([[u,304],[u,v+4],[u+3,v],[u+l-5,v-1],[u+l,v+3],[u+l,304]],shade(ash,ri(-12,1)));
   line(u+3,v,u+l-6,v-1,hex(0x696e70));
   line(u+l,v+4,u+l-1,299,shale);
   for(let j=0;j<7;j++){
    let a=u+R(hash(u,j)*(l-5)),b=v+R(hash(j,u)*(h-2))+1;
    rect(a,b,2+F(hash(a,b)*4),2,hash(j,a)>.45?ash:shale,148);
   }
   if(rnd()<.68)moss(u+2,v+1,l-8,.44);
  }
 }
 // The empty house: weathered horizontal beams, a sagging drying line,
 // torn indigo and one still-sealed travel chest under the floor.
 for(let [x,y,w] of [[4424,98,234],[4448,168,183],[4449,238,178]]){
  eave(x,y,w);
  for(let u=x+3;u<x+w-9;u+=ri(9,23))line(u,y+1,u+ri(3,9),y+1,hex(0x675748),171);
 }
 // Follow the four rendered posts down to their stone shoes. Only the
 // outer bays retain braces; the abandoned luggage sits in the gap.
 const beam=hex(0x474343),grain=hex(0x60564d);
 for(let [x,s] of [[4456,1],[4513,0],[4570,1],[4626,-1]]){
  if(s){
   for(let j=0;j<4;j++)line(x,274+j,x+s*39,243+j,j==0?grain:beam);
  }
  rect(x-3,242,7,42,beam);
  line(x+2,244,x+2,280,grain);
  rect(x-5,247,11,4,hex(0x514b47));
  line(x-4,247,x+4,247,grain);
  ellipse(x,300,15,2,shale,211);
  poly([[x-9,300],[x-6,282],[x+6,282],[x+9,300]],shale);
  rect(x-7,281,15,4,ash);
  line(x-6,281,x+6,281,hex(0x6b706f));
  line(x+5,286,x+7,297,ash);
 }
 ivy(4429,97,41,42);ivy(4610,99,25,29);ivy(4566,167,25,18);ivy(4449,238,20,22);
 cord(4458,170,4622,171,18,hex(0x463d38));
 for(let [x,w,h] of [[4481,14,31],[4498,7,17],[4596,6,12]]){
  for(let i=0;i<w;i++){
   let t=(x+i-4458)/164,y=170+t+72*t*(1-t),end=y+h+ri(-3,1);
   line(x+i,y,x+i-2,end,shade(hex(0x384552),R(sin(i*1.4)*7)));
   px(x+i-2,end-4,hex(0x687072));
  }
 }
 trunk(4515,322);
 for(let [x,r,h] of [[3494,19,6],[3544,28,8],[3594,13,4],[3706,36,12],[3819,18,5],[3904,28,11],
   [3948,21,8],[3984,10,2],[4137,23,9],[4160,16,4],[4381,14,5],[4456,12,4],[4623,23,6],[4693,18,4]]){
  mute=x>3700&&x<3910;   // 12-16: the scree at the foot of the crag went with the crag
  spill(x,325,r,h);
  mute=false;
 }
 for(let x=3331;x<4750;x++){
  let y=floorY(x),k=fb(x/31,9);
  if(A(x-4050)<26)continue;
  line(x,y-1,x,y-3-R(k*8),shale,111+R(76*k));
  if(hash(x,4)<.13)line(x,y-6,x+2,y-6,ash,183);
 }
 for(let [x,w] of [[3341,12],[3405,17],[3463,34],[3553,22],[3638,40],[3730,54],[3846,24],[3926,34],
    [3990,18],[4100,22],[4175,43],[4284,27],[4358,31],[4420,48],[4540,24],[4612,43],[4684,35]]){
  for(let i=x;i<x+w;i+=ri(6,11)){
   moss(i,floorY(i)-5,7,.22);
   if(rnd()<.5)grass(i,floorY(i)-6,ri(6,17));
  }
 }
 // Pool at the foot of the waving figure. The paving mask continues it
 // across the walkable edge and picks up the same moving sky as the road.
 ellipse(4051,328,32,3,shale);ellipse(4051,328,24,2,ash);
 line(4034,326,4054,326,rim);line(4058,327,4070,327,rim);
 // 12-16: with the crag gone the ledge (the old road) ends at x=3704 in open air; nothing of its
 // dressing may hang past that end.
 for(let y=0;y<318;y++)for(let x=3705;x<3760;x++)data[y*(W*4+1)+1+x*4+3]=0;
 seed=keep;
}
save("trim");
seed=739;

// Near silhouettes: wind-pruned pine and weathered corners. Keep out of the play band.
init(5184,508);
const deep=hex(0x111318),leaf=hex(0x181a1b),top=hex(0x242829);
// 12-16: pines. A limb is a run of short steps that sag and then lift at the tip, tapering as it goes;
// pBark gets a lit upper edge, plates and a dark underside. Needles grow in flat layered pads (cloud
// pads), lit along the top, spiky at the rim, dark and dripping underneath. It used to be straight
// quads with ellipse blobs.
const pBark=hex(0x1b1e20),pBarkLit=hex(0x292d2f),pCrack=hex(0x0b0d10),pNeedle=hex(0x191c1c),pNeedleLit=hex(0x272c2b);
function stroke(x,y,u,v,w,a){
 let s=sin(a)*w,t=cos(a)*w;
 if(w<1){line(x,y,u,v,deep);return}
 poly([[x-s,y+t],[x+s,y-t],[u+s,v-t],[u-s,v+t]],deep);
 ellipse(u,v,max(1,R(w)),max(1,R(w*.8)),deep);
 let up=t>0?1:-1;                                   // the side facing up
 if(w>=2)line(x+up*s*.8,y-up*t*.8,u+up*s*.8,v-up*t*.8,pBarkLit);
 if(w>=3.5)line(x-up*s*.55,y+up*t*.55,u-up*s*.55,v+up*t*.55,pCrack);
}
function limb(x,y,a,len,w0,w1,g){
 let steps=max(3,R(len/6)),sl=len/steps;
 for(let i=0;i<steps;i++){
  let f=i/steps;
  a+=(rnd()-.5)*.14+(f<.68?g:-1.7*g)*cos(a);       // sag, then the tip lifts
  let u=x+cos(a)*sl,v=y+sin(a)*sl,w=mix(w0,w1,f);
  stroke(x,y,u,v,w,a);
  if(w>=4&&rnd()<.55){                              // pBark plates and cracks along the top half
   let q=rnd(),h=mix(x,u,q),k=mix(y,v,q)-w*.35;
   line(h,k,h+cos(a)*ri(2,4),k+sin(a)*ri(2,4),rnd()<.6?pBarkLit:pBark);
  }
  if(w>=2.5&&rnd()<.12)ellipse(R(u),R(v),R(w*.7)+1,R(w*.55)+1,pCrack);  // knot
  x=u;y=v;
 }
 return [x,y,a];
}
function pad(cx,cy,wd,ht){
 cx=R(cx);cy=R(cy);
 for(let i=-wd;i<=wd;i++){
  let t=i/wd,dome=1-t*t;
  let top=cy-R(ht*dome*(.55+.7*n(i/4+cx,cy))),bot=cy+R(ht*.4*dome+1.6*n(i/3+cx,cy+5));
  if(top>bot)continue;
  line(cx+i,top,cx+i,bot,pNeedle);
  if(n(i/2+cx,cy+9)>.35)px(cx+i,bot,deep);
  if(n(i/3+cx*.1,cy)>.42)px(cx+i,top,pNeedleLit);   // the lit crown, broken
  if(rnd()<.18)line(cx+i,bot,cx+i+ri(-1,1),bot+ri(1,3),deep);       // needles hanging off the underside
 }
 for(let j=0;j<wd*.45;j++){                         // needle texture inside: short slanted strokes
  let i=ri(-wd+2,wd-2),k=cy-ri(0,max(0,ht-1));
  line(cx+i,k,cx+i+(i<0?-1:1),k-1,rnd()<.5?pNeedleLit:deep);
 }
 for(let j=0;j<wd*.55;j++){                         // ragged rim: needle tufts fanning up and out
  let i=ri(-wd,wd),t=i/wd,top=cy-R(ht*(1-t*t)*.8);
  let k=ri(1,3),s=i<0?-1:1;
  line(cx+i,top,cx+i+s*ri(0,k+1),top-ri(1,k),rnd()<.4?pNeedleLit:pNeedle);
 }
 if(rnd()<.6){let e=rnd()<.5?-1:1,k=ri(2,4);line(cx+e*wd,cy,cx+e*(wd+k),cy-ri(0,2),pNeedle)}
}
function foliage(x,y,a){
 // one clump: a broad pad nearest the tip, then 1–3 smaller tiers stacked on it, overlapping
 let n0=ri(1,3),dir=cos(a)>=0?1:-1;
 let h=x+dir*ri(0,6),k=y+ri(-1,1),wd=ri(11,17);
 pad(h,k,wd,ri(3,5));
 for(let j=1;j<=n0;j++){
  let hh=h+ri(-wd*.5,wd*.5),kk=k-j*ri(3,5);
  line(x,y,hh,kk+1,pBark);
  pad(hh,kk,max(5,R(wd*(.75-.15*j))+ri(-2,2)),ri(2,4));
 }
}
function bough(x,y,a,len,w,depth){
 let [u,v,b]=limb(x,y,a,len,w,max(.5,w*.72),.035);
 if(depth){
  bough(u,v,b+ri(-26,30)*.012,len*(.61+.25*rnd()),max(.5,w*.66),depth-1);
  bough(u,v,b+(rnd()>.5?1:-1)*(.32+.46*rnd()),len*(.54+.23*rnd()),max(.5,w*.48),depth-1);
  if(depth<=2&&rnd()<.6){                           // a side spray partway along
   let q=.4+.4*rnd(),h=mix(x,u,q),k=mix(y,v,q);
   let [p,r]=limb(h,k,b+(rnd()<.5?-1:1)*(.5+.4*rnd()),len*.35,max(.5,w*.4),.5,.02);
   foliage(p,r,b);
  }
 }else foliage(u,v,b);
}
bough(107,65,.18,86,12,5);
bough(102,50,.44,61,7,4);
bough(1033,0,.39,98,14,5);
bough(1322,20,2.92,76,8,4);
// 12-16: the pine that hung over the lantern-shop gate (2635, 2777) is gone at the producer's request.
bough(3980,-24,2.71,48,8,4);
bough(3980,12,3.05,37,6,4);

// 12-16: the near ground at the bottom of the frame, in front of the road's own retaining wall.
// It is natural ground, never masonry (a coursed stone version read as a second wall or a house):
// a dark earth slope with half-buried rocks (each with a lit top edge, a lighter facet, a dark crevice
// underneath), ferns, grass and a few hanging roots; ragged top, the ends running out in a slope,
// darker towards the frame edge. Values stay 0.5–1.5 (08 §2.1 前景压边).
seed=741;
{
 const soil=hex(0x101215),soilB=hex(0x14161a),rockA=hex(0x191c1f),rockB=hex(0x1e2124),rockTop=hex(0x25292c),
       crev=hex(0x0a0c0e),frond=hex(0x171b1a),frondLit=hex(0x232826),root=hex(0x1c1f20);
 function rock(cx,cy,rx,ry){
  // a boulder bedded in the crest of the slope: a lumpy dome above the soil line, nothing below it
  let pts=[],k=ri(9,12),ph=rnd()*.6;
  for(let i=0;i<=k;i++){
   let t=3.1416+ph*.2+i/k*3.1416*(1-ph*.07),r=.8+.3*rnd();      // upper half only
   pts.push([cx+cos(t)*rx*r,cy+sin(t)*ry*r]);
  }
  pts.push([cx+rx*.9,cy+2],[cx-rx*.9,cy+2]);
  poly(pts,rnd()<.5?rockA:rockB);
  for(let i=0;i<k;i++){                                         // lit crown on the upper-left, shadow side darker
   let [u,v]=pts[i],[u2,v2]=pts[i+1];
   if(u2<cx+rx*.35&&rnd()<.85)line(u,v,u2,v2,rockTop);
   else if(u>cx+rx*.3)line(u,v+1,u2,v2+1,crev);
  }
  if(rnd()<.6){let u=cx+ri(-rx*.4,rx*.4);line(u,cy-ry*.7,u+ri(-2,2),cy+1,crev)}             // a crack
  line(cx-rx*.9,cy+2,cx+rx*.9,cy+2,crev);                       // where it sinks into the soil
 }
 function fern(x,y,h,dir){
  // one arching frond: a curved rib with leaflets, tip drooping
  let a=-1.57+dir*(.35+.5*rnd()),u=x,v=y;
  for(let i=0;i<h;i++){
   a+=dir*.07;let nu=u+cos(a),nv=v+sin(a);
   px(nu,nv,i<h*.5?frond:frondLit);
   if(i%2==0&&i>1){let l=max(1,R((h-i)*.35));line(nu,nv,nu-dir*l*.4,nv-l*.6,frond);line(nu,nv,nu+dir*l*.8,nv-l*.2,i<h*.6?frond:frondLit)}
   u=nu;v=nv;
  }
 }
 for(let [x,y,w] of [[-10,412,290],[516,419,215],[850,418,340],[1560,367,251],[2004,367,220],[2480,333,280],[2915,337,209],[3325,337,312],[3710,455,300]]){
  const base=t=>t<.36?mix(y,y-6,t/.36):t<.61?mix(y-6,y-10,(t-.36)/.25):mix(y-10,y,(t-.61)/.39);
  const eL=ri(38,60),eR=ri(38,60),bottom=y+96,tops=[];
  for(let c=x-8;c<x+w+8;c++){
   let t=clamp((c-x)/w),top=base(t)+6+R(7*fb(c/17,x*.13)+3*n(c/5,y));
   // the ends run all the way down to the frame edge in a slope (a mound, not a block)
   if(c<x+eL)top+=R(((x+eL-c)/(eL+8))**1.5*(bottom-top)+4*n(c/3,x));
   if(c>x+w-eR)top+=R(((c-(x+w-eR))/(eR+8))**1.5*(bottom-top)+4*n(c/3,x+1));
   tops.push([c,top]);
   for(let yy=top;yy<bottom;yy++){
    let d=yy-top,g=fb(c/13,yy/9);
    let col=g>.55?soilB:soil;
    if(d<2&&n(c/3,y)>.45)col=frondLit;                       // wet grass catching light on the rim
    px(c,yy,shade(col,-R(min(6,d*.07))));                     // darker towards the frame edge
   }
  }
  // roots hanging out of the turf, ferns and grass on the rim
  for(let [c,top] of tops){
   if(rnd()<.05){let k=ri(5,15),u=c;for(let j=0;j<k;j++){u+=(rnd()-.5)*.9;px(u,top+3+j,root)}px(u,top+3+k,crev)}
   if(rnd()<.045)fern(c,top+2,ri(7,14),rnd()<.5?-1:1);
   if(rnd()<.12)grass(c,top+2,ri(5,13),true);
  }
  // a few boulders bedded in the crest, breaking the skyline of the slope (after the grass: they sit in front of it)
  const nr=max(2,R(w/45));
  for(let i=0;i<nr;i++){
   let [c,top]=tops[ri(eL,max(eL,tops.length-eR-1))];
   rock(c,top+ri(1,3),ri(9,20),ri(8,13));
  }
 }
}

// At the foot the camera bottom is world y=390, i.e. canopy row 471.
// Keep all lower silhouettes below the wet edge even at maximum parallax.
{
 const keep=seed;seed=4710;
 for(let [x,y,w] of [[3731,451,150],[3933,444,211],[4197,460,120],[4417,450,213],[4698,445,177],[4938,451,183]]){
  for(let i=0;i<w;i++){
   let t=i/w,v=y+R(26*(2*t-1)**2+12*(fb(i/28,x)-.5));
   line(x+i,v,x+i,490,deep);
   line(x+i,v+6+R(14*n(i/24,y)),x+i,490,leaf);
   if(rnd()<.09)grass(x+i,v+5,ri(8,19),true);
  }
 }
 for(let [x,y,w] of [[3830,441,91],[4068,448,75],[4331,447,62],[4543,439,82],[4832,447,62]]){
  poly([[x-32,480],[x,y+8],[x+w*.3,y],[x+w,y+9],[x+w+12,480]],deep);
  for(let u=x;u<x+w;u+=ri(6,11))grass(u,y+7,ri(7,19),true);
 }
 seed=keep;
}
save('canopy');

// In hill_back's local pixels. Rain has eaten through the two banks
// below the high houses. Leave a mist-filled cut between them.
{
 const keep=seed;seed=8051;
 init(1192,480);
 const fogStone=hex(0x656b72), seam=hex(0x4a5058), wet=hex(0x767c81);
 // The rear terrace: old capstones, weeds, and runoff beneath the parapet.
 for(let x=265;x<1188;x+=ri(19,41)){
  if(x>408&&x<558||x>845&&x<1025)continue;
  let y=ri(268,272),w=ri(12,33);
  rect(x,y,w,3,seam,140);line(x+1,y,x+w-2,y,wet,145);
  if(rnd()<.7)cluster(x,y-2,ri(4,10),hex(0x555b56),hex(0x676d62),165);
  for(let i=0;i<5;i++)rect(x+ri(1,w),y+3,ri(1,3),ri(3,23),seam,ri(46,96));
 }
 const bankLip=x=>350+R(10*fb(x/86,23))+clamp(F((x-557)/14),0,9)*5-clamp(F((x-770)/14),0,9)*5;
 // Slabs slope away in short flights. Vertical joints break across courses.
 for(let x=205;x<W;x++){
  let bank=fb(x/86,23),drip=fb(x/11,7);
  let lip=bankLip(x);
  for(let y=lip;y<H;y++){
   let d=y-lip, k=fb(x/45,y/28), j=n(x/5,y/29);
   let row=F((y+R(k*3))/13), t=(y+R(k*3))%13;
   let u=x+R(n(x/18,y/13)*4)+row*17;
   let block=F(u/33),joint=u%33;
   let v=R((hash(block,row)-.5)*11+(k-.5)*17+(j-.5)*7);
   if(t==0||joint==0||joint+t<3)v-=10;
   if(t==1&&joint>2)v+=6;
   if(d<6)v-=14;
   if(d<2)v+=15;
   let rock=shade(fogStone,v-11-R(max(0,drip-.48)*33*clamp(1-d/69)));
   px(x,y,tint(rock,wet,.54*smooth(d/135)+.24*smooth(clamp((d-28)/62))),235);
  }
  if(x%3==0&&bank>.44){
   cluster(x,lip-2,ri(2,8),hex(0x484f50),hex(0x666d65),212);
   if(drip>.53)line(x,lip,x+1,lip+ri(4,29),seam,131);
  }
 }
 // Broken rails of the uphill yard, with no continuous walkable edge.
 for(let [x,y,w] of [[300,353,96],[574,358,64],[857,356,96],[1051,352,64]]){
  for(let i=0;i<=w;i+=32){
   let u=x+i;
   rect(u,y-29,4,bankLip(u)-y+31,seam);rect(u-2,y-30,8,2,fogStone);
   line(u+3,y-28,u+3,bankLip(u)-3,fogStone);
   rect(u-2,bankLip(u)-4,8,5,seam);
   if(i+32>w)break;
   for(let h of [23,9])rect(u,y-h,32,3,seam);
   line(u,y-22,u+31,y-7,seam);
  }
 }
 for(let [x,y,r] of [[404,167,32],[535,170,20],[431,230,24],[869,175,28],[995,231,25],[342,350,16],[807,359,29],[1050,352,52]]){
  for(let i=0;i<r;i+=3){
   let h=ri(2,9)+R(21*n(i/10,x)),u=x+i;
   if(y>340)y=bankLip(u);
   cluster(u,y-1,4,hex(0x434948),hex(0x5e6458),186);
   if(rnd()<.46)for(let j=0;j<h;j++){
    u+=ri(-1,1)*.55;px(u,y+j,seam,218);
    if(rnd()<.32)rect(u-1,y+j,3,2,hex(0x555b4e),206);
   }
  }
 }
 save("terrace");
 seed=keep;
}
