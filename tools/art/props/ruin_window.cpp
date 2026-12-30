// 带窗洞的矮断墙（崖脚那间用）：左头斜着塌下去，窗洞还在，上头横着一根石过梁；右头是撕开的直茬。
// 跟塌山墙是同一座房子的：一样的石头、一样一层层码平。窗洞右边那一块（x -6.1 到 -4.5、离地 2.6 以下）是一整片平的实墙，前头什么都不许堆。
// 坐标是试验间的：x 0 是试验间的 x 0，前脸在 z 0.25，墙往后厚。
#include "core.hpp"
static const box BOX = {{-9.20f, -0.14f, -1.62f}, {-3.55f, 3.75f, 1.30f}};
#ifndef CELL
#define CELL 0.0095f
#endif
#define GAP 0.010f
#include "erode.hpp"
#include "coursed.hpp"

static const float FACE = 0.25f;
static float thick(float y) { return 1.60f - 0.70f * sat(y / 8.0f); }
static float rear(float, float y) { return FACE - thick(y); }
static float front(float, float) { return FACE; }
static float ends(const float (*P)[2], int n, float y) { for (int i = 0; i + 1 < n; i++) if (y < P[i + 1][1]) return mix(P[i][0], P[i + 1][0], sat((y - P[i][1]) / (P[i + 1][1] - P[i][1]))); return P[n - 1][0]; }
static float broken(float y) { static const float P[][2] = {{-8.10f, 0.0f}, {-8.10f, 1.10f}, {-7.62f, 2.00f}, {-7.55f, 2.44f}, {-6.60f, 2.92f}, {-5.50f, 3.10f}, {-5.20f, 3.30f}}; return ends(P, 7, y); }      // 左头；过梁左边底下留一条窄墙垛，托着它
static float torn(float y) { static const float P[][2] = {{-4.35f, 0.0f}, {-4.38f, 1.20f}, {-4.50f, 2.40f}, {-4.50f, 3.30f}}; return ends(P, 4, y); }                                                  // 右头
static const std::vector<float>& courses() { static const std::vector<float> Y = {0.0f, 0.44f, 0.84f, 1.20f, 1.52f, 1.83f, 2.13f, 2.44f, 2.76f, 3.04f, 3.28f}; return Y; }
#define LAY courses()
static const hole WINDOW = {-7.24f, -6.38f, 1.20f, 2.13f}, HEAD = {-7.62f, -6.00f, 2.13f, 2.44f};

static void lay() {
	auto left = [](int k, float y) { return broken(y) + 0.13f * (rnd1(k, 9101) - 0.5f); };
	auto right = [](int k, float y) { return torn(y) + 0.16f * (rnd1(k, 9102) - 0.5f) + (k & 1 ? 0.06f : -0.06f); };
	auto calm = [](float x, float y) { return step01(-6.30f, -6.05f, x) * step01(-4.35f, -4.75f, x) * step01(2.75f, 2.55f, y); };
	auto easy = [](float, float) { return 0.0f; };
	BIG.push_back({-5.95f, -5.12f, LAY[1], LAY[3]}); BIG.push_back({-5.30f, -4.62f, LAY[4], LAY[6]}); BIG.push_back({-7.86f, -7.26f, LAY[1], LAY[3]});
	coursed(LAY, left, right, front, 1.0f, {WINDOW, HEAD}, {}, 0.50f, 1.05f, 9110, calm, 1.0f);
	coursed(LAY, left, right, rear, -1.0f, {WINDOW, HEAD}, {}, 0.80f, 1.25f, 9210, easy);
	// 过梁：前后三根并排，头一根长。窗台：一块长石板，往外挑一点
	auto bar = [](float x0, float x1, float y0, float y1, float z1, float z0, int seed, float roll) {
		const v3 r = V(0.5f * (x1 - x0), 0.5f * (y1 - y0) - 0.006f, 0.5f * (z1 - z0) - 0.006f);
		auto j = [&](int k) { return rnd1(k, seed) - 0.5f; };
		crag(V(0.5f * (x0 + x1), 0.5f * (y0 + y1), 0.5f * (z0 + z1)), r, {{V(0.012f * j(1), 1, 0.03f * j(2)), r.y * 0.99f}, {V(0.012f * j(3), -1, 0.03f * j(4)), r.y * 0.99f}, {V(1, 0.10f * j(5), 0.10f * j(6)), r.x * 0.99f}, {V(-1, 0.10f * j(7), 0.10f * j(8)), r.x * 0.99f}, {V(0.03f * j(9), 0.05f * j(10), 1), r.z * 0.985f}, {V(0.03f, 0.03f, -1), r.z * 0.985f}}, seed, 0, 0, roll).wear = 0.014f;
	};
	const float T = thick(2.2f), t = thick(1.2f);
	bar(-7.60f, -6.02f, 2.13f, 2.43f, FACE + 0.035f, FACE - 0.47f, 9301, -0.5f);
	bar(-7.52f, -6.06f, 2.13f, 2.40f, FACE - 0.47f, FACE - 0.94f, 9302, 0.4f);
	bar(-7.56f, -6.10f, 2.13f, 2.42f, FACE - 0.94f, FACE - T, 9303, 0.0f);
	bar(-7.34f, -6.28f, 1.10f, 1.215f, FACE + 0.075f, FACE - 0.62f, 9311, -0.6f);
	bar(-7.30f, -6.32f, 1.08f, 1.205f, FACE - 0.62f, FACE - t, 9312, 0.0f);
	// 窗洞两边：前后两面石头中间露着的，竖着塞几块
	for (int k = 3; k < 6; k++) for (int side = 0; side < 2; side++) {
		const float y0 = LAY[k], y1 = LAY[k + 1], x = side ? -6.38f : -7.24f, a = side ? 0.30f : 0.24f;
		crag(V(x + (side ? 0.5f : -0.5f) * a, 0.5f * (y0 + y1), FACE - 0.5f * thick(1.6f)), V(0.5f * a, 0.5f * (y1 - y0) - 0.006f, 0.46f), {{V(0, 1, 0.02f), 0.5f * (y1 - y0) - 0.008f}, {V(0, -1, 0), 0.5f * (y1 - y0) - 0.008f}, {V(1, 0.02f, 0.03f), 0.49f * a}, {V(-1, 0.02f, 0.03f), 0.49f * a}, {V(0.03f, 0, 1), 0.45f}, {V(0, 0, -1), 0.45f}}, 9320 + k * 2 + side);
	}
	// 两头断面里露着的碎石
	for (int i = 0; i < 64; i++) {
		const bool l = i & 1; const float y = 0.12f + 2.9f * rnd1(i, 9501), T1 = thick(y), r = 0.065f + 0.060f * rnd1(i, 9502), x = l ? broken(y) + 0.10f + 0.36f * rnd1(i, 9503) : torn(y) - 0.10f - 0.34f * rnd1(i, 9503);
		if (y > 1.02f && y < 2.5f && x > -7.45f && x < -6.2f) continue;
		lump(V(x, y, FACE - 0.5f * T1 + (T1 - 0.62f) * (rnd1(i, 9504) - 0.5f)), V(r * 1.35f, r * 0.75f, r), 9510 + i, 360.0f * rnd1(i, 9505), 30.0f * (rnd1(i, 9506) - 0.5f), 30.0f * (rnd1(i, 9507) - 0.5f)).mud = 0;
	}
	// 塌下来的只堆在左头和右头脚下，当中那片墙根是空的
	auto drop = [](int n, float x0, float x1, float y0, float z0, float z1, float big, int seed) { for (int i = 0; i < n; i++) { const float r = big * (0.42f + 0.70f * sqr(rnd1(i, seed))); falling(V(mix(x0, x1, rnd1(i, seed + 1)), y0 + 0.27f * i, mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.35f + 0.5f * rnd1(i, seed + 3)), r * (0.62f + 0.25f * rnd1(i, seed + 4)), r), seed + 10 + i, 360.0f * rnd1(i, seed + 5), 40.0f * (rnd1(i, seed + 6) - 0.5f), 0); } };
	drop(12, -8.55f, -7.70f, 0.35f, 0.52f, 0.86f, 0.25f, 9600);
	drop(7, -8.80f, -8.50f, 0.30f, -0.95f, 0.20f, 0.22f, 9640);
	{ ash& s = flag(V(-7.05f, 0.55f, 0.72f), 0.36f, 0.27f, 0.095f, 9681, 20.0f, 46.0f, 8.0f); freed(s); }
#ifndef UNSETTLED
	#include "settled/ruin_window.inc"
#endif
}
static float soil(v3 p) {
	static const float M[][5] = {{-8.20f, 0.35f, 0.80f, 0.60f, 0.16f}, {-8.55f, -0.45f, 0.50f, 0.85f, 0.12f}, {-6.60f, 0.20f, 1.10f, 0.36f, 0.05f}, {-4.40f, -0.35f, 0.55f, 0.75f, 0.09f}};
	float d = p.y < 1.0f ? mound(p, M) : 9.0f;
	const float w = 0.040f * gn(p * 2.9f, 66) + 0.014f * gn(p * 9.0f, 67), T = thick(p.y), z = p.z - (FACE - 0.5f * T);
	float c = smax(std::fabs(z) - (0.5f * T - 0.27f) + w, std::fmax((broken(p.y) + 0.24f - p.x) * 0.72f, p.x - torn(p.y) + 0.26f) + w, 0.08f);
	c = smax(c, p.y - 2.98f + 2.0f * w, 0.06f);
	c = std::fmax(c, -std::fmax(std::fabs(p.x - 0.5f * (WINDOW.x0 + WINDOW.x1)) - 0.55f, std::fabs(p.y - 0.5f * (1.10f + HEAD.y1)) - 0.70f));      // 窗洞里没有泥
	return smin(d, c, 0.06f);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.58f, 0.10f)), 0.62f, 0.040f, 0.9f, 241}};
static const seam SEAM[] = {{0.05f, 0.014f, 0.015f, 271}, {0.55f, 0.011f, 0.012f, 277}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
