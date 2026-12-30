// 石板路叫老树根拱起来一截：两块石板叫根一左一右撑开，根从当中露出背来，翻过路沿往下爬，分成几股扎回土里。石板底下空了，黑洞洞的。
// 谁做的：修这条路的人铺平过；根是后来长的。怎么坏的：根一年粗一点，一年顶高一点；石板顶到一处，后排那块先绷断了，路肩底下垒的石头也给挤出来一块。
// 影子：平平一条路，当中拱起一个包，左边石板长、坡缓，右边石板短、坡陡，当中夹着一段圆鼓鼓的根，像一条蛇翻过路沿。还走得过去。
#include "core.hpp"
#include "block.hpp"
#define PLUG (0.09f - 0.20f * std::exp(-sqr((p.x - 1.98f) / 0.42f)) * step01(0.45f, -0.10f, p.z))                   // 土也跟着拱起来，不然石板底下能望穿到后头
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f;
static const box BOX = {{-0.44f, -0.78f, -1.16f}, {4.04f, 0.46f, 1.66f}};
static const int VAR = 12;
static const float CELL = 0.0060f;
static const slab S[] = {
	{0.02f, 0.59f, -0.12f, 1.00f, 0.160f,  0.002f, 0.014f, -0.008f,  0.00f,  0.05f},
	{2.88f, 3.54f, -0.09f, 1.02f, 0.165f, -0.006f, -0.020f, 0.022f, 0.05f,  -0.03f},
	{3.59f, 3.99f, -0.14f, 0.99f, 0.150f,  0.001f, 0.010f, 0.006f,  -0.02f,  0.00f},
	{0.36f, 0.62f, -1.02f, -0.16f, 0.150f, -0.004f, 0.020f, 0.004f, 0.03f,  0.04f},
	{3.14f, 3.52f, -0.98f, -0.17f, 0.150f, -0.010f, -0.030f, -0.010f, 0.04f, 0.02f},
	{3.56f, 4.32f, -1.00f, -0.18f, 0.150f, -0.006f, 0.006f, -0.004f, 0.00f,  0.03f},
};
static const int N = 6, FRONT = 3;
static const block BLOCK[] = {
	{V(1.210f, 0.018f, 0.450f), V(0.595f, 0.088f, 0.545f),  0.030f, 0.070f,  0.182f, 1401, 0.33f, 2, 0, 1.00f, 0.018f, 0.10f, 0.026f, 0},             // 左边那块，长，坡缓
	{V(2.470f, 0.082f, 0.400f), V(0.420f, 0.080f, 0.520f),  0.130f, 0.090f, -0.375f, 1402, 0.36f, 1, 0, 0.95f, 0.016f, 0.12f, 0.024f, 0.30f},          // 右边那块，短，陡，压裂了，往后撇
	// 后排：左边整的，右边绷断成两截
	{V(1.200f, 0.055f, -0.590f), V(0.580f, 0.078f, 0.410f), -0.040f, 0.080f,  0.175f, 1403, 0.38f, 1, 0, 0.93f, 0.010f, 0, 0.022f, 0},
	{V(2.330f, 0.125f, -0.600f), V(0.290f, 0.076f, 0.400f),  0.050f, 0.070f, -0.300f, 1404, 0.40f, 2, 0, 0.98f, 0.0f, 0, 0.022f, 0},
	{V(2.850f, 0.004f, -0.580f), V(0.270f, 0.074f, 0.405f), -0.030f, 0.020f, -0.170f, 1405, 0.40f, 1, 0, 0.90f, 0.0f, 0, 0.020f, 0},
	// 崩下来的碎石，卡在根边上
	{V(1.800f, 0.165f, 0.780f), V(0.055f, 0.034f, 0.050f),  0.500f, 0.300f, 0.350f,  1411, 0.85f, 2, 0, 0.92f, 0, 0, 0, 0},
	{V(2.300f, -0.150f, 0.960f), V(0.080f, 0.040f, 0.060f), -0.300f, 0.150f, -0.200f, 1412, 0.80f, 2, 0, 0.86f, 0, 0, 0, 0},
	// 路肩里垒的
	{V(0.830f, -0.275f, 0.700f), V(0.200f, 0.090f, 0.200f),  0.120f, 0.030f, 0.060f,  1421, 0.85f, 2, 0, 0.52f, 0, 0, 0.020f, 0},
	{V(1.230f, -0.300f, 0.720f), V(0.170f, 0.100f, 0.190f), -0.180f, 0.050f, -0.070f, 1422, 0.90f, 1, 0, 0.48f, 0, 0, 0.018f, 0},
	{V(0.980f, -0.480f, 0.860f), V(0.240f, 0.090f, 0.190f),  0.060f, 0.090f, 0.030f,  1423, 0.88f, 2, 0, 0.46f, 0, 0, 0.020f, 0},
	{V(2.720f, -0.270f, 0.700f), V(0.170f, 0.085f, 0.180f), -0.120f, 0.060f, -0.080f, 1424, 0.88f, 1, 0, 0.50f, 0, 0, 0.018f, 0},
	{V(1.400f, -0.560f, 1.290f), V(0.160f, 0.088f, 0.130f),  0.500f, 0.320f, -0.260f, 1425, 0.80f, 2, 0, 0.74f, 0, 0, 0.022f, 0},                    // 挤出来滚下去的那块
	{V(3.120f, -0.300f, 0.690f), V(0.190f, 0.092f, 0.180f), -0.100f, 0.040f, 0.050f,  1426, 0.88f, 2, 0, 0.50f, 0, 0, 0.018f, 0},
	{V(3.520f, -0.330f, 0.720f), V(0.160f, 0.105f, 0.180f),  0.200f, 0.050f, -0.040f, 1427, 0.90f, 1, 0, 0.48f, 0, 0, 0.018f, 0},
	{V(3.180f, -0.650f, 1.480f), V(0.075f, 0.046f, 0.060f), -0.400f, 0.120f, 0.150f,  1428, 0.90f, 1, 0, 0.62f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), PAVE = 5;
#include "roots.hpp"
static const v3 A1[] = {V(1.66f, 0.020f, -1.26f), V(1.75f, 0.110f, -0.85f), V(1.86f, 0.155f, -0.35f), V(1.94f, 0.165f, 0.15f), V(1.98f, 0.155f, 0.55f), V(2.03f, 0.090f, 0.86f), V(2.10f, -0.060f, 1.06f), V(2.21f, -0.250f, 1.15f), V(2.42f, -0.400f, 1.17f), V(2.70f, -0.440f, 1.20f), V(2.98f, -0.520f, 1.24f), V(3.24f, -0.560f, 1.34f), V(3.44f, -0.680f, 1.48f)};      // 顶起石板的那条，从两块石板当中露出背来，翻过路沿往下爬
static const v3 F1[] = {V(2.08f, -0.040f, 1.05f), V(2.03f, -0.180f, 1.15f), V(1.96f, -0.310f, 1.175f), V(1.95f, -0.420f, 1.19f)};                              // 往左下岔出去的一条，早断了，悬着半截
static const v3 F2[] = {V(2.22f, -0.270f, 1.14f), V(2.34f, -0.460f, 1.24f), V(2.56f, -0.550f, 1.32f), V(2.76f, -0.630f, 1.44f), V(2.92f, -0.710f, 1.60f)};
static const v3 F3[] = {V(2.86f, -0.480f, 1.22f), V(2.98f, -0.400f, 1.25f), V(3.14f, -0.400f, 1.22f), V(3.28f, -0.500f, 1.15f), V(3.44f, -0.560f, 1.10f)};
static const v3 G1[] = {V(1.90f, 0.060f, 0.42f), V(1.72f, -0.060f, 0.66f), V(1.52f, -0.150f, 0.86f), V(1.38f, -0.270f, 0.97f), V(1.30f, -0.410f, 1.07f), V(1.18f, -0.520f, 1.16f)};      // 往左边三角里岔出去的一条细的
static const v3 H1[] = {V(1.70f, -0.060f, 0.72f), V(1.68f, -0.170f, 0.90f), V(1.71f, -0.280f, 0.96f), V(1.67f, -0.390f, 1.00f)};
static const v3 H2[] = {V(2.52f, -0.120f, 0.86f), V(2.58f, -0.220f, 0.98f), V(2.56f, -0.310f, 1.03f), V(2.60f, -0.400f, 1.07f)};
static const root ROOT[] = {
	{A1, 13, 0.190f, 0.030f, 1, 1}, {F1, 4, 0.062f, 0.036f, 2, 2}, {F2, 5, 0.075f, 0.016f, 1, 3}, {F3, 5, 0.032f, 0.012f, 1, 4}, {G1, 6, 0.050f, 0.014f, 1, 5},
	{H1, 4, 0.0110f, 0.0068f, 0, 7}, {H2, 4, 0.0100f, 0.0066f, 0, 8},
};
static const int NRT = sizeof(ROOT) / sizeof(ROOT[0]);
static const bool GROWN = grow(ROOT, NRT);
static float dig(v3 p) { return 0.24f * std::exp(-sqr((p.x - 1.60f) / 0.30f) - sqr((p.y + 0.16f) / 0.12f)) + 0.22f * std::exp(-sqr((p.x - 2.44f) / 0.26f) - sqr((p.y + 0.14f) / 0.12f)) - 0.08f * std::exp(-sqr((p.x - 2.1f) / 0.6f) - sqr((p.y + 0.66f) / 0.10f)); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { on_root o; float d = roots(p, &o); *k = 20;
	if (o.which == 0 && d < 0.05f && p.z < 0.80f) d = smax(d, p.y - o.mid.y - 0.80f * o.r, 0.45f * o.r);              // 路当中那一段，背上叫脚磨平了
	return d; }
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) {
	float w = hand(p.x);
	return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w);
}
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.15f, 0.55f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.16f, 0.026f, 0.05f, -0.14f, 1}, {1, 2.74f, 0.018f, 0.03f, -0.13f, 2}, {1, 0.46f, 0.016f, 0.00f, -0.15f, 3}};
static float soil_near(v3 p) { return earth(p); }
static float trodden(v3 p) { return bell(p.z - 0.15f, 0.50f) * step01(0.10f, 0.20f, p.y); }
static float peeled(v3 p, const on_root& o) {
	const float v = 0.55f * gn(V(o.along * 1.9f, o.which * 2.3f, o.ca * 1.1f), 1111) + 0.25f * gn(V(o.along * 6.0f, o.which * 2.3f, o.ca * 2.6f), 1112) + 0.10f * gn(p * 24.0f, 1113);
	return step01(-0.04f, 0.05f, v + 0.30f * o.sa - 0.14f + 0.75f * trodden(p) * step01(0.0f, 0.6f, o.sa) - 0.35f * step01(0.09f, 0.0f, soil_near(p)));
}
static float extra_skin(v3 p, float d, int) { on_root o; roots(p, &o); if (o.which < 0) return d; RT = o; return root_skin(p, d); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) { on_root o; roots(p, &o); if (o.which < 0) return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; RT = o; return root_paint(p, n, flow, cave, edge); }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < PAVE ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y; }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), -0.25f - 0.154f * (p.z + 1.1f) - p.y);
	}
}
