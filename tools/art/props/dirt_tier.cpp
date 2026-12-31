// 泥路贰贰：路沿外头矮一级还有一条旧田埂，从前这儿是地，路是后来垫高了才有的。田埂一尺来宽，踩得实，草皮早秃了，外沿压着几块从地里翻出来的扁石头；左边一段塌了，土淌到坎脚。
// 谁做的：种地的人，一代一代，用锄头背拍出来的。怎么坏的：没人种了，头一场大水就把左边冲开一个口子。
// 影子：两条横着的边，上头一条是路，矮一尺又是一条，下头那条到左边三分之一的地方断了。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 1.0f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.84f, -1.16f}, {4.04f, 0.14f, 2.00f}};
static const int VAR = 95;
static inline float on_(float x) { return step01(0.30f, 0.74f, x) * step01(3.72f, 3.36f, x); }                  // 有田埂的那一段
static inline float gap_(float x) { return bell(x - 1.180f - 0.05f * gn(V(x * 3.0f, 0.5f, 0.5f), 9501), 0.300f); }          // 冲开的口子
static inline float shelf(float x, float z) {                                                                  // 田埂那一级多高：往外斜一点，存不住水（当中踩低了就成一条水槽，近看像水泥抹的）
	return -0.306f + 0.030f * gn(V(x * 1.1f, 0.5f, z * 0.9f), 9502) + 0.015f * gn(V(x * 4.2f, 0.5f, z * 4.2f), 9503) + 0.007f * gn(V(x * 12.0f, 0.5f, z * 12.0f), 9506) - 0.080f * (z - 1.20f) - 0.23f * step01(0.35f, 0.85f, gap_(x)) - 0.10f * step01(1.02f, 1.55f, z) * step01(0.35f, 0.85f, gap_(x));
}
static inline float brow(float x) { return 1.510f + 0.085f * gn(V(x * 1.5f, 0.5f, 0.5f), 9504) + 0.034f * gn(V(x * 5.2f, 0.5f, 0.5f), 9505) - 0.12f * step01(0.35f, 0.85f, gap_(x)); }                                                // 田埂的外沿在哪儿
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.30f, 0.022f, 0.01f, 0.095f}, {0.62f, -0.024f, -0.02f, 0.120f}, {0.98f, 0.048f, 0.04f, 0.080f}, {1.30f, 0.060f, 0.05f, 0.090f}, {1.56f, 0.012f, 0.00f, 0.105f}, {2.06f, -0.026f, -0.02f, 0.140f}, {2.70f, 0.020f, 0.01f, 0.090f}, {3.10f, -0.014f, 0.00f, 0.120f}, {3.52f, 0.026f, 0.02f, 0.095f}, {3.80f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x) * mix(1.0f, 0.25f, step01(-0.36f, -0.30f, (p).y) * step01(1.05f, 1.12f, (p).z)))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	// 压在外沿上的扁石头：一块挨不着一块，有的翘着，有的已经往外栽
	{V(1.840f, -0.312f, 1.405f), V(0.250f, 0.052f, 0.130f),  0.080f, 0.030f,  0.030f, 9511, 0.70f, 2, 0, 0.82f, 0, 0, 0.010f, 0},
	{V(2.500f, -0.318f, 1.390f), V(0.170f, 0.054f, 0.125f),  0.050f, 0.040f,  0.040f, 9523, 0.72f, 1, 0, 0.86f, 0, 0, 0.012f, 0},
	{V(2.960f, -0.345f, 1.450f), V(0.200f, 0.044f, 0.115f),  0.160f, 0.220f, -0.050f, 9514, 0.70f, 3, 0, 0.80f, 0, 0, 0.012f, 0},              // 往外栽着的
	{V(3.330f, -0.325f, 1.380f), V(0.120f, 0.048f, 0.105f), -0.060f, 0.040f,  0.070f, 9515, 0.78f, 1, 0, 0.72f, 0, 0, 0.010f, 0},
	{V(0.640f, -0.330f, 1.360f), V(0.140f, 0.046f, 0.110f),  0.100f, 0.050f, -0.100f, 9516, 0.78f, 2, 0, 0.74f, 0, 0, 0.010f, 0},
	{V(1.080f, -0.640f, 1.680f), V(0.150f, 0.050f, 0.105f),  0.420f, 0.180f,  0.140f, 9517, 0.66f, 3, 0, 0.80f, 0, 0, 0.012f, 0},              // 跟着口子冲下去的
	{V(1.420f, -0.690f, 1.760f), V(0.085f, 0.042f, 0.066f), -0.600f, 0.120f, -0.120f, 9518, 0.80f, 2, 0, 0.74f, 0, 0, 0, 0},
	{V(0.880f, -0.700f, 1.840f), V(0.060f, 0.034f, 0.048f),  0.800f, 0.080f,  0.080f, 9519, 0.86f, 1, 0, 0.70f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
#define MUD_BITE(p, y) tier(p, y)
static float tier(v3 p, float y);
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float fallen_mud(v3 p);
// 矮的那一级是另加的一层土，跟上头的坎不是一块：上头的坎照旧往里啃，这一级自己有自己的沿
static float ledge(v3 p) {
	const float w = 0.090f * gn(V(p.x * 2.3f, p.y * 3.2f, p.z * 2.6f), 9521) + 0.042f * gn(p * 7.5f, 9527) + 0.034f * facets(p, 0.120f, 9528);          // 口子和右头的边：一坨一坨地塌，不是抹出来的弧
	const float k = on_(p.x + w), y = shelf(p.x + 0.8f * w, p.z) - 0.42f * (1.0f - k);
	const float under = std::fmax(y - p.y, 0.0f), out = brow(p.x) - 0.035f * bell(under - 0.13f, 0.07f) + 0.16f * sqr(step01(0.14f, 0.46f, under)) + 0.040f * gn(V(p.x * 2.7f, p.y * 3.5f, 0.5f), 9524) + 0.022f * gn(p * V(7.0f, 9.0f, 7.0f), 9522) + 0.012f * gn(p * V(15.0f, 21.0f, 15.0f), 9530) + 0.005f * gn(p * 34.0f, 9531) + 0.012f * facets(p, 0.085f, 9523) - 0.070f * std::fmax(chips(p, 0.160f, 9525) - 0.04f, 0.0f);
	const float lip = step01(-0.20f, -0.02f, p.z - out);
	return smax((p.z - out) * 0.80f, (p.y - y + (0.030f * std::fmax(chips(p, 0.130f, 9526), 0.0f) + 0.012f * std::fmax(chips(p, 0.060f, 9529), 0.0f)) * lip) * 0.90f, 0.010f);
}
static float extra(v3 p, int* k) {
	*k = 2; if (p.z < 0.55f || p.y > -0.10f) return 0.4f; float d = ledge(p);
	if (p.y < -0.32f && p.z > 0.8f) d = std::fmin(d, fallen_mud(p));
	return d;
}
#define BOTTOM(p) (-0.27f - 0.185f * ((p).z + 1.1f))
#include "mudroad.hpp"
static float tier(v3 p, float y) { return 0.050f * on_(p.x) * step01(-0.14f, -0.22f, y); }
