// 石板路叫老树根拱起来一截：两块石板一左一右顶成一个歪的“人”字，底下黑洞洞一个三角。根从路底下斜着钻过来，从石板前沿底下冒头，顺着路肩往右爬，扎回土里。
// 谁做的：修这条路的人铺平过；根是后来长的。怎么坏的：根一年粗一点，一年顶高一点；石板顶到一处，后排那块先绷断了，路肩底下垒的石头也给挤出来一块。
// 影子：平平一条路，当中拱起一个不对称的尖，左边坡长、右边坡陡，尖上两块石板错开一道口子。还走得过去。
#include "core.hpp"
#include "block.hpp"
#define PLUG 0.09f
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f;
static const box BOX = {{-0.44f, -0.78f, -1.16f}, {4.04f, 0.46f, 1.66f}};
static const int VAR = 12;
static const float CELL = 0.0060f;
static const slab S[] = {
	{0.02f, 0.78f, -0.12f, 1.00f, 0.160f,  0.002f, 0.014f, -0.008f,  0.00f,  0.05f},
	{3.06f, 3.56f, -0.09f, 1.02f, 0.165f, -0.006f, -0.024f, 0.022f, 0.05f,  -0.03f},
	{3.61f, 3.99f, -0.14f, 0.99f, 0.150f,  0.001f, 0.010f, 0.006f,  -0.02f,  0.00f},
	{0.36f, 0.62f, -1.02f, -0.16f, 0.150f, -0.004f, 0.020f, 0.004f, 0.03f,  0.04f},
	{3.14f, 3.52f, -0.98f, -0.17f, 0.150f, -0.010f, -0.030f, -0.010f, 0.04f, 0.02f},
	{3.56f, 4.32f, -1.00f, -0.18f, 0.150f, -0.006f, 0.006f, -0.004f, 0.00f,  0.03f},
};
static const int N = 6, FRONT = 3;
static const block BLOCK[] = {
	{V(1.360f, -0.004f, 0.440f), V(0.620f, 0.088f, 0.550f),  0.030f, 0.060f,  0.138f, 1401, 0.33f, 2, 0, 1.00f, 0.018f, 0.10f, 0.026f, 0},            // 左边那块，长，坡缓，右头压在底下
	{V(2.385f, 0.092f, 0.460f), V(0.505f, 0.080f, 0.560f), -0.060f, 0.045f, -0.350f, 1402, 0.36f, 1, 0, 0.95f, 0.016f, 0.12f, 0.024f, 0.36f},          // 右边那块，陡，左头骑到上面去了，压裂了
	// 后排：左边整的，右边绷断成两截
	{V(1.250f, 0.052f, -0.600f), V(0.600f, 0.078f, 0.410f), -0.040f, 0.080f,  0.150f, 1403, 0.38f, 1, 0, 0.93f, 0.010f, 0, 0.022f, 0},
	{V(2.130f, 0.150f, -0.590f), V(0.290f, 0.076f, 0.400f),  0.050f, 0.070f, -0.190f, 1404, 0.40f, 2, 0, 0.98f, 0.0f, 0, 0.022f, 0},
	{V(2.750f, 0.004f, -0.580f), V(0.355f, 0.074f, 0.405f), -0.030f, 0.020f, -0.290f, 1405, 0.40f, 1, 0, 0.90f, 0.0f, 0, 0.020f, 0},
	// 尖上崩下来的碎石，卡在口子里
	{V(1.890f, 0.205f, 0.800f), V(0.060f, 0.036f, 0.055f),  0.500f, 0.300f, 0.550f,  1411, 0.85f, 2, 0, 0.92f, 0, 0, 0, 0},
	{V(1.870f, -0.130f, 1.010f), V(0.075f, 0.038f, 0.060f), -0.300f, 0.150f, -0.200f, 1412, 0.80f, 2, 0, 0.86f, 0, 0, 0, 0},
	// 路肩里垒的
	{V(0.930f, -0.275f, 0.700f), V(0.200f, 0.090f, 0.200f),  0.120f, 0.030f, 0.060f,  1421, 0.85f, 2, 0, 0.52f, 0, 0, 0.020f, 0},
	{V(1.330f, -0.300f, 0.720f), V(0.170f, 0.100f, 0.190f), -0.180f, 0.050f, -0.070f, 1422, 0.90f, 1, 0, 0.48f, 0, 0, 0.018f, 0},
	{V(1.080f, -0.480f, 0.860f), V(0.240f, 0.090f, 0.190f),  0.060f, 0.090f, 0.030f,  1423, 0.88f, 2, 0, 0.46f, 0, 0, 0.020f, 0},
	{V(1.560f, -0.500f, 0.900f), V(0.180f, 0.095f, 0.180f), -0.120f, 0.080f, -0.080f, 1424, 0.88f, 1, 0, 0.50f, 0, 0, 0.018f, 0},
	{V(1.790f, -0.560f, 1.270f), V(0.160f, 0.088f, 0.130f),  0.500f, 0.320f, -0.260f, 1425, 0.80f, 2, 0, 0.74f, 0, 0, 0.022f, 0},                    // 挤出来滚下去的那块
	{V(3.160f, -0.300f, 0.690f), V(0.190f, 0.092f, 0.180f), -0.100f, 0.040f, 0.050f,  1426, 0.88f, 2, 0, 0.50f, 0, 0, 0.018f, 0},
	{V(3.520f, -0.330f, 0.720f), V(0.160f, 0.105f, 0.180f),  0.200f, 0.050f, -0.040f, 1427, 0.90f, 1, 0, 0.48f, 0, 0, 0.018f, 0},
	{V(2.560f, -0.640f, 1.360f), V(0.075f, 0.046f, 0.060f), -0.400f, 0.120f, 0.150f,  1428, 0.90f, 1, 0, 0.62f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), PAVE = 5;
#include "roots.hpp"
static const v3 A1[] = {V(1.62f, 0.030f, -1.26f), V(1.70f, -0.010f, -0.80f), V(1.86f, -0.035f, -0.25f), V(1.98f, -0.045f, 0.22f), V(2.10f, -0.100f, 0.64f), V(2.28f, -0.180f, 0.94f), V(2.52f, -0.250f, 1.07f), V(2.80f, -0.260f, 1.10f), V(3.08f, -0.360f, 1.08f), V(3.34f, -0.450f, 1.14f), V(3.58f, -0.600f, 1.26f), V(3.66f, -0.700f, 1.40f)};      // 顶起石板的那条
static const v3 F1[] = {V(2.16f, -0.140f, 0.74f), V(2.10f, -0.280f, 0.99f), V(1.96f, -0.390f, 1.09f), V(1.93f, -0.500f, 1.22f), V(1.78f, -0.580f, 1.40f), V(1.66f, -0.680f, 1.58f)};
static const v3 F2[] = {V(2.34f, -0.200f, 0.98f), V(2.54f, -0.390f, 1.14f), V(2.76f, -0.470f, 1.23f), V(3.00f, -0.590f, 1.34f), V(3.18f, -0.650f, 1.50f), V(3.36f, -0.730f, 1.66f)};
static const v3 F3[] = {V(2.92f, -0.300f, 1.09f), V(3.02f, -0.230f, 1.13f), V(3.18f, -0.250f, 1.12f), V(3.30f, -0.360f, 1.06f), V(3.46f, -0.420f, 1.02f)};
static const v3 G1[] = {V(1.92f, -0.130f, 0.40f), V(1.72f, -0.190f, 0.66f), V(1.52f, -0.215f, 0.84f), V(1.36f, -0.300f, 0.96f), V(1.30f, -0.420f, 1.06f), V(1.18f, -0.520f, 1.16f)};      // 往左边三角里岔出去的一条细的
static const v3 B1[] = {V(2.44f, -0.220f, 1.05f), V(2.45f, -0.135f, 1.14f), V(2.51f, -0.110f, 1.21f)};                                                                                  // 断剩的短桩
static const v3 H1[] = {V(1.98f, -0.130f, 0.72f), V(1.95f, -0.230f, 0.92f), V(1.98f, -0.330f, 0.98f), V(1.94f, -0.440f, 1.02f)};
static const v3 H2[] = {V(2.74f, -0.220f, 0.92f), V(2.80f, -0.330f, 1.03f), V(2.78f, -0.450f, 1.09f), V(2.82f, -0.540f, 1.14f)};
static const root ROOT[] = {
	{A1, 12, 0.170f, 0.030f, 1, 1}, {F1, 6, 0.066f, 0.013f, 1, 2}, {F2, 6, 0.100f, 0.018f, 1, 3}, {F3, 5, 0.032f, 0.012f, 1, 4}, {G1, 6, 0.050f, 0.014f, 1, 5}, {B1, 3, 0.042f, 0.030f, 2, 6},
	{H1, 4, 0.0110f, 0.0068f, 0, 7}, {H2, 4, 0.0100f, 0.0066f, 0, 8},
};
static const int NRT = sizeof(ROOT) / sizeof(ROOT[0]);
static const bool GROWN = grow(ROOT, NRT);
static float dig(v3 p) { return 0.26f * std::exp(-sqr((p.x - 1.86f) / 0.34f) - sqr((p.y + 0.20f) / 0.13f)) + 0.12f * std::exp(-sqr((p.x - 2.80f) / 0.36f) - sqr((p.y + 0.52f) / 0.10f)) - 0.08f * std::exp(-sqr((p.x - 2.0f) / 0.5f) - sqr((p.y + 0.66f) / 0.10f)); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { on_root o; *k = 20; return roots(p, &o); }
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
static float trodden(v3) { return 0.0f; }
static float peeled(v3 p, const on_root& o) {
	const float v = 0.55f * gn(V(o.along * 1.9f, o.which * 2.3f, o.ca * 1.1f), 1111) + 0.25f * gn(V(o.along * 6.0f, o.which * 2.3f, o.ca * 2.6f), 1112) + 0.10f * gn(p * 24.0f, 1113);
	return step01(-0.04f, 0.05f, v + 0.30f * o.sa - 0.14f - 0.35f * step01(0.09f, 0.0f, soil_near(p)));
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
