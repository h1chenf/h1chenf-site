// 马道：给驮马走的斜坡，不分级。隔五十多厘米横一道石条给蹄子蹬，石条当中铺河卵石，朝镜头一沿是斜着的路牙石。四米升一米。
// 谁做的：开路跑盐的人。怎么坏的：山水顺着坡往下跑，当中一段把垫土掏走了，卵石一颗一颗滚下来，路牙石跟着掉了两块，横的石条还在，前头那一半悬空架着。
// 影子：一条斜线，线上隔一段顶起一道棱；当中缺着一口，缺口里横着石条的头，底下是黑的。
#define TAME
#include "core.hpp"
#include "block.hpp"
#include "egg.hpp"
static const float LEN = 4.0f, RISE = 1.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 1.12f, 1.78f}};
static const int VAR = 33;
static const float CELL = 0.0062f;
static const slab S[] = {
	{0.02f, 0.47f, -0.10f, 0.99f, 0.160f,  0.004f, 0.012f, -0.008f,  0.00f, 0.04f},
	{3.50f, 3.99f, -0.14f, 1.02f, 0.170f, RISE + 0.002f, 0.012f, 0.008f, -0.03f, 0.00f},
	{0.36f, 0.56f, -1.02f, -0.14f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.58f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static inline float R(float x, float dy) { return (x - R0) / (R1 - R0) * RISE + dy; }                  // 斜线上 x 那儿，往上 dy
#define TILT 0.2943f
static const block BLOCK[] = {
	// 六道石条：横着，头朝镜头。没有一道一样宽，搁得比坡面平一点，左边那条棱立出来给蹄子蹬
	{V(0.660f, R(0.660f, -0.090f), -0.030f), V(0.082f, 0.120f, 0.905f),  0.020f, 0.012f, 0.205f, 11, 0.42f, 1, 0, 1.00f, 0.020f, 0.02f, 0.010f, 0},
	{V(1.190f, R(1.190f, -0.082f), -0.020f), V(0.094f, 0.112f, 0.890f), -0.028f, 0.020f, 0.235f, 12, 0.36f, 2, 0, 0.92f, 0.026f, 0.02f, 0.014f, 0},
	{V(1.752f, R(1.752f, -0.088f),  0.030f), V(0.076f, 0.122f, 0.960f),  0.034f, 0.010f, 0.195f, 13, 0.44f, 1, 0, 1.06f, 0.022f, 0.05f, 0.010f, 0},
	{V(2.262f, R(2.262f, -0.094f),  0.055f), V(0.090f, 0.110f, 0.985f), -0.040f, 0.034f, 0.250f, 14, 0.40f, 2, 0, 0.96f, 0.024f, 0.08f, 0.016f, 0},        // 悬着的
	{V(2.806f, R(2.806f, -0.086f),  0.010f), V(0.080f, 0.126f, 0.930f),  0.016f, 0.016f, 0.210f, 15, 0.38f, 1, 0, 1.04f, 0.020f, 0.03f, 0.012f, 0},
	{V(3.330f, R(3.330f, -0.088f), -0.030f), V(0.092f, 0.116f, 0.900f), -0.022f, 0.012f, 0.225f, 16, 0.42f, 2, 0, 0.90f, 0.026f, 0.02f, 0.010f, 0},
	// 路牙石：斜着一块接一块。当中缺两块
	{V(0.785f, R(0.785f, -0.100f), 0.945f), V(0.290f, 0.138f, 0.088f),  0.012f, 0.040f, TILT + 0.016f, 21, 0.34f, 1, 0, 0.98f, 0, 0.05f, 0.012f, 0},
	{V(1.385f, R(1.385f, -0.092f), 0.955f), V(0.298f, 0.146f, 0.092f), -0.018f, 0.070f, TILT - 0.022f, 22, 0.40f, 2, 0, 0.88f, 0, 0.07f, 0.016f, 0.44f},
	{V(3.135f, R(3.135f, -0.096f), 0.950f), V(0.318f, 0.140f, 0.090f),  0.024f, 0.052f, TILT + 0.010f, 23, 0.36f, 1, 0, 1.04f, 0, 0.06f, 0.014f, 0},
	// 靠里那一沿的路牙，矮一点
	{V(0.880f, R(0.880f, -0.080f), -0.985f), V(0.350f, 0.130f, 0.075f),  0.010f, 0.0f, TILT - 0.014f, 31, 0.44f, 1, 0, 0.90f, 0, 0, 0.010f, 0},
	{V(1.640f, R(1.640f, -0.072f), -0.990f), V(0.390f, 0.130f, 0.080f), -0.012f, 0.0f, TILT + 0.018f, 32, 0.50f, 2, 0, 1.02f, 0, 0, 0.010f, 0},
	{V(2.480f, R(2.480f, -0.086f), -0.980f), V(0.430f, 0.130f, 0.078f),  0.016f, 0.0f, TILT - 0.008f, 33, 0.42f, 1, 0, 0.94f, 0, 0, 0.012f, 0},
	{V(3.220f, R(3.220f, -0.078f), -0.985f), V(0.290f, 0.130f, 0.075f), -0.008f, 0.0f, TILT + 0.012f, 34, 0.46f, 2, 0, 1.00f, 0, 0, 0.010f, 0},
	// 垫在路牙底下的毛石，大小差得开，少几块
	{V(0.930f, R(0.930f, -0.360f), 0.745f), V(0.270f, 0.128f, 0.210f),  0.150f, 0.040f, 0.240f, 41, 0.85f, 2, 0, 0.52f, 0, 0, 0.018f, 0},
	{V(1.500f, R(1.500f, -0.350f), 0.725f), V(0.200f, 0.122f, 0.200f), -0.200f, 0.050f, 0.420f, 42, 0.90f, 2, 0, 0.46f, 0, 0, 0.018f, 0},
	{V(1.200f, R(1.200f, -0.585f), 0.945f), V(0.310f, 0.108f, 0.190f),  0.090f, 0.120f, 0.260f, 43, 0.85f, 1, 0, 0.50f, 0, 0, 0.018f, 0},
	{V(2.915f, R(2.915f, -0.375f), 0.735f), V(0.225f, 0.150f, 0.210f),  0.220f, 0.030f, 0.200f, 44, 0.95f, 2, 0, 0.50f, 0, 0, 0.018f, 0},
	{V(3.385f, R(3.385f, -0.365f), 0.765f), V(0.190f, 0.116f, 0.180f), -0.120f, 0.040f, 0.360f, 45, 0.85f, 1, 0, 0.44f, 0, 0, 0.018f, 0},
	{V(3.130f, R(3.130f, -0.600f), 0.965f), V(0.290f, 0.112f, 0.190f),  0.080f, 0.110f, 0.300f, 46, 0.90f, 2, 0, 0.48f, 0, 0, 0.018f, 0},
	{V(1.930f, R(1.930f, -0.560f), 0.800f), V(0.170f, 0.095f, 0.150f),  0.300f, 0.060f, 0.100f, 47, 0.95f, 2, 0, 0.44f, 0, 0, 0.016f, 0},
	// 掉下去的那块路牙，趴在坡脚
	{V(2.500f, R(2.500f, -0.655f), 1.290f), V(0.262f, 0.130f, 0.086f),  0.420f, 1.150f, 0.060f, 51, 0.42f, 3, 0, 0.86f, 0, 0.05f, 0.014f, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), RIBS = 6;
// 垫土让水掏走的那一段：只在靠镜头的半边，人走的那条线（z 0 上下）底下还是实的
static inline float gone(v3 p) {
	const float x = p.x + 0.050f * gn(V(p.z * 4.0f, 0.5f, 0.5f), 1601), z = p.z + 0.060f * gn(V(p.x * 4.5f, 0.5f, 0.5f), 1602) + 0.10f * bell(p.x - 2.02f, 0.18f);
	return step01(1.74f, 1.90f, x) * step01(2.76f, 2.60f, x) * step01(0.34f, 0.52f, z);
}
static inline float hollow(v3 p) { return 0.058f + 0.010f * gn(V(p.x * 3.0f, 0.5f, p.z * 3.0f), 1603) + 0.330f * gone(p); }
#define PLUG hollow(p)
static float dig(v3 p) {
	const float y = p.y - R(p.x, 0.0f);
	return 0.44f * std::exp(-sqr(sqr((p.x - 2.26f) / 0.46f)) - sqr((y + 0.20f) / 0.21f)) - 0.12f * std::exp(-sqr((p.x - 2.22f) / 0.52f) - sqr((y + 0.62f) / 0.11f));
}
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { int w; *k = 30; return eggs(p, &w); }
#include "way.hpp"
static float ground_at(float x, float z, float from) { float y = from; for (int i = 0; i < 160 && earth(V(x, y, z)) > 0.0f; i++) y -= 0.01f; return y; }
static bool sow() {
	int s = 1;
	// 铺在石条当中的：大的先放，小的塞缝。顶让蹄子磨平了
	for (int size = 0; size < 4; size++) for (int t = 0; t < (size == 0 ? 260 : size == 1 ? 900 : size == 2 ? 1800 : 2600); t++, s++) {
		const float r = (size == 0 ? 0.098f : size == 1 ? 0.074f : size == 2 ? 0.054f : 0.036f) * (0.88f + 0.30f * rnd1(s, 1611)), x = 0.50f + 3.02f * rnd1(s, 1612), z = -0.90f + 1.77f * rnd1(s, 1613);
		bool rib = false; for (int i = 0; i < RIBS; i++) rib |= std::fabs(x - BLOCK[i].at.x) < BLOCK[i].half.x + 0.66f * r; if (rib) continue;
		const float g = gone(V(x, 0, z + 0.05f)); if (g > 0.06f + 0.30f * rnd1(s, 1614) * rnd1(s, 1615)) continue;
		const float top = R(x, 0.004f + 0.026f * (rnd1(s, 1616) - 0.4f) - 0.020f * bell(z - 0.05f, 0.45f));
		egg_put(V(x, top - 0.40f * r, z), r, s, 0.92f, 0.28f, 1.05f, top);
	}
	const int laid_down = (int)EGGS.size();
	// 掏空那一段里剩下的，和一路滚到坡脚的：大的滚得远
	for (int i = 0; i < 90; i++, s++) {
		const float r = 0.030f + 0.066f * std::pow(rnd1(s, 1621), 1.6f), x = 2.24f + 0.98f * (rnd1(s, 1622) - 0.5f) * (0.75f + 4.0f * r) - 0.10f, z = 0.50f + 1.05f * rnd1(s, 1623), y = ground_at(x, z, R(x, -0.10f));
		if (z < 0.80f && gone(V(x, 0, z)) < 0.8f) continue;
		egg_put(V(x, y + 0.30f * r, z), r, s, 1.0f);
	}
	printf("    卵石 %d 颗铺着，%d 颗掉了\n", laid_down, (int)EGGS.size() - laid_down);
	egg_sort(); return true;
}
static const bool SOWN = sow();
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { const float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.05f, 0.46f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.40f, 0.030f, R(1.40f, -0.02f), R(1.40f, -0.50f), 1}, {1, 3.05f, 0.022f, R(3.05f, -0.02f), R(3.05f, -0.42f), 3}};
static float extra_skin(v3 p, float d, int) { return egg_skin(p, d); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) {
	Paint c = egg_paint(p, n, flow, cave, edge); int w; eggs(p, &w); if (w < 0 || EGGS[w].top > 8.0f) return c;
	const float worn = step01(0.55f, 0.9f, n.y) * (0.35f + 0.65f * foot_worn(p)); c.alb = c.alb * mix(1.0f, 1.18f, worn); c.rough = mix(c.rough, 0.46f, 0.7f * worn); return c;          // 蹄子和脚磨出来的平顶，亮一点、滑一点
}
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < RIBS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : AT.kind == 30 ? -0.5f : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.30f - 0.154f * (p.z + 1.1f) - p.y);
	}
}
