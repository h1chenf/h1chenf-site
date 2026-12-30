// 牛角片：煮软了压平、刮薄，弯过来当灯罩。一片一片搭着，搭缝拿黑铁丝一针一针缝上。
// 贴图里的蓝（别的件写湿痕的那一格）在这儿写的是透光几成：1 最透，0 不透。点着了多亮由着色器 lamp_horn.gdshader 照火苗在哪儿现算。
// 用它的 .cpp：先写 BOX、CELL、LOW，再 #define OWNED、包 goods.hpp，然后写：
//   HOLD(y)        罩子在这个高度的半径（当中那层）
//   LEAF[]         几片：从哪个角到哪个角（弧度，0 朝右，往镜头这边转），上下到哪儿
//   GAP            砸掉的那一块：在哪个角、多高、多大；裂缝都从这儿往外走
// 再包这一份，build() 里写 put(h, leaf(p, i))。
#pragma once

struct leaf_ { float a, b, lo, hi; int id; };
struct gap_ { float at, y, r; int id; float turn; };                        // 在哪个角、多高、多大；第几种样子；裂缝整个转多少
static float HOLD(float y);
extern const leaf_ LEAF[]; extern const int LEAVES; extern const gap_ GAP;
static const float SHELL = 0.0019f;                                      // 角片一半厚

static inline float gap_d(float s, float y) {                              // 离砸掉的那块多远（负的在洞里）：几条直茬围成的，不是圆窟窿
	float x = s, z = y - GAP.y, d = -9.0f;
	for (int i = 0; i < 6; i++) { float g = i * 1.0472f + 0.55f * (rnd1(i + GAP.id * 9, 881) - 0.5f), r = GAP.r * (0.62f + 0.62f * rnd1(i + GAP.id * 9, 882)); d = std::fmax(d, x * std::cos(g) + z * std::sin(g) * 0.80f - r); }
	return d + 0.0007f * gn(V(s * 260.0f, y * 260.0f, 0.5f), 883);
}
static hit leaf(v3 p, int i) {
	const leaf_& k = LEAF[i]; hit h; h.mat = 20; h.id = k.id; float r = std::sqrt(p.x * p.x + p.z * p.z), y = p.y, R = HOLD(y);
	float mid = 0.5f * (k.a + k.b), half = 0.5f * (k.b - k.a), a = wrapped(std::atan2(p.z, p.x) - mid), u = a / half, off = 0.0026f * u;                    // 一边搭在外头，一边压在里头
	float wa = 0.0022f * gn(V(y * 31.0f, k.id * 3.0f, 0.5f), 884), wb = 0.0024f * gn(V(a * 14.0f, k.id * 3.0f, 7.5f), 885), side = std::fabs(a) * R - half * R + wa, ends = std::fmax(k.lo - y, y - k.hi) + wb;
	float skin_ = std::fabs(r - R - off - 0.0012f * gn(V(a * 5.0f, y * 24.0f, k.id), 886)) - SHELL, d = smax(skin_, smax(side, ends, 0.0120f), 0.0012f);
	if (i == 0) { float s = wrapped(std::atan2(p.z, p.x) - GAP.at) * R; if (std::fabs(s) < 0.06f && std::fabs(y - GAP.y) < 0.06f) d = std::fmax(d, -gap_d(s, y)); }
	h.d = d * 0.90f; h.t = y; h.a = std::atan2(p.z, p.x); h.b = (r - R - off) / SHELL; h.L = -side; h.W = -ends; return h;
}
// 裂缝：从砸掉的那块往外，走几段直的。返回离最近那条多远，*along 离洞多远（米）
static float crack_d(float s, float y, float* along) {
	static const float DIR[4] = {2.30f, 4.35f, 0.55f, 1.35f}, LONG[4] = {0.075f, 0.060f, 0.030f, 0.042f}; float best = 9.0f; *along = 9.0f;
	for (int j = 0; j < 4; j++) { float g = DIR[j] + GAP.turn; float x0 = 0, y0 = GAP.y, seg_ = LONG[j] / 4.0f; for (int q = 0; q < 4; q++) { float gg = g + 0.75f * (rnd1(j * 7 + q + GAP.id * 50, 887) - 0.5f), x1 = x0 + seg_ * std::cos(gg), y1 = y0 + seg_ * std::sin(gg) * 1.15f, ex = x1 - x0, ey = y1 - y0, wx = s - x0, wy = y - y0, t = sat((wx * ex + wy * ey) / (ex * ex + ey * ey)), d = std::sqrt(sqr(wx - ex * t) + sqr(wy - ey * t)) + 0.0004f * (q + t); if (d < best) { best = d; *along = (q + t) * seg_ / LONG[j]; } x0 = x1; y0 = y1; } }
	return best;
}
// 针脚：搭缝上一针一针的黑铁丝；还有一条裂缝上补了四针
static float stitch_d(v3 p, const hit& q) {
	float best = 9.0f, R = HOLD(p.y), th = std::atan2(p.z, p.x);
	for (int i = 0; i < LEAVES; i++) { const leaf_& k = LEAF[i]; float s = wrapped(th - k.b) * R + 0.0085f; if (std::fabs(s) > 0.016f) continue; float step = 0.0190f, u = (p.y - k.lo - 0.010f) / step, c = std::floor(u + 0.5f), y = (u - c) * step; if (c < 0 || c * step > k.hi - k.lo - 0.016f || rnd1((int)c + i * 40, 888) < 0.10f) continue; float lean = 0.5f * (rnd1((int)c + i * 40, 889) - 0.5f), e = y - lean * s; best = std::fmin(best, std::sqrt(sqr(e) + sqr(std::fmax(std::fabs(s) - 0.0052f, 0.0f))) - 0.00115f); }
	{ float s = wrapped(th - GAP.at) * R; if (std::fabs(s) < 0.09f) for (int j = 0; j < 4; j++) { float t = (j + 1.1f) / 5.2f, g = 2.30f + GAP.turn, cx = 0.075f * t * std::cos(g), cy = GAP.y + 0.075f * 1.15f * t * std::sin(g), nx = std::sin(g), ny = -std::cos(g), ex = s - cx, ey = p.y - cy, a = ex * nx + ey * ny, b = -ex * ny + ey * nx; best = std::fmin(best, std::sqrt(sqr(b) + sqr(std::fmax(std::fabs(a) - 0.0060f, 0.0f))) - 0.0011f); } }
	return best;
}
// ==== 往下只管细处和颜色 ====
static float own_in(v3 p, const hit& q) {
	float R = HOLD(p.y), s = q.a * R, grain = 0.00022f * gn(V(s * 520.0f + 9.0f * gn(V(s * 20.0f, p.y * 9.0f, q.id), 891), p.y * 16.0f, q.id), 892) + 0.00016f * gn(V(s * 190.0f, p.y * 7.0f, q.id + 4.0f), 893);
	float nick = 0.0006f * step01(0.52f, 0.62f, gn(V(s * 90.0f, p.y * 90.0f, q.id), 894)), along, c = q.id == LEAF[0].id ? crack_d(wrapped(q.a - GAP.at) * R, p.y, &along) : 9.0f;
	float st = q.b > 0 ? stitch_d(p, q) : 9.0f; return grain + nick + 0.0012f * step01(0.0011f, 0.0003f, c) - 0.0012f * step01(0.0004f, -0.0008f, st);
}
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) {
	float R = HOLD(p.y), s = q.a * R, along;
	float warp = gn(V(s * 18.0f, p.y * 6.0f, q.id * 2.0f), 895), streak = gn(V(s * 210.0f + 10.0f * warp, p.y * 8.0f, q.id), 896), fine = gn(V(s * 620.0f + 16.0f * warp, p.y * 18.0f, q.id), 897), cloud = fbm(V(s * 26.0f + 3.0f * warp, p.y * 13.0f, q.id * 3.0f), 3, 898);
	float thru = 0.72f + 0.10f * streak + 0.05f * fine + 0.20f * cloud;                                     // 一丝丝顺着长，一团团深浅
	thru *= mix(0.62f, 1.0f, step01(0.0f, 0.0085f, std::fmin(q.L, q.W)));                                     // 边上没刮薄
	float over = 0; for (int i = 0; i < LEAVES; i++) { const leaf_& k = LEAF[i]; float o = wrapped(q.a - k.b) * R; if (p.y > k.lo && p.y < k.hi) over = std::fmax(over, step01(-0.0175f, -0.0160f, o) * step01(0.0005f, -0.0010f, o)); }
	thru *= mix(1.0f, 0.58f, over);                                                                             // 搭了两层
	float top = LEAF[0].hi, low = LEAF[0].lo, soot = step01(top - 0.075f, top - 0.004f, p.y + 0.016f * gn(V(s * 34.0f, p.y * 10.0f, 0.5f), 899)); thru *= mix(1.0f, 0.42f, soot);          // 上头熏黑
	thru *= mix(1.0f, 0.66f, step01(low + 0.040f, low + 0.002f, p.y + 0.010f * gn(V(s * 40.0f, 0.5f, q.id), 900)));                                                            // 底下积了灰和油垢
	float drip = step01(0.10f, 0.45f, gn(V(s * 70.0f, p.y * 2.2f, 5.5f), 901)); thru *= 1.0f - 0.16f * drip;
	float c = q.id == LEAF[0].id ? crack_d(wrapped(q.a - GAP.at) * R, p.y, &along) : 9.0f, line = step01(0.0010f, 0.0003f, c), glow_ = step01(0.0042f, 0.0012f, c) * (1.0f - line); thru = mix(thru * (1.0f + 0.22f * glow_), 0.16f, line);
	float st = q.b > 0 ? stitch_d(p, q) : 9.0f, wire = step01(0.0004f, -0.0003f, st), pin = 0; thru *= 1.0f - wire; thru *= mix(1.0f, 0.75f, step01(0.0030f, 0.0004f, st)); (void)pin;
	float t = 0.17f * (1.0f + 0.34f * cloud + 0.20f * streak + 0.10f * fine) * mix(1.0f, 0.55f, soot) * (1.0f + 0.5f * edge) * mix(1.0f, 0.62f, drip); a = V(1.12f, 1.0f, 0.78f) * t; a = mix(a, V(0.020f, 0.020f, 0.020f), std::fmax(wire, 0.8f * line));
	rough = mix(0.30f + 0.10f * cloud + 0.25f * step01(0.2f, 0.5f, gn(V(s * 60.0f, p.y * 60.0f, 3.5f), 902)), 0.45f, wire); damp = sat(thru);
}
