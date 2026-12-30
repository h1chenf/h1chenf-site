// 画面的样子都在这里。黑白，只有火有颜色：明暗算成一个数，只有火照到的地方才加上橙色。
import { LEAN, EYE, EAVES, HOLES } from './shape.js';

const f = (x) => { const s = String(+x.toFixed(6)); return /[.e]/.test(s) ? s : s + '.'; };

const COMMON = `#version 300 es
precision highp float;
uniform sampler2D uNoise;
uniform vec3 uCam;
uniform float uTime, uRise, uFar;      // uRise：爬到哪了，0 塔脚 1 塔顶；uFar：1 是远远看着塔，0 是贴着塔壁
const float TAU = 6.2831853;
float n1(vec2 p){ return texture(uNoise, p).r; }
float n2(vec2 p){ return texture(uNoise, p).g; }
// 往那个方向看过去天有多亮：贴着地一条亮，往上沉下去，塔背后那片最亮
float air(vec3 d){
  float back = .5 - .5 * d.z / max(length(d.xz), 1e-4);
  float side = mix(1., smoothstep(-.75, .22, d.x / max(length(d.xz), 1e-4)), uFar * .5);
  float low = mix(.12, .5, back * back) * side;
  low = mix(low, mix(.2, .3, back), 1. - uFar);
  float high = mix(.018, .05 + .03 * back, 1. - uFar);
  float v = mix(low, high, smoothstep(-.02, .5, d.y));
  return mix(v, low * .55, smoothstep(0., -.4, d.y));
}`;

const FULL = `${COMMON}
out vec2 vP;
void main(){ vP = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4. - 1.; gl_Position = vec4(vP, 0., 1.); }`;

const CARD = `${COMMON}
uniform mat4 uVP; uniform vec3 uAt, uX, uY; out vec2 vQ; out vec3 vP;
void main(){ vQ = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2. - 1.; vP = uAt + uX * vQ.x + uY * vQ.y; gl_Position = uVP * vec4(vP, 1.); }`;

const eaveShade = EAVES.map((q) => `k = min(k, h < ${f(q)} ? smoothstep(0., .7, ${f(q)} - h) : smoothstep(0., .1, h - ${f(q)}) * .4 + .6);`).join(' ');

export const PROGRAMS = {
  sky: [FULL, `${COMMON}
in vec2 vP; uniform mat4 uInv; out vec4 o;
void main(){
  vec4 a = uInv * vec4(vP, -1., 1.), b = uInv * vec4(vP, 1., 1.);
  vec3 d = normalize(b.xyz / b.w - a.xyz / a.w);
  vec2 p = d.xz / (abs(d.y) + .2);
  float w = n1(p * .031 + uTime * .0004), c = n1(p * vec2(.05, .09) + w * .22 + vec2(uTime * .0012, 0.)) * .6 + n2(p * vec2(.09, .15) + w * .3 - vec2(uTime * .0016, .3)) * .4;
  float v = air(d) * mix(1., .3 + 1.4 * smoothstep(.18, .86, c), smoothstep(-.02, .16, d.y));
  o = vec4(vec3(v), 1.);
}`],

  peaks: [`${COMMON}
layout(location=0) in vec3 aP; layout(location=1) in vec3 aD; uniform mat4 uVP; out vec3 vP, vD;
void main(){ vP = aP; vD = aD; gl_Position = uVP * vec4(aP, 1.); }`, `${COMMON}
in vec3 vP, vD; out vec4 o;
void main(){
  if (uFar > .5 && (vP.z > 170. || vD.z < .5)) discard;      // 远看时镜头站在山圈外头：挡在跟前的半圈、埋在雾里的矮山都不画
  vec3 d = vP - uCam; float dist = length(d); d /= dist;
  float a = atan(vP.x, vP.z), layer = vD.z;
  float rock = n2(vec2(a * 11., vP.y * .0035 + layer)) * .55 + n1(vec2(a * 37., vP.y * .0017)) * .45;
  float v = .012 + .05 * rock * (.55 + .75 * vD.y) * smoothstep(0., 30., vD.x);
  float mist = n1(vec2(a * 1.7 + uTime * .0005, vP.y * .0021 + layer * .37));
  float fog = 1. - exp(-dist * mix(.00034, .0007, 1. - uFar));
  fog = max(fog, 1. - smoothstep(-8., 34. + 46. * layer, vP.y - 60. * (mist - .35)));
  fog = mix(fog, 1., layer * .13);
  o = vec4(vec3(mix(v, air(d), fog)), 1.);
}`],

  tower: [`${COMMON}
layout(location=0) in vec3 aP; layout(location=1) in vec3 aN; layout(location=2) in float aK; uniform mat4 uVP; out vec3 vP, vN; out float vK;
void main(){ vP = aP; vN = aN; vK = aK; gl_Position = uVP * vec4(aP, 1.); }`, `${COMMON}
in vec3 vP, vN; in float vK;
uniform sampler2D uFolk, uWax; uniform vec3 uFire, uSun; uniform vec4 uMe; out vec4 o;
float dice(vec2 p){ p = fract(p * vec2(127.31, 311.77)); p += dot(p, p + 34.23); return fract(p.x * p.y); }
// 贴图里第 who 个人的第 step 格，q 是格子里的位置
float folk(vec2 q, float who, float step, vec2 dx, vec2 dy){
  if (q.x < .01 || q.x > .99 || q.y < .005 || q.y > .995) return 0.;
  vec2 k = vec2(1. / 12., 1. / 3.);
  return smoothstep(.12, .8, textureGrad(uFolk, vec2((q.x + mod(step, 12.)) / 12., (who + 1. - q.y) / 3.), dx * k, dy * k).r);
}
void main(){
  float y = vP.y, h = y / 10.5, alpha = 1.;
  bool wall = vK < .5;
  vec2 c = vec2(vP.x - y * ${f(LEAN)}, vP.z);
  float a = atan(c.x, c.y), r = length(c);
  vec3 V = uCam - vP; float dist = length(V); V /= dist;
  vec3 n = normalize(vN); if (dot(n, V) < 0.) n = -n;
  vec2 ax = vec2(dFdx(a), dFdy(a)), ay = vec2(dFdx(y), dFdy(y));
  if (abs(ax.x) > 3.) ax.x = 0.; if (abs(ax.y) > 3.) ax.y = 0.;       // 转满一圈接头的地方
  if (wall) {                                       // 针眼前后打通
    vec2 e = vec2(c.x / ${f(EYE.w)}, (y - ${f(EYE.y)}) / ${f(EYE.h)});
    float q = length(e), w = fwidth(q); alpha = smoothstep(1. - w, 1. + w, q);
    if (alpha < .02) discard;
  }
  // 蜡一道道往下淌：大的一层，细的一层
  vec2 u1 = vec2(a / TAU * 4., -y / 118.), k1 = vec2(4. / TAU, -1. / 118.), u2 = vec2(a / TAU * 9. + .37, -y / 52. + .2), k2 = vec2(9. / TAU, -1. / 52.);
  vec3 w1 = textureGrad(uWax, u1, vec2(ax.x, ay.x) * k1, vec2(ax.y, ay.y) * k1).rgb, w2 = textureGrad(uWax, u2, vec2(ax.x, ay.x) * k2, vec2(ax.y, ay.y) * k2).rgb;
  float bulge = w1.b * .62 + w2.b * .38;
  vec2 tilt = ((w1.xy - .5) * 1.5 + (w2.xy - .5) * .9) * (vK > 1.5 && vK < 2.5 ? .2 : 1.);
  vec3 side = normalize(vec3(c.y, 0., -c.x));
  if (vK < 1.5) n = normalize(n + (side * tilt.x * 1.35 + vec3(0., 1., 0.) * tilt.y * .8) * (wall ? 1. : .3));
  float close = 1. - smoothstep(60., 420., dist), seam = 0.;
  if (wall) {                                       // 下半截蜡薄的地方，还看得出一层层的石头
    float row = y / 6.2 + (n1(vec2(a * .5, y * .001)) - .5) * .3, rr = fract(row), col = fract(a * 7.3 + floor(row) * .5 + dice(vec2(floor(row), 3.)));
    float wy = fwidth(row) * 1.2 + .014, wx = (abs(ax.x) + abs(ax.y)) * 8.8 + .01;
    seam = max(1. - smoothstep(0., wy, min(rr, 1. - rr)), 1. - smoothstep(0., wx, min(col, 1. - col)));
    seam *= (1. - smoothstep(130., 330., y)) * close * (1. - smoothstep(.22, .5, bulge)) * .7;
  }
  float d = dot(n, uSun), lit = pow(clamp(d * .72 + .28, 0., 1.), 1.7);
  float wet = pow(max(dot(n, normalize(uSun + V)), 0.), 38.) * (1. - uRise * .7);
  float top = smoothstep(400., 505., y);
  lit = mix(lit, .5 + .35 * lit, top * .5);         // 越靠近塔顶的火，暗处越站不住
  float v = mix(.02, .78, lit) * mix(wall ? .42 : .8, wall ? 1.12 : 1., smoothstep(.0, .62, bulge)) * (1. - seam) + wet * .2;
  v += pow(1. - clamp(dot(n, V), 0., 1.), 4.) * .32 * air(-V);
  if (vK > .5 && vK < 1.5) v = v * .62 + .03 * max(n.y, 0.);
  if (vK > 1.5 && vK < 2.5) v *= .42;
  if (wall && h < 14.) { float k = 1.; ${eaveShade} v *= mix(.12, 1., k); }                    // 檐底下压暗
  if (wall && h > 14. && h < 29.8) {                // 二层风廊：一列绕着往上的小洞
    float k0 = floor((h - ${f(HOLES.from)}) / ${f(HOLES.step)} + .5);
    for (float i = -1.; i < 2.; i += 1.) {
      float k = k0 + i; if (k < 0. || k > ${f(HOLES.count - 1)}) continue;
      float da = a - (TAU / 4. - (k * ${f(HOLES.turn)} ${HOLES.start < 0 ? '-' : '+'} ${f(Math.abs(HOLES.start))})); da -= TAU * floor(da / TAU + .5);
      vec2 q = vec2(da * r, (h - ${f(HOLES.from)} - k * ${f(HOLES.step)}) * 10.5);
      float arch = q.y > .9 ? length(vec2(q.x, q.y - .9)) - 1.15 : max(abs(q.x) - 1.15, -2.4 - q.y), w = abs(ay.x) + abs(ay.y) + .02;
      v = mix(v, .006, 1. - smoothstep(-w, w, arch));
      v += .16 * lit * (1. - smoothstep(0., .2 + w, abs(arch - .2))) * close;
    }
  }
  float da = a - uMe.x; da -= TAU * floor(da / TAU + .5); vec2 off = vec2(da * r, y - uMe.y);      // 离“你”多远
  if (wall && uMe.w > 0.) v = mix(v, .2 + v * .85, smoothstep(8., 1., length(off * vec2(1., .8))) * .85 * uMe.w);      // 你背后那一块墙总是亮的，不然黑影子贴在黑缝上看不见
  if (wall && y > 4. && y < 478.) {                 // 人死后变成影子，贴在塔壁上往上爬：低处密，高处稀
    float cols = y < 137. ? 64. : 30., wide = r * TAU / cols, col = floor(a / TAU * cols), luck = dice(vec2(col, 1.7 + cols));
    float pace = luck < .34 ? 0. : .035 + .075 * luck, up = y / 3.6 - uTime * pace + luck * 61., row = floor(up), z = dice(vec2(col, row));
    if (z < mix(.8, .05, smoothstep(6., 440., y)) * smoothstep(478., 440., y) && fwidth(up) < 1.) {
      float big = .8 + .3 * dice(vec2(row, col)), way = z * 97. - floor(z * 97.) > .5 ? 1. : -1.;
      vec2 k = vec2(way / 1.56, 1. / 2.73) / big, q = vec2((fract(a / TAU * cols) - .5 + (dice(vec2(col, row + 9.)) - .5) * .3) * wide, (fract(up) - .5) * 3.6) * k + .5;
      float m = folk(q, floor(dice(vec2(row + 3., col)) * 2.99), floor(uTime * pace * 35. + luck * 12.), vec2(ax.x * r, ay.x) * k, vec2(ax.y * r, ay.y) * k);
      if (uMe.w > 0.) m *= smoothstep(1.3, 2.6, length(off * vec2(1., .7)));      // 别跟你叠在一起
      v *= 1. - m * mix(.86, .5, smoothstep(40., 420., y)) * mix(.4, 1., close);
    }
    if (uMe.w > 0.) {                               // 读这一页的你，也在爬
      vec2 k = vec2(1. / 1.56, 1. / 2.73) / 1.25, q = off * k + .5;
      v = mix(v, .003, folk(q, 0., uMe.z, vec2(ax.x * r, ay.x) * k, vec2(ax.y * r, ay.y) * k) * uMe.w);
    }
  }
  // 雾：远看从塔脚漫上来，近看只有薄薄一层
  float thick = 1. - exp(-dist * mix(.0016, .00062, uFar));
  float sink = uFar * (1. - smoothstep(-20., 128., y - 60. * (n1(vec2(vP.x * .0042 + uTime * .0008, .2)) - .5)));
  float veil = max(thick, sink);
  vec3 col = vec3(mix(v, air(-V) * mix(1., 1.12, uFar), veil));
  // 塔顶的火：只有一盏灯那么大
  vec3 L = uFire - vP; float r2 = dot(L, L); L *= inversesqrt(r2);
  float warm = (vK > 2.5 ? 1.15 : .5) * (clamp(dot(n, L), 0., 1.) * .85 + .15) / (1. + r2 / 120.) + .12 / (1. + r2 / 520.);
  col += vec3(1., .6, .26) * warm * (1. - veil * .5);
  o = vec4(col, alpha);
}`],

  // 横在塔腰的云、塔脚的雾：一张大软片，边上被噪声啃掉
  veil: [CARD, `${COMMON}
in vec2 vQ; in vec3 vP; uniform vec4 uLook; out vec4 o;      // x 浓淡，y 花纹多密，z 往哪边飘，w 亮多少
void main(){
  vec2 p = vec2(vQ.x * uLook.y + uLook.z * uTime, vQ.y * uLook.y * .1);
  float w = n1(p * .55 + .17), c = n1(p + w * .16) * .5 + n2(p * vec2(1.3, 1.5) + w * .2) * .32 + n2(p * 3.1) * .18;
  float body = (1. - abs(vQ.y + (w - .5) * .5)) * smoothstep(1., .45, abs(vQ.x));
  float al = smoothstep(.12, .72, body * 1.25 - (1. - c) * .75) * uLook.x;
  o = vec4(vec3(air(normalize(vP - uCam)) * uLook.w * (.72 + .5 * c)), al);
}`],

  thread: [`${COMMON}
layout(location=0) in vec4 aP; uniform mat4 uVP; out float vA; void main(){ vA = aP.w; gl_Position = uVP * vec4(aP.xyz, 1.); }`, `${COMMON}
in float vA; uniform float uK; out vec4 o; void main(){ o = vec4(vec3(.8), vA * uK); }`],

  fire: [CARD, `${COMMON}
in vec2 vQ; in vec3 vP; uniform vec2 uK; out vec4 o;          // x 光晕多亮，y 火苗在这张片子里占多大
void main(){
  float r = length(vQ), halo = pow(max(0., 1. - r), 4.) * .5 + pow(max(0., 1. - r), 12.) * .85;
  vec2 q = vQ / uK.y; q.y -= .15;
  float w = .46 * sqrt(max(0., (q.y + 1.)) * .9) * pow(clamp(1. - (q.y + 1.) / 2.5, 0., 1.), .8) * 1.28;
  float e = fwidth(q.x) * 1.2 + .03, flame = q.y < -1. || q.y > 1.5 ? 0. : 1. - smoothstep(w - e, w + e, abs(q.x));
  o = vec4(vec3(1., .55, .2) * halo * uK.x + mix(vec3(1., .72, .36), vec3(1., .97, .88), smoothstep(.9, -.7, q.y)) * flame * 1.1, 1.);
}`],

  // 崖头、草、崖上站着的他：全黑
  cliff: [`${COMMON}
layout(location=0) in vec4 aP; uniform vec4 uPut; uniform float uAspect; out float vY;     // uPut：崖尖在哪（横、竖）、放多大
void main(){
  float gust = sin(uTime * 1.3 + aP.w + aP.x * 9.) * .6 + sin(uTime * 2.9 + aP.w * 2.) * .25 - .35;
  vec2 p = uPut.xy + (aP.xy + vec2(gust * aP.z, -abs(gust) * aP.z * .22)) * uPut.z; vY = aP.y;
  gl_Position = vec4(p.x / uAspect * 2. - 1., p.y * 2. - 1., 0., 1.);
}`, `${COMMON}
in float vY; out vec4 o; void main(){ o = vec4(vec3(.004), 1.); }`],
  hero: [`${COMMON}
uniform vec4 uBox; uniform float uAspect; out vec2 vQ;        // 左下角和宽高，拿屏幕的高当 1
void main(){ vQ = vec2(gl_VertexID & 1, gl_VertexID >> 1); vec2 p = uBox.xy + vQ * uBox.zw; gl_Position = vec4(p.x / uAspect * 2. - 1., p.y * 2. - 1., 0., 1.); }`, `${COMMON}
in vec2 vQ; uniform sampler2D uHero; uniform float uStep; out vec4 o;
void main(){ vec2 q = vec2(mod(uStep, 8.), floor(uStep / 8.)); o = vec4(vec3(.004), texture(uHero, (q + vec2(vQ.x, 1. - vQ.y)) / vec2(8., 4.)).r); }`],

  rain: [`${COMMON}
uniform mat4 uVP; uniform vec2 uSize; uniform vec3 uRight, uAhead; out float vA, vE;
float dice(float n){ return fract(sin(n * 127.1) * 43758.5453); }
void main(){
  float id = float(gl_InstanceID), k = float(gl_VertexID & 1), e = float(gl_VertexID >> 1);
  vec3 box = vec3(70., 46., 60.), p = vec3(dice(id + .1), dice(id + .37), dice(id + .73)) * box;
  float speed = 27. + 9. * dice(id + .91), len = .9 + 1.1 * dice(id + .55);
  p.xy -= uTime * speed * vec2(.12, 1.);
  vec3 q = mod(p - vec3(0., uCam.y, 0.), box) - box * .5; q.z = q.z + box.z * .5 + 6.;
  vec3 head = uCam + uRight * q.x * (.4 + q.z * .03) + vec3(0., q.y * (.4 + q.z * .03), 0.) + uAhead * q.z;
  vec4 A = uVP * vec4(head, 1.), B = uVP * vec4(head + uRight * len * .12 + vec3(0., len, 0.), 1.), C = mix(A, B, e);
  vec2 dir = normalize((B.xy / B.w - A.xy / A.w) * uSize), across = vec2(-dir.y, dir.x);
  C.xy += across * (k - .5) * clamp(uSize.y / 900. * 22. / q.z, .8, 2.6) * 2. / uSize * C.w;
  gl_Position = C; vE = e; vA = clamp(11. / q.z, .1, .75);
}`, `${COMMON}
in float vA, vE; uniform float uK; out vec4 o; void main(){ o = vec4(vec3(.85), vA * uK * smoothstep(0., .3, vE) * (1. - smoothstep(.4, 1., vE)) * .55); }`],

  // 胶片：细颗粒，一秒换 15 次；四角压暗
  film: [FULL, `${COMMON}
in vec2 vP; uniform float uTick, uGrain; out vec4 o;
void main(){
  float g = texelFetch(uNoise, ivec2(mod(gl_FragCoord.xy + vec2(uTick * 73., uTick * 151.), 256.)), 0).b;
  vec2 q = vP * vec2(.62, .7); float dark = smoothstep(.22, 1.2, dot(q, q)) * .5, k = abs(g - .5) * .11 * uGrain;
  o = vec4(vec3(g > .5 ? k : 0.), 1. - (1. - dark) * (1. - k));
}`],
};
