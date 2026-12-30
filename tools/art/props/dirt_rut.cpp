// 泥路：没铺石板的一截。两道车辙里汪着水，路心一串脚印；朝镜头那道辙的水找着了出路，把路肩啃掉一大口，露出一层一层的土，一条老根横在缺口上。
// 谁做的：走出来、碾出来的，后来有人往车辙里垫了几块扁石头。怎么坏的：下雨天水没处去，自己冲开的。
// 缺口的左壁朝右，逆光里亮一片，别处的土坎都是黑的，远远就认得出来。
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 1.7f
#define NICKS 90
#define SOIL_STONES 0.0f
#define MELT 1
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.20f, -0.050f, -0.02f, 0.150f}, {0.345f, 0.030f, 0.02f, 0.080f}, {0.50f, 0.115f, 0.00f, 0.050f}, {0.75f, 0.070f, 0.02f, 0.090f}, {0.90f, 0.155f, 0.00f, 0.040f}, \
	{1.085f, -0.060f, -0.05f, 0.170f}, {1.245f, 0.045f, 0.04f, 0.090f}, {1.33f, -0.028f, 0.00f, 0.130f}, {1.58f, 0.105f, 0.01f, 0.060f}, {1.77f, 0.015f, 0.02f, 0.120f}, \
	{3.02f, 0.045f, 0.06f, 0.080f}, {3.13f, -0.055f, -0.05f, 0.165f}, {3.315f, 0.145f, 0.00f, 0.050f}, {3.48f, 0.040f, 0.04f, 0.100f}, {3.56f, -0.032f, -0.01f, 0.140f}, {3.705f, 0.085f, 0.01f, 0.075f}, {3.83f, 0.000f, 0.00f, 0.125f}}
#define MUD_POOL {1.05f, -0.160f, 0.72f, 0.400f}
#define MUD_BLACK(p) step01(0.50f, 0.42f, len(((p) - TURF) * V(1.0f, 1.6f, 1.2f)))
#define SPARE(p) (len((p) - TURF) < 0.36f ? 0.12f : step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 0.14f, 1.62f}};
static const int VAR = 6;
static const float CELL = 0.0060f;
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	// 垫在车辙里的扁石头
	{V(1.300f, -0.082f, 0.505f), V(0.120f, 0.034f, 0.078f),  0.250f, 0.050f, -0.050f, 301, 0.50f, 2, 0, 0.80f, 0.004f, 0, 0.008f, 0},
	{V(1.590f, -0.092f, 0.520f), V(0.098f, 0.030f, 0.070f), -0.350f, 0.080f, 0.070f,  302, 0.55f, 1, 0, 0.72f, 0.004f, 0, 0.008f, 0},
	{V(1.830f, -0.100f, 0.495f), V(0.078f, 0.028f, 0.060f),  0.700f, 0.030f, -0.090f, 303, 0.60f, 1, 0, 0.85f, 0, 0, 0, 0},
	// 缺口壁上那道石子层里的大个的
	{V(1.960f, -0.318f, 0.960f), V(0.058f, 0.036f, 0.050f),  0.400f, 0.100f, 0.150f,  311, 0.90f, 1, 0, 0.72f, 0, 0, 0, 0},
	{V(2.110f, -0.322f, 0.760f), V(0.046f, 0.032f, 0.045f), -0.300f, 0.000f, -0.200f, 312, 0.90f, 1, 0, 0.84f, 0, 0, 0, 0},
	{V(2.300f, -0.300f, 0.640f), V(0.062f, 0.038f, 0.048f),  0.900f, 0.100f, 0.080f,  313, 0.90f, 2, 0, 0.66f, 0, 0, 0, 0},
	{V(2.780f, -0.318f, 0.800f), V(0.050f, 0.034f, 0.044f),  0.200f, 0.150f, -0.100f, 314, 0.90f, 1, 0, 0.72f, 0, 0, 0, 0},
	{V(2.860f, -0.330f, 1.010f), V(0.066f, 0.040f, 0.050f), -0.600f, 0.050f, 0.120f,  315, 0.90f, 2, 0, 0.58f, 0, 0, 0, 0},
	{V(3.220f, -0.330f, 0.905f), V(0.046f, 0.030f, 0.040f),  0.500f, 0.000f, 0.200f,  316, 0.90f, 1, 0, 0.66f, 0, 0, 0, 0},
	{V(1.420f, -0.330f, 0.905f), V(0.070f, 0.044f, 0.055f),  0.100f, 0.100f, -0.100f, 317, 0.90f, 2, 0, 0.56f, 0, 0, 0, 0},
	{V(0.420f, -0.345f, 0.915f), V(0.055f, 0.036f, 0.048f), -0.800f, 0.050f, 0.050f,  318, 0.90f, 1, 0, 0.62f, 0, 0, 0, 0},
	{V(3.620f, -0.335f, 0.925f), V(0.050f, 0.032f, 0.042f),  0.300f, 0.100f, 0.150f,  319, 0.90f, 1, 0, 0.64f, 0, 0, 0, 0},
	// 沿口里露着的石子，朝上的一头接得着光
	{V(0.500f, -0.098f, 0.960f), V(0.046f, 0.030f, 0.040f),  0.500f, 0.150f, -0.200f, 331, 0.90f, 1, 0, 0.86f, 0, 0, 0, 0},
	{V(0.960f, -0.150f, 0.905f), V(0.062f, 0.040f, 0.050f), -0.300f, 0.100f, 0.150f,  332, 0.88f, 2, 0, 0.78f, 0, 0, 0, 0},
	{V(1.275f, -0.112f, 1.000f), V(0.036f, 0.025f, 0.032f),  0.900f, 0.200f, 0.100f,  333, 0.90f, 1, 0, 0.92f, 0, 0, 0, 0},
	{V(1.700f, -0.158f, 0.930f), V(0.052f, 0.034f, 0.046f),  0.200f, 0.100f, -0.250f, 334, 0.90f, 2, 0, 0.80f, 0, 0, 0, 0},
	{V(3.065f, -0.110f, 0.950f), V(0.042f, 0.030f, 0.036f), -0.700f, 0.150f, 0.200f,  335, 0.90f, 1, 0, 0.88f, 0, 0, 0, 0},
	{V(3.375f, -0.185f, 0.900f), V(0.070f, 0.044f, 0.056f),  0.350f, 0.050f, -0.150f, 336, 0.86f, 2, 0, 0.76f, 0, 0, 0, 0},
	{V(3.770f, -0.120f, 0.990f), V(0.040f, 0.028f, 0.034f),  0.100f, 0.200f, 0.100f,  337, 0.90f, 1, 0, 0.90f, 0, 0, 0, 0},
	// 冲下去的
	{V(2.300f, -0.590f, 1.240f), V(0.095f, 0.054f, 0.072f),  0.600f, 0.150f, 0.150f,  321, 0.85f, 2, 0, 0.66f, 0, 0, 0, 0},
	{V(2.180f, -0.625f, 1.430f), V(0.062f, 0.040f, 0.050f), -0.300f, 0.100f, -0.150f, 322, 0.90f, 1, 0, 0.60f, 0, 0, 0, 0},
	{V(2.440f, -0.420f, 0.860f), V(0.050f, 0.032f, 0.042f),  1.200f, 0.100f, 0.100f,  323, 0.90f, 1, 0, 0.72f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
// 根：从左边的土里出来，横过缺口，扎进右边；几条细的往下垂
static const v3 A1[] = {V(1.40f, -0.110f, 0.82f), V(1.68f, -0.085f, 0.95f), V(1.90f, -0.150f, 1.04f), V(2.10f, -0.245f, 1.05f), V(2.34f, -0.270f, 1.02f), V(2.55f, -0.215f, 1.03f), V(2.76f, -0.150f, 0.98f), V(2.98f, -0.170f, 0.90f), V(3.20f, -0.150f, 0.84f)};
static const v3 A2[] = {V(2.06f, -0.230f, 1.05f), V(2.13f, -0.310f, 1.10f), V(2.10f, -0.400f, 1.13f), V(2.17f, -0.480f, 1.18f), V(2.15f, -0.560f, 1.24f)};
static const v3 A3[] = {V(2.50f, -0.235f, 1.03f), V(2.56f, -0.320f, 1.06f), V(2.53f, -0.390f, 1.05f), V(2.57f, -0.450f, 1.07f)};
static const v3 A4[] = {V(1.86f, -0.135f, 1.03f), V(2.08f, -0.150f, 0.92f), V(2.30f, -0.125f, 0.78f), V(2.52f, -0.170f, 0.66f), V(2.80f, -0.120f, 0.58f), V(3.02f, -0.140f, 0.50f)};
static const v3 A5[] = {V(1.10f, -0.120f, 0.93f), V(1.17f, -0.200f, 1.01f), V(1.13f, -0.300f, 1.00f), V(1.19f, -0.390f, 1.03f)};
static const v3 A6[] = {V(3.32f, -0.110f, 0.94f), V(3.38f, -0.210f, 1.04f), V(3.34f, -0.310f, 1.05f), V(3.40f, -0.420f, 1.09f)};
// 沿口断开的地方垂着的须根，三五成群
static const v3 H1[] = {V(0.270f, -0.110f, 1.000f), V(0.262f, -0.200f, 1.045f), V(0.286f, -0.285f, 1.040f), V(0.268f, -0.350f, 1.055f)};
static const v3 H2[] = {V(0.320f, -0.120f, 0.990f), V(0.330f, -0.190f, 1.030f), V(0.314f, -0.255f, 1.035f)};
static const v3 H3[] = {V(1.215f, -0.120f, 1.020f), V(1.234f, -0.220f, 1.065f), V(1.222f, -0.310f, 1.060f), V(1.252f, -0.430f, 1.075f)};
static const v3 H4[] = {V(1.158f, -0.130f, 1.030f), V(1.148f, -0.205f, 1.062f), V(1.168f, -0.275f, 1.060f)};
static const v3 H5[] = {V(3.200f, -0.120f, 1.030f), V(3.190f, -0.225f, 1.075f), V(3.216f, -0.325f, 1.070f), V(3.204f, -0.385f, 1.080f)};
static const v3 H6[] = {V(3.268f, -0.130f, 1.020f), V(3.288f, -0.220f, 1.060f), V(3.276f, -0.290f, 1.065f)};
static const v3 H7[] = {V(3.632f, -0.110f, 0.990f), V(3.622f, -0.205f, 1.030f), V(3.648f, -0.295f, 1.030f)};
static const strand STRAND[] = {{A1, 9, 0.027f, 0.015f, 10, 1}, {A2, 5, 0.0120f, 0.0075f, 10, 2}, {A3, 4, 0.0100f, 0.0072f, 10, 3}, {A4, 6, 0.0165f, 0.0085f, 10, 4}, {A5, 4, 0.0115f, 0.0072f, 10, 5}, {A6, 4, 0.0120f, 0.0072f, 10, 6},
	{H1, 4, 0.0098f, 0.0072f, 10, 7}, {H2, 3, 0.0090f, 0.0070f, 10, 8}, {H3, 4, 0.0100f, 0.0072f, 10, 9}, {H4, 3, 0.0088f, 0.0070f, 10, 10}, {H5, 4, 0.0100f, 0.0072f, 10, 11}, {H6, 3, 0.0088f, 0.0070f, 10, 12}, {H7, 3, 0.0092f, 0.0070f, 10, 13}};
static const bool STRUNG = (string_up(STRAND, 13, 0.45f), true);
#define MUD_DEEP(x, k) ((k) ? 0.030f * bell((x) - 1.50f, 0.60f) - 0.012f * bell((x) - 3.55f, 0.30f) : 0.034f * bell((x) - 2.10f, 1.00f))
#define MUD_BITE(p, y) (-0.150f * bell((p).x - 0.80f, 0.36f) * bell((y) + 0.46f, 0.13f))                 // 滑下去的那块草皮底下鼓出来一坨泥托着它
static float dig(v3) { return 0.0f; }
static inline float ply_of(v3 p); static inline float gravel(v3 p);
// 缺口：朝镜头那道辙的水冲出来的。后头一道陡坎，水从坎上跌下来，底下是平的一条沟；左坡缓，朝右敞着，光从坎上头斜着照进来，亮一大片；右壁陡，底下掏空了，是黑的
static float cut(v3 p) {
	if (p.x < 1.2f || p.x > 3.4f || p.z < -0.05f) return 9.0f;
	const float z = p.z + 0.05f * gn(V(p.x * 2.0f, 0.5f, 0.5f), 746), x = p.x - 2.56f - 0.16f * step01(1.15f, 0.25f, z) - 0.05f * gn(V(0.3f, 0, z * 2.4f), 747);
	float head = 0.200f + 0.10f * sqr((x + 0.2f) / 0.6f) - 0.05f * bell(p.y + 0.27f, 0.09f) + 0.030f * facets(p, 0.13f, 755);                           // 坎：上头的草皮探着，底下让跌水淘进去
	float yf = -0.455f - 0.145f * step01(0.25f, 1.30f, z) + 0.030f * gn(p * V(3.0f, 0, 5.0f), 748), wide = 0.050f + 0.06f * step01(0.3f, 1.2f, z);
	float a = (yf - p.y) * 0.95f;
	float l = (-x - wide - (p.y - yf) * (1.62f + 0.25f * gn(V(p.x * 1.4f, 0, 0), 749))) * 0.53f;
	l += 0.050f * gn(p * V(2.6f, 1.6f, 2.6f), 741) + 0.018f * gn(p * 7.0f, 742) + 0.014f * facets(p, 0.11f, 743);
	l += 0.060f * step01(-0.150f, -0.095f, p.y) * (0.6f + 0.8f * gn(V(p.x * 4.0f, 0, p.z * 4.0f), 744)) + 0.020f * gravel(p) + 0.030f * step01(0.385f, 0.420f, ply_of(p));       // 草根网着的一层探出来，石子层、胶泥层硬，各留一道坎
	float r = x - wide - (p.y - yf) * 0.16f - (0.09f + 0.05f * gn(V(0.5f, 0.5f, z * 3.0f), 750)) * bell(p.y + 0.27f, 0.11f);
	r += 0.040f * gn(p * V(2.6f, 1.6f, 2.6f), 751) + 0.018f * facets(p, 0.12f, 752) + 0.030f * step01(-0.150f, -0.100f, p.y);
	return smax(smax(smax(a, l, 0.045f), r, 0.035f), (head - p.z) * 0.9f, 0.05f);
}
// 塌下来的土块，摔在底下；左边路肩上滑下去半拃的一块草皮
struct lump { v3 at; float r; };
static const lump CLOD[] = {{{2.700f, -0.545f, 1.210f}, 0.120f}, {{2.900f, -0.600f, 1.330f}, 0.080f}, {{2.520f, -0.630f, 1.400f}, 0.060f}, {{1.960f, -0.625f, 1.420f}, 0.065f}, {{3.060f, -0.590f, 1.180f}, 0.095f}, {{0.620f, -0.610f, 1.380f}, 0.070f}};
static const v3 TURF = {0.800f, -0.290f, 1.085f};
static float turf(v3 p) {
	v3 g = p - TURF; float far = len(g) - 0.46f;
	if (far > 0.08f) return far;
	v3 e = into(g, 0.12f, 0.26f, 0.15f);
	float x = std::fabs(e.x + 0.05f * gn(V(0.4f, e.y * 5.0f, e.z * 5.0f), 761)) - 0.300f + 0.40f * std::fmax(e.z, 0.0f), z = std::fabs(e.z + 0.03f * gn(V(e.x * 5.0f, e.y * 5.0f, 0.4f), 766)) - 0.165f;
	float y = std::fmax(e.y - 0.085f - 0.020f * gn(e * 5.0f, 762) + 0.25f * std::fmax(std::fabs(e.x) - 0.20f, 0.0f), -e.y - 0.080f - 0.060f * gn(V(e.x * 8.0f, 0.5f, e.z * 8.0f), 763));
	return smax(smax(x, z, 0.045f), y, 0.035f) + 0.012f * facets(e, 0.12f, 764) + 0.010f * gn(e * 15.0f, 765);
}
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) {
	on_cord o = cords(p); *k = 10; float d = o.d;
	if (p.x < 1.4f) { float t = turf(p); if (t < d) { d = t; *k = 2; } }
	if (p.y < -0.36f) for (const lump& c : CLOD) {
		v3 e = p - c.at; float l = len(e * V(1.0f, 1.25f, 1.0f)) - c.r;
		if (l > 0.08f) { d = std::fmin(d, l - 0.02f); continue; }
		l += 0.28f * c.r * facets(e + c.at * 3.0f, c.r * 0.9f, 753) + 0.12f * c.r * gn(p * 16.0f, 754);
		if (l < d) { d = l; *k = 2; }
	}
	if (p.y < -0.32f && p.z > 0.8f) { float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } }
	return d;
}
#include "way.hpp"
#include "dirt.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) {
	float w = hand(p.x);
	return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w);
}
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.05f, 0.22f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float extra_skin(v3 p, float d, int) { on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { on_cord o = cords(p); return o.which < 0 ? Paint{V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#include "dirtskin.hpp"
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < 3 ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - mud_top(p); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), -0.25f - 0.154f * (p.z + 1.1f) - p.y);
	}
}
