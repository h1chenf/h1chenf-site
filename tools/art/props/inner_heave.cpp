// 路里头那半边，伍：后头那棵老树的根从底下钻过来，把石板一块一块拱起来。
// 谁做的：树。怎么坏的：根一年粗一圈，石板没处躲，后沿先翘，再叫后来的雨把底下的土掏空，翘着就下不来了。
// 影子：头一排还平，往里一块一块翘起来，高高低低一溜，每块底下都是黑的；根在石板缝里露一截、钻进去、又露一截。
static const int VAR = 162;
#define OWN_EXTRA
#include "inner.hpp"
#include "roots.hpp"
static const v3 A1[] = {V(1.55f, -0.150f, -4.000f), V(2.05f, -0.022f, -3.450f), V(2.70f, 0.056f, -2.980f), V(3.45f, 0.052f, -2.720f), V(4.15f, 0.030f, -2.560f), V(4.85f, 0.012f, -2.470f), V(5.60f, -0.022f, -2.300f), V(6.25f, -0.085f, -2.060f)};
static const v3 A2[] = {V(2.62f, 0.040f, -3.030f), V(2.86f, 0.032f, -2.600f), V(2.98f, 0.004f, -2.220f), V(3.06f, -0.050f, -1.860f), V(3.20f, -0.120f, -1.560f)};
static const v3 A3[] = {V(4.05f, 0.024f, -2.590f), V(4.60f, 0.040f, -2.860f), V(5.30f, 0.030f, -3.080f), V(6.10f, 0.000f, -3.200f), V(6.90f, -0.075f, -3.240f)};
static const v3 A4[] = {V(2.10f, 0.012f, -3.420f), V(1.62f, 0.022f, -3.020f), V(1.20f, 0.004f, -2.760f), V(0.80f, -0.040f, -2.600f), V(0.48f, -0.100f, -2.500f)};
static const v3 A5[] = {V(4.80f, 0.008f, -2.480f), V(5.02f, -0.010f, -2.180f), V(5.10f, -0.060f, -1.900f), V(5.26f, -0.120f, -1.640f)};
static const root ROOT[] = {{A1, 8, 0.088f, 0.026f, 1, 161}, {A2, 5, 0.046f, 0.014f, 1, 162}, {A3, 5, 0.044f, 0.012f, 1, 163}, {A4, 5, 0.038f, 0.011f, 1, 164}, {A5, 4, 0.028f, 0.010f, 1, 165}};
static const int NRT = sizeof(ROOT) / sizeof(ROOT[0]);
static const bool GROWN = grow(ROOT, NRT);
static float LAND(float x, float z, float y) {
	const float in = step01(-2.30f, -3.00f, z), n = gn(V(x * 0.8f, 0.5f, z * 1.5f), 16201), m = gn(V(x * 2.3f, 0.5f, z * 3.0f), 16202);
	y += in * (0.028f * n + 0.020f * m) + hump(x, z, 2.55f, -3.10f, 0.95f, 0.42f, 0.055f) + hump(x, z, 5.55f, -3.12f, 0.80f, 0.36f, 0.048f) + hump(x, z, 7.10f, -3.02f, 0.62f, 0.34f, 0.050f) + hump(x, z, 0.72f, -3.02f, 0.55f, 0.32f, 0.036f);
	y -= 0.030f * bell(std::hypot((x - 3.55f) / 0.62f, (z + 2.36f) / 0.17f), 0.9f) + 0.026f * bell(std::hypot((x - 5.10f) / 0.50f, (z + 2.30f) / 0.15f), 0.9f);      // 翘起来的石板底下，土让雨掏走了
	return y;
}
static float SPARED(float, float z) { return 0.5f * step01(-2.1f, -2.7f, z); }
static mixes TILT(float, float z) { mixes m{0, 0, 0}; const float in = step01(-2.2f, -2.9f, z); m.sod = -0.12f + 0.32f * in; m.grit = 0.10f * (1.0f - in) - 0.06f; m.litter = 0.02f + 0.24f * in; return m; }      // 树底下，落叶多
static float BRIGHT(float, float) { return 0.18f; }
static float extra(v3 p, int* k) { on_root o; *k = 20; return p.z > -1.4f || p.y < -0.22f ? 9.0f : roots(p, &o); }
static void STONES(std::vector<block>& q) {
	static const float A[9][6] = {{0.030f, 0.730f, -1.750f, 0.002f, 0.006f, 0.004f}, {0.775f, 1.820f, -1.785f, 0.004f, -0.003f, -0.004f}, {1.865f, 2.560f, -1.740f, -0.005f, 0.010f, 0.010f}, {2.610f, 3.560f, -1.770f, 0.008f, -0.010f, 0.026f}, {3.605f, 4.250f, -1.755f, -0.003f, 0.012f, 0.012f}, {4.295f, 5.420f, -1.790f, 0.005f, 0.004f, 0.020f}, {5.470f, 6.130f, -1.735f, -0.008f, -0.012f, 0.006f}, {6.180f, 7.240f, -1.780f, 0.002f, 0.004f, 0.004f}, {7.290f, 7.970f, -1.750f, 0.000f, -0.006f, 0.008f}};
	for (int i = 0; i < 9; i++) flag(q, A[i][0], A[i][1], A[i][2], -1.135f, A[i][3], A[i][4], A[i][5], 0.012f * (rnd1(i, 16211) - 0.5f), 16220 + i, i % 4 == 2 ? 2 : 1, 0.94f + 0.12f * rnd1(i, 16212), i == 7 ? 0.010f : 0.0f, i == 5 ? -0.26f : 0.0f);
	// 第二排：后沿让根顶起来，越靠近根翘得越高
	flag(q, 0.460f, 1.240f, -2.400f, -1.840f, 0.000f, 0.014f, 0.030f, 0.020f, 16231, 2, 0.94f);
	flag(q, 1.300f, 2.180f, -2.430f, -1.850f, 0.018f, 0.036f, 0.075f, -0.024f, 16232, 1, 0.98f);
	flag(q, 2.240f, 2.860f, -2.410f, -1.845f, 0.040f, 0.030f, 0.130f, 0.040f, 16233, 2, 0.92f);
	flag(q, 3.120f, 4.020f, -2.440f, -1.860f, 0.046f, -0.046f, 0.150f, -0.060f, 16234, 2, 1.00f, 0.0f, 0.22f);
	flag(q, 4.110f, 4.900f, -2.390f, -1.835f, 0.022f, 0.030f, 0.085f, 0.030f, 16235, 3, 0.95f);
	flag(q, 5.190f, 6.020f, -2.420f, -1.850f, 0.016f, -0.050f, 0.060f, -0.050f, 16236, 2, 0.97f);
	flag(q, 6.560f, 7.350f, -2.440f, -1.840f, -0.010f, 0.014f, 0.024f, 0.016f, 16237, 2, 0.92f);
	// 第三排：架在根上，往后倒，前沿翘着
	flag(q, 1.720f, 2.420f, -2.980f, -2.520f, 0.070f, 0.050f, -0.120f, 0.160f, 16241, 2, 0.92f);
	flag(q, 3.560f, 4.460f, -3.060f, -2.560f, 0.098f, -0.060f, -0.160f, -0.130f, 16242, 2, 0.96f);
	flag(q, 5.560f, 6.200f, -2.960f, -2.560f, 0.020f, -0.070f, -0.070f, 0.220f, 16243, 3, 0.88f);
	PAVED = (int)q.size();
	drop_stone(q, 3.040f, -2.700f, V(0.090f, 0.050f, 0.070f), 0.7f, 0.10f, 0.12f, 16251, 0.20f, 0.78f, 0.9f, 2, 0.008f);
	drop_stone(q, 6.700f, -2.780f, V(0.140f, 0.085f, 0.110f), 1.8f, -0.08f, 0.12f, 16252, 0.32f, 0.80f, 1.0f, 3, 0.012f);
	drop_stone(q, 5.060f, -1.960f, V(0.085f, 0.034f, 0.060f), 0.3f, 0.06f, -0.10f, 16253, 0.24f, 0.84f, 0.7f, 2, 0.006f);
	for (int i = 0; i < 24; i++) { const float x = 0.35f + 7.3f * rnd1(i, 16261), z = -1.90f - 1.35f * rnd1(i, 16262), r = 0.012f + 0.028f * std::pow(rnd1(i, 16263), 2.0f); drop_stone(q, x, z, V(r * 1.35f, r * 0.8f, r), 6.28f * rnd1(i, 16264), 0.4f * (rnd1(i, 16265) - 0.5f), 0.4f * (rnd1(i, 16266) - 0.5f), 16270 + i, 0.34f, 0.62f + 0.3f * rnd1(i, 16267), 1.0f, 1, 0); }
}
static void GRASS(std::vector<tuft>& q) {
	static const float T[9][4] = {{0.900f, -2.900f, 0.040f, 0.150f}, {1.420f, -3.180f, 0.042f, 0.165f}, {3.080f, -3.120f, 0.040f, 0.160f}, {4.980f, -3.040f, 0.036f, 0.140f}, {6.420f, -2.620f, 0.034f, 0.120f}, {7.060f, -2.880f, 0.046f, 0.180f}, {7.560f, -2.340f, 0.030f, 0.090f}, {0.280f, -2.260f, 0.030f, 0.090f}, {6.260f, -2.260f, 0.028f, 0.085f}};
	for (int i = 0; i < 9; i++) tuft_at(q, T[i][0], T[i][1], T[i][2], T[i][3], 0.25f + 0.55f * rnd1(i, 16281), 6.28f * rnd1(i, 16282), 16285 + i);
}
static float soil_near(v3 p) { return land(p); }
static float trodden(v3) { return 0.0f; }
static float peeled(v3 p, const on_root& o) {
	const float v = 0.55f * gn(V(o.along * 1.9f, o.which * 2.3f, o.ca * 1.1f), 16291) + 0.25f * gn(V(o.along * 6.0f, o.which * 2.3f, o.ca * 2.6f), 16292) + 0.10f * gn(p * 24.0f, 16293);
	return step01(-0.04f, 0.05f, v + 0.34f * o.sa - 0.16f - 0.35f * step01(0.09f, 0.0f, soil_near(p)));
}
static float extra_skin(v3 p, float d, int) { on_root o; roots(p, &o); if (o.which < 0) return d; RT = o; return root_skin(p, d); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) { on_root o; roots(p, &o); if (o.which < 0) return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; RT = o; Paint c = root_paint(p, n, flow, cave, edge); c.alb = c.alb * 0.80f; return c; }
#include "inner_skin.hpp"
