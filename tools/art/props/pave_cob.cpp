// 平路丙一：河边那一段，路基是滩上滚来的大圆石头，不讲究横平竖直，大的先放，小的塞空，泥一糊就算数。当中一颗特别大的，比人还沉，是就着它垒的。
// 谁做的：河边的人，滩上有的是。怎么坏的：圆石头咬不住，右边底下滚出去三四颗，豁口上头那几颗悬着，还没掉。
// 影子：路沿的直线底下一堆圆的，大大小小，颗颗顶上一弯细光；右下角空一块黑的。
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.88f, -1.16f}, {4.04f, 0.15f, 1.92f}};
static const int VAR = 75;
static const slab S[] = {
	{0.02f, 0.65f, -0.12f, 1.00f, 0.150f,  0.002f, -0.005f, -0.002f,  0.00f, -0.02f},
	{0.70f, 1.55f, -0.11f, 0.98f, 0.145f, -0.009f, -0.001f,  0.021f, -0.02f, -0.00f},
	{1.60f, 2.29f, -0.11f, 0.99f, 0.124f,  0.004f, -0.006f,  0.018f, -0.00f,  0.03f},
	{2.34f, 3.35f, -0.13f, 0.94f, 0.140f, -0.001f,  0.005f,  0.001f,  0.03f, -0.03f},
	{3.40f, 3.99f, -0.13f, 0.99f, 0.150f,  0.003f,  0.003f, -0.004f, -0.03f,  0.00f},
	{0.36f, 1.45f, -1.01f, -0.18f, 0.132f,  0.000f,  0.007f,  0.017f,  0.00f,  0.03f},
	{1.50f, 2.29f, -1.02f, -0.20f, 0.125f,  0.003f, -0.005f,  0.005f,  0.03f, -0.03f},
	{2.34f, 3.35f, -0.99f, -0.19f, 0.131f,  0.002f,  0.014f,  0.017f, -0.03f, -0.03f},
	{3.40f, 4.32f, -1.02f, -0.19f, 0.124f,  0.000f, -0.007f,  0.020f, -0.03f,  0.00f},
};
static const int N = 9, FRONT = 5;
static const block BLOCK[] = {
	{V(0.560f, -0.300f, 0.840f), V(0.150f, 0.070f, 0.160f),  0.080f, 0.040f,  0.030f, 8201, 0.86f, 2, 0, 0.56f, 0, 0, 0.014f, 0},
	{V(3.500f, -0.310f, 0.840f), V(0.140f, 0.074f, 0.160f), -0.100f, 0.030f, -0.040f, 8202, 0.86f, 1, 0, 0.56f, 0, 0, 0.014f, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), PAVE = 0;
#include "egg.hpp"
static inline float lost(float x, float y) { return std::hypot((x - 2.880f) / 0.330f, (y + 0.560f) / 0.150f); }          // 滚走了几颗的豁口
static bool sow() {
	if (!EGGS.empty()) return true;
	int s = 8210;
	egg_put(V(1.700f, -0.470f, 0.860f), 0.330f, 8203, 0.5f, 0.0f, 1.0f);           // 最大的一颗
	static const float SIZE[6] = {0.205f, 0.158f, 0.118f, 0.086f, 0.060f, 0.040f}; static const int TRY[6] = {260, 700, 1500, 2600, 3600, 4200};
	for (int size = 0; size < 6; size++) for (int t = 0; t < TRY[size]; t++, s++) {
		const float r = SIZE[size] * (0.88f + 0.28f * rnd1(s, 8211)), x = 0.62f + 2.80f * rnd1(s, 8212), up = -0.150f - 0.560f * std::pow(rnd1(s, 8213), 0.8f), y = up - 0.62f * r;
		if (y - 0.4f * r < -0.76f || lost(x, y) < 1.0f) continue;
		const float z = 0.985f + 0.30f * (-y - 0.16f) + 0.30f * sqr(std::fmax(-y - 0.40f, 0.0f)) - 0.56f * r + 0.05f * (rnd1(s, 8214) - 0.5f); egg_put(V(x, y, z), r, s, 0.86f, 0.0f, 1.08f);
	}
	static const float F[6][4] = {{3.060f, -0.640f, 1.520f, 0.150f}, {2.720f, -0.680f, 1.600f, 0.110f}, {3.330f, -0.690f, 1.460f, 0.085f}, {2.500f, -0.715f, 1.520f, 0.058f}, {2.930f, -0.735f, 1.710f, 0.048f}, {1.180f, -0.720f, 1.480f, 0.060f}};
	for (int i = 0; i < 6; i++) egg_put(V(F[i][0], F[i][1], F[i][2]), F[i][3], 8290 + i, 0.7f, 0.0f, 0.95f);                 // 滚出来的
	egg_sort(); return true;
}
static const bool SOWN = sow();
static float dig(v3 p) { return (0.15f + 0.26f * step01(1.25f, 0.70f, lost(p.x, p.y))) * step01(0.46f, 0.74f, p.x) * step01(3.56f, 3.32f, p.x) * step01(-0.82f, -0.72f, p.y); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { int w; *k = 30; return eggs(p, &w); }
#define BOTTOM(p) ((p).x < 0.55f || (p).x > 3.55f ? -0.25f - 0.154f * ((p).z + 1.1f) : -0.36f - 0.130f * ((p).z + 1.1f))
#define PLUG 0.05f
#define GULLY 0.6f
#define OTHER_SKIN
static float extra_skin(v3 p, float d, int) { return egg_skin(p, d); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) { Paint c = egg_paint(p, n, flow, cave, edge); c.alb = c.alb * 0.86f; return c; }
static const inkline INK[] = {{1, 1.20f, 0.022f, 0.00f, -0.15f, 1}, {1, 3.02f, 0.024f, 0.00f, -0.15f, 2}};
#include "pave.hpp"
