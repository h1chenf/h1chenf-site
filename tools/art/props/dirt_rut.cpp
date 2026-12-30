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
	{V(2.200f, -0.312f, 0.900f), V(0.055f, 0.034f, 0.050f),  0.400f, 0.100f, 0.150f,  311, 0.90f, 1, 0, 0.66f, 0, 0, 0, 0},
	{V(2.265f, -0.325f, 0.730f), V(0.042f, 0.030f, 0.045f), -0.300f, 0.000f, -0.200f, 312, 0.90f, 1, 0, 0.78f, 0, 0, 0, 0},
	{V(2.390f, -0.305f, 0.590f), V(0.060f, 0.036f, 0.045f),  0.900f, 0.100f, 0.080f,  313, 0.90f, 2, 0, 0.60f, 0, 0, 0, 0},
	{V(2.620f, -0.318f, 0.500f), V(0.045f, 0.030f, 0.040f),  0.200f, 0.150f, -0.100f, 314, 0.90f, 1, 0, 0.72f, 0, 0, 0, 0},
	{V(2.850f, -0.308f, 0.520f), V(0.065f, 0.038f, 0.050f), -0.600f, 0.050f, 0.120f,  315, 0.90f, 2, 0, 0.58f, 0, 0, 0, 0},
	{V(3.170f, -0.320f, 0.780f), V(0.040f, 0.028f, 0.040f),  0.500f, 0.000f, 0.200f,  316, 0.90f, 1, 0, 0.70f, 0, 0, 0, 0},
	{V(1.420f, -0.330f, 0.900f), V(0.070f, 0.044f, 0.055f),  0.100f, 0.100f, -0.100f, 317, 0.90f, 2, 0, 0.56f, 0, 0, 0, 0},
	{V(0.820f, -0.345f, 0.925f), V(0.050f, 0.034f, 0.045f), -0.800f, 0.050f, 0.050f,  318, 0.90f, 1, 0, 0.62f, 0, 0, 0, 0},
	{V(3.560f, -0.335f, 0.930f), V(0.046f, 0.030f, 0.040f),  0.300f, 0.100f, 0.150f,  319, 0.90f, 1, 0, 0.64f, 0, 0, 0, 0},
	// 冲下去的
	{V(2.560f, -0.560f, 1.180f), V(0.090f, 0.052f, 0.070f),  0.600f, 0.150f, 0.150f,  321, 0.85f, 2, 0, 0.66f, 0, 0, 0, 0},
	{V(2.980f, -0.610f, 1.330f), V(0.062f, 0.040f, 0.050f), -0.300f, 0.100f, -0.150f, 322, 0.90f, 1, 0, 0.60f, 0, 0, 0, 0},
	{V(2.740f, -0.500f, 0.900f), V(0.050f, 0.032f, 0.042f),  1.200f, 0.100f, 0.100f,  323, 0.90f, 1, 0, 0.72f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
// 根：从左边的土里出来，横过缺口，扎进右边；几条细的往下垂
static const v3 A1[] = {V(1.86f, -0.150f, 0.86f), V(2.14f, -0.130f, 0.90f), V(2.42f, -0.175f, 0.96f), V(2.74f, -0.215f, 0.93f), V(3.02f, -0.180f, 0.89f), V(3.30f, -0.120f, 0.90f), V(3.60f, -0.150f, 0.84f)};
static const v3 A2[] = {V(2.46f, -0.180f, 0.96f), V(2.52f, -0.290f, 1.02f), V(2.48f, -0.410f, 1.08f), V(2.55f, -0.540f, 1.14f), V(2.50f, -0.640f, 1.24f)};
static const v3 A3[] = {V(2.86f, -0.205f, 0.91f), V(2.90f, -0.300f, 0.94f), V(2.86f, -0.390f, 0.93f), V(2.89f, -0.450f, 0.95f)};
static const v3 A4[] = {V(2.30f, -0.135f, 0.70f), V(2.46f, -0.210f, 0.72f), V(2.62f, -0.260f, 0.76f), V(2.80f, -0.350f, 0.80f), V(2.96f, -0.400f, 0.90f)};
static const v3 A5[] = {V(1.02f, -0.120f, 0.95f), V(1.10f, -0.200f, 1.00f), V(1.06f, -0.300f, 1.00f), V(1.12f, -0.380f, 1.03f)};
static const strand STRAND[] = {{A1, 7, 0.030f, 0.021f, 10, 1}, {A2, 5, 0.013f, 0.006f, 10, 2}, {A3, 4, 0.010f, 0.005f, 10, 3}, {A4, 5, 0.014f, 0.007f, 10, 4}, {A5, 4, 0.011f, 0.005f, 10, 5}};
static const bool STRUNG = (string_up(STRAND, 5), true);
#define MUD_DEEP(x, k) ((k) ? 0.030f * bell((x) - 1.70f, 0.75f) - 0.012f * bell((x) - 3.45f, 0.30f) : 0.034f * bell((x) - 2.10f, 1.00f))
static float dig(v3) { return 0.0f; }
// 缺口：从朝镜头那道辙啃开的，上头窄、当中往里掏，底是一道往外淌的斜坡
static float cut(v3 p) {
	if (p.x < 1.9f || p.x > 3.5f || p.z < 0.25f) return 9.0f;
	float r = (len(V((p.x - 2.72f) / 0.50f, 0, (p.z - 1.14f) / 0.62f)) - 1.0f) * 0.52f;
	r += 0.055f * gn(p * V(2.3f, 1.1f, 2.3f), 741) + 0.020f * gn(p * 6.5f, 742) + 0.012f * facets(p, 0.10f, 743) - 0.15f * (p.y + 0.10f) - 0.045f * bell(p.y + 0.24f, 0.09f);
	float lip = 0.070f * step01(-0.15f, -0.07f, p.y) * step01(0.0f, 0.35f, gn(V(p.x * 4.0f, 0, p.z * 4.0f), 744));      // 草根网着的那一层探出来，一块一块的
	return smax(r + lip, -0.470f - 0.33f * (p.z - 0.55f) - 0.05f * gn(p * 4.0f, 745) - p.y, 0.09f);
}
// 塌下来的土块，摔在底下
struct lump { v3 at; float r; };
static const lump CLOD[] = {{{2.330f, -0.560f, 1.200f}, 0.125f}, {{2.800f, -0.600f, 1.190f}, 0.085f}, {{3.080f, -0.560f, 1.090f}, 0.105f}, {{2.640f, -0.650f, 1.420f}, 0.060f}, {{2.180f, -0.650f, 1.410f}, 0.055f}};
static float extra(v3 p, int* k) {
	on_cord o = cords(p); *k = 10; float d = o.d;
	if (p.y < -0.38f && p.x > 1.9f && p.x < 3.4f) for (const lump& c : CLOD) {
		v3 e = p - c.at; float l = len(e * V(1.0f, 1.25f, 1.0f)) - c.r;
		if (l > 0.08f) { d = std::fmin(d, l - 0.02f); continue; }
		l += 0.28f * c.r * facets(e + c.at * 3.0f, c.r * 0.9f, 751) + 0.12f * c.r * gn(p * 16.0f, 752);
		if (l < d) { d = l; *k = 2; }
	}
	return d;
}
#include "way.hpp"
#include "mud.hpp"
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
#include "mudskin.hpp"
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < 3 ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - mud_top(p); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), -0.25f - 0.154f * (p.z + 1.1f) - p.y);
	}
}
