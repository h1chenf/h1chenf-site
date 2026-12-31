// 路里头那半边，贰拾（泥路用）：后头坡上一棵大树的根，隔一截伸过来一条，歪歪扭扭爬到人脚边，当中兜着泥、落叶和小水。
// 谁做的：树。怎么坏的：走的人把根上头的土一层一层踩掉了，根露出来；迎脚的几条磨得发亮，有两条的梢子踩断了。
// 影子：四条根各从各的地方进来，一条横着压过另外两条；后头粗、隆着，越往前越细越贴地，钻进泥里就没了；当中是平的，汪着水。
// 别让几条根从一个点上撒开：树不在画面里的时候，那就是趴着的一只八爪鱼。
static const int VAR = 181;
#define INNER_MUD(x) 1.0f
#define VERGE_TOP 0.46f
#define OWN_EXTRA
#include "inner.hpp"
#include "roots.hpp"
#define PA V(1.12f, -0.060f, -3.62f), V(1.22f, 0.110f, -3.24f), V(0.98f, 0.100f, -2.90f), V(1.10f, 0.055f, -2.50f), V(0.92f, -0.030f, -2.10f)
#define PB V(2.52f, -0.060f, -3.68f), V(2.32f, 0.135f, -3.28f), V(2.52f, 0.128f, -2.88f), V(2.18f, 0.085f, -2.45f), V(2.26f, 0.045f, -1.98f), V(2.02f, -0.040f, -1.62f)
#define PC V(3.66f, -0.060f, -3.66f), V(3.92f, 0.128f, -3.30f), V(3.78f, 0.122f, -2.98f), V(4.22f, 0.090f, -2.62f), V(4.10f, 0.055f, -2.12f), V(4.42f, -0.030f, -1.70f)
#define PD V(5.42f, -0.060f, -3.64f), V(5.62f, 0.115f, -3.30f), V(5.50f, 0.108f, -3.00f), V(5.98f, 0.075f, -2.66f), V(6.42f, 0.030f, -2.42f), V(6.78f, -0.040f, -2.14f)
#define PE V(6.92f, 0.010f, -3.32f), V(6.05f, 0.098f, -3.22f), V(5.10f, 0.128f, -3.30f), V(4.30f, 0.156f, -3.08f), V(3.40f, 0.112f, -2.72f), V(2.92f, 0.060f, -2.36f), V(2.66f, -0.030f, -2.18f)
#define QB V(2.20f, 0.085f, -2.46f), V(1.78f, 0.055f, -2.20f), V(1.50f, -0.020f, -1.92f)
#define QC V(4.20f, 0.090f, -2.60f), V(4.68f, 0.070f, -2.38f), V(5.04f, 0.035f, -1.98f), V(5.30f, -0.030f, -1.72f)
#define QD V(5.54f, 0.112f, -3.06f), V(5.20f, 0.085f, -2.72f), V(5.26f, 0.055f, -2.36f), V(5.48f, -0.020f, -2.06f)
#define QE V(1.02f, 0.100f, -2.96f), V(1.46f, 0.075f, -2.70f), V(1.62f, 0.045f, -2.42f), V(1.50f, -0.030f, -2.24f)
static const v3 A1[] = {PA}, A2[] = {PB}, A3[] = {PC}, A4[] = {PD}, A5[] = {PE}, B1[] = {QB}, B2[] = {QC}, B3[] = {QD}, B4[] = {QE};
static const root ROOT[] = {{A1, 5, 0.050f, 0.014f, 1, 181}, {A2, 6, 0.088f, 0.018f, 2, 182}, {A3, 6, 0.072f, 0.016f, 1, 183}, {A4, 6, 0.062f, 0.014f, 1, 184}, {A5, 7, 0.044f, 0.015f, 1, 185}, {B1, 3, 0.032f, 0.010f, 1, 186}, {B2, 4, 0.034f, 0.012f, 2, 187}, {B3, 4, 0.026f, 0.009f, 0, 188}, {B4, 4, 0.024f, 0.009f, 0, 189}};
static const int NRT = sizeof(ROOT) / sizeof(ROOT[0]);
static const bool GROWN = grow(ROOT, NRT, 0.80f);
static const trail LINE[] = {trail{PA}, trail{PB}, trail{PC}, trail{PD}, trail{PE}, trail{QB}, trail{QC}, trail{QD}, trail{QE}};
// 土抱着根：根露着上半截，土顺着两边坡下去，不能悬着
static inline float hug(float x, float z, float y, float* near_) {
	float best = 9.0f; for (int k = 0; k < NRT; k++) { float s, h; const float d = std::fabs(LINE[k].at(x, z, &s, &h)), u = sat(s / LINE[k].end()), r = mix(ROOT[k].r0, ROOT[k].r1, std::pow(u, 0.85f)); best = std::fmin(best, d / std::fmax(r, 0.02f)); y = std::fmax(y, h - 0.10f * r - std::fmax(d - 0.5f * r, 0.0f) * mix(0.42f, 0.70f, u)); }
	if (near_) *near_ = best;
	return y;
}
static float LAND(float x, float z, float y) {
	const float in = step01(-1.70f, -2.50f, z), n = gn(V(x * 0.9f, 0.5f, z * 1.5f), 18111), m = gn(V(x * 2.7f, 0.5f, z * 3.6f), 18112);
	y = y * (1.0f - 0.45f * in) + in * (0.018f * n + 0.014f * m) - 0.016f * in;
	y = hug(x, z, y, nullptr) + 0.012f * m * in;
	return y + hump(x, z, 7.10f, -3.05f, 0.70f, 0.36f, 0.050f) + hump(x, z, 0.80f, -3.08f, 0.62f, 0.34f, 0.044f);
}
static float SPARED(float, float z) { return 0.20f * step01(-1.5f, -2.0f, z); }
static mixes TILT(float x, float z) { float k; hug(x, z, 0, &k); const float in = step01(-1.9f, -2.6f, z), by = step01(4.0f, 1.4f, k); mixes m{0, 0, 0}; m.sod = -0.30f + 0.22f * in; m.grit = 0.02f + 0.06f * by; m.litter = 0.02f + 0.20f * in + 0.16f * by; return m; }
static float BRIGHT(float, float z) { return mix(0.75f, 0.22f, step01(-1.5f, -2.3f, z)); }
static float extra(v3 p, int* k) { on_root o; *k = 20; return p.z > -1.40f || p.y < -0.18f ? 9.0f : roots(p, &o); }
static void STONES(std::vector<block>& q) {
	PAVED = 0;
	drop_stone(q, 2.880f, -2.140f, V(0.110f, 0.065f, 0.085f), 0.6f, 0.08f, 0.10f, 18121, 0.34f, 0.78f, 1.0f, 3, 0.010f);
	drop_stone(q, 5.560f, -2.720f, V(0.160f, 0.095f, 0.120f), 1.5f, -0.08f, 0.12f, 18122, 0.32f, 0.80f, 1.0f, 3, 0.012f);
	drop_stone(q, 1.420f, -3.100f, V(0.130f, 0.080f, 0.100f), 0.2f, 0.10f, -0.08f, 18123, 0.34f, 0.76f, 1.0f, 2, 0.010f);
	drop_stone(q, 6.720f, -1.880f, V(0.070f, 0.040f, 0.055f), 2.1f, 0.08f, 0.10f, 18124, 0.34f, 0.76f, 1.0f, 2, 0.008f);
	for (int i = 0; i < 34; i++) { const float x = 0.30f + 7.4f * rnd1(i, 18131), z = -1.20f - 1.9f * rnd1(i, 18132), r = 0.010f + 0.028f * std::pow(rnd1(i, 18133), 2.2f); drop_stone(q, x, z, V(r * 1.35f, r * 0.8f, r), 6.28f * rnd1(i, 18134), 0.4f * (rnd1(i, 18135) - 0.5f), 0.4f * (rnd1(i, 18136) - 0.5f), 18140 + i, 0.36f, 0.62f + 0.3f * rnd1(i, 18137), 1.0f, 1, 0); }
}
static void GRASS(std::vector<tuft>& q) {                              // 树底下草稀，几把细的
	static const float T[9][4] = {{0.760f, -2.980f, 0.036f, 0.135f}, {1.060f, -3.140f, 0.034f, 0.120f}, {6.980f, -2.980f, 0.040f, 0.155f}, {7.360f, -3.060f, 0.036f, 0.135f}, {7.420f, -2.440f, 0.028f, 0.090f}, {0.420f, -2.200f, 0.028f, 0.085f}, {5.420f, -2.180f, 0.022f, 0.070f}, {3.000f, -2.560f, 0.022f, 0.075f}, {6.120f, -3.300f, 0.030f, 0.115f}};
	for (int i = 0; i < 9; i++) tuft_at(q, T[i][0], T[i][1], T[i][2], T[i][3], 0.30f + 0.55f * rnd1(i, 18181), 6.28f * rnd1(i, 18182), 18185 + i);
}
static float soil_near(v3 p) { return land(p); }
static float trodden(v3 p) { return 0.60f * step01(-2.5f, -1.95f, p.z); }
static float peeled(v3 p, const on_root& o) { const float v = 0.55f * gn(V(o.along * 1.9f, o.which * 2.3f, o.ca * 1.1f), 18191) + 0.25f * gn(V(o.along * 6.0f, o.which * 2.3f, o.ca * 2.6f), 18192) + 0.10f * gn(p * 24.0f, 18193); return step01(-0.04f, 0.05f, v + 0.34f * o.sa - 0.14f - 0.35f * step01(0.09f, 0.0f, soil_near(p))); }
static float extra_skin(v3 p, float d, int) { on_root o; roots(p, &o); if (o.which < 0) return d; RT = o; return root_skin(p, d); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) { on_root o; roots(p, &o); if (o.which < 0) return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; RT = o; Paint c = root_paint(p, n, flow, cave, edge); c.alb = c.alb * 0.76f; return c; }
#include "inner_skin.hpp"
