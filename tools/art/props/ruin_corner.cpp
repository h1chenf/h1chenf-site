// 塌了的墙角：两面乱石墙拐成的一个角。拐角那一溜大石头一长一短咬着，所以它还立着；两头没有东西咬，塌得只剩半人高。
// 影子：右边一溜直上直下的角，断口上长的那几块像牙一样龇着，左边拖一截矮墙。
// 整个转过二十来度：左边那面背着光是黑的，右边那面朝右、迎着光。墙里头、墙脚下是塌下来的石头和土。
// 没有门窗，看不出是房子还是圈。前后都能看，两头能接矮墙。
#include "core.hpp"
static const box BOX = {{-2.30f, -0.14f, -2.02f}, {1.72f, 2.42f, 1.12f}};
#ifndef CELL
#define CELL 0.0065f
#endif
#include "erode.hpp"
#include "rubble.hpp"

static const float HALF = 0.31f, YAW = 22.0f;                                                         // 墙厚的一半，整个转多少度
static const v3 CORNER = {0.34f, 0.0f, 0.42f};                                                        // 拐角的外棱站在哪儿
static float half(float y) { return HALF - 0.055f * sat(y / 2.0f); }
static float top1(float x) { return 2.10f - 0.92f * step01(-0.66f, -1.06f, x) - 0.40f * step01(-1.40f, -2.05f, x) + 0.12f * gn(V(x * 2.1f, 0.3f, 0.2f), 11); }      // 左边那面墙的顶：x 从 -2.2（左头）到 0（拐角）。拐角边上一下子塌下去，长的那几块大石头就从断口里一颗一颗龇出来
static float top2(float u) { return 1.94f - 0.98f * std::fmax(u - 0.50f, 0.0f) + 0.12f * gn(V(u * 2.3f, 5.3f, 0.2f), 12); }                                           // 右边往后去的那面：u 从 0（拐角）到 2
// 拐角的大石头：一层长边朝左，一层长边朝后。每层多高
static const float LAYER[] = {0.0f, 0.37f, 0.69f, 0.98f, 1.24f, 1.47f, 1.69f, 1.89f, 2.07f, 2.22f};
static float fill1(float x) { return std::fmin(top1(x) - 0.24f, 1.55f * (x + 2.16f)); }                 // 墙当中填的土有多高：比石头矮一拃，到头上塌下去
static float fill2(float u) { return std::fmin(top2(u) - 0.24f, 1.55f * (1.95f - u)); }
static int level(float y) { int k = 0; while (k < 8 && y > LAYER[k + 1]) k++; return k; }
static float arm(int k, bool left) { if (left && k == 6) return 0.62f; return ((k & 1) == (left ? 0 : 1) ? 0.80f : 0.40f) - 0.012f * k + 0.05f * (rnd1(k, left ? 31 : 32) - 0.5f); }      // 这一层的大石头往左、往后伸多远

static void lay() {
	std::vector<ash> all;
	auto move = [&](size_t from, float yaw, v3 by) { shove(from, V(0, 0, 0), yaw, 0, 0, by); };
	// 左边那面
	auto keep1 = [](float x, float y, float h) { return y + 0.25f * h < top1(x) && x > -2.2f && x < -arm(level(y), true) - 0.07f; };
	auto f1 = [](float, float y) { return half(y); };
	auto b1 = [](float, float y) { return -half(y); };
	auto inner1 = [](float x, float y, float h) { return y + 0.25f * h < top1(x) - 0.05f && x > -2.2f && x < -2.0f * HALF - 0.05f; };
	std::vector<cellstone> F = dry(-2.2f, 0.0f, 0.0f, 2.05f, keep1, f1, 1.0f, 0.225f, 6107), B = dry(-2.2f, 0.0f, 0.0f, 2.05f, inner1, b1, -1.0f, 0.205f, 6211);
	pins(F, keep1, f1, 1.0f, 0.12f, 640);
	hearting(-2.0f, -0.5f, 0.35f, 1.6f, 0, 0.14f, 40, 6300, 0.085f);
	move(0, 0, V(0, 0, -HALF));
	// 右边往后去的那面
	const size_t second = STONES.size();
	auto keep2 = [](float u, float y, float h) { return y + 0.25f * h < top2(u) && u < 2.0f && u > arm(level(y), false) + 0.07f; };
	auto inner2 = [](float u, float y, float h) { return y + 0.25f * h < top2(u) - 0.05f && u < 2.0f && u > 2.0f * HALF + 0.05f; };
	std::vector<cellstone> G2 = dry(0.0f, 2.0f, 0.0f, 2.0f, keep2, f1, 1.0f, 0.215f, 6411);
	dry(0.0f, 2.0f, 0.0f, 2.0f, inner2, b1, -1.0f, 0.205f, 6509);
	pins(G2, keep2, f1, 1.0f, 0.12f, 660);
	hearting(0.5f, 1.8f, 0.35f, 1.6f, 0, 0.14f, 36, 6600, 0.085f);
	move(second, -90.0f, V(-HALF, 0, 0));
	// 拐角
	for (int k = 0; k < 8; k++) {
		const float y0 = LAYER[k], y1 = LAYER[k + 1], h = (y1 - y0) * 0.5f, a = arm(k, true), b = arm(k, false), in = 0.018f * k * 0.5f;
		const bool left = !(k & 1);
		const v3 r = V((left ? a : 0.36f) * 0.5f + 0.012f, h + 0.012f, (left ? 0.36f : b) * 0.5f + 0.012f);
		crag(V(-r.x - in + 0.02f * (rnd1(k, 41) - 0.5f), y0 + h, -r.z - in + 0.02f * (rnd1(k, 42) - 0.5f)), r, {{V(0.06f * (rnd1(k, 43) - 0.5f), 1, 0.06f * (rnd1(k, 44) - 0.5f)), r.y * 0.95f}, {V(0.05f, -1, 0.0f), r.y * 0.95f}, {V(1, 0.05f, 0.05f), r.x * 0.96f}, {V(-1, 0.05f, 0.05f), r.x * 0.96f}, {V(0.05f, 0.05f, 1), r.z * 0.96f}, {V(0.05f, 0.05f, -1), r.z * 0.96f}},
			6700 + k, 5.0f * (rnd1(k, 45) - 0.5f), 3.0f * (rnd1(k, 46) - 0.5f), 3.0f * (rnd1(k, 47) - 0.5f)).mud = 0.02f;
	}
	// 顶上松的、两头没咬住的，都放开让它自己掉
	for (ash& s : STONES) {
		if (s.at.y < 0.02f || s.kind != 3 || (s.seed >= 6700 && s.seed < 6708)) continue;
		const bool one = s.at.z > -2.0f * HALF - 0.05f && s.at.x < -0.05f && !(s.at.x > -2.0f * HALF && s.at.z < -0.36f);
		const float t = one ? top1(s.at.x) : top2(-s.at.z), end = one ? s.at.x + 2.2f : 2.0f + s.at.z;
		if (s.at.y > t - 0.19f || end < 0.22f + 0.10f * rnd1(s.seed, 48)) { freed(s); s.kick = one ? V(-0.25f * rnd1(s.seed, 51), 0, 0.7f * (rnd1(s.seed, 52) - 0.35f)) : V(0.7f * (rnd1(s.seed, 53) - 0.35f), 0, -0.25f * rnd1(s.seed, 54)); }
	}
	// 早先塌下来的：左头淌出一片，角里头堆一堆，右边墙根几块
	auto drop = [](int n, float x0, float x1, float z0, float z1, float big, int seed) { for (int i = 0; i < n; i++) { const float r = big * (0.42f + 0.75f * sqr(rnd1(i, seed))); falling(V(mix(x0, x1, rnd1(i, seed + 1)), 0.45f + 0.10f * i, mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.15f + 0.4f * rnd1(i, seed + 3)), r * (0.62f + 0.25f * rnd1(i, seed + 4)), r), seed + 10 + i, 360.0f * rnd1(i, seed + 5), 50.0f * (rnd1(i, seed + 6) - 0.5f), 0); } };
	drop(17, -2.35f, -1.05f, 0.05f, 0.62f, 0.185f, 6800);
	drop(20, -1.55f, -0.70f, -1.55f, -0.75f, 0.175f, 6840);
	drop(10, 0.10f, 0.55f, -1.75f, -0.70f, 0.165f, 6880);
	freed(flag(V(-1.30f, 1.75f, 0.42f), 0.36f, 0.28f, 0.090f, 6901, 20.0f, 24.0f, 14.0f)).kick = V(-0.1f, 0, 0.35f);
	for (float x = -2.0f; x < -0.3f; x += 0.34f) guard(V(x, -0.2f, -HALF - 0.12f), V(x + 0.34f, std::fmin(fill1(x), fill1(x + 0.34f)) - 0.04f, -HALF + 0.12f));
	for (float u = 0.3f; u < 1.8f; u += 0.34f) guard(V(-HALF - 0.12f, -0.2f, -u - 0.34f), V(-HALF + 0.12f, std::fmin(fill2(u), fill2(u + 0.34f)) - 0.04f, -u));
	for (ash& s : STONES) swing(s, V(0, 0, 0), YAW, 0, 0, CORNER);
#ifndef UNSETTLED
	#include "settled/ruin_corner.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 2.0f) return 9.0f;
	const float c = std::cos(YAW * 0.01745329f), s = std::sin(YAW * 0.01745329f);
	const v3 e = p - CORNER, q = V(c * e.x + s * e.z, e.y, -s * e.x + c * e.z);                             // 转回墙自己的方向
	static const float M[][5] = {{-1.50f, -0.10f, 0.80f, 0.62f, 0.080f}, {-1.05f, -1.05f, 0.66f, 0.66f, 0.200f}, {-0.45f, -0.45f, 0.70f, 0.70f, 0.110f}, {-0.30f, -1.60f, 0.62f, 0.72f, 0.075f}};
	float d = mound(q, M), w = 0.030f * gn(p * 3.7f, 66) + 0.012f * gn(p * 11.0f, 67);
	auto core = [&](float across, float up) { return smax((std::fabs(across + HALF) - 0.155f + 0.03f * p.y + w) * 0.95f, (p.y - up + 2.0f * w) * 0.55f, 0.05f); };
	if (q.x < -0.2f && q.x > -2.1f) d = smin(d, core(q.z, fill1(q.x)), 0.06f);
	if (q.z < -0.2f && q.z > -1.9f) d = smin(d, core(q.x, fill2(-q.z)), 0.06f);
	return d;
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.58f, 0.10f)), 0.62f, 0.040f, 0.9f, 241}};
static const seam SEAM[] = {{0.05f, 0.014f, 0.015f, 271}, {0.55f, 0.011f, 0.012f, 277}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
