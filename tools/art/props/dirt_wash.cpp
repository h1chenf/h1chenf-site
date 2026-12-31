// 泥路拾肆：山水从后坡下来，横着冲过路面，把泥带走了，剩下一片石头，大的小的，都让水磨过；水从前头的豁口漏下去，石头跟着滚成一扇，铺到坡脚。
// 谁做的：每年头一场大雨做的，人回回把大块的捡出去，回回又冲回来。怎么坏的：路沿冲开一个口子，口子边上的草皮悬着。
// 影子：路沿当中矮下去一截，一溜石头从口子里往下淌，越往下摊得越开；口子里一片薄水照着天。
#define TAME
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 0.8f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.80f, -1.16f}, {4.04f, 0.14f, 2.02f}};
static const int VAR = 80;
static inline float bed_x(float z) { return 1.780f + 0.200f * z + 0.09f * std::sin(2.6f * z + 0.4f); }                                       // 水从后往前走的那条线
static inline float wash_(float x, float z) { return bell(x - bed_x(z), 0.440f + 0.05f * z); }
#define MUD_RUT(x) (1.0f - 0.92f * bell((x) - 1.86f, 0.60f))
#define MUD_MORE(x, z, y) ((y) - loose(x) * (0.052f * wash_(x, z) + 0.035f * bell((x) - bed_x(z) - 0.06f * gn(V((z) * 3.0f, 0.5f, 0.5f), 8701), 0.110f)) + 0.012f * wash_(x, z) * gn(V((x) * 5.0f, 0.5f, (z) * 4.0f), 8702) + 0.022f * loose(x) * bell(std::fabs((x) - bed_x(z)) - 0.62f, 0.14f))
#define MUD_BITE(p, y) (-0.40f * bell((p).x - 2.06f, 0.46f + 0.30f * step01(-0.3f, -0.7f, y)) * step01(-0.22f, -0.60f, y) + 0.10f * bell((p).x - 1.98f, 0.20f) * bell((y) + 0.16f, 0.09f))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.28f, -0.030f, -0.02f, 0.160f}, {0.62f, 0.024f, 0.02f, 0.090f}, {0.94f, -0.020f, -0.02f, 0.150f}, {1.36f, 0.036f, 0.04f, 0.060f}, {1.58f, 0.115f, 0.03f, 0.040f}, {2.30f, 0.060f, 0.04f, 0.055f}, {2.52f, -0.026f, -0.03f, 0.165f}, {2.94f, 0.022f, 0.02f, 0.090f}, {3.36f, -0.018f, -0.01f, 0.140f}, {3.72f, 0.012f, 0.01f, 0.110f}, {3.84f, 0.000f, 0.00f, 0.125f}}
#define MUD_POOL {1.92f, 0.560f, 0.340f, 0.330f}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(1.560f, -0.180f, 0.930f), V(0.120f, 0.070f, 0.100f),  0.300f, 0.080f, -0.080f, 8711, 0.72f, 2, 0, 0.84f, 0, 0, 0.012f, 0},              // 卡在口子边上的
	{V(2.330f, -0.200f, 0.960f), V(0.100f, 0.064f, 0.085f), -0.400f, 0.100f,  0.120f, 8712, 0.76f, 2, 0, 0.78f, 0, 0, 0.012f, 0},
	{V(1.440f, -0.560f, 1.300f), V(0.160f, 0.090f, 0.120f),  0.150f, 0.160f,  0.180f, 8713, 0.74f, 3, 0, 0.74f, 0, 0, 0.014f, 0},
	{V(2.620f, -0.600f, 1.360f), V(0.110f, 0.064f, 0.085f),  0.700f, 0.140f, -0.160f, 8714, 0.80f, 2, 0, 0.70f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
#include "egg.hpp"
static inline float ground_(float x, float z) {                                     // 石头搁在多高：路面上顺着水沟，前头顺着那扇
	if (z < 0.92f) return -0.060f - 0.034f * z - 0.060f * wash_(x, z);
	const float t = z - 0.92f; return -0.180f - 0.62f * t * (1.0f - 0.16f * t);
}
static bool sow() {
	if (!EGGS.empty()) return true;
	int s = 8720; static const float SIZE[5] = {0.092f, 0.066f, 0.046f, 0.032f, 0.024f}; static const int TRY[5] = {60, 170, 520, 1300, 1800};
	for (int size = 0; size < 5; size++) for (int t = 0; t < TRY[size]; t++, s++) {
		const float z = -1.08f + 2.86f * rnd1(s, 8721), spread = z < 0.9f ? 0.30f + 0.05f * z : 0.26f + 0.52f * (z - 0.9f), x = (z < 0.9f ? bed_x(z) : bed_x(0.9f) + 0.10f * (z - 0.9f)) + spread * 1.5f * (rnd1(s, 8722) + rnd1(s, 8723) - 1.0f), r = SIZE[size] * (0.86f + 0.32f * rnd1(s, 8724));
		if (size == 0 && z < 0.35f && z > -0.55f) continue;                       // 人走的那一条，大块的都捡走了
		const float sink = z < 0.9f ? (z > -0.45f && z < 0.45f ? 0.42f : 0.20f) : 0.10f, y = ground_(x, z) + r * (0.62f - sink) - 0.012f; if (y < -0.78f) continue;
		egg_put(V(x, y, z), r, s, z < 0.9f ? 0.98f : 0.92f, 0.0f, 0.86f, z > -0.45f && z < 0.45f ? std::fmin(y + 0.52f * r, -0.014f) : 9.0f);
	}
	egg_sort(); return true;
}
static const bool SOWN = sow();
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) { int w; float d = eggs(p, &w); *k = 30; if (p.y < -0.32f && p.z > 0.8f && (p.x < 1.0f || p.x > 2.9f)) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } } return d; }
#define BOTTOM(p) (-0.27f - (0.154f + 0.03f * bell((p).x - 2.05f, 0.9f)) * ((p).z + 1.1f))
#define OTHER_SKIN
static float extra_skin(v3 p, float d, int) { return egg_skin(p, d); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) { Paint c = egg_paint(p, n, flow, cave, edge); LEANING = 0.35f * step01(0.60f, 0.95f, n.y); c.alb = c.alb * 0.80f; return c; }
#include "mudroad.hpp"
