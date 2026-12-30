// 沟那边，路又起头的地方：头一块大石板还搁在岸上，前头小半截悬空；再前头那一块早先滑下去了，脚扎在泥里，头正好卡在它肚子底下，斜着把它顶住。两块石板跟地皮搭出一个「之」字，透着后头的亮。
// 谁做的：修这条路的人。怎么坏的：岸让水从底下掏空了，前头那块先掉，后头这块往前一沉，压在它头上，两块谁也走不了，就这么停住了。
// 跟断头路（slab_end）不是一回事：那边断口朝光，看的是亮的断面和老根；这边断口背光，看的是影子和透亮的窟窿。
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#define FREE_LEFT
#define PLUG 0.045f
#define SPARE(p) step01(LEN - 0.05f, LEN - 0.45f, (p).x)
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f;
static const box BOX = {{-0.26f, -0.78f, -1.16f}, {4.04f, 0.16f, 1.62f}};
static const int VAR = 8;
static const float CELL = 0.0060f;
static const slab S[] = {
	{1.660f, 2.220f, -0.10f, 0.94f, 0.150f, -0.008f,  0.016f,  0.012f,  0.04f, -0.03f},
	{2.270f, 3.060f, -0.05f, 1.03f, 0.185f,  0.005f, -0.010f, -0.006f, -0.02f,  0.05f},
	{3.110f, 3.560f, -0.12f, 0.88f, 0.140f, -0.016f,  0.022f, -0.012f,  0.06f,  0.00f},
	{3.610f, 3.990f, -0.12f, 1.01f, 0.155f,  0.000f,  0.010f,  0.006f,  0.00f,  0.00f},
	{1.640f, 2.420f, -1.03f, -0.16f, 0.150f, 0.004f, -0.012f, -0.004f, -0.03f,  0.04f},
	{2.470f, 2.930f, -0.95f, -0.11f, 0.150f, -0.012f, 0.014f,  0.010f,  0.05f, -0.02f},
	{2.980f, 3.510f, -1.01f, -0.18f, 0.150f, -0.004f, -0.006f, -0.008f, 0.02f,  0.03f},
	{3.560f, 4.320f, -1.00f, -0.18f, 0.150f, -0.006f, 0.006f, -0.004f,  0.00f,  0.03f},
};
static const int N = 8, FRONT = 4;
static const block BLOCK[] = {
	{V(0.845f, -0.113f, 0.040f), V(0.770f, 0.104f, 0.990f), -0.020f, 0.030f, 0.042f, 501, 0.38f, 3, 0, 1.00f, 0.014f, 0.10f, 0.026f, -0.30f},          // 还搁着的那块，前头悬空，当中压裂了
	{V(0.420f, -0.478f, 0.200f), V(0.475f, 0.080f, 0.560f), -0.090f, 0.050f, 0.430f, 502, 0.34f, 2, 0, 0.92f, 0.010f, 0.10f, 0.028f, 0},               // 滑下去、斜着顶住的那块
	// 岸里垫着的：头一块是从岸里伸出来的长石，托着大石板；往右的都半埋在土里
	{V(1.600f, -0.300f, 0.520f), V(0.340f, 0.082f, 0.320f),  0.120f, 0.030f, -0.040f, 511, 0.80f, 2, 0, 0.56f, 0, 0.05f, 0.024f, 0},
	{V(1.980f, -0.475f, 0.700f), V(0.200f, 0.085f, 0.190f), -0.350f, 0.080f, 0.160f,  512, 0.95f, 2, 0, 0.48f, 0, 0, 0.020f, 0},
	{V(2.420f, -0.305f, 0.620f), V(0.150f, 0.080f, 0.190f),  0.450f, 0.040f, -0.220f, 513, 1.00f, 2, 0, 0.54f, 0, 0, 0, 0},
	{V(2.900f, -0.400f, 0.660f), V(0.310f, 0.135f, 0.220f), -0.120f, 0.060f, 0.070f,  514, 0.90f, 3, 0, 0.44f, 0, 0, 0.026f, 0},
	{V(2.520f, -0.575f, 0.930f), V(0.130f, 0.062f, 0.120f),  0.600f, 0.140f, 0.140f,  515, 0.95f, 1, 0, 0.52f, 0, 0, 0, 0},
	{V(3.420f, -0.300f, 0.640f), V(0.110f, 0.070f, 0.150f),  0.700f, 0.000f, 0.240f,  516, 0.95f, 1, 0, 0.46f, 0, 0, 0, 0},
	// 从窟窿里滚出来的
	{V(0.980f, -0.590f, 0.980f), V(0.130f, 0.075f, 0.100f),  0.600f, 0.150f, -0.200f, 521, 0.86f, 2, 0, 0.66f, 0, 0, 0, 0},
	{V(1.180f, -0.625f, 1.200f), V(0.075f, 0.048f, 0.062f), -0.400f, 0.100f, 0.120f,  522, 0.90f, 1, 0, 0.58f, 0, 0, 0, 0},
	{V(0.300f, -0.640f, 0.980f), V(0.090f, 0.052f, 0.074f),  0.200f, 0.100f, 0.300f,  523, 0.88f, 1, 0, 0.62f, 0, 0, 0, 0},
	{V(2.020f, -0.615f, 1.270f), V(0.100f, 0.058f, 0.080f), -0.900f, 0.120f, 0.100f,  524, 0.88f, 1, 0, 0.56f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
// 根：岸里出来的，一条顺着斜石板的头搭过去，钩住了它；几条细的在窟窿口垂着
static const v3 A1[] = {V(2.16f, -0.330f, 0.52f), V(2.05f, -0.300f, 0.74f), V(1.88f, -0.255f, 0.88f), V(1.62f, -0.285f, 0.93f), V(1.36f, -0.262f, 0.92f), V(1.08f, -0.305f, 0.88f), V(0.84f, -0.292f, 0.82f), V(0.66f, -0.350f, 0.80f), V(0.53f, -0.420f, 0.79f), V(0.46f, -0.520f, 0.80f), V(0.48f, -0.600f, 0.83f)};
static const v3 A2[] = {V(1.36f, -0.250f, 0.60f), V(1.27f, -0.330f, 0.72f), V(1.30f, -0.430f, 0.78f), V(1.24f, -0.530f, 0.84f)};
static const v3 A3[] = {V(1.22f, -0.280f, 0.90f), V(1.14f, -0.360f, 0.95f), V(1.17f, -0.450f, 0.97f), V(1.12f, -0.545f, 1.00f)};
static const v3 A4[] = {V(1.50f, -0.275f, 0.92f), V(1.42f, -0.400f, 0.94f), V(1.45f, -0.500f, 0.98f), V(1.40f, -0.590f, 1.04f)};
static const strand STRAND[] = {{A1, 11, 0.030f, 0.0100f, 10, 1}, {A2, 4, 0.0130f, 0.0080f, 10, 2}, {A3, 4, 0.0110f, 0.0075f, 10, 3}, {A4, 4, 0.0125f, 0.0078f, 10, 4}};
static const bool STRUNG = (string_up(STRAND, 4, 0.32f), true);
static float dig(v3 p) { return 0.08f * std::exp(-sqr((p.x - 2.20f) / 0.28f) - sqr((p.y + 0.46f) / 0.11f)); }
// 岸：让水从底下掏进去，前后是通的，从这头看得见那头
static float cut(v3 p) {
	float x = 1.27f + 0.09f * gn(V(0.4f, p.y * 3.1f, p.z * 1.7f), 571) + 0.035f * gn(V(0.4f, p.y * 9.0f, p.z * 7.0f), 572) + 0.17f * bell(p.y + 0.40f, 0.120f) - 0.62f * sqr(step01(-0.50f, -0.69f, p.y)) + 0.06f * step01(0.2f, -0.6f, p.z);
	x += 0.022f * facets(p, 0.12f, 573);
	return (p.x - x) * 0.72f;
}
static float extra(v3 p, int* k) { on_cord o = cords(p); *k = 10; return o.d; }
// 悬空那块的肚子底下掉过几片：压在下头那块石板上的地方先酥了，一片一片剥下来，底边就不是一条直线
struct flake { v3 c, r; };
static const flake FLAKE[] = {{V(0.670f, -0.285f, 1.050f), V(0.300f, 0.118f, 0.520f)}, {V(1.170f, -0.262f, 1.060f), V(0.150f, 0.074f, 0.260f)}, {V(0.040f, -0.262f, 1.000f), V(0.200f, 0.120f, 0.460f)}, {V(0.360f, -0.236f, 1.070f), V(0.090f, 0.050f, 0.150f)}};
static float spall(v3 p, float d) {
	if (d > 0.03f || p.x > 1.45f || p.y > -0.08f || p.y < -0.26f || p.z < 0.45f || p.y > -0.150f + 0.10f * p.x + 0.05f) return d;
	const float rag = 0.020f * facets(p, 0.085f, 581) + 0.007f * facets(p, 0.030f, 582) + 0.010f * gn(p * 9.0f, 583);
	for (const flake& f : FLAKE) { const v3 e = p - f.c; const float l = (len(V(e.x / f.r.x, e.y / f.r.y, e.z / f.r.z)) - 1.0f) * f.r.y + rag; d = smax(d, -l, 0.005f); }
	return d;
}
#define CARVE(p, d) spall(p, d)
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }                           // 左头是断的，不能拿它去接右头；右头雨不冲，跟下一截原样对得上
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.15f, 0.55f) * step01(0.10f, 0.60f, p.x); }
static float FRESH(v3 p) { return 0.50f * step01(0.20f, 0.10f, p.x) * step01(-0.24f, -0.16f, p.y); }
#define FOOT(p) ((p).y + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 0.55f, 0.026f, 0.01f, -0.18f, 1}, {1, 2.74f, 0.022f, 0.0f, -0.17f, 2}, {1, 1.63f, 0.014f, 0.0f, -0.14f, 3}};
static float extra_skin(v3 p, float d, int) { on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { on_cord o = cords(p); return o.which < 0 ? Paint{V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < 1 ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y; }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), p.x > 1.9f ? -0.25f - 0.154f * (p.z + 1.1f) - p.y : -0.70f - p.y);
	}
}
