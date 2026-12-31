// 平路甲十二：从前拉纤的路。底下走船，人在上头拉，绳子一头在船上、一头在肩上，回回都从这块石头的沿口上勒过去。勒了多少年，石头沿上勒出一道一道的槽，浅的一指，深的能塞进半条胳膊，槽里磨得跟碗底一样滑。
// 谁做的：拉纤的人，都是往一个方向走，所以槽全往一边斜。怎么坏的：有一道勒得太深，两道槽当中那块站不住，自己崩下来了，掉在坎脚。
// 影子：又直又厚的一条路沿，沿口上一排深浅不一的小豁口，挤在当中那一段，有一处掉了一整块角；底下是两层长条石头。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0056f;
static const box BOX = {{-0.44f, -0.86f, -1.16f}, {4.04f, 0.15f, 1.76f}};
static const int VAR = 100;
// 槽：在路沿上哪儿、跟路沿夹多大角、往上仰多少、咬进去多深、绳子多粗
struct gouge { float x, a, up, deep, r; };
static const gouge ROPE[] = {
	{1.150f, 1.22f, 0.66f, 0.022f, 0.015f}, {1.610f, 1.12f, 0.60f, 0.050f, 0.020f}, {1.690f, 1.18f, 0.66f, 0.026f, 0.014f},
	{2.180f, 1.24f, 0.68f, 0.030f, 0.016f}, {2.372f, 1.10f, 0.58f, 0.066f, 0.022f}, {2.446f, 1.16f, 0.64f, 0.038f, 0.015f}, {2.622f, 1.08f, 0.56f, 0.080f, 0.022f}, {2.846f, 1.14f, 0.60f, 0.058f, 0.019f}, {3.060f, 1.26f, 0.70f, 0.022f, 0.014f}, {3.128f, 1.20f, 0.64f, 0.034f, 0.016f},
};
static const float LIP = 0.985f;
static float rope_(v3 p) {                                                     // 槽里头是负的
	if (p.z < 0.55f || p.y < -0.36f || p.x < 0.95f || p.x > 3.30f) return 9.0f;
	float d = 9.0f;
	for (const gouge& g : ROPE) {
		if (std::fabs(p.x - g.x) > 0.42f) continue;
		const v3 w = V(std::cos(g.a) * std::cos(g.up), std::sin(g.up), -std::sin(g.a) * std::cos(g.up)), m = V(0, 0.66f, 0.751f), n = norm(m - w * dot(m, w)), b = V(w.y * n.z - w.z * n.y, w.z * n.x - w.x * n.z, w.x * n.y - w.y * n.x);
		const v3 q = p - (V(g.x, 0.0f, LIP) - m * g.deep); const float along = dot(q, w), u = dot(q, n) + 0.06f * along * along / (0.05f + g.deep), v = dot(q, b) + 0.04f * along + 0.004f * gn(q * 9.0f, 10110);          // 绳子是绷直的，槽底往两头稍稍翘着出去
		d = std::fmin(d, std::hypot(v, std::fmin(u, 0.0f)) - g.r * (1.0f + 5.0f * std::fmax(u, 0.0f)));
	}
	return d;
}
static float chunk_(v3 p) {                                                    // 两道深槽当中崩掉的那块角
	const v3 n = norm(V(0.20f, 0.60f, 0.78f)); const float br = dot(p - V(2.735f, -0.128f, LIP), n) + 0.050f * chips(p * V(1.0f, 1.2f, 1.0f), 0.130f, 10101) + 0.014f * chips(p, 0.045f, 10102);
	return std::fmax(-br, std::fabs(p.x - 2.740f - 0.12f * (p.z - LIP)) - 0.112f);
}
#define CARVE(p, d) smax(smax(d, -rope_(p), 0.007f), -chunk_(p), 0.004f)
static const slab S[] = {
	{0.02f, 0.80f, -0.12f, 0.99f, 0.150f,  0.001f,  0.008f,  0.002f,  0.00f,  0.02f},
	{0.85f, 1.95f, -0.10f, 0.98f, 0.196f, -0.002f, -0.004f,  0.002f,  0.02f, -0.02f},
	{2.00f, 3.30f, -0.12f, 0.99f, 0.208f, -0.004f,  0.005f,  0.000f, -0.02f,  0.03f},
	{3.35f, 3.99f, -0.10f, 0.98f, 0.150f,  0.002f, -0.005f,  0.003f,  0.03f,  0.00f},
	{0.36f, 1.30f, -1.02f, -0.18f, 0.138f, -0.003f,  0.008f,  0.012f,  0.00f,  0.03f},
	{1.35f, 2.36f, -1.00f, -0.17f, 0.130f,  0.000f, -0.006f,  0.016f,  0.03f, -0.02f},
	{2.41f, 3.40f, -1.03f, -0.19f, 0.134f, -0.004f,  0.007f,  0.010f, -0.02f,  0.01f},
	{3.45f, 4.32f, -1.00f, -0.18f, 0.146f, -0.002f,  0.006f,  0.006f,  0.01f,  0.00f},
};
static const int N = 8, FRONT = 4;
static const block BLOCK[] = {
	{V(0.990f, -0.318f, 0.780f), V(0.400f, 0.112f, 0.170f),  0.030f, 0.030f,  0.014f, 10001, 0.52f, 3, 0, 0.70f, 0, 0, 0.010f, 0},              // 上头一层三条长的
	{V(1.835f, -0.334f, 0.790f), V(0.430f, 0.100f, 0.170f), -0.026f, 0.040f, -0.010f, 10002, 0.54f, 3, 0, 0.62f, 0, 0, 0.010f, 0},
	{V(2.830f, -0.336f, 0.785f), V(0.540f, 0.098f, 0.170f),  0.018f, 0.030f,  0.008f, 10003, 0.50f, 3, 0, 0.74f, 0, 0, 0.010f, 0},
	{V(0.835f, -0.585f, 0.905f), V(0.250f, 0.130f, 0.180f), -0.050f, 0.050f, -0.020f, 10004, 0.40f, 3, 0, 0.50f, 0, 0, 0.018f, 0},              // 底下一层泡过水的，棱磨圆了，颜色深
	{V(1.480f, -0.592f, 0.925f), V(0.375f, 0.128f, 0.180f),  0.040f, 0.060f,  0.016f, 10005, 0.42f, 3, 0, 0.46f, 0, 0, 0.018f, 0},
	{V(2.230f, -0.590f, 0.905f), V(0.350f, 0.130f, 0.180f), -0.020f, 0.050f, -0.012f, 10006, 0.40f, 3, 0, 0.52f, 0, 0, 0.018f, 0},
	{V(2.960f, -0.600f, 0.930f), V(0.350f, 0.122f, 0.180f),  0.060f, 0.060f,  0.024f, 10007, 0.44f, 3, 0, 0.48f, 0, 0, 0.018f, 0},
	{V(2.660f, -0.690f, 1.420f), V(0.115f, 0.052f, 0.078f),  0.500f, 0.260f,  0.180f, 10008, 0.56f, 2, 0, 0.92f, 0, 0, 0.006f, 0},              // 崩下来的那块角
	{V(2.900f, -0.730f, 1.500f), V(0.048f, 0.030f, 0.040f), -0.600f, 0.080f, -0.100f, 10009, 0.80f, 2, 0, 0.80f, 0, 0, 0, 0},
	{V(2.460f, -0.735f, 1.540f), V(0.036f, 0.024f, 0.030f),  0.900f, 0.060f,  0.120f, 10010, 0.82f, 1, 0, 0.84f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), PAVE = 0;
static float dig(v3 p) { return 0.20f * step01(0.46f, 0.76f, p.x) * step01(3.60f, 3.34f, p.x) * step01(-0.84f, -0.72f, p.y); }
static float cut(v3) { return 9.0f; }
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#define NEW(p) (0.7f * step01(0.020f, 0.004f, std::fabs(chunk_(p))) * step01(0.0f, -0.02f, (p).y))
#define BOTTOM(p) ((p).x < 0.50f || (p).x > 3.55f ? -0.25f - 0.154f * ((p).z + 1.1f) : -0.60f - 0.070f * ((p).z + 1.1f))
#define PLUG 0.07f
#define GULLY 0.5f
static const inkline INK[] = {{1, 1.24f, 0.022f, 0.00f, -0.40f, 1}, {1, 2.90f, 0.026f, 0.00f, -0.42f, 2}};
// 槽里头：绳子磨了几十年，滑，颜色浅一点，带着一丝一丝顺着绳子走的细道
#define TINT(p, n, c) worn_(p, c)
static void worn_(v3 p, Paint& c);
#include "pave.hpp"
static void worn_(v3 p, Paint& c) {
	const float in = AT.kind == 0 ? step01(0.014f, 0.002f, std::fabs(rope_(p))) : 0.0f; if (in <= 0.0f) return;
	c.rough = mix(c.rough, 0.40f, in); c.alb = mix(c.alb, V(0.150f, 0.146f, 0.138f), 0.75f * in); c.damp = mix(c.damp, 0.50f, in);
}
