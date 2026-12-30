// 平路子：路基是薄石片斜着插的。一片挨一片全往右倒，像书架上倒下去的一排书；插到右头换了个人，剩下半米平着垒完。
// 谁做的：这一带出薄石片，斜着插不用灰，越压越紧。怎么坏的：当中掉了三片，后头的土露出来，边上几片松了，多倒下去一截。
// 影子：路沿底下一排往右倒的斜道道，中间豁一个黑口子。别的路基都是横的，就它是斜的。
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0056f;
static const box BOX = {{-0.44f, -0.80f, -1.16f}, {4.04f, 0.15f, 1.74f}};
static const int VAR = 31;
static const slab S[] = {
	{0.02f, 0.82f, -0.12f, 1.00f, 0.150f,  0.002f, 0.010f, -0.006f,  0.00f,  0.04f},
	{0.87f, 1.60f, -0.10f, 1.03f, 0.120f, -0.004f, 0.006f, 0.008f,  0.04f, -0.03f},
	{1.65f, 2.30f, -0.13f, 0.98f, 0.125f, -0.010f, -0.012f, 0.014f, -0.03f,  0.05f},
	{2.35f, 3.24f, -0.09f, 1.04f, 0.120f,  0.002f, 0.004f, 0.006f,  0.05f, -0.04f},
	{3.29f, 3.99f, -0.13f, 1.01f, 0.150f,  0.001f, 0.010f, 0.004f, -0.04f,  0.00f},
	{0.36f, 1.66f, -1.03f, -0.17f, 0.150f, -0.004f, -0.004f, 0.004f, 0.03f,  0.04f},
	{1.71f, 2.62f, -0.97f, -0.15f, 0.150f,  0.006f, 0.006f, -0.004f, 0.04f, -0.05f},
	{2.67f, 3.50f, -1.02f, -0.18f, 0.150f, -0.004f, 0.006f, 0.006f, -0.05f, 0.02f},
	{3.56f, 4.32f, -1.00f, -0.18f, 0.150f, -0.006f, 0.006f, -0.004f, 0.00f,  0.03f},
};
static const int N = 9, FRONT = 5;
static const block BLOCK[] = {
	// 右头平着垒完的几块
	{V(3.120f, -0.215f, 0.830f), V(0.180f, 0.055f, 0.200f),  0.060f, 0.030f, 0.030f,  3101, 0.82f, 1, 0, 0.62f, 0, 0, 0.018f, 0},
	{V(3.180f, -0.335f, 0.850f), V(0.230f, 0.058f, 0.200f), -0.080f, 0.040f, -0.020f, 3102, 0.84f, 2, 0, 0.58f, 0, 0, 0.018f, 0},
	{V(3.090f, -0.465f, 0.880f), V(0.170f, 0.064f, 0.200f),  0.100f, 0.030f, 0.040f,  3103, 0.86f, 1, 0, 0.54f, 0, 0, 0.020f, 0},
	{V(3.380f, -0.470f, 0.860f), V(0.100f, 0.058f, 0.180f), -0.200f, 0.050f, -0.050f, 3104, 0.88f, 1, 0, 0.52f, 0, 0, 0, 0},
	{V(3.200f, -0.600f, 0.920f), V(0.220f, 0.062f, 0.200f), -0.050f, 0.060f, 0.020f,  3105, 0.88f, 2, 0, 0.50f, 0, 0, 0.018f, 0},
	// 掉下来的三片：平躺在坎脚
	{V(1.640f, -0.655f, 1.380f), V(0.230f, 0.030f, 0.140f),  0.350f, 0.120f, 0.100f,  3111, 0.70f, 2, 0, 0.86f, 0, 0, 0, 0},
	{V(2.020f, -0.640f, 1.280f), V(0.200f, 0.028f, 0.130f), -0.500f, 0.200f, -0.160f, 3112, 0.72f, 1, 0, 0.90f, 0, 0, 0, 0},
	{V(1.880f, -0.605f, 1.420f), V(0.170f, 0.026f, 0.110f),  0.900f, 0.080f, 0.220f,  3113, 0.70f, 2, 0, 0.94f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), PAVE = 0;
// 斜插的石片：x 从左到右一片一片，每片厚薄、长短、倒得多狠、探出来多少都不一样
struct leaf { float x, thick, tilt, out, top; int seed; };
static std::vector<leaf> LEAF;
static bool plant() {
	float x = 0.50f; int i = 0;
	while (x < 3.02f) {
		const float t = 0.042f + 0.095f * std::pow(rnd1(i, 3121), 2.0f);
		const bool gone = x > 1.60f && x < 1.98f;                                             // 当中掉了三片
		const float loose = bell(x - 2.06f, 0.14f) + 0.6f * bell(x - 1.50f, 0.12f);
		if (!gone) LEAF.push_back({x + 0.5f * t, 0.5f * t, 0.66f + 0.10f * (rnd1(i, 3122) - 0.5f) + (x > 1.98f ? -0.24f : 0.10f) * loose, 0.955f + 0.19f * (rnd1(i, 3123) - 0.5f) + 0.05f * loose, -0.135f - 0.05f * rnd1(i, 3124) * rnd1(i, 3125), i});
		x += t / 0.79f + (rnd1(i, 3126) < 0.45f ? -0.016f : 0.008f + 0.020f * rnd1(i, 3127)); i++;                        // 有的贴死，有的松开一两厘米
	}
	return true;
}
static const bool PLANTED = plant();
static float leaves(v3 p, int* which, v3* own) {
	float d = 9.0f; if (p.y > 0.05f || p.z < 0.35f || p.x < 0.10f || p.x > 3.75f) return 0.12f + std::fmax(0.0f, 0.35f - p.z);
	const v3 w = V(p.x + 0.010f * gn(p * V(5.0f, 5.0f, 2.0f), 3131), p.y + 0.010f * gn(p * V(5.0f, 5.0f, 2.0f), 3132), p.z);
	for (const leaf& f : LEAF) {
		// 片子的脚在 (x, -0.42)，往右倒：长的那个方向 (sin, cos)
		const float s = std::sin(f.tilt), c = std::cos(f.tilt), gx = w.x - f.x, gy = w.y + 0.40f;
		const float along = gx * s + gy * c, across = gx * c - gy * s; if (std::fabs(across) > f.thick + 0.09f) { d = std::fmin(d, std::fabs(across) - f.thick - 0.03f); continue; }
		const float up = p.y - f.top - 0.020f * gn(V(f.seed * 1.7f, p.z * 9.0f, 0.5f), 3133), dn = -0.80f - p.y;
		const float belly = 0.05f * sqr(sat((-p.y - 0.15f) / 0.5f));                                 // 越往底下越往外撑一点，压得住
		const float front = p.z - f.out - belly - 0.055f * chips(V(f.seed * 0.37f + 0.15f * p.x, along, p.z * 0.2f), 0.13f, 3134) - 0.012f * gn(V(f.seed * 2.3f, along * 14.0f, 0.5f), 3135);
		float v = smax(std::fabs(across + 0.006f * gn(V(f.seed * 1.1f, along * 6.0f, p.z * 6.0f), 3136)) - f.thick * (1.0f + 0.25f * gn(V(f.seed * 3.3f, along * 4.0f, p.z * 3.0f), 3137)), std::fmax(std::fmax(up, dn), front), 0.008f);
		v += 0.007f * step01(0.10f, 0.0f, std::fabs(gn(V(f.seed * 5.1f, across * 26.0f, 0.5f), 3138))) * step01(-0.06f, -0.01f, front);          // 薄片自己又分了层，边上一道细缝
		if (v < d) { d = v; if (which) *which = f.seed; if (own) *own = V(along, across, p.z); }
	}
	return d;
}
static float dig(v3 p) { return 0.16f * step01(0.52f, 0.80f, p.x) * step01(3.44f, 3.10f, p.x) * step01(-0.13f, -0.20f, p.y) + 0.10f * std::exp(-sqr((p.x - 1.98f) / 0.20f)) * step01(-0.12f, -0.22f, p.y); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 4; return leaves(p, nullptr, nullptr); }
static float grain(v3 p) { int i = 0; v3 e = p; leaves(p, &i, &e); return 1.6f * e.y + 0.05f * e.x + 0.61f * i; }
#define ROCK_BED(p) grain(p)
#define ROCK_LIP(p) (-0.15f - (p).y)
#define ROUGH_PITS 0.22f
#define BOTTOM(p) ((p).x < 0.60f || (p).x > 3.30f ? -0.25f - 0.154f * ((p).z + 1.1f) : -0.34f - 0.135f * ((p).z + 1.1f))
#define GULLY 0.5f
static const inkline INK[] = {{1, 1.62f, 0.026f, 0.00f, -0.15f, 1}, {1, 2.32f, 0.020f, 0.00f, -0.15f, 2}};
#include "pave.hpp"
