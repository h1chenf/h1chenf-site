// 塌了的墙角：两面乱石墙拐成的一个角。拐角那一溜大石头一长一短咬着，所以它还立着；两头没有东西咬，一路塌下来。
// 影子是半个直角：右边一条从地面到顶直上直下的硬边，墙头从角上往左一级一级慢慢矮下去，拖得老长。右脚底下只留三四块石头，不堆起来。
// 往后拐的那面只剩一小截，跟角上一样高，齐着断的；朝右，迎着光。只转过去一点点，不然从前头看右边也成了斜坡，像个坟堆。
// 没有门窗，看不出是房子还是圈。前后都能看，两头能接矮墙。
#include "core.hpp"
static const box BOX = {{-2.20f, -0.14f, -1.42f}, {2.10f, 2.34f, 1.12f}};
#ifndef CELL
#define CELL 0.0065f
#endif
#include "erode.hpp"
#include "rubble.hpp"

static const float HALF = 0.31f, YAW = 5.0f, LEFT = 3.20f, BACK = 1.02f;                                                         // 墙厚的一半，整个转多少度
static const v3 CORNER = {1.28f, 0.0f, 0.36f};                                                        // 拐角的外棱站在哪儿
static float half(float y) { return HALF - 0.055f * sat(y / 2.0f); }
// 左边那面墙的顶：x 从 -3.2（左头）到 0（拐角）。五级，有宽有窄，越往左越缓；每一级自己也不平
static float top1(float x) {
	static const float AT[] = {-0.62f, -1.12f, -2.02f, -2.72f}, H[] = {2.14f, 1.74f, 1.44f, 1.16f, 0.82f};
	const float e = x + 0.10f * gn(V(x * 1.7f, 0.3f, 0.2f), 11);
	float y = H[0];
	for (int i = 0; i < 4; i++) y = mix(y, H[i + 1], step01(0.07f, -0.07f, e - AT[i]));
	return y + 0.045f * (e + 1.9f) * step01(-0.5f, -0.9f, e) + 0.07f * gn(V(x * 2.6f, 0.3f, 0.7f), 13) - 0.35f * step01(-2.95f, -3.25f, x);
}
static float top2(float u) { return 2.06f + 0.05f * gn(V(u * 2.3f, 5.3f, 0.2f), 12); }                    // 右边往后拐的那一截：u 从 0（拐角）到 1，跟角上一样高
// 拐角的大石头：一层长边朝左，一层长边朝后。每层多高
static const float LAYER[] = {0.0f, 0.37f, 0.69f, 0.98f, 1.24f, 1.47f, 1.69f, 1.89f, 2.07f, 2.22f};
static float fill1(float x) { return std::fmin(top1(x) - 0.24f, 1.55f * (x + LEFT - 0.04f)); }                 // 墙当中填的土有多高：比石头矮一拃，到头上塌下去
static float fill2(float u) { return std::fmin(top2(u) - 0.24f, 6.0f * (BACK - 0.16f - u)); }
static int level(float y) { int k = 0; while (k < 8 && y > LAYER[k + 1]) k++; return k; }
static float arm(int k, bool left) { if (left && k == 6) return 0.62f; return ((k & 1) == (left ? 0 : 1) ? 0.80f : 0.40f) - 0.012f * k + 0.05f * (rnd1(k, left ? 31 : 32) - 0.5f); }      // 这一层的大石头往左、往后伸多远

static void lay() {
	std::vector<ash> all;
	auto move = [&](size_t from, float yaw, v3 by) { shove(from, V(0, 0, 0), yaw, 0, 0, by); };
	// 左边那面
	auto keep1 = [](float x, float y, float h) { return y + 0.25f * h < top1(x) && x > -LEFT && x < -arm(level(y), true) - 0.07f; };
	auto f1 = [](float, float y) { return half(y); };
	auto b1 = [](float, float y) { return -half(y); };
	auto inner1 = [](float x, float y, float h) { return y + 0.25f * h < top1(x) - 0.05f && x > -LEFT && x < -2.0f * HALF - 0.05f; };
	std::vector<cellstone> F = dry(-LEFT, 0.0f, 0.0f, 2.05f, keep1, f1, 1.0f, 0.225f, 6107), B = dry(-LEFT, 0.0f, 0.0f, 2.05f, inner1, b1, -1.0f, 0.205f, 6211);
	pins(F, keep1, f1, 1.0f, 0.12f, 640);
	hearting(-2.9f, -0.5f, 0.30f, 1.6f, 0, 0.14f, 52, 6300, 0.085f);
	move(0, 0, V(0, 0, -HALF));
	// 右边往后去的那面
	const size_t second = STONES.size();
	auto keep2 = [](float u, float y, float h) { return y + 0.25f * h < top2(u) && u < BACK - 0.10f * (level(y) & 1) && u > arm(level(y), false) + 0.07f; };
	auto inner2 = [](float u, float y, float h) { return y + 0.25f * h < top2(u) - 0.05f && u < BACK - 0.06f && u > 2.0f * HALF + 0.05f; };
	std::vector<cellstone> G2 = dry(0.0f, BACK, 0.0f, 2.05f, keep2, f1, 1.0f, 0.215f, 6411);
	dry(0.0f, BACK, 0.0f, 2.05f, inner2, b1, -1.0f, 0.205f, 6509);
	pins(G2, keep2, f1, 1.0f, 0.12f, 660);
	hearting(0.45f, 0.85f, 0.35f, 1.7f, 0, 0.13f, 14, 6600, 0.080f);
	move(second, -90.0f, V(-HALF, 0, 0));
	// 拐角
	for (int k = 0; k < 8; k++) {
		const float y0 = LAYER[k], y1 = LAYER[k + 1], h = (y1 - y0) * 0.5f, a = arm(k, true), b = arm(k, false), in = 0.0f;
		const bool left = !(k & 1);
		const v3 r = V((left ? a : 0.36f) * 0.5f + 0.012f, h + 0.012f, (left ? 0.36f : b) * 0.5f + 0.012f);
		crag(V(-r.x - in + 0.012f * (rnd1(k, 41) - 0.5f), y0 + h, -r.z - in + 0.012f * (rnd1(k, 42) - 0.5f)), r, {{V(0.06f * (rnd1(k, 43) - 0.5f), 1, 0.06f * (rnd1(k, 44) - 0.5f)), r.y * 0.95f}, {V(0.05f, -1, 0.0f), r.y * 0.95f}, {V(1, 0.05f, 0.05f), r.x * 0.96f}, {V(-1, 0.05f, 0.05f), r.x * 0.96f}, {V(0.05f, 0.05f, 1), r.z * 0.96f}, {V(0.05f, 0.05f, -1), r.z * 0.96f}},
			6700 + k, 5.0f * (rnd1(k, 45) - 0.5f), 3.0f * (rnd1(k, 46) - 0.5f), 3.0f * (rnd1(k, 47) - 0.5f)).mud = 0.004f;
	}
	// 顶上松的、两头没咬住的，都放开让它自己掉
	for (ash& s : STONES) {
		if (s.at.y < 0.02f || s.kind != 3 || (s.seed >= 6700 && s.seed < 6708)) continue;
		const bool one = s.at.z > -2.0f * HALF - 0.05f && s.at.x < -0.05f && !(s.at.x > -2.0f * HALF && s.at.z < -0.36f);
		const float t = one ? top1(s.at.x) : top2(-s.at.z), end = one ? s.at.x + LEFT : 9.0f;
		if (s.at.y > t - (one ? 0.15f : 0.02f) || end < 0.22f + 0.10f * rnd1(s.seed, 48)) { freed(s); s.kick = one ? V(-0.25f * rnd1(s.seed, 51), 0, 0.7f * (rnd1(s.seed, 52) - 0.35f)) : V(0.7f * (rnd1(s.seed, 53) - 0.35f), 0, -0.25f * rnd1(s.seed, 54)); }
	}
	// 早先塌下来的：左头淌出一片，角里头堆一堆，右边墙根几块
	auto drop = [](int n, float x0, float x1, float z0, float z1, float big, int seed) { for (int i = 0; i < n; i++) { const float r = big * (0.42f + 0.75f * sqr(rnd1(i, seed))); falling(V(mix(x0, x1, rnd1(i, seed + 1)), 0.45f + 0.10f * i, mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.15f + 0.4f * rnd1(i, seed + 3)), r * (0.62f + 0.25f * rnd1(i, seed + 4)), r), seed + 10 + i, 360.0f * rnd1(i, seed + 5), 50.0f * (rnd1(i, seed + 6) - 0.5f), 0); } };
	drop(6, -3.25f, -2.10f, 0.12f, 0.46f, 0.125f, 6800);
	drop(15, -1.90f, -0.80f, -1.15f, -0.72f, 0.150f, 6840);
	falling(V(0.30f, 0.40f, 0.02f), V(0.200f, 0.130f, 0.160f), 6881, 30.0f); falling(V(0.55f, 0.30f, -0.34f), V(0.120f, 0.080f, 0.105f), 6882, 80.0f); falling(V(0.10f, 0.25f, 0.22f), V(0.105f, 0.060f, 0.085f), 6883, 10.0f); falling(V(0.66f, 0.22f, 0.05f), V(0.075f, 0.050f, 0.060f), 6884, 140.0f);      // 右脚底下就这四块
	for (float x = -3.0f; x < -0.3f; x += 0.34f) guard(V(x, -0.2f, -HALF - 0.12f), V(x + 0.34f, std::fmin(fill1(x), fill1(x + 0.34f)) - 0.04f, -HALF + 0.12f));
	for (float u = 0.3f; u < 0.9f; u += 0.34f) guard(V(-HALF - 0.12f, -0.2f, -u - 0.34f), V(-HALF + 0.12f, std::fmin(fill2(u), fill2(u + 0.34f)) - 0.04f, -u));
	for (ash& s : STONES) swing(s, V(0, 0, 0), YAW, 0, 0, CORNER);
#ifndef UNSETTLED
	#include "settled/ruin_corner.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 2.0f) return 9.0f;
	const float c = std::cos(YAW * 0.01745329f), s = std::sin(YAW * 0.01745329f);
	const v3 e = p - CORNER, q = V(c * e.x + s * e.z, e.y, -s * e.x + c * e.z);                             // 转回墙自己的方向
	static const float M[][5] = {{-2.45f, -0.15f, 0.80f, 0.60f, 0.075f}, {-1.45f, -0.20f, 0.85f, 0.62f, 0.070f}, {-1.10f, -0.95f, 0.62f, 0.40f, 0.120f}, {-0.35f, -0.45f, 0.62f, 0.66f, 0.060f}};
	float d = mound(q, M), w = 0.030f * gn(p * 3.7f, 66) + 0.012f * gn(p * 11.0f, 67);
	auto core = [&](float across, float up) { return smax((std::fabs(across + HALF) - 0.155f + 0.03f * p.y + w) * 0.95f, (p.y - up + 2.0f * w) * 0.55f, 0.05f); };
	// 两头各收成圆的，不能一刀切：石头上沾的泥是照离这儿多远算的，切齐了石头上就有一条笔直的竖印子
	if (q.x < 0.1f && q.x > -LEFT) d = smin(d, smax(core(q.z, fill1(clampf(q.x, -LEFT + 0.1f, -0.2f))), std::fmax(q.x + 0.34f, -q.x - LEFT + 0.22f) + 1.5f * w, 0.10f), 0.06f);
	if (q.z < 0.1f && q.z > -BACK) d = smin(d, smax(core(q.x, fill2(clampf(-q.z, 0.2f, BACK - 0.14f))), std::fmax(q.z + 0.34f, -q.z - BACK + 0.26f) + 1.5f * w, 0.10f), 0.06f);
	return d;
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.58f, 0.10f)), 0.62f, 0.040f, 0.9f, 241}};
static const seam SEAM[] = {{0.05f, 0.014f, 0.015f, 271}, {0.55f, 0.011f, 0.012f, 277}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
