// 干到一半走了的石料垛：最底下一块两米长的粗石头垫在两根滚木上，等着往前推；上头摞着两块凿好的，一块大一块小；最上头那块让人撬起来一半，底下塞了块小石头垫着，
// 撬杠还插在它底下：尖顶着它的底，当中垫一块小石头做支点，长的那头松了手，落在右边地上。左边还有一块只劈开、没凿的，歪在一根滚木上，上沿一排劈石头的楔眼。
// 影子：石头大小差着五六倍，不是几个一样的方盒子；底下两根圆木，石头离着地；最上头那块斜着，底下一道尖尖的亮；杠子从它底下往右斜下来，一头落地（翘到天上去，整堆就像一辆架着炮的车；落到另一块石头跟前，又像挖土机的胳膊，所以右边空着）。刚凿好就停了工，棱是利的，直的就是直的。
#include "core.hpp"
static const box BOX = {{-2.54f, -0.14f, -0.80f}, {1.72f, 1.72f, 1.16f}};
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
	if (s.seed >= 8101 && s.seed < 8110) return d + 0.016f * facets(u, 0.27f, 571) + 0.006f * facets(u, 0.09f, 572) + 0.016f * std::pow(std::fabs(gn(V(u.x * 0.8f, u.y * 7.0f, u.z * 0.8f + s.seed), 573)), 1.5f);      // 没凿的粗石头
	if (s.kind != 0) return d;
	if (s.seed == RAW_BLOCK) d = gnawed(s, q, u, d);
	else {                                                                                                // 凿好的：六个面平的、棱直的，自己重算一遍，不用乱石那套随手磕角的
		const float un = 0.0024f * gn(u * 2.7f, 501) + 0.0011f * gn(u * 9.0f, 502), x = std::fabs(q.x) - s.r.x + un, y = std::fabs(q.y) - s.r.y + un, z = std::fabs(q.z) - s.r.z + un;
		const float w = s.wear * (0.6f + 0.9f * sat(gn(u * 6.0f, 503) + 0.4f)) + 0.0012f * chips(u, 0.024f, 504);
		d = smax(std::fmax(x, std::fmax(y, z)), std::fmax(x + y, std::fmax(y + z, x + z)) * 0.70710678f + w, 0.0015f);
	}
	static const struct { int seed; float x, y, z, big; } GONE[] = {{8131, 1, 1, 1, 0.090f}, {8131, -1, 1, 1, 0.060f}, {8111, 1, -1, 1, 0.070f}};      // 撬的时候、卸车的时候磕掉的角，就这三处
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
	const float Y1 = 0.520f, Y2 = 0.900f;
	auto raw = [](ash& s, float tone) { s.wear = 0.012f; s.tone = tone; s.grime = 0.45f; };
	raw(crag(V(-0.45f, 0.347f, 0.0f), V(1.00f, 0.176f, 0.44f), {{V(0.0f, 1, 0.0f), 0.172f}, {V(0.02f, -1, 0), 0.170f}, {V(1, 0.46f, 0.16f), 0.880f}, {V(0.52f, 1, 0.10f), 0.560f}, {V(-1, -0.05f, 0.10f), 0.900f}, {V(0.03f, 0.16f, 1), 0.405f}, {V(0, 0.05f, -1), 0.42f}, {V(-0.70f, -0.10f, 0.72f), 0.860f}}, 8104, 1.5f), 0.88f);      // 最底下那块：从山上劈下来什么样就什么样，只有上头是平的
	block(-1.27f, -0.51f, Y1, Y2, -0.33f, 0.29f, 8111, -5.0f).tone = 0.94f;
	block(-0.480f, 0.130f, Y1, 0.725f, -0.24f, 0.26f, 8112, 11.0f).tone = 0.84f;
	{	// 撬起来一半的：左头的底棱还压在下头那块上，右头离开一拃多
		ash& s = block(-0.54f, 0.54f, -0.175f, 0.175f, -0.28f, 0.28f, 8131); s.tone = 0.92f; aim(s, 0, 0, 0); s.at = V(-1.115f + 0.54f * 0.9613f - 0.175f * 0.2756f, Y2 + 0.004f + 0.54f * 0.2756f + 0.175f * 0.9613f, 0.02f); swing(s, s.at, 11.0f, 0, 16.0f, V(0, 0, 0));
	}
	{ ash& s = block(-0.070f, 0.070f, -0.062f, 0.062f, -0.125f, 0.125f, 8141); s.tone = 0.80f; s.at = V(-0.618f, Y2 + 0.063f, 0.07f); aim(s, 19.0f, 0, 4.0f); }      // 撬起来一点、垫一点
	{ ash& s = block(-0.100f, 0.100f, -0.078f, 0.078f, -0.120f, 0.120f, 8142); s.tone = 0.84f; s.at = V(-0.010f, 0.803f, 0.150f); aim(s, -31.0f, 0, -4.0f); }      // 撬杠的支点
	raw(crag(V(0.90f, 0.070f, -0.24f), V(0.165f, 0.115f, 0.150f), {{V(0.34f, 1, 0.06f), 0.096f}, {V(1, 0.2f, 0.1f), 0.140f}, {V(-1, 0.3f, 0.1f), 0.145f}, {V(0.1f, 0.2f, 1), 0.130f}, {V(0, 0, -1), 0.14f}, {V(0, -1, 0), 0.11f}}, 8103, -20.0f), 0.86f);
	for (int i = 0; i < 11; i++) {                                                                      // 凿下来的碎片，扁的、带尖角的
		const int sd = 8310 + i; const float r = 0.030f + 0.036f * rnd1(i, 8301), a = 6.28f * rnd1(sd, 11); std::vector<plane> h = {{V(0.3f * (rnd1(sd, 12) - 0.5f), 1, 0.25f * (rnd1(sd, 13) - 0.5f)), r * 0.36f}, {V(0.2f, -1, 0.1f), r * 0.32f}};
		for (int k = 0; k < 4; k++) h.push_back({V(std::cos(a + 1.57f * k + 0.7f * rnd1(k, sd)), 0.5f * (rnd1(k, sd + 1) - 0.4f), std::sin(a + 1.57f * k + 0.7f * rnd1(k, sd))), r * (0.55f + 0.45f * rnd1(k, sd + 2))});
		freed(crag(V(-0.95f + 1.55f * rnd1(i, 8302), 0.12f + 0.08f * i, 0.64f + 0.30f * rnd1(i, 8303)), V(r * 1.5f, r * 0.6f, r), h, sd, 360 * rnd1(i, 8304))).wear = 0.0035f;
	}
	// 只劈开、没凿的那块：歪在一根滚木上
	{ ash& s = put(V(-1.940f, 0.212f, 0.180f), V(0.345f, 0.178f, 0.225f), RAW_BLOCK, -14.0f, 3.0f, -14.0f); s.show = 63; s.mud = 0; s.face = 0.016f; s.flake = 0.012f; s.wear = 0.024f; s.tone = 0.86f; s.grime = 0.6f; }
	for (int i = 0; i < 5; i++) { const float t = (i + 0.5f) / 5; guard(V(-1.40f + 0.64f * t - 0.15f, -0.1f, 0.68f - 1.22f * t - 0.14f), V(-1.40f + 0.64f * t + 0.15f, 0.17f, 0.68f - 1.22f * t + 0.14f)); guard(V(-0.31f + 0.44f * t - 0.13f, -0.1f, 0.72f - 1.28f * t - 0.14f), V(-0.31f + 0.44f * t + 0.13f, 0.17f, 0.72f - 1.28f * t + 0.14f)); } guard(V(-2.40f, -0.1f, -0.34f), V(-2.13f, 0.14f, 0.62f)); guard(V(1.30f, -0.1f, 0.76f), V(1.58f, 0.16f, 0.98f));
#ifndef UNSETTLED
	#include "settled/ruin_stack.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.6f) return 9.0f;
	static const float M[][5] = {{-1.10f, 0.08f, 0.56f, 0.66f, 0.030f}, {-0.09f, 0.08f, 0.46f, 0.70f, 0.030f}, {-1.93f, 0.12f, 0.56f, 0.62f, 0.055f}, {0.90f, -0.24f, 0.32f, 0.32f, 0.040f}};      // 两根滚木当中不垫高，要透得过光
	return mound(p, M);
}

// ---------------- 木头：三根滚木、一根撬杠 ----------------
static const float PITH[2] = {0.010f, -0.006f};
static const float RINGW = 0.015f, RELIEF = 0.0046f;
static const knot KNOT[] = {{0.32f, 60.0f, 0.018f}, {5.55f, 200.0f, 0.020f}};
static const split SPLIT[] = {{ 80.0f, 0.05f, 0.90f, 0.0085f, 0.050f, 1}, {200.0f, 4.95f, 5.90f, 0.0080f, 0.050f, 2}, {30.0f, 9.98f, 10.60f, 0.0070f, 0.045f, 3}, {120.0f, 14.98f, 15.70f, 0.0070f, 0.045f, 4}, {0, 0, 0, 0, 0, 0}};
#include "poles.hpp"
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = {
		{V(-1.400f, 0.086f, 0.68f), V(-0.760f, 0.088f, -0.54f), 0.089f, 0.083f, 0.0f, 0.0f, 0, 31, true, {}, {}, 0.012f},                 // 最底下那块石头底下两根，斜着垫的：正对着人只剩两个圆头，像车轮子
		{V(-0.310f, 0.084f, 0.72f), V(0.130f, 0.088f, -0.56f), 0.084f, 0.088f, 0.0f, 5.0f, 0, 33, true, {}, {}, 0.012f},
		{V(-2.330f, 0.066f, 0.60f), V(-2.200f, 0.070f, -0.32f), 0.070f, 0.066f, 0.0f, 10.0f, 0, 35, true, {}, {}, 0.008f},                       // 闲着的一根
		{V(-0.285f, 1.098f, 0.060f), V(1.560f, 0.040f, 0.900f), 0.045f, 0.037f, 0.0f, 15.0f, 0, 37, true, {}, {}, 0.026f},                      // 撬杠
	};
	return P;
}
static float damp_at(v3 p, const tim&) { return clampf(step01(0.22f, 0.02f, p.y + 0.04f * gn(p * 5.0f, 41)), 0.42f, 0.60f); }
#include "timber.hpp"
static float woodwork(v3 p) {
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
#define RETONE {8131, 0.70f}, {8890, 0.70f}
#define DULL {8131, 0.70f}, {8890, 0.70f}
// 滚木新砍的，压在石头的黑影子里：不提亮就看不出底下垫着东西
static float timbers(v3 p) { return frame(p).t < 14.0f ? 1.30f : 0.60f; }
#define WOODTONE timbers(p)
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
