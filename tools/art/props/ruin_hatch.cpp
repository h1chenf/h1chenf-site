// 盖着板的废梯井（第一章底图 10 号）：地上一个圆口子，大块乱石头垒了一圈矮井台，压着一圈扁石头；朝镜头偏右的那一角整个塌了，看得见里头是黑的。
// 一架木梯子从里头伸上来，高出井台快一米，往右歪十度，露在天光里的有两根整的横档：梯子就是“这儿能下去”的记号。两根杆子一高一低，矮的那根断了。
// 口上原来并着盖几块厚板：靠后的一块还横着，当中一块断开，左半截让人推到左边，右半截顺着塌口滑下来。
// 井台（带梯子）和板是两件（以后主角从底下把板顶开），原点是同一个（井口正中），摆在同一处就对上。
//   PART 0 两件一起，只拿来看样子；1 井台和梯子（ruin_hatch_base.cpp）；2 板（ruin_hatch_lid.cpp）
// 井口里半径 0.44，朝上是空的，往下也是空的，底下接别的。
#ifndef PART
#define PART 0
#endif
#include "core.hpp"
#if PART == 2
static const box BOX = {{-1.34f, -0.08f, -0.62f}, {1.30f, 1.06f, 1.00f}};
#else
static const box BOX = {{-1.36f, -0.14f, -1.04f}, {1.44f, 1.72f, 1.30f}};
#endif
#ifndef CELL
#define CELL 0.0052f
#endif
#include "erode.hpp"
#define WOODY
#include "rubble.hpp"

static const float IN = 0.46f, OUT = 0.70f, RM = 0.5f * (IN + OUT), TOP = 0.66f;                       // 井口里半径、外半径、当中、井台多高
// 井台垒到多高：绕着圈走（0 右，90 朝镜头，180 左），朝镜头偏右那一角一级一级塌下去
static const float STEP_AT[][2] = {{-180, 0.64f}, {-24, 0.50f}, {4, 0.33f}, {30, 0.12f}, {82, 0.27f}, {104, 0.46f}, {126, 0.64f}, {181, 0.64f}};
static float crest(float x, float z) {
	const float a = std::atan2(z, x) * 57.29578f + 5.0f * gn(V(x * 2.3f, 0.5f, z * 2.3f), 69);
	for (int i = 6; i > 0; i--) if (a >= STEP_AT[i][0]) return STEP_AT[i][1];
	return STEP_AT[0][1];
}
static void lay() {
#if PART != 2
	const float L = 6.2831853f * RM, FROM = 262.0f;                                                    // 先垒成一面直的，再卷起来；接缝藏在后头
	auto at = [&](float u, float r) { const float a = (FROM - u / RM * 57.29578f) * 0.01745329f; return V(r * std::cos(a), 0, r * std::sin(a)); };
	auto keep = [&](float u, float y, float h) { const v3 q = at(u, RM); return y + 0.22f * h < crest(q.x, q.z) && u > 0.0f && u < L; };
	auto face = [&](float, float y) { return 0.5f * (OUT - IN) + 0.045f * (1.0f - y / TOP); };
	auto back = [&](float, float) { return -0.5f * (OUT - IN); };
	std::vector<cellstone> F = dry(0.0f, L, 0.0f, TOP, keep, face, 1.0f, 0.235f, 9815);
	const size_t inner = STONES.size();
	dry(0.0f, L, 0.0f, TOP, keep, back, -1.0f, 0.15f, 9825);
	for (size_t i = inner; i < STONES.size(); i++) STONES[i].tone = 0.42f;                              // 里头那一面常年不见光，又潮
	pins(F, keep, face, 1.0f, 0.16f, 9835);
	curl(0, V(0, 0, 0), RM, 0.0f, FROM);
	// 顶上压的一圈扁石头：没塌的那大半圈才有，缺了两块；塌口边上那块歪出去，眼看要掉
	static const float CAP[][5] = {{139, 0.00f, 0.0f, 0.0f, 1.00f}, {171, 0.00f, 1.0f, -1.5f, 1.06f}, {204, 0.00f, -1.5f, 1.0f, 0.96f}, {268, 0.00f, 1.0f, 1.0f, 1.05f}, {301, 0.00f, 0.0f, -1.0f, 0.95f}};
	for (int i = 0; i < 5; i++) {
		const float a = CAP[i][0] * 0.01745329f, r = RM + 0.020f + 0.02f * rnd1(i, 9841);
		ash& s = flag(V(r * std::cos(a), 0.668f + CAP[i][1] + 0.012f * rnd1(i, 9842), r * std::sin(a)), 0.172f * CAP[i][4], 0.165f, 0.078f + 0.018f * rnd1(i, 9843), 9845 + i, -90.0f - CAP[i][0], CAP[i][2], CAP[i][3]);
		s.mud = 0;
	}
	{ const float a = 113.0f * 0.01745329f; flag(V(0.63f * std::cos(a), 0.535f, 0.63f * std::sin(a)), 0.185f, 0.160f, 0.080f, 9851, -90.0f - 106.0f, 9.0f, -16.0f).mud = 0; }
	// 塌下来的：大的是井台上的，扁的是压顶的
	for (int i = 0; i < 12; i++) { const float r = 0.135f * (0.45f + 0.70f * sqr(rnd1(i, 9861))); falling(V(0.40f + 0.62f * rnd1(i, 9862), 0.25f + 0.15f * i, 0.62f + 0.34f * rnd1(i, 9863)), V(r * (1.30f + 0.5f * rnd1(i, 9864)), r * (0.60f + 0.25f * rnd1(i, 9865)), r), 9870 + i, 360.0f * rnd1(i, 9866), 40.0f * (rnd1(i, 9867) - 0.5f), 0); }
#else
	guard(V(-0.1f, 0.5f, -0.1f), V(0.1f, 0.6f, 0.1f));
#endif
#ifndef UNSETTLED
#if PART != 2
	#include "settled/ruin_hatch.inc"
#endif
#endif
}
static float soil(v3 p) {
#if PART == 2
	(void)p; return 9.0f;
#else
	static const float M[][5] = {{0.72f, 0.72f, 0.72f, 0.50f, 0.085f}, {-0.62f, 0.52f, 0.78f, 0.50f, 0.075f}, {-0.80f, -0.35f, 0.50f, 0.60f, 0.09f}, {0.80f, -0.30f, 0.50f, 0.60f, 0.09f}};
	const float k = std::hypot(p.x, p.z), w = 0.024f * gn(p * 3.7f, 66) + 0.010f * gn(p * 11.0f, 67);
	float d = p.y < 0.7f ? mound(p, M) : 9.0f;
	d = std::fmax(d, IN + 0.05f - k);                                                                  // 井口里没有土
	const float top = crest(p.x, p.z);
	return smin(d, smax(std::fabs(k - RM) - 0.5f * (OUT - IN) + 0.105f + w, p.y - top + 0.12f + w, 0.05f), 0.05f);      // 两层石头当中填的泥
#endif
}
// ---------------- 木头：板（当中两块断了）、梯子 ----------------
#include "poles.hpp"
static const float PITH[2] = {0.030f, -0.060f};
static const float RINGW = 0.018f, RELIEF = 0.0040f;
static const knot KNOT[] = {{0.62f, 90.0f, 0.020f}, {5.55f, 90.0f, 0.024f}, {10.70f, 90.0f, 0.018f}, {15.60f, 90.0f, 0.020f}, {30.70f, 40.0f, 0.014f}, {35.90f, 120.0f, 0.013f}};
static const split SPLIT[] = {{90.0f, -0.1f, 0.85f, 0.0060f, 0.030f, 1}, {90.0f, 5.6f, 6.6f, 0.0070f, 0.034f, 2}, {90.0f, 10.0f, 10.7f, 0.0060f, 0.030f, 3}, {90.0f, 15.0f, 15.9f, 0.0055f, 0.028f, 4}, {70.0f, 30.2f, 31.4f, 0.0045f, 0.020f, 5}, {110.0f, 35.1f, 36.3f, 0.0045f, 0.020f, 6}};
static float damp_at(v3 p, const tim& q) { return sat(0.40f + 0.50f * step01(0.60f, 0.10f, p.y) + 0.25f * gn(V(q.t * 2.0f, q.a * 9.0f, 0.5f), 41)); }
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = {
#if PART != 1
		{V(-0.90f, 0.768f, -0.100f), V(0.80f, 0.612f, -0.030f), 0.150f, 0.030f, 0.0f, 0.0f, 0, 31, false, V(0, 0, 0), V(0, 0, 0), 0.010f},          // 靠后的一块，还横在口上
		{V(-1.13f, 0.640f, 0.410f), V(-0.11f, 0.838f, 0.110f), 0.142f, 0.030f, 0.0f, 5.0f, 1, 32, false, V(0, 0, 0), V(0, 0, 0), 0.008f},           // 断了的左半截，推到左边，断口悬在口子上头
		{V(1.12f, 0.055f, 0.720f), V(0.24f, 0.470f, 0.260f), 0.140f, 0.030f, 6.0f, 15.0f, 1, 34, false, V(0, 0, 0), V(0, 0, 0), 0.008f},           // 右半截，顺着塌口滑下来，断口朝着井里
#endif
#if PART != 2
		{V(-0.180f, -0.120f, -0.250f), V(0.118f, 1.570f, -0.452f), 0.037f, 0.031f, 0.0f, 30.0f, 0, 51, true, V(0, 0, 0), V(0.15f, 1.0f, 0.3f), 0.014f},      // 梯子左边那根
		{V(0.160f, -0.120f, -0.250f), V(0.440f, 1.450f, -0.438f), 0.035f, 0.030f, 0.0f, 35.0f, 1, 52, true, V(0, 0, 0), V(0, 0, 0), 0.014f},                 // 右边那根，断了
		{V(-0.170f, 0.115f, -0.278f), V(0.235f, 0.095f, -0.276f), 0.018f, 0.017f, 0.0f, 40.0f, 0, 53, true, V(0, 0, 0), V(0, 0, 0), 0.004f},
		{V(-0.120f, 0.405f, -0.313f), V(0.287f, 0.385f, -0.311f), 0.018f, 0.017f, 0.0f, 41.0f, 0, 54, true, V(0, 0, 0), V(0, 0, 0), 0.004f},
		{V(-0.070f, 0.700f, -0.348f), V(0.055f, 0.692f, -0.347f), 0.018f, 0.016f, 0.0f, 43.0f, 1, 56, true, V(0, 0, 0), V(0, 0, 0), 0.0f},           // 断得只剩一截的横档，让板挡着
		{V(-0.010f, 1.050f, -0.390f), V(0.402f, 1.026f, -0.388f), 0.020f, 0.019f, 0.0f, 42.0f, 0, 55, true, V(0, 0, 0), V(0, 0, 0), 0.005f},          // 这两根整的露在天光里
		{V(0.038f, 1.335f, -0.424f), V(0.448f, 1.306f, -0.422f), 0.020f, 0.019f, 0.0f, 44.0f, 0, 57, true, V(0, 0, 0), V(0, 0, 0), -0.005f},
#endif
	};
	return P;
}
#include "timber.hpp"
static float woodwork(v3 p) { tim q; float d; which(p, &q, &d); return d > 0.03f ? d : cracks(d, q); }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.42f, 0.10f, 0.90f)), 0.16f, 0.030f, 0.9f, 341}};
static const seam SEAM[] = {{0.05f, 0.012f, 0.014f, 371}, {0.55f, 0.010f, 0.012f, 377}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
