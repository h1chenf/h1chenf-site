// 首页背后那一整片夜雨。原生 WebGL2，不靠外部库，也不下载模型。
// const s = createScene(canvas, { hero, folk });  s.resize(宽, 高, 倍率);  s.draw({ view: 'far' | 'climb', time, rise, push, px, py, step });
import { FIRE_Y, CLIFF, axisAt, radiusAt, buildTower, buildPeaks, buildThreads, buildCliff, cross, dot, unit } from './shape.js';
import { noiseMap, waxMap } from './paint.js';
import { PROGRAMS } from './shaders.js';

const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

// ───────── 矩阵（竖着存） ─────────
function mul(a, b) {
  const o = new Float32Array(16);
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
  return o;
}
// 能移轴的镜头：抬头看塔时把取景框往上挪，不转镜头，竖线不会倒
const frustum = (l, r, b, t, n, f) => new Float32Array([2 * n / (r - l), 0, 0, 0, 0, 2 * n / (t - b), 0, 0, (r + l) / (r - l), (t + b) / (t - b), -(f + n) / (f - n), -1, 0, 0, -2 * f * n / (f - n), 0]);
function look(eye, to) {
  const z = unit([eye[0] - to[0], eye[1] - to[1], eye[2] - to[2]]), x = unit(cross([0, 1, 0], z)), y = cross(z, x);
  return { x, y, z, m: new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, eye), -dot(y, eye), -dot(z, eye), 1]) };
}
// 从屏幕上一点反推往哪边看：移轴投影和转动都好倒，直接写出来
function unproject(p, v) {
  const near = [1 / p[0], 0, 0, 0, 0, 1 / p[5], 0, 0, 0, 0, 0, 1 / p[14], p[8] / p[0], p[9] / p[5], -1, p[10] / p[14]];
  const [x, y, z] = [v.x, v.y, v.z], e = v.eye;
  return mul(new Float32Array([...x, 0, ...y, 0, ...z, 0, ...e, 1]), new Float32Array(near));
}

export function createScene(canvas, pictures = {}) {
  const gl = canvas.getContext('webgl2', { antialias: true, alpha: false, powerPreference: 'high-performance' });
  if (!gl) return null;

  const compile = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return s; };
  const progs = {};
  for (const [name, [vs, fs]] of Object.entries(PROGRAMS)) {
    const p = gl.createProgram(), a = compile(gl.VERTEX_SHADER, vs), b = compile(gl.FRAGMENT_SHADER, fs);
    gl.attachShader(p, a); gl.attachShader(p, b); gl.linkProgram(p);
    progs[name] = { p, a, b };
  }
  for (const [name, q] of Object.entries(progs)) {   // 一起编译完再一个个问，显卡能并着干
    if (!gl.getProgramParameter(q.p, gl.LINK_STATUS)) throw new Error(`${name}: ${gl.getShaderInfoLog(q.a) || ''}${gl.getShaderInfoLog(q.b) || ''}${gl.getProgramInfoLog(q.p) || ''}`);
    q.u = {};
    for (let i = 0, n = gl.getProgramParameter(q.p, gl.ACTIVE_UNIFORMS); i < n; i++) { const u = gl.getActiveUniform(q.p, i).name; q.u[u] = gl.getUniformLocation(q.p, u); }
  }

  const mesh = (data, parts) => {                    // parts：每个属性几个数
    const vao = gl.createVertexArray(), stride = parts.reduce((a, b) => a + b, 0); let o = 0;
    gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
    parts.forEach((n, i) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, stride * 4, o * 4); o += n; });
    return { vao, count: data.length / stride };
  };
  const tower = mesh(buildTower(), [3, 3, 1]), peaks = mesh(buildPeaks(), [3, 3]), threads = mesh(buildThreads(), [4]), cliff = mesh(buildCliff(), [4]), none = gl.createVertexArray();

  const aniso = gl.getExtension('EXT_texture_filter_anisotropic');
  const texture = (slot, fill, wrap) => {
    gl.activeTexture(gl.TEXTURE0 + slot); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    const send = (f) => { gl.activeTexture(gl.TEXTURE0 + slot); f(); gl.generateMipmap(gl.TEXTURE_2D); };
    send(fill);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrap);
    if (aniso) gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, 8);
    return send;
  };
  const raw = ({ size, px }) => gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, size[0], size[1], 0, gl.RGBA, gl.UNSIGNED_BYTE, px);
  const blank = { size: [1, 1], px: new Uint8Array(4) };
  const slots = { noise: 0, wax: 1, folk: 2, hero: 3 };
  texture(slots.noise, () => raw(noiseMap()), gl.REPEAT);
  texture(slots.wax, () => raw(waxMap()), gl.REPEAT);
  for (const name of ['folk', 'hero']) {             // 影子和他是两张小图，到了再换上
    const send = texture(slots[name], () => raw(blank), gl.CLAMP_TO_EDGE);
    pictures[name]?.then((im) => send(() => gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im))).catch(() => {});
  }

  const fire = [axisAt(FIRE_Y), FIRE_Y, 0];
  let W = 1, H = 1;
  function resize(w, h, scale) {
    W = Math.max(1, Math.round(w * scale)); H = Math.max(1, Math.round(h * scale));
    if (canvas.width !== W) canvas.width = W;
    if (canvas.height !== H) canvas.height = H;
  }

  function camera(s) {
    const asp = W / H, wide = smooth(0.62, 1.5, asp);                                       // 0 是竖着的手机，1 是横屏
    if (s.view === 'far') {
      const dist = 1010 - 220 * s.push, eye = [-150 + s.px * 9, 12 + s.py * 3 + 30 * s.push, dist], v = look(eye, [eye[0], eye[1], 0]);
      const low = -0.115 + 0.03 * s.push, tall = 0.735, w = tall * asp, mid = (axisAt(300) - eye[0]) / dist, left = mid - w * (0.635 + 0.055 * wide);
      return { v: { ...v, eye }, p: frustum(left, left + w, low, low + tall, 1, 6000) };
    }
    const y = 9 + (FIRE_Y - 6) * s.rise, near = smooth(0, 1, s.rise), turn = -2.5 * (1 - near) + s.px * 0.05, x = axisAt(y), far = radiusAt(Math.min(y, 440)) + 44 - 4 * near;
    const eye = [x + Math.sin(turn) * far, y + s.py * 1.5, Math.cos(turn) * far], v = look(eye, [x, y, 0]);
    const tall = 0.58 * (1 + 0.5 * (1 - wide)), w = tall * asp, mid = -w * 0.2 * wide, tilt = 0.1 * (1 - near);
    return { v: { ...v, eye }, p: frustum(mid - w / 2, mid + w / 2, tilt - tall / 2, tilt + tall / 2, 1, 6000), y, turn, near };
  }

  function draw(s) {
    const cam = camera(s), { v, p } = cam, { eye } = v, vp = mul(p, v.m), far = s.view === 'far', rise = far ? 0 : s.rise, asp = W / H;
    const ahead = v.z.map((q) => -q), sun = far ? unit([0.8, 0.3, 0.34]) : unit([0, 1, 2].map((i) => v.x[i] * (1.05 - 0.55 * cam.near) + (i === 1 ? 0.42 : 0) + v.z[i] * (0.3 + 0.4 * cam.near)));
    let u;
    const use = (name) => {
      gl.useProgram(progs[name].p); u = progs[name].u;
      gl.uniform1i(u.uNoise, slots.noise); gl.uniform1i(u.uWax, slots.wax); gl.uniform1i(u.uFolk, slots.folk); gl.uniform1i(u.uHero, slots.hero);
      gl.uniform3fv(u.uCam, eye); gl.uniform1f(u.uTime, s.time); gl.uniform1f(u.uRise, rise); gl.uniform1f(u.uFar, far ? 1 : 0);
      gl.uniformMatrix4fv(u.uVP, false, vp); gl.uniform2f(u.uSize, W, H); gl.uniform1f(u.uAspect, asp);
    };
    const solid = (on) => { (on ? gl.disable : gl.enable).call(gl, gl.BLEND); gl.depthMask(on); };
    const card = (n = 4) => { gl.bindVertexArray(none); gl.drawArrays(gl.TRIANGLE_STRIP, 0, n); };
    const veil = (at, w, h, shade) => { gl.uniform3fv(u.uAt, at); gl.uniform3fv(u.uX, v.x.map((q) => q * w)); gl.uniform3f(u.uY, 0, h, 0); gl.uniform4fv(u.uLook, shade); card(); };

    gl.viewport(0, 0, W, H); solid(true); gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.disable(gl.DEPTH_TEST); use('sky'); gl.uniformMatrix4fv(u.uInv, false, unproject(p, v)); card(3);
    gl.enable(gl.DEPTH_TEST); use('peaks'); gl.bindVertexArray(peaks.vao); gl.drawArrays(gl.TRIANGLES, 0, peaks.count);

    if (far) {
      solid(false); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      use('veil'); veil([-200, 90, -520], 1900, 130, [0.8, 1.1, -0.0011, 1.05]); veil([150, 338, -160], 760, 60, [0.55, 0.9, 0.0014, 2.6]);
      use('thread'); gl.uniform1f(u.uK, 0.42); gl.bindVertexArray(threads.vao); gl.drawArrays(gl.LINES, 0, threads.count);
      solid(true);
    }

    gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE); use('tower');
    gl.uniform3fv(u.uFire, fire); gl.uniform3fv(u.uSun, sun);
    if (far) gl.uniform4f(u.uMe, 0, 0, 0, 0); else gl.uniform4f(u.uMe, cam.turn - 0.03, cam.y + 0.5, s.step || 0, 1 - smooth(0.84, 0.89, rise));
    gl.bindVertexArray(tower.vao); gl.drawArrays(gl.TRIANGLES, 0, tower.count); gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE);

    solid(false); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); use('veil');
    if (far) {
      veil([20, 322, 74], 640, 42, [0.92, 0.75, 0.0019, 2.9]);
      veil([-60, 30, 120], 1000, 82, [0.95, 1.2, 0.0013, 1.12]); veil([140, -6, 430], 760, 52, [0.9, 1.5, -0.0018, 0.8]);
    } else for (const [y, k] of [[60, 0.7], [312, 1], [348, 1.1], [420, 0.7]]) veil([axisAt(y) + v.z[0] * (radiusAt(y) + 12), y, v.z[2] * (radiusAt(y) + 12)], 80, 15, [0.6 * k, 0.8, 0.004, 1.7]);

    // 火不晃不灭，只有光晕，不闪
    gl.blendFunc(gl.ONE, gl.ONE); use('fire'); const big = far ? 92 : 40;
    gl.uniform3fv(u.uAt, fire); gl.uniform3fv(u.uX, v.x.map((q) => q * big)); gl.uniform3fv(u.uY, v.y.map((q) => q * big)); gl.uniform2f(u.uK, far ? 0.85 : 0.7, far ? 0.062 : 0.032); card();

    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.disable(gl.DEPTH_TEST);
    if (far) {                                       // 崖头上看塔的他
      const tip = Math.min(0.66, Math.max(0.27, asp * 0.36)) + s.px * 0.006, base = -0.02 - s.push * 0.62, size = 1 + s.push * 0.5, m = 0.077 * size;   // 一米占多少屏高
      use('cliff'); gl.uniform4f(u.uPut, tip, base, size, 0); gl.bindVertexArray(cliff.vao); gl.drawArrays(gl.TRIANGLES, 0, cliff.count);
      const k = m / 128, foot = [tip + CLIFF.stand * size, base + CLIFF.top * size - 0.003];
      use('hero'); gl.uniform4f(u.uBox, foot[0] - 34 * k, foot[1] - 4 * k, 160 * k, 232 * k); gl.uniform1f(u.uStep, Math.floor(s.time * 12) % 32); card();
    }

    const wet = far ? 1 : 1 - smooth(0.08, 0.86, rise), drops = Math.round(1100 * wet * Math.min(1.2, 0.4 + asp * 0.4));      // 越往上雨越稀，塔顶没有雨
    if (drops) { use('rain'); gl.uniform3fv(u.uRight, v.x); gl.uniform3fv(u.uAhead, ahead); gl.uniform1f(u.uK, 0.4 + 0.6 * wet); gl.bindVertexArray(none); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, drops); }
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); use('film'); gl.uniform1f(u.uTick, Math.floor(s.time * 15) % 97); gl.uniform1f(u.uGrain, s.grain ?? 1); card(3);
  }
  return { gl, resize, draw };
}
