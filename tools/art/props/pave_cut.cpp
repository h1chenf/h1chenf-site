// 平路甲五：有人看上了路沿那两块好石板，撬走了。底下垫的东西一层一层露出来：最上头薄石片码的，中间一层砂，再下头一层河滩上的圆石头，最底下才是土。撬下来的一块搬到坎脚就裂了，没人要，扔在那儿。
// 谁做的：修房子的人，夜里来的。怎么坏的：石板没了，雨一场一场往里灌，砂先走，圆石头跟着松，掉了几颗。
// 影子：平平的路沿到当中矮下去一掌，隔两步又高回来；矮下去的那一截，断面上一道一道粗细不一样的横条；底下斜着一块断石板。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.86f, -1.16f}, {4.04f, 0.15f, 1.86f}};
static const int VAR = 89;
static const slab S[] = {
	{0.02f, 0.63f, -0.10f, 0.98f, 0.150f,  0.000f,  0.015f, -0.006f,  0.00f,  0.05f},
	{0.68f, 1.48f, -0.13f, 0.97f, 0.140f,  0.005f, -0.004f,  0.012f,  0.05f,  0.02f},
	{1.53f, 2.32f, -0.09f, 0.42f, 0.127f,  0.004f,  0.011f, -0.001f,  0.02f, -0.04f},                  // 外头那半截让人撬走了，剩里头这一条
	{2.37f, 3.29f, -0.11f, 0.45f, 0.133f, -0.001f,  0.003f,  0.003f, -0.04f, -0.04f},
	{3.34f, 3.99f, -0.12f, 0.98f, 0.150f,  0.002f,  0.012f,  0.004f, -0.04f,  0.00f},
	{0.36f, 1.35f, -1.03f, -0.18f, 0.127f, -0.004f,  0.003f,  0.002f,  0.00f,  0.04f},
	{1.40f, 2.24f, -1.02f, -0.21f, 0.141f, -0.004f, -0.008f, -0.001f,  0.04f,  0.02f},
	{2.29f, 3.48f, -0.99f, -0.20f, 0.135f, -0.002f,  0.004f,  0.014f,  0.02f,  0.00f},
	{3.53f, 4.32f, -1.00f, -0.18f, 0.144f, -0.004f, -0.007f,  0.012f,  0.00f,  0.00f},
};
static const int N = 9, FRONT = 5;
static std::vector<block> make() {
	std::vector<block> q; int id = 9500;
	static const float Y[3] = {-0.176f, -0.201f, -0.226f};
	for (int r = 0; r < 3; r++) for (int c = 0; c < 4; c++) {                                          // 薄石片：三层，一片压着一片；最上头那层从里到外铺了四排，看得见背
		if (r > 0 && c < 2) continue;                                                              // 底下两层只有外头看得见
		float x = 1.46f + 0.10f * rnd1(r * 7 + c, 9501); const float z = c == 3 ? 0.945f : c == 2 ? 0.780f : c == 1 ? 0.620f : 0.480f, end = 3.36f;
		for (int k = 0; k < 24 && x < end; k++) {
			const int g = r * 200 + c * 40 + k; const float w = 0.090f + 0.150f * std::pow(rnd1(g, 9502), 1.3f), cx = x + 0.5f * w; x += w * (0.90f + 0.16f * rnd1(g, 9503));
			if (c == 3 && rnd1(g, 9504) < (r == 0 ? 0.20f : 0.10f)) continue;                      // 掉了的
			q.push_back({V(cx, Y[r] + 0.007f * (rnd1(g, 9505) - 0.5f), z + 0.040f * (rnd1(g, 9506) - 0.5f) + 0.012f * r), V(0.54f * w, 0.0115f + 0.0040f * rnd1(g, 9507), 0.088f + 0.022f * rnd1(g, 9508)), 0.34f * (rnd1(g, 9509) - 0.5f), 0.09f * (rnd1(g, 9510) - 0.2f), 0.09f * (rnd1(g, 9511) - 0.5f), id++, 0.60f + 0.20f * rnd1(g, 9512), 1 + g % 3, 0, 0.62f + 0.34f * rnd1(g, 9513), 0, 0, 0.004f, 0});
		}
	}
	q.push_back({V(2.760f, -0.610f, 1.480f), V(0.340f, 0.060f, 0.240f),  0.240f,  0.340f, -0.150f, 9591, 0.44f, 3, 0, 0.90f, 0, 0, 0.012f, 0.34f});          // 撬下来又扔了的那块，断了一角
	q.push_back({V(2.250f, -0.700f, 1.560f), V(0.110f, 0.048f, 0.080f), -0.420f,  0.160f,  0.120f, 9592, 0.60f, 3, 0, 0.86f, 0, 0, 0.010f, 0});
	q.push_back({V(1.120f, -0.300f, 0.830f), V(0.190f, 0.070f, 0.170f),  0.060f,  0.040f, -0.040f, 9593, 0.84f, 2, 0, 0.60f, 0, 0, 0.012f, 0});              // 两头没动过的老路基
	q.push_back({V(0.720f, -0.420f, 0.880f), V(0.150f, 0.066f, 0.160f), -0.100f,  0.050f,  0.050f, 9594, 0.86f, 2, 0, 0.54f, 0, 0, 0.012f, 0});
	q.push_back({V(1.180f, -0.470f, 0.900f), V(0.170f, 0.068f, 0.160f),  0.100f,  0.060f,  0.020f, 9595, 0.86f, 1, 0, 0.56f, 0, 0, 0.012f, 0});
	q.push_back({V(3.560f, -0.290f, 0.820f), V(0.150f, 0.064f, 0.160f),  0.080f,  0.030f,  0.030f, 9596, 0.84f, 2, 0, 0.58f, 0, 0, 0.012f, 0});
	q.push_back({V(1.920f, -0.180f, 0.960f), V(0.070f, 0.012f, 0.060f),  0.700f,  0.300f,  0.160f, 9597, 0.70f, 2, 0, 0.92f, 0, 0, 0, 0});                      // 撬松了、翘着的一片
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size(), PAVE = 0;
#include "egg.hpp"
static inline float bed_(float x) { return step01(1.36f, 1.56f, x) * step01(3.44f, 3.26f, x); }              // 撬走石板的那一截
static inline float sag_(float x) { return 0.020f * gn(V(x * 1.5f, 0.5f, 0.5f), 9521); }                     // 各层不是拿尺子拉的
static bool sow() {
	if (!EGGS.empty()) return true;
	int s = 9530; static const float SIZE[5] = {0.086f, 0.070f, 0.054f, 0.040f, 0.028f}; static const int TRY[5] = {300, 700, 1400, 2200, 2600};
	for (int size = 0; size < 5; size++) for (int t = 0; t < TRY[size]; t++, s++) {
		const float r = SIZE[size] * (0.88f + 0.28f * rnd1(s, 9531)), x = 1.40f + 1.98f * rnd1(s, 9532), y = -0.372f + sag_(x) - 0.150f * rnd1(s, 9533) * (1.0f - 0.5f * r / 0.086f); if (bed_(x) < 0.4f) continue;
		if (std::hypot((x - 2.520f) / 0.170f, (y + 0.470f) / 0.080f) < 1.0f) continue;                    // 掉了几颗的地方
		egg_put(V(x, y, 0.985f + 0.32f * sqr(std::fmax(-y - 0.40f, 0.0f)) - 0.40f * r + 0.030f * (rnd1(s, 9534) - 0.5f)), r, s, 0.84f, 0.0f, 0.95f);
	}
	static const float F[6][4] = {{2.420f, -0.690f, 1.340f, 0.076f}, {2.060f, -0.715f, 1.420f, 0.060f}, {1.760f, -0.725f, 1.380f, 0.044f}, {3.180f, -0.715f, 1.500f, 0.056f}, {1.980f, -0.740f, 1.600f, 0.034f}, {3.340f, -0.735f, 1.420f, 0.036f}};
	for (int i = 0; i < 6; i++) egg_put(V(F[i][0], F[i][1], F[i][2]), F[i][3], 9560 + i, 0.7f, 0.0f, 0.95f);
	egg_sort(); return true;
}
static const bool SOWN = sow();
// 土：撬走石板的那截往外堆到路沿那么远，立着一面坎；砂层让雨冲掉一条，缩进去
static float dig(v3 p) {
	const float b = bed_(p.x), y = p.y - sag_(p.x), ends = step01(0.46f, 0.74f, p.x) * step01(3.60f, 3.36f, p.x);
	const float face = 0.930f + 0.020f * gn(V(p.x * 4.0f, p.y * 9.0f, 0.5f), 9541) - 0.055f * step01(-0.226f, -0.246f, y) * step01(-0.336f, -0.300f, y) * (0.7f + 1.2f * gn(V(p.x * 2.2f, 0.5f, 0.5f), 9542)) + 0.10f * step01(-0.50f, -0.62f, y);
	const float was = 0.50f + 0.17f * step01(-0.17f, -0.34f, y) + 0.60f * sqr(step01(-0.32f, -0.72f, y));
	return ends * mix(0.14f * step01(-0.80f, -0.66f, p.y), was - std::fmax(face, was - 0.16f), b);
}
static float cut(v3 p) { const float b = std::fmin(p.x - 1.50f, 3.31f - p.x); return b > -0.06f && p.z > 0.30f ? std::fmax(-0.196f + 0.006f * gn(p * V(9.0f, 0.0f, 9.0f), 9543) - p.y, std::fmax(0.46f - p.z, -b)) : 9.0f; }          // 石板没了，上头是空的
static float extra(v3 p, int* k) { int w; *k = 30; return eggs(p, &w); }
#define BOTTOM(p) ((p).x < 0.55f || (p).x > 3.55f ? -0.25f - 0.154f * ((p).z + 1.1f) : -0.36f - 0.150f * ((p).z + 1.1f))
#define PLUG 0.05f
#define GULLY 0.5f
#define OTHER_SKIN
static float extra_skin(v3 p, float d, int) { return egg_skin(p, d); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) { Paint c = egg_paint(p, n, flow, cave, edge); c.alb = c.alb * 0.84f; return c; }
static const inkline INK[] = {{1, 1.50f, 0.022f, 0.00f, -0.15f, 1}, {1, 3.33f, 0.022f, 0.00f, -0.15f, 2}};
#include "pave.hpp"
