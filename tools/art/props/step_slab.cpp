// 缓石阶：四米升一米，一级一块长石板，搁在大石头上。当中那一级压断了，前半截往外耷拉；底下让水掏出一个黑窝，窝里垂着树根。
// 谁做的：修这条路的人，板子是山上揭下来的，只把面剁平。怎么坏的：路肩的土让雨水掏空，板子悬着，压断的。
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
static const float LEN = 4.0f, RISE = 1.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 1.10f, 1.62f}};
static const int VAR = 2;
static const float CELL = 0.006f;
static const slab S[] = {
	{0.02f, 0.50f, -0.10f, 0.99f, 0.160f,  0.004f, 0.012f, -0.008f,  0.00f, 0.05f},
	{3.48f, 3.99f, -0.14f, 1.02f, 0.170f, RISE + 0.002f, 0.012f, 0.008f, -0.04f, 0.00f},
	{0.36f, 0.62f, -1.02f, -0.14f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.56f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static float R(float x, float dy) { return (x - R0) / (R1 - R0) * RISE + dy; }                  // 斜线上 x 那儿，往下 dy
static const block BLOCK[] = {
	// 五级石阶：正中、半长半高半厚、转倒歪、号、糙、崩角、上宽、深浅、踩的洼、断茬、岩层、裂缝
	{V(0.86f, 0.082f, -0.030f), V(0.385f, 0.088f, 1.050f),  0.020f, 0.012f, -0.012f, 11, 0.32f, 1, 0, 1.00f, 0.022f, 0.09f, 0.022f, 0},
	{V(1.47f, 0.246f, -0.080f), V(0.400f, 0.096f, 1.000f), -0.024f, -0.006f, 0.018f, 12, 0.36f, 2, 0, 0.88f, 0.026f, 0.11f, 0.030f, -0.38f},
	{V(2.06f, 0.412f, -0.390f), V(0.380f, 0.088f, 0.700f),  0.012f, 0.010f, 0.006f,  13, 0.30f, 0, 0, 1.05f, 0.020f, 0.05f, 0, 0},        // 断了的那一级，后半截还在
	{V(2.075f, 0.292f, 0.690f), V(0.375f, 0.088f, 0.330f),  0.070f, 0.330f, -0.085f, 14, 0.36f, 2, 0, 1.05f, 0.0f, 0.08f, 0.026f, 0},           // 前半截耷拉下去
	{V(2.68f, 0.584f, -0.045f), V(0.390f, 0.092f, 1.060f),  0.030f, 0.004f, -0.014f, 15, 0.28f, 1, 0, 0.94f, 0.024f, 0.10f, 0.024f, 0},
	{V(3.26f, 0.748f, -0.100f), V(0.370f, 0.094f, 0.975f), -0.018f, 0.014f, 0.016f,  16, 0.36f, 2, 0, 1.06f, 0.026f, 0.10f, 0.030f, 0.30f},
	// 垒在底下的：大小差得开，少几块
	{V(0.98f, R(0.98f, -0.310f), 0.710f), V(0.290f, 0.155f, 0.240f),  0.180f, 0.050f, 0.090f,  21, 0.80f, 2, 0, 0.50f, 0, 0, 0.020f, 0},
	{V(1.53f, R(1.53f, -0.300f), 0.650f), V(0.200f, 0.180f, 0.220f), -0.220f, 0.060f, 0.330f,  22, 0.90f, 2, 0, 0.44f, 0, 0, 0.020f, 0},
	{V(1.33f, R(1.33f, -0.530f), 0.960f), V(0.350f, 0.120f, 0.210f),  0.100f, 0.140f, 0.240f,  23, 0.85f, 1, 0, 0.46f, 0, 0, 0.020f, 0},
	{V(2.53f, R(2.53f, -0.350f), 0.700f), V(0.235f, 0.215f, 0.230f),  0.260f, 0.030f, 0.180f,  24, 0.95f, 2, 0, 0.48f, 0, 0, 0.020f, 0},
	{V(3.03f, R(3.03f, -0.320f), 0.680f), V(0.260f, 0.145f, 0.220f), -0.120f, 0.040f, 0.360f,  25, 0.80f, 1, 0, 0.42f, 0, 0, 0.020f, 0},
	{V(2.88f, R(2.88f, -0.560f), 0.960f), V(0.320f, 0.125f, 0.200f),  0.080f, 0.120f, 0.300f,  26, 0.90f, 2, 0, 0.48f, 0, 0, 0.020f, 0},
	{V(3.42f, R(3.42f, -0.490f), 0.840f), V(0.200f, 0.115f, 0.180f), -0.300f, 0.100f, 0.200f,  27, 0.90f, 1, 0, 0.44f, 0, 0, 0.020f, 0},
	{V(1.92f, R(1.92f, -0.450f), 0.740f), V(0.125f, 0.085f, 0.150f),  0.500f, 0.050f, 0.100f,  28, 0.90f, 1, 0, 0.46f, 0, 0, 0.020f, 0},          // 塞在断板底下的一块
	// 滚下来的
	{V(1.98f, R(1.98f, -0.610f), 1.240f), V(0.165f, 0.080f, 0.120f),  0.600f, 0.200f, 0.150f,  31, 0.70f, 2, 0, 0.66f, 0, 0, 0.020f, 0},
	{V(0.66f, R(0.66f, -0.625f), 1.160f), V(0.100f, 0.062f, 0.090f), -0.400f, 0.100f, 0.200f,  32, 0.90f, 1, 0, 0.58f, 0, 0, 0.020f, 0},
	{V(3.10f, R(3.10f, -0.640f), 1.260f), V(0.085f, 0.055f, 0.075f),  0.900f, 0.100f, 0.300f,  33, 0.90f, 1, 0, 0.58f, 0, 0, 0.020f, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), STEPS = 6;
static const v3 ROOT1[] = {V(2.62f, R(2.62f, -0.200f), 0.30f), V(2.40f, R(2.40f, -0.215f), 0.56f), V(2.24f, R(2.24f, -0.330f), 0.74f), V(2.12f, R(2.12f, -0.490f), 0.86f), V(1.86f, R(1.86f, -0.560f), 1.06f), V(1.60f, R(1.60f, -0.600f), 1.22f), V(1.36f, R(1.36f, -0.690f), 1.34f)};
static const v3 ROOT2[] = {V(2.24f, R(2.24f, -0.330f), 0.74f), V(2.30f, R(2.30f, -0.450f), 0.88f), V(2.26f, R(2.26f, -0.590f), 1.04f), V(2.36f, R(2.36f, -0.680f), 1.22f)};
static const v3 ROOT3[] = {V(1.78f, R(1.78f, -0.170f), 0.52f), V(1.80f, R(1.80f, -0.290f), 0.64f), V(1.74f, R(1.74f, -0.420f), 0.66f), V(1.77f, R(1.77f, -0.520f), 0.74f)};
static const strand STRAND[] = {{ROOT1, 7, 0.036f, 0.012f, 10, 1}, {ROOT2, 4, 0.017f, 0.007f, 10, 2}, {ROOT3, 4, 0.013f, 0.006f, 10, 3}};
static const bool STRUNG = (string_up(STRAND, 3), true);
static float dig(v3 p) {
	float y = p.y - (p.x - R0) / (R1 - R0) * RISE;
	return 0.42f * std::exp(-sqr((p.x - 2.04f) / 0.36f) - sqr((y + 0.30f) / 0.17f)) - 0.10f * std::exp(-sqr((p.x - 1.85f) / 0.50f) - sqr((y + 0.62f) / 0.10f));       // 掏出来的土摊在窝底下
}
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { on_cord o = cords(p); *k = 10; return o.d; }
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) {
	float w = hand(p.x);
	return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w);
}
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.15f, 0.55f); }
static float FRESH(v3 p) { return 0.75f * step01(0.12f, 0.03f, std::fabs(p.z - 0.32f)) * step01(0.45f, 0.35f, std::fabs(p.x - 2.08f)) * step01(0.10f, 0.2f, p.y); }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 0.98f, 0.026f, 0.19f, 0.00f, 1}, {1, 2.84f, 0.024f, 0.72f, 0.50f, 2}, {1, 3.36f, 0.016f, 0.87f, 0.66f, 3}, {1, 1.33f, 0.014f, 0.37f, 0.17f, 4}};
static float extra_skin(v3 p, float d, int k) { (void)k; on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) { (void)n; (void)flow; (void)k; on_cord o = cords(p); return o.which < 0 ? Paint{V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 && AT.id < STEPS ? AT.e.y - BLOCK[AT.id].half.y : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.25f - 0.154f * (p.z + 1.1f) - p.y);          // 斜着切掉看不见的底
	}
}
