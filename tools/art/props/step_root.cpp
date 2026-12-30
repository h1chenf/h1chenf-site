// 往右陡下去的土坡，四米下去两米，没有石阶：坡后头那棵枯树的根横过路面，一条拦住一兜土，人就踩着根下去。根翻过路沿往下扒，一条条肋骨似的，土都叫雨掏走了，当中还抱着一块石头。
// 谁做的：没人做，是走出来的；走的人多，根上朝天那一面磨得发亮。怎么坏的：树死了，根不再长，土一年比一年少，根一年比一年悬空。
// 影子：八道圆鼓鼓的坎一级级往右下去，路沿底下八条粗细不一的根岔开，最粗的那条拐了个弯，斜着压过右边几条。
#include "core.hpp"
#include "block.hpp"
#define FLOOR_Y -2.60f
#define DIRT(x) (step01(0.26f, 0.48f, x) * step01(3.74f, 3.56f, x))
#define PLUG 0.05f
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = -2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -2.82f, -1.16f}, {4.04f, 0.20f, 1.72f}};
static const int VAR = 11;
static const float CELL = 0.0068f;
static const slab S[] = {
	{0.02f, 0.34f, -0.12f, 0.98f, 0.160f,  0.002f, 0.010f, -0.012f,  0.00f,  0.06f},
	{3.66f, 3.99f, -0.14f, 1.00f, 0.165f, RISE + 0.004f, -0.030f, 0.010f, 0.05f, 0.00f},
	{3.56f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 3, FRONT = 2;
static const block BLOCK[] = {
	{V(2.235f, -1.800f, 1.040f), V(0.250f, 0.185f, 0.215f),  0.300f, 0.080f, -0.200f, 1301, 0.70f, 2, 0, 0.94f, 0, 0, 0.030f, 0},                     // 根抱着的石头
	{V(0.640f, -0.700f, 0.980f), V(0.120f, 0.085f, 0.105f), -0.300f, 0.100f, 0.150f,  1302, 0.88f, 1, 0, 0.66f, 0, 0, 0.018f, 0},
	{V(1.180f, -1.420f, 1.330f), V(0.140f, 0.080f, 0.110f),  0.500f, 0.150f, -0.250f, 1303, 0.86f, 2, 0, 0.62f, 0, 0, 0.018f, 0},
	{V(3.220f, -2.560f, 1.420f), V(0.120f, 0.075f, 0.095f), -0.500f, 0.120f, -0.200f, 1304, 0.88f, 1, 0, 0.60f, 0, 0, 0.018f, 0},
	{V(2.690f, -2.180f, 1.300f), V(0.085f, 0.055f, 0.070f),  0.200f, 0.150f, 0.250f,  1305, 0.90f, 1, 0, 0.66f, 0, 0, 0, 0},
	{V(1.560f, -0.700f, 0.140f), V(0.075f, 0.040f, 0.065f),  0.700f, 0.0f, -0.080f,   1306, 0.85f, 1, 0, 0.80f, 0, 0, 0, 0},                          // 路面上垫的两块
	{V(2.760f, -1.440f, -0.220f), V(0.090f, 0.045f, 0.080f), -0.400f, 0.0f, 0.100f,   1307, 0.85f, 2, 0, 0.78f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);

#include "roots.hpp"
// 八条当台阶的大根，从坡后头那棵树散开来：左边的往左歪，右边的往右歪
static const v3 A1[] = {V(0.66f, -0.020f, -1.24f), V(0.60f, -0.100f, -0.70f), V(0.53f, -0.135f, -0.20f), V(0.50f, -0.140f, 0.25f), V(0.46f, -0.180f, 0.62f), V(0.41f, -0.340f, 0.90f), V(0.45f, -0.550f, 1.05f), V(0.35f, -0.740f, 1.24f), V(0.33f, -0.880f, 1.42f), V(0.20f, -1.000f, 1.60f)};
static const v3 A2[] = {V(0.98f, -0.300f, -1.24f), V(0.97f, -0.360f, -0.65f), V(0.93f, -0.395f, -0.10f), V(0.92f, -0.405f, 0.35f), V(0.90f, -0.460f, 0.70f), V(0.85f, -0.640f, 0.98f), V(0.78f, -0.880f, 1.14f), V(0.82f, -1.080f, 1.32f), V(0.72f, -1.240f, 1.50f), V(0.64f, -1.360f, 1.68f)};
static const v3 A3[] = {V(1.24f, -0.500f, -1.24f), V(1.30f, -0.560f, -0.60f), V(1.31f, -0.600f, 0.00f), V(1.34f, -0.615f, 0.40f), V(1.37f, -0.680f, 0.70f), V(1.46f, -0.870f, 0.91f), V(1.41f, -1.080f, 1.04f), V(1.53f, -1.270f, 1.20f), V(1.50f, -1.460f, 1.40f), V(1.60f, -1.600f, 1.60f)};
static const v3 A4[] = {V(1.62f, -0.740f, -1.24f), V(1.68f, -0.820f, -0.60f), V(1.74f, -0.900f, 0.00f), V(1.78f, -0.925f, 0.42f), V(1.84f, -0.990f, 0.76f), V(1.99f, -1.180f, 1.03f), V(2.22f, -1.390f, 1.16f), V(2.40f, -1.600f, 1.19f), V(2.66f, -1.720f, 1.24f), V(2.94f, -1.980f, 1.26f), V(3.20f, -2.240f, 1.38f), V(3.32f, -2.480f, 1.54f), V(3.50f, -2.620f, 1.68f)};
static const v3 A5[] = {V(1.96f, -0.960f, -1.24f), V(2.06f, -1.060f, -0.55f), V(2.12f, -1.110f, 0.05f), V(2.18f, -1.130f, 0.45f), V(2.26f, -1.200f, 0.74f), V(2.41f, -1.350f, 0.92f), V(2.50f, -1.560f, 1.00f), V(2.49f, -1.800f, 1.12f), V(2.40f, -2.000f, 1.30f), V(2.42f, -2.160f, 1.50f), V(2.32f, -2.280f, 1.66f)};
static const v3 A6[] = {V(2.28f, -1.180f, -1.24f), V(2.42f, -1.300f, -0.60f), V(2.54f, -1.380f, 0.00f), V(2.63f, -1.410f, 0.42f), V(2.74f, -1.480f, 0.72f), V(2.91f, -1.660f, 0.94f), V(2.98f, -1.880f, 1.04f), V(2.93f, -2.100f, 1.20f), V(3.00f, -2.300f, 1.40f), V(2.92f, -2.440f, 1.60f)};
static const v3 A7[] = {V(2.60f, -1.380f, -1.24f), V(2.78f, -1.530f, -0.60f), V(2.94f, -1.620f, 0.00f), V(3.06f, -1.660f, 0.42f), V(3.18f, -1.730f, 0.72f), V(3.34f, -1.920f, 0.93f), V(3.40f, -2.140f, 1.05f), V(3.35f, -2.340f, 1.22f), V(3.44f, -2.520f, 1.44f), V(3.52f, -2.640f, 1.62f)};
static const v3 A8[] = {V(2.96f, -1.620f, -1.24f), V(3.14f, -1.780f, -0.60f), V(3.30f, -1.870f, 0.00f), V(3.40f, -1.900f, 0.40f), V(3.48f, -1.970f, 0.66f), V(3.55f, -2.150f, 0.86f), V(3.53f, -2.340f, 1.00f), V(3.60f, -2.500f, 1.18f), V(3.56f, -2.640f, 1.38f)};
// 分出来的岔
static const v3 F2[] = {V(0.89f, -0.520f, 0.80f), V(1.01f, -0.730f, 0.97f), V(1.10f, -0.930f, 1.10f), V(1.22f, -1.080f, 1.27f), V(1.24f, -1.240f, 1.46f), V(1.34f, -1.380f, 1.64f)};
static const v3 F3[] = {V(1.40f, -0.760f, 0.80f), V(1.27f, -0.900f, 0.98f), V(1.18f, -1.020f, 1.10f), V(1.03f, -1.090f, 1.24f), V(0.96f, -1.220f, 1.42f), V(0.84f, -1.320f, 1.58f)};
static const v3 F4[] = {V(1.92f, -1.090f, 0.92f), V(1.88f, -1.320f, 1.11f), V(1.79f, -1.520f, 1.20f), V(1.86f, -1.700f, 1.36f), V(1.78f, -1.860f, 1.54f), V(1.80f, -1.980f, 1.70f)};
static const v3 F4b[] = {V(1.84f, -1.62f, 1.20f), V(1.98f, -1.82f, 1.25f), V(2.16f, -1.96f, 1.24f), V(2.36f, -2.04f, 1.27f), V(2.50f, -2.18f, 1.36f)};            // 从石头底下兜过去
static const v3 F6[] = {V(2.80f, -1.55f, 0.82f), V(2.76f, -1.76f, 0.98f), V(2.68f, -1.96f, 1.08f), V(2.72f, -2.14f, 1.22f)};
static const v3 F7[] = {V(3.24f, -1.800f, 0.82f), V(3.15f, -1.980f, 0.98f), V(3.18f, -2.180f, 1.08f), V(3.08f, -2.360f, 1.26f), V(3.12f, -2.520f, 1.44f)};
static const v3 B1[] = {V(2.30f, -1.48f, 1.20f), V(2.35f, -1.44f, 1.34f), V(2.33f, -1.47f, 1.44f)};                       // 大根上断剩的短桩
static const v3 B2[] = {V(0.80f, -0.84f, 1.12f), V(0.70f, -0.86f, 1.22f), V(0.62f, -0.92f, 1.29f)};
static const v3 B3[] = {V(3.36f, -2.02f, 1.00f), V(3.45f, -2.03f, 1.10f), V(3.50f, -2.07f, 1.17f)};
static const v3 B4[] = {V(1.36f, -0.67f, 0.66f), V(1.25f, -0.66f, 0.80f), V(1.17f, -0.70f, 0.88f)};
// 路面上半埋着的细根，横七竖八
static const v3 C1[] = {V(0.98f, -0.34f, -0.40f), V(1.08f, -0.47f, -0.28f), V(1.18f, -0.50f, -0.05f), V(1.30f, -0.56f, 0.10f)};
static const v3 C2[] = {V(1.76f, -0.83f, 0.30f), V(1.90f, -0.985f, 0.38f), V(2.02f, -1.02f, 0.56f), V(2.18f, -1.09f, 0.62f)};
static const v3 C3[] = {V(2.56f, -1.30f, -0.50f), V(2.68f, -1.47f, -0.36f), V(2.78f, -1.51f, -0.10f), V(2.94f, -1.58f, 0.06f)};
static const v3 C4[] = {V(1.33f, -0.56f, 0.46f), V(1.48f, -0.72f, 0.52f), V(1.60f, -0.77f, 0.44f), V(1.76f, -0.86f, 0.50f)};
static const v3 C5[] = {V(3.00f, -1.60f, 0.34f), V(3.10f, -1.75f, 0.28f), V(3.22f, -1.80f, 0.40f), V(3.38f, -1.87f, 0.36f)};
// 掏空的地方垂着的须根
static const v3 H1[] = {V(0.68f, -0.24f, 0.60f), V(0.66f, -0.38f, 0.74f), V(0.69f, -0.52f, 0.78f), V(0.66f, -0.66f, 0.80f)};
static const v3 H2[] = {V(1.10f, -0.48f, 0.56f), V(1.13f, -0.62f, 0.70f), V(1.10f, -0.78f, 0.74f), V(1.14f, -0.92f, 0.76f)};
static const v3 H3[] = {V(1.62f, -0.76f, 0.60f), V(1.60f, -0.94f, 0.76f), V(1.64f, -1.12f, 0.80f), V(1.61f, -1.32f, 0.84f)};
static const v3 H4[] = {V(1.68f, -0.80f, 0.60f), V(1.70f, -0.96f, 0.74f), V(1.68f, -1.10f, 0.77f)};
static const v3 H5[] = {V(2.44f, -1.22f, 0.58f), V(2.60f, -1.40f, 0.76f), V(2.64f, -1.56f, 0.80f), V(2.61f, -1.70f, 0.84f)};
static const v3 H6[] = {V(3.04f, -1.62f, 0.62f), V(3.06f, -1.80f, 0.78f), V(3.03f, -1.96f, 0.82f)};
static const root ROOT[] = {
	{A1, 10, 0.088f, 0.018f, 1, 1}, {A2, 10, 0.118f, 0.024f, 1, 2}, {A3, 10, 0.080f, 0.017f, 1, 3}, {A4, 13, 0.140f, 0.030f, 1, 4}, {A5, 11, 0.074f, 0.016f, 1, 5}, {A6, 10, 0.124f, 0.022f, 1, 6}, {A7, 10, 0.098f, 0.020f, 1, 7}, {A8, 9, 0.078f, 0.018f, 1, 8},
	{F2, 6, 0.058f, 0.013f, 1, 12}, {F3, 6, 0.040f, 0.010f, 1, 13}, {F4, 6, 0.076f, 0.016f, 1, 14}, {F4b, 5, 0.042f, 0.014f, 1, 15}, {F6, 4, 0.060f, 0.030f, 2, 16}, {F7, 5, 0.042f, 0.012f, 1, 17},
	{B1, 3, 0.046f, 0.034f, 2, 18}, {B2, 3, 0.036f, 0.022f, 2, 19}, {B3, 3, 0.032f, 0.022f, 2, 20}, {B4, 3, 0.030f, 0.020f, 2, 26},
	{C1, 4, 0.022f, 0.014f, 0, 21}, {C2, 4, 0.026f, 0.015f, 0, 22}, {C3, 4, 0.024f, 0.014f, 0, 23}, {C4, 4, 0.018f, 0.012f, 0, 24}, {C5, 4, 0.021f, 0.013f, 0, 25},
	{H1, 4, 0.0110f, 0.0068f, 0, 31}, {H2, 4, 0.0100f, 0.0066f, 0, 32}, {H3, 4, 0.0120f, 0.0068f, 0, 33}, {H4, 3, 0.0090f, 0.0066f, 0, 34}, {H5, 4, 0.0110f, 0.0068f, 0, 35}, {H6, 3, 0.0100f, 0.0066f, 0, 36},
};
static const int NRT = sizeof(ROOT) / sizeof(ROOT[0]), STEPS = 8;
static const bool GROWN = grow(ROOT, NRT);
// 每条大根在前后哪儿、左右在哪、顶多高：土照着它一兜一兜地攒
struct tread { float x[48], y[48]; };
static const float TZ0 = -1.24f, TZ1 = 0.66f;
static std::vector<tread> TREAD;
static bool survey() {
	for (int i = 0; i < STEPS; i++) {
		tread t; const grown& k = ROOTS[i];
		for (int j = 0; j < 48; j++) { const float z = mix(TZ0, TZ1, j / 47.0f); size_t a = 0; while (a + 2 < k.p.size() && k.p[a + 1].z < z) a++; const float u = sat((z - k.p[a].z) / (k.p[a + 1].z - k.p[a].z + 1e-6f)); t.x[j] = mix(k.p[a].x, k.p[a + 1].x, u); t.y[j] = mix(k.p[a].y, k.p[a + 1].y, u) + 0.70f * mix(k.r[a], k.r[a + 1], u); }
		TREAD.push_back(t);
	}
	return true;
}
static const bool SEEN = survey();
static inline void step_at(int i, float z, float* x, float* y) { const float f = clampf((z - TZ0) / (TZ1 - TZ0), 0.0f, 1.0f) * 47.0f; const int a = std::min((int)f, 46); const float u = f - a; *x = mix(TREAD[i].x[a], TREAD[i].x[a + 1], u); *y = mix(TREAD[i].y[a], TREAD[i].y[a + 1], u); }
static float dirt_y(float x, float z) {                                              // 土面多高
	float xa = 0.24f, ya = -0.030f, xb = 3.70f, yb = RISE - 0.060f; int i = 0;
	for (; i < STEPS; i++) { float a, b; step_at(i, z, &a, &b); if (x < a) { xb = a; yb = b; break; } xa = a; ya = b; }
	const float u = sat((x - xa) / std::fmax(xb - xa, 0.05f)), fall = i == 0 ? 0.0f : 0.60f * std::fmax(ya - yb, 0.0f);
	float y = mix(ya - fall, yb - 0.020f, u * (0.55f + 0.45f * u)) - 0.040f * bell(u - 0.80f, 0.16f) * (i < STEPS ? 1.0f : 0.0f);                  // 根跟前叫脚踩出一个洼，汪着水
	return y + 0.05f * step01(-0.62f, -0.98f, z) - 0.018f * bell(z - 0.10f, 0.32f);
}
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { on_root o; float d = roots(p, &o); *k = 20;
	if (o.which >= 0 && d < 0.05f && o.which < STEPS && p.z < 0.72f) d = smax(d, p.y - o.mid.y - 0.74f * o.r, 0.45f * o.r);              // 走的那一段顶上磨平了
	return d; }
#include "way.hpp"
struct hole { float x, y, z, a, b, c, deep; };                                        // 根和根当中掏空的地方
static const hole HOLE[] = {{0.68f, -0.46f, 0.80f, 0.13f, 0.17f, 0.30f, 0.26f}, {1.13f, -0.80f, 0.82f, 0.15f, 0.20f, 0.30f, 0.28f}, {1.63f, -1.12f, 0.84f, 0.17f, 0.24f, 0.30f, 0.34f}, {2.12f, -1.44f, 0.86f, 0.18f, 0.14f, 0.30f, 0.24f}, {2.66f, -1.62f, 0.88f, 0.13f, 0.17f, 0.30f, 0.28f}, {3.08f, -1.92f, 0.86f, 0.11f, 0.20f, 0.30f, 0.26f}};
static float mud_top(v3 p) { return dirt_y(p.x, p.z) - ramp(p.x) + 0.012f * gn(V(p.x * 2.9f, 0.5f, p.z * 2.9f), 1101) + 0.009f * gn(V(p.x * 8.0f, 0.5f, p.z * 8.0f), 1102); }
static float mud_lean(v3 p, float y) {
	float out = 0.640f + 0.070f * gn(V(p.x * 2.1f, 0.5f, 0.5f), 1103) + 0.030f * gn(V(p.x * 6.3f, 0.5f, 0.5f), 1104) + 0.16f * step01(-0.10f, -0.42f, y) + 0.68f * sqr(step01(-0.30f, -0.80f, y));
	out += 0.045f * step01(-0.13f, -0.08f, y) + 0.020f * gn(V(p.x * 9.0f, p.y * 6.0f, 0.5f), 1105);              // 路沿那层草皮探着
	for (const hole& h : HOLE) out -= h.deep * std::exp(-sqr((p.x - h.x) / h.a) - sqr((p.y - h.y) / h.b));
	return out;
}
static float crumbs(v3) { return 9.0f; }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) {
	float w = hand(p.x);
	return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w);
}
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.15f, 0.55f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float soil_near(v3 p) { return earth(p); }
static float trodden(v3 p) { return bell(p.z - 0.12f, 0.50f); }
static float peeled(v3 p, const on_root& o) {                                         // 朝天、朝右的地方皮先掉；踩的地方全光了；背阴贴土的还包着
	const float up = o.sa, v = 0.55f * gn(V(o.along * 1.9f, o.which * 2.3f, o.ca * 1.1f), 1111) + 0.25f * gn(V(o.along * 6.0f, o.which * 2.3f, o.ca * 2.6f), 1112) + 0.10f * gn(p * 24.0f, 1113);
	return step01(-0.04f, 0.05f, v + 0.34f * up - 0.10f + 0.75f * trodden(p) * step01(0.0f, 0.6f, up) - 0.35f * step01(0.09f, 0.0f, soil_near(p)));
}
static float extra_skin(v3 p, float d, int) { on_root o; roots(p, &o); if (o.which < 0) return d; RT = o; return root_skin(p, d); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) { on_root o; roots(p, &o); if (o.which < 0) return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; RT = o; return root_paint(p, n, flow, cave, edge); }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 && AT.id >= 5 ? AT.e.y - BLOCK[AT.id].half.y : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.32f - 0.170f * (p.z + 1.1f) - p.y);          // 斜着切掉看不见的底
	}
}
