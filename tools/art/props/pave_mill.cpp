// 平路寅：缺一块石板，拿一扇废磨盘补上。磨盘比缺口大，有一小半探在路沿外头，底下垫了两块石头；磨眼里汪着水，面上一道一道的磨齿让脚磨得快没了，靠外的边上磕掉一块。
// 谁做的：哪家的磨坏了，舍不得扔。怎么坏的：探出去的那一头吃不住劲，往下低了两指。
// 影子：直直的路沿上探出半个圆，圆的底下空着，两块垫石一高一矮。
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.80f, -1.16f}, {4.04f, 0.17f, 1.86f}};
static const int VAR = 33;
static const slab S[] = {
	{0.02f, 0.90f, -0.12f, 1.00f, 0.155f,  0.002f, 0.010f, -0.006f,  0.00f,  0.02f},
	{0.95f, 1.52f, -0.09f, 0.94f, 0.140f, -0.004f, 0.008f, 0.010f,  0.02f, -0.10f},
	{2.66f, 3.36f, -0.13f, 0.97f, 0.135f,  0.002f, -0.010f, 0.012f,  0.12f, -0.03f},
	{3.41f, 3.99f, -0.12f, 1.01f, 0.150f,  0.001f, 0.010f, 0.004f, -0.03f,  0.00f},
	{0.36f, 1.18f, -1.02f, -0.17f, 0.150f, -0.004f, -0.004f, 0.004f, 0.03f,  0.05f},
	{1.23f, 2.46f, -0.98f, -0.20f, 0.150f,  0.004f, 0.006f, -0.004f, 0.05f, -0.02f},
	{2.51f, 3.50f, -1.03f, -0.17f, 0.150f, -0.004f, 0.004f, 0.006f, -0.02f, 0.02f},
	{3.56f, 4.32f, -1.00f, -0.18f, 0.150f, -0.006f, 0.006f, -0.004f, 0.00f,  0.03f},
};
static const int N = 8, FRONT = 4;
static const block BLOCK[] = {
	{V(1.800f, -0.300f, 1.080f), V(0.170f, 0.105f, 0.150f),  0.250f, 0.060f, 0.080f,  3301, 0.86f, 2, 0, 0.62f, 0, 0, 0.018f, 0},             // 垫着磨盘的两摞
	{V(1.760f, -0.520f, 1.120f), V(0.210f, 0.110f, 0.180f), -0.150f, 0.080f, -0.050f, 3302, 0.88f, 1, 0, 0.56f, 0, 0, 0.022f, 0},
	{V(2.420f, -0.390f, 1.000f), V(0.150f, 0.180f, 0.150f),  0.420f, 0.050f, -0.140f, 3303, 0.90f, 2, 0, 0.56f, 0, 0, 0.020f, 0},
	{V(1.180f, -0.360f, 0.740f), V(0.190f, 0.100f, 0.170f),  0.100f, 0.040f, 0.060f,  3311, 0.90f, 1, 0, 0.50f, 0, 0, 0.020f, 0},
	{V(1.140f, -0.560f, 0.880f), V(0.240f, 0.090f, 0.190f), -0.080f, 0.070f, -0.040f, 3312, 0.90f, 2, 0, 0.46f, 0, 0, 0.022f, 0},
	{V(2.900f, -0.330f, 0.730f), V(0.180f, 0.090f, 0.170f), -0.180f, 0.030f, -0.050f, 3313, 0.88f, 2, 0, 0.52f, 0, 0, 0.020f, 0},
	{V(3.040f, -0.540f, 0.880f), V(0.230f, 0.100f, 0.190f),  0.080f, 0.080f, 0.050f,  3314, 0.90f, 1, 0, 0.47f, 0, 0, 0.022f, 0},
	{V(2.480f, -0.650f, 1.480f), V(0.130f, 0.050f, 0.090f),  0.600f, 0.150f, -0.180f, 3321, 0.60f, 1, 0, 0.92f, 0, 0, 0, 0},                  // 磨盘上磕下来的那一块
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), PAVE = 0;
// 磨盘：半径五十八厘米，厚十三厘米；往镜头这边低下去两指
static const v3 MC = {2.080f, -0.076f, 0.740f};
static float wheel(v3 p, v3* own) {
	const v3 e = into(p - MC, 0.0f, -0.062f, 0.026f); if (own) *own = e; const float r = std::sqrt(e.x * e.x + e.z * e.z), a = std::atan2(e.z, e.x);
	const float far = std::fmax(r - 0.58f, std::fabs(e.y) - 0.066f); if (far > 0.10f) return far - 0.03f;
	const float R = 0.580f + 0.006f * gn(V(a * 2.0f, e.y * 3.0f, 0.5f), 3330) + 0.004f * facets(p, 0.09f, 3331);
	float y = std::fabs(e.y) - 0.066f + 0.004f * gn(p * V(6.0f, 0, 6.0f), 3332);
	if (e.y > 0.0f) {                                                        // 磨齿：八片，一片里头平行的几道；脚踩得多的当中磨没了
		const float s = std::floor((a + 3.14159f) / 0.7854f), m = -3.14159f + (s + 0.5f) * 0.7854f + 0.42f, u = -e.x * std::sin(m) + e.z * std::cos(m), k = u / 0.058f, f = std::fabs(k - std::floor(k) - 0.5f);
		y += 0.009f * step01(0.24f, 0.10f, f) * step01(0.10f, 0.15f, r) * step01(-0.15f, 0.25f, gn(p * V(3.0f, 0, 3.0f), 3333) + 0.9f * (r - 0.30f));
		y += 0.010f * bell(r - 0.36f, 0.16f);
	}
	float d = smax(r - R, y, 0.012f + 0.008f * sat(gn(p * 5.0f, 3334)));
	d += 0.030f * std::fmax(chips(p, 0.12f, 3335) - 0.05f, 0.0f) * step01(-0.09f, 0.0f, r - R);
	d = smax(d, -(len(V(e.x - 0.330f, 0.6f * e.y - 0.02f, e.z - 0.420f)) - 0.135f + 0.03f * facets(p, 0.07f, 3336)), 0.010f);                 // 靠外的边上磕掉的一块
	d = smax(d, -(r - 0.074f - 0.006f * gn(V(a * 1.5f, 0.5f, 0.5f), 3337)), 0.008f);                                                         // 磨眼
	return smax(d, -(std::sqrt(sqr(e.x + 0.250f) + sqr(e.z - 0.060f)) - 0.030f), 0.008f);                                                      // 下料的小眼
}
static float dig(v3 p) { return 0.20f * step01(1.36f, 1.62f, p.x) * step01(2.78f, 2.52f, p.x) * step01(-0.12f, -0.20f, p.y) * step01(-0.70f, -0.52f, p.y); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 4; return wheel(p, nullptr); }
#define ROCK_BED(p) (0.7f * (p).y + 0.10f * (p).x)
#define ROCK_LIP(p) (-0.06f - (p).y)
#define ROUGH_PITS 0.24f
#define BOTTOM(p) ((p).x < 0.70f || (p).x > 3.35f ? -0.25f - 0.154f * ((p).z + 1.1f) : -0.40f - 0.120f * ((p).z + 1.1f))
#define GULLY 0.6f
#define PLUG 0.030f                                                // 磨盘是圆的，石板是方的，四个角拿土填实，跟路面差不多平
static const inkline INK[] = {{1, 0.92f, 0.022f, 0.01f, -0.15f, 1}, {1, 3.38f, 0.020f, 0.00f, -0.14f, 2}};
#include "pave.hpp"
