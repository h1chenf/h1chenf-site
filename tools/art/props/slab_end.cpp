// 断头路：沟边的土年年往下掉，路跟着一块一块掉。最后两块石板悬在外头：一块还平着，前角崩了；一块从它底下滑出去，往下耷拉，叫老根和上头那块压着才没掉。
// 谁做的：修这条路的人。怎么坏的：雨水从石板缝里灌下去，把底下的土掏空了。断口上看得见路是怎么铺的：石板、垫的碎石、土、根。
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#define FREE_RIGHT
#define PLUG 0.035f
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f;
static const box BOX = {{-0.44f, -1.10f, -1.16f}, {4.36f, 0.16f, 1.62f}};
static const int VAR = 4;
static const float CELL = 0.0062f;
static const slab S[] = {
	{0.02f, 0.62f, -0.08f, 1.00f, 0.170f,  0.006f, 0.010f, -0.010f,  0.00f, -0.05f},
	{0.67f, 1.52f, -0.15f, 0.90f, 0.125f, -0.012f, -0.030f, 0.010f, -0.05f,  0.06f},
	{1.57f, 2.14f, -0.06f, 1.05f, 0.200f,  0.010f, -0.020f, 0.004f,  0.06f, -0.02f},
	{0.36f, 1.30f, -1.02f, -0.13f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.04f},
	{1.35f, 1.94f, -0.96f, -0.20f, 0.150f, 0.008f, 0.010f, -0.006f, 0.04f, -0.03f},
	{1.99f, 2.62f, -1.04f, -0.11f, 0.150f, -0.010f, -0.016f, 0.006f, -0.03f, 0.05f},
	{3.56f, 4.32f, -1.00f, -0.18f, 0.150f, -0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 7, FRONT = 3;
static const block BLOCK[] = {
	{V(2.720f, -0.088f, 0.080f), V(0.535f, 0.088f, 0.960f), -0.030f, 0.038f, -0.014f, 51, 0.34f, 2, 0, 1.00f, 0.018f, 0.10f, 0.026f, 0},           // 还平着的那块，探出去小半截
	{V(3.500f, -0.318f, 0.140f), V(0.560f, 0.078f, 0.860f),  0.060f, 0.050f, -0.262f, 52, 0.36f, 2, 0, 0.94f, 0.012f, 0.11f, 0.030f, 0.24f},      // 滑出去、耷拉着的那块
	{V(2.960f, -0.115f, -0.640f), V(0.300f, 0.075f, 0.330f), 0.120f, -0.030f, -0.060f, 53, 0.40f, 1, 0, 0.90f, 0.0f, 0.0f, 0.020f, 0},              // 靠里的半块
	// 垫在底下的
	{V(2.360f, -0.300f, 0.690f), V(0.270f, 0.120f, 0.230f),  0.140f, 0.040f, 0.060f,  61, 0.80f, 2, 0, 0.50f, 0, 0, 0.020f, 0},
	{V(2.850f, -0.345f, 0.640f), V(0.200f, 0.110f, 0.200f), -0.260f, 0.030f, -0.200f, 62, 0.90f, 2, 0, 0.55f, 0, 0, 0.020f, 0},                    // 快要掉的那块
	{V(2.080f, -0.510f, 0.900f), V(0.310f, 0.100f, 0.200f),  0.080f, 0.110f, 0.050f,  63, 0.85f, 1, 0, 0.46f, 0, 0, 0.020f, 0},
	{V(1.500f, -0.330f, 0.680f), V(0.330f, 0.130f, 0.210f), -0.100f, 0.030f, -0.050f, 64, 0.80f, 2, 0, 0.48f, 0, 0, 0.020f, 0},
	{V(1.020f, -0.360f, 0.700f), V(0.190f, 0.155f, 0.200f),  0.300f, 0.050f, 0.160f,  65, 0.95f, 2, 0, 0.44f, 0, 0, 0.020f, 0},
	{V(2.620f, -0.530f, 0.960f), V(0.150f, 0.080f, 0.150f), -0.400f, 0.100f, 0.120f,  66, 0.90f, 1, 0, 0.46f, 0, 0, 0, 0},
	{V(2.700f, -0.300f, -0.150f), V(0.220f, 0.105f, 0.240f), 0.300f, 0.0f, -0.120f,   67, 0.90f, 1, 0, 0.40f, 0, 0, 0, 0},
	// 掉在沟沿上的
	{V(3.360f, -0.565f, 1.060f), V(0.145f, 0.080f, 0.110f),  0.500f, 0.180f, 0.260f,  71, 0.75f, 2, 0, 0.72f, 0, 0, 0, 0},
	{V(3.080f, -0.600f, 1.230f), V(0.085f, 0.055f, 0.075f), -0.700f, 0.100f, 0.100f,  72, 0.85f, 1, 0, 0.62f, 0, 0, 0, 0},
	{V(3.720f, -0.600f, 0.720f), V(0.105f, 0.060f, 0.090f),  1.100f, 0.0f, -0.150f,   73, 0.85f, 1, 0, 0.60f, 0, 0, 0, 0},
	{V(1.260f, -0.600f, 1.270f), V(0.110f, 0.062f, 0.085f),  0.300f, 0.150f, 0.050f,  74, 0.85f, 1, 0, 0.60f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
// 根：从土里伸出来，搭在断口上往下垂
static const v3 A1[] = {V(2.55f, -0.215f, 0.52f), V(2.92f, -0.225f, 0.60f), V(3.14f, -0.330f, 0.70f), V(3.22f, -0.470f, 0.78f), V(3.40f, -0.560f, 0.90f), V(3.66f, -0.572f, 0.99f), V(3.85f, -0.645f, 1.00f), V(3.92f, -0.765f, 0.98f), V(4.05f, -0.840f, 0.97f), V(4.07f, -0.955f, 0.98f), V(4.02f, -1.055f, 0.96f)};
static const v3 A2[] = {V(2.80f, -0.205f, 0.20f), V(3.02f, -0.250f, 0.36f), V(3.10f, -0.400f, 0.46f), V(3.05f, -0.560f, 0.52f), V(3.12f, -0.640f, 0.60f)};
static const v3 A3[] = {V(3.14f, -0.330f, 0.70f), V(3.02f, -0.420f, 0.84f), V(2.98f, -0.540f, 0.92f), V(3.04f, -0.640f, 1.00f)};
static const v3 A4[] = {V(2.70f, -0.200f, -0.30f), V(3.05f, -0.280f, -0.20f), V(3.40f, -0.480f, -0.10f), V(3.90f, -0.560f, 0.05f), V(4.14f, -0.700f, 0.10f), V(4.20f, -0.830f, 0.10f)};
static const v3 A5[] = {V(3.78f, -0.610f, 1.00f), V(3.97f, -0.640f, 1.08f), V(4.09f, -0.725f, 1.09f), V(4.13f, -0.850f, 1.07f), V(4.17f, -0.930f, 1.08f)};
static const v3 A6[] = {V(3.92f, -0.765f, 0.98f), V(3.86f, -0.870f, 1.03f), V(3.90f, -0.985f, 1.04f), V(3.87f, -1.060f, 1.05f)};
static const strand STRAND[] = {{A1, 11, 0.037f, 0.0125f, 10, 1}, {A2, 5, 0.020f, 0.010f, 10, 2}, {A3, 4, 0.016f, 0.010f, 10, 3}, {A4, 6, 0.024f, 0.011f, 10, 4}, {A5, 5, 0.0165f, 0.0105f, 10, 5}, {A6, 4, 0.0145f, 0.0105f, 10, 6}};
static const bool STRUNG = (string_up(STRAND, 6, 0.30f), true);
static float dig(v3 p) { return 0.10f * std::exp(-sqr((p.x - 1.75f) / 0.30f) - sqr((p.y + 0.42f) / 0.12f)); }
// 断口：上头一层让根网着，探出来；底下掏进去
static float cut(v3 p) {
	float x = 2.99f + 0.10f * gn(V(0.4f, p.y * 3.1f, p.z * 1.7f), 471) + 0.035f * gn(V(0.4f, p.y * 9.0f, p.z * 7.0f), 472) - 0.36f * bell(p.y + 0.365f, 0.135f) + 0.55f * sqr(step01(-0.48f, -0.68f, p.y)) - 0.10f * step01(0.2f, -0.6f, p.z);
	return (x - p.x) * 0.72f;
}
static float extra(v3 p, int* k) { on_cord o = cords(p); *k = 10; return o.d; }
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.15f, 0.55f) * step01(3.3f, 2.8f, p.x); }
static float FRESH(v3 p) { return 0.60f * step01(3.06f, 3.20f, p.x) * step01(-0.20f, -0.12f, p.y) * step01(3.40f, 3.30f, p.x) + 0.45f * step01(3.90f, 4.0f, p.x) * step01(-0.62f, -0.5f, p.y); }
#define FOOT(p) ((p).y + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 2.42f, 0.030f, 0.01f, -0.18f, 1}, {1, 0.98f, 0.020f, 0.0f, -0.14f, 2}, {1, 3.02f, 0.016f, 0.0f, -0.17f, 3}};
static float extra_skin(v3 p, float d, int) { on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { on_cord o = cords(p); return o.which < 0 ? Paint{V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < 3 ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y; }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), p.x < 2.3f ? -0.25f - 0.154f * (p.z + 1.1f) - p.y : (p.x < 3.70f ? -0.68f - p.y : -1.0f));
	}
}
