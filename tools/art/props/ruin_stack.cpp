// 没砌完的石料垛：打好了的方石头码在两根垫木上，四面都凿平了，边上留着夹钳咬的小坑，等着砌。没人来砌。
// 右边那根垫木泡软了，陷下去，整垛往右歪，一块一块往外滑：最上头那块滑出来，歪着搭在下一层的肩上；第二层右头那块整个溜下来，一头杵在地上，斜靠着垛子。
// 刚凿好就停了工，棱是利的，直的就是直的；只有滑下来的那三块各磕掉一个角。最右边还有一块在滚木上，推到半路停了：它只劈开、没凿，上沿一排劈石头的楔眼。
#include "core.hpp"
static const box BOX = {{-1.74f, -0.14f, -0.92f}, {2.18f, 1.62f, 1.02f}};
#ifndef CELL
#define CELL 0.0055f
#endif
#include "erode.hpp"
#define WOODY
#define MARKS
#define NICKS 60
#define NICK_AT(s, q) ((s).seed == RAW_BLOCK ? 1.0f : ((s).kind == 0 ? 0.0f : 1.0f))      // 只有劈开没凿的那块、垫木上才随手敲；凿好的那些只掉角
#define WASH 0.10f
enum { RAW_BLOCK = 8890 };
#define prepare rained                  // 淋雨那套照走，走完再把凿好的几块的棱补利，见 prepare()
#include "rubble.hpp"
#undef prepare

static const v3 HINGE = {-1.12f, 0.13f, 0.0f};                                                        // 左边那根垫木的顶：整垛绕着它往右歪
static const float LEAN = -4.6f;
// 棱上磕掉的：装车、卸车、撬棍别的，一块石头十来处，有的一小口，有的连着崩下去一溜。真从形上拿掉，影子的边才不是一条直线
static float gnawed(const ash& s, v3 q, v3 u, float d) {
	const float a = s.r.x - std::fabs(q.x), b = s.r.y - std::fabs(q.y), c = s.r.z - std::fabs(q.z), lo = std::fmin(a, std::fmin(b, c)), hi = std::fmax(a, std::fmax(b, c));
	if (d > 0.04f || a + b + c - lo - hi > 0.12f) return d;                                             // 离哪条棱都远
	const float R[3] = {s.r.x, s.r.y, s.r.z}, Q[3] = {q.x, q.y, q.z};
	for (int k = 0; k < 17; k++) {
		auto r = [&](int i) { return rnd1(k * 7 + i, s.seed + 600); };
		const int e = (int)(11.99f * r(0)), ax = e / 4, i = (ax + 1) % 3, j = (ax + 2) % 3;                // 十二条棱里的哪一条
		const float si = e & 1 ? 1.0f : -1.0f, sj = e & 2 ? 1.0f : -1.0f, big = sqr(r(1)), deep = 0.012f + 0.038f * big, half = deep * (2.2f + 3.8f * r(2)), along = Q[ax] - (2.0f * r(3) - 1.0f) * 0.94f * R[ax];
		if (std::fabs(along) > half * 1.4f) continue;
		const float lean = 0.30f + 0.40f * r(4), l = std::hypot(lean, 1.0f - lean), skew = 0.35f * (r(5) - 0.5f);      // 口子朝哪边斜
		const float f = ((Q[i] * si - R[i]) * lean + (Q[j] * sj - R[j]) * (1.0f - lean)) / l + skew * along + deep * (1.0f - sqr(along / half)) + 0.30f * deep * gn(u * (0.9f / deep), 604) + 0.0035f * chips(u, 0.028f, 606);
		if (f > d - 0.003f && r(6) < 0.4f) TORN = std::fmin(TORN, std::fabs(f));                              // 有几处是后来磕的，颜色浅
		d = smax(d, f, 0.0025f);
	}
	return d;
}
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.kind != 0) return d;
	if (s.seed == RAW_BLOCK) d = gnawed(s, q, u, d);
	else {                                                                                                // 凿好的：六个面平的、棱直的，自己重算一遍，不用乱石那套随手磕角的
		const float un = 0.0024f * gn(u * 2.7f, 501) + 0.0011f * gn(u * 9.0f, 502), x = std::fabs(q.x) - s.r.x + un, y = std::fabs(q.y) - s.r.y + un, z = std::fabs(q.z) - s.r.z + un;
		const float w = s.wear * (0.6f + 0.9f * sat(gn(u * 6.0f, 503) + 0.4f)) + 0.0012f * chips(u, 0.024f, 504);
		d = smax(std::fmax(x, std::fmax(y, z)), std::fmax(x + y, std::fmax(y + z, x + z)) * 0.70710678f + w, 0.0015f);
	}
	static const struct { int seed; float x, y, z, big; } GONE[] = {{8131, 1, -1, 1, 0.105f}, {8201, 1, 1, 1, 0.085f}, {8203, -1, 1, 1, 0.095f}};      // 滑下来磕掉的角，就这三处
	for (const auto& g : GONE) if (g.seed == s.seed) {
		const v3 n = norm(V(g.x * (0.55f + 0.5f * rnd1(s.seed, 578)), g.y * (0.55f + 0.5f * rnd1(s.seed, 580)), g.z * (0.55f + 0.5f * rnd1(s.seed, 582))));
		const float f = dot(n, q - V(g.x * s.r.x, g.y * s.r.y, g.z * s.r.z)) + g.big + 0.016f * facets(u, 0.055f, 586) + 0.010f * gn(u * 9.0f, 587);
		d = smax(d, f, 0.0015f); TORN = std::fmin(TORN, std::fabs(f));
	}
	if (s.seed == RAW_BLOCK) {                                                                          // 楔眼：沿着上沿一排，石头从这儿劈开，留下半边
		const float x = q.x + 0.045f, k = std::floor(x / 0.092f + 0.5f), e = x - k * 0.092f + 0.004f * gn(V(k * 3.1f, 0.5f, 0.5f), 551), deep = 0.075f + 0.030f * rnd1((int)k + 40, 8891);
		if (std::fabs(k) < 4) d = std::fmax(d, -std::fmax(std::hypot(e, (q.z - s.r.z + 0.016f)) - 0.0245f, s.r.y - deep - q.y));
		return d;
	}
	if (rnd1(s.seed, 554) < 0.40f) for (int k = 0; k < 2; k++) {                                        // 夹钳咬的坑：前后各一个，偏上；夹过的才有
		const float at = k ? s.r.z : -s.r.z, e = std::hypot((q.x - 0.5f * s.r.x * (rnd1(s.seed, 552) - 0.5f)) * 0.75f, (q.y - (0.25f + 0.25f * rnd1(s.seed, 555)) * s.r.y) * 1.3f), in = std::fabs(q.z - at);
		d = std::fmax(d, -(std::hypot(e, in) - 0.0165f * (1.0f + 0.5f * gn(u * 22.0f, 553))));
	}
	return d;
}
static ash& block(float x0, float x1, float y0, float y1, float z0, float z1, int seed, float yaw = 0) {      // 一块凿好的方石头
	ash& s = put(V((x0 + x1) * 0.5f, (y0 + y1) * 0.5f, (z0 + z1) * 0.5f), V((x1 - x0) * 0.5f - 0.003f, (y1 - y0) * 0.5f - 0.002f, (z1 - z0) * 0.5f - 0.003f), seed, yaw, 1.2f * (rnd1(seed, 61) - 0.5f), 1.0f * (rnd1(seed, 62) - 0.5f));
	s.show = 63; s.mud = 0; s.face = 0; s.wear = 0.0022f + 0.0022f * rnd1(seed, 63); s.tone = 0.80f + 0.30f * (rnd1(seed, 64) - 0.5f); s.grime = 0.45f;
	if (rnd1(seed, 65) > 0.25f) s.flake = 0;
	return s;
}
static void lay() {
	const float Y0 = 0.135f, Y1 = 0.470f, Y2 = 0.760f, Y3 = 1.045f;
	// 头一层：前后两排。越往上越往右错
	block(-1.50f, -0.88f, Y0, Y1, 0.03f, 0.46f, 8101, 1.6f); block(-0.86f, -0.34f, Y0, Y1 - 0.012f, -0.02f, 0.40f, 8102, -2.4f); block(-0.32f, 0.31f, Y0, Y1, 0.03f, 0.45f, 8103, 1.9f);
	block(-1.44f, -0.92f, Y0, Y1, -0.44f, 0.00f, 8104, -0.7f); block(-0.90f, -0.20f, Y0, Y1, -0.45f, -0.04f, 8105, 1.5f); block(-0.19f, 0.27f, Y0, Y1 - 0.008f, -0.41f, 0.00f, 8106, -1.2f);
	// 第二层
	block(-1.38f, -0.95f, Y1, Y2, -0.02f, 0.40f, 8111, -4.0f); block(-0.92f, -0.19f, Y1, Y2 - 0.010f, 0.05f, 0.46f, 8112, 3.6f);
	block(-1.42f, -0.75f, Y1, Y2, -0.43f, -0.03f, 8114, 1.4f); block(-0.72f, -0.17f, Y1, Y2 - 0.006f, -0.40f, 0.01f, 8115, -2.2f);
	// 第三层：只剩一块横着压两排
	block(-1.40f, -0.97f, Y2, Y3, -0.38f, 0.43f, 8121, 2.8f);
	const size_t top = STONES.size();                                                                   // 本来在它上头的那块：滑出来，一头还挂在它右肩上，一头杵在第二层顶上
	block(-0.985f, -0.515f, 0.888f, 1.133f, -0.05f, 0.33f, 8131, 9.0f);
	swing(STONES[top], STONES[top].at, 0, 0, -42.0f, V(0, 0, 0));
	shove(0, HINGE, 0, 0, LEAN, V(0, 0, 0));
	freed(STONES[top]);
	// 第二层右头滑下来的：斜靠着垛子；后排那块、第三层那块滚到地上
	{ ash& s = block(0.236f, 0.916f, 0.201f, 0.471f, 0.04f, 0.44f, 8201); swing(s, s.at, 0, 0, -37.0f, V(0, 0, 0)); swing(s, s.at, -15.0f, 0, 0, V(0.01f, 0, 0.02f)); }
	{ ash& s = freed(block(0.26f, 0.72f, 0.42f, 0.70f, -0.46f, -0.08f, 8202, 26.0f)); swing(s, s.at, 0, 0, -30.0f, V(0.20f, 0, 0)); s.kick = V(0.5f, 0, -0.35f); }
	{ ash& s = freed(block(0.62f, 1.05f, 0.72f, 0.98f, 0.30f, 0.66f, 8203, 38.0f)); swing(s, s.at, 0, 20.0f, -64.0f, V(0, 0, 0)); s.kick = V(0.35f, 0, 0.35f); }
	for (int i = 0; i < 9; i++) { const float r = 0.035f + 0.030f * rnd1(i, 8301); falling(V(0.30f + 0.55f * rnd1(i, 8302), 0.9f + 0.1f * i, -0.35f + 0.85f * rnd1(i, 8303)), V(r * 1.3f, r * 0.7f, r), 8310 + i, 360 * rnd1(i, 8304)); }      // 磕下来的碎渣
	// 滚木上的那块
	{ ash& s = put(V(1.56f, 0.300f, 0.10f), V(0.345f, 0.178f, 0.225f), RAW_BLOCK, -7.0f, 1.0f, -7.0f); s.show = 63; s.mud = 0; s.face = 0.016f; s.flake = 0.012f; s.wear = 0.024f; s.tone = 0.86f; s.grime = 0.6f; }
	guard(V(-1.20f, -0.1f, -0.56f), V(-1.04f, 0.13f, 0.60f)); guard(V(-0.02f, -0.1f, -0.52f), V(0.14f, 0.05f, 0.64f)); guard(V(1.30f, -0.1f, -0.36f), V(1.44f, 0.13f, 0.56f));
#ifndef UNSETTLED
	#include "settled/ruin_stack.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.6f) return 9.0f;
	static const float M[][5] = {{-1.05f, 0.02f, 0.80f, 0.66f, 0.045f}, {0.10f, 0.05f, 0.72f, 0.66f, 0.105f}, {0.80f, 0.08f, 0.62f, 0.56f, 0.050f}, {1.72f, 0.08f, 0.52f, 0.52f, 0.085f}};
	return mound(p, M);
}

// ---------------- 木头：两根垫木、两根滚木 ----------------
static const float PITH[2] = {0.010f, -0.006f};
static const float RINGW = 0.015f, RELIEF = 0.0046f;
static const knot KNOT[] = {{0.32f, 60.0f, 0.018f}, {5.55f, 200.0f, 0.020f}};
static const split SPLIT[] = {{ 80.0f, 0.05f, 0.90f, 0.0085f, 0.050f, 1}, {200.0f, 4.95f, 5.90f, 0.0080f, 0.050f, 2}, {30.0f, 9.98f, 10.60f, 0.0070f, 0.045f, 3}, {120.0f, 14.98f, 15.70f, 0.0070f, 0.045f, 4}, {0, 0, 0, 0, 0, 0}};
#include "poles.hpp"
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = {
		{V(-1.135f, 0.060f, 0.66f), V(-1.105f, 0.062f, -0.60f), 0.078f, 0.068f, 4.0f, 0.0f, 0, 31, false, {}, {}, 0.0f},                 // 左边的垫木
		{V(0.055f, -0.030f, 0.71f), V(0.075f, -0.020f, -0.55f), 0.080f, 0.066f, -9.0f, 5.0f, 1, 33, false, {}, {}, 0.0f},               // 右边的，陷下去了
		{V(1.375f, 0.062f, 0.64f), V(1.320f, 0.070f, -0.42f), 0.068f, 0.063f, 0, 10.0f, 0, 35, true, {}, {}, 0.0f},                        // 滚木
		{V(1.795f, 0.022f, 0.59f), V(1.760f, 0.030f, -0.46f), 0.064f, 0.068f, 0, 15.0f, 0, 37, true, {}, {}, 0.0f},
	};
	return P;
}
static float damp_at(v3 p, const tim&) { return std::fmax(step01(0.22f, 0.02f, p.y + 0.04f * gn(p * 5.0f, 41)), 0.45f); }
#include "timber.hpp"
static float woodwork(v3 p) {
	if (p.y > 0.34f) return 0.2f;
	tim q; float d; which(p, &q, &d);
	if (d > 0.05f) return d;
	return cracks(d + 0.0055f * gullies({q.t + 5.0f, q.a * 1.6f, q.b * 1.6f}), q);
}
// 凿好的那几块，雨和磕碰只让它脏，不让它圆：淋完了照原来凿好的样子补回来，棱还是刀切的
extern "C" void prepare() {
	rained();
	if (std::getenv("TAPER_FORM")) return;
	const field wet = G;
	fill(G, BOX.lo, BOX.hi, CELL, [&](v3 p) {
		const float d = wet.at(p);
		if (std::fabs(d) > 0.05f) return d;
		touch t; const float k = pile_d(p, &t);
		return t.i >= 0 && STONES[t.i].kind == 0 && STONES[t.i].seed != RAW_BLOCK ? std::fmin(d, k) : d;
	}, 1.6f);
	redistance(G, 2);
	humble(G);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.58f, 0.10f)), 0.62f, 0.040f, 0.9f, 241}};
static const seam SEAM[] = {{0.05f, 0.014f, 0.015f, 271}, {0.55f, 0.011f, 0.012f, 277}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define RETONE {8131, 0.60f}, {8201, 0.70f}, {8890, 0.70f}
#define DULL {8131, 0.60f}, {8890, 0.70f}
#define OWN_RELIEF
#define OWN_PAINT
#include "masonry_skin.hpp"
// 石匠的手法：每一面先沿着四边用平凿走一圈，留一道三指宽的平边，一下一下的细道子垂直于棱；当中用尖凿一排一排斜着剔，比平边高出一点点。
// 尖凿啃过的地方石头是新茬，发白。只有劈开没凿的那块没有这些
static float hewn(const touch& t, float* white) {
	const ash& s = STONES[t.i]; const v3 q = t.q; *white = 0;
	const float a = std::fabs(q.x) - s.r.x, b = std::fabs(q.y) - s.r.y, c = std::fabs(q.z) - s.r.z;
	float u, v, U, W; int f;
	if (c >= a && c >= b) { u = q.x; v = q.y; U = s.r.x; W = s.r.y; f = q.z > 0 ? 0 : 1; } else if (a >= b) { u = q.z; v = q.y; U = s.r.z; W = s.r.y; f = q.x > 0 ? 2 : 3; } else { u = q.x; v = q.z; U = s.r.x; W = s.r.z; f = q.y > 0 ? 4 : 5; }
	const int k = s.seed * 7 + f; const float eu = U - std::fabs(u), ev = W - std::fabs(v), e = std::fmin(eu, ev), z = k * 0.37f;
	const float side = eu < ev ? (u > 0 ? 0 : 1) : (v > 0 ? 2 : 3), wide = (0.027f + 0.012f * rnd1((int)side, k)) * step01(0.10f, 0.12f, rnd1((int)side, k + 3)) + 0.0025f * gn(V(u * 21.0f, v * 21.0f, z), 711);      // 十道边里有一道偷懒没走
	const float in = step01(wide - 0.0015f, wide + 0.0035f, e);
	const float th = (52.0f + 20.0f * (rnd1(k, 712) - 0.5f)) * (rnd1(k, 713) < 0.5f ? 1.0f : -1.0f) * 0.01745329f, co = std::cos(th), si = std::sin(th);
	const float x = (co * v - si * u) / (0.0185f + 0.006f * rnd1(k, 714)) + 0.75f * gn(V(u * 6.0f, v * 6.0f, z), 715), y = co * u + si * v, row = std::floor(x), g = x - row;
	const float beat = y / (0.050f + 0.030f * rnd1((int)row, k + 9)) + 7.0f * rnd1((int)row, k + 5), h = beat - std::floor(beat);                                          // 一排里一凿一凿的：进得深、出得浅
	const float gone = step01(-0.42f, -0.15f, gn(V(u * 5.0f, v * 5.0f, z + 3.0f), 716)), hit = gone * (0.45f + 0.55f * rnd1((int)std::floor(beat), (int)row * 13 + k)) * step01(1.0f, 0.55f, h) * step01(0.0f, 0.10f, h);
	const float tooth = hit * std::pow(std::fmax(1.0f - std::fabs(g - 0.45f) * 2.2f, 0.0f), 1.25f);
	const float m = (eu < ev ? v : u) / 0.0078f + 0.5f * gn(V(u * 9.0f, v * 9.0f, z), 717), n = m - std::floor(m), fine = (1.0f - std::fabs(2.0f * n - 1.0f)) * (0.35f + 0.65f * rnd1((int)std::floor(m), k + 11));
	*white = in * (0.60f * tooth - 0.08f) + (1.0f - in) * (0.10f + 0.10f * fine);
	return in * (0.0036f * tooth - 0.0016f) + (1.0f - in) * 0.0008f * fine;
}
static bool is_hewn(const touch& t) { return t.i >= 0 && STONES[t.i].kind == 0 && STONES[t.i].seed != RAW_BLOCK && t.cut > 0.004f; }
static float own_relief(const touch& t, v3 p, v3, float, float r) {
	if (!is_hewn(t)) return r;
	float w, white; const float h = chisel(STONES[t.i], t.q, &w), cut = step01(0.006f, 0.020f, t.cut);
	return r - 0.0019f * h * w * cut * (1.0f - 0.8f * step01(0.4f, 0.9f, crown(p))) + cut * hewn(t, &white);      // 通用的那套顺道子像木纹，去掉，换成上头这套
}
// 上头滴下来的水顺着平石面淌，淌出来的湿印子是一条笔直的带子：拆成几股细的，断断续续，两边毛开
static void own_paint(const touch& t, v3 p, v3 n, float, float, Paint& c) {
	if (is_hewn(t)) { float white; hewn(t, &white); c.alb = c.alb * (1.0f + 1.15f * white); c.rough = mix(c.rough, 0.92f, sat(1.5f * white)); }
	if (STONES[t.i].kind != 0 || n.y > 0.5f) return;
	const float k = step01(0.04f, 0.40f, FLOW.at(p + n * (FLOW.h * 0.3f))) * step01(-0.16f, 0.12f, gn(V(p.x * 52.0f, p.y * 4.5f, p.z * 52.0f), 701) + 0.55f * gn(V(p.x * 120.0f, p.y * 17.0f, p.z * 120.0f), 702));
	c.damp *= 1.0f - 0.85f * k; c.rough = mix(c.rough, 0.90f, 0.75f * k); c.alb = c.alb * mix(1.0f, 1.20f, k);
}
