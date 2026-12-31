// 泥路拾：往上的泥坡，没有台阶。雨水顺着两道车辙往下淌，把辙冲成了两条沟，越往下越深；半坡一条老树根横着过路，替上头那半坡土挡着，根上头平平的，根底下一脚坎。四米上去一米。
// 谁做的：车轮、雨水和一棵早没了的树。怎么坏的：每下一场雨，根底下那一坎就再掏进去一点；根从路沿翻下去，半截悬在外头。
// 影子：一条斜斜的软线，当中让一条粗根绊了一下；朝镜头那面，根底下一个黑窝。
#define TAME
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 1.0f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 1.0f, R0 = 0.30f, R1 = 3.70f;
static const box BOX = {{-0.44f, -0.76f, -1.16f}, {4.04f, 1.16f, 1.70f}};
static const int VAR = 60;
static const float CELL = 0.0062f;
static inline float root_x(float z) { return 2.300f + 0.16f * step01(0.0f, -1.0f, z) + 0.05f * gn(V(0.5f, 0.5f, z * 1.6f), 6601); }          // 那条根在路面上从哪儿过
static inline float kick(float x, float z) {                                     // 根上头的土垫高了，底下的掏低了
	const float d = x - root_x(z); return d > 0.0f ? 0.072f * step01(1.05f, 0.10f, d) : -0.108f * step01(-1.15f, -0.06f, d) * step01(0.55f, 1.1f, x);
}
#define MUD_DEEP(x, k) ((k ? 0.055f : 0.040f) * step01(2.2f, 1.7f, x) + 0.016f * step01(2.4f, 2.7f, x))
#define MUD_RUT(x) (1.0f - 0.80f * bell((x) - 2.36f, 0.16f))
#define MUD_MORE(x, z, y) ((y) + kick(x, z) + 0.014f * loose(x) * gn(V((x) * 3.4f, 0.5f, (z) * 3.0f), 6602))
#define MUD_BITE(p, y) (0.170f * bell((p).x - 2.12f, 0.24f) * bell((y) + 0.24f, 0.17f) + 0.05f * bell((p).x - 1.0f, 0.35f) * bell((y) + 0.33f, 0.15f))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.34f, 0.022f, 0.01f, 0.090f}, {0.66f, -0.018f, -0.02f, 0.150f}, {1.06f, 0.066f, 0.05f, 0.070f}, {1.42f, 0.010f, 0.00f, 0.110f}, {1.86f, 0.030f, 0.03f, 0.070f}, {2.40f, -0.024f, -0.04f, 0.170f}, {2.92f, 0.012f, 0.01f, 0.100f}, {3.22f, 0.046f, 0.04f, 0.080f}, {3.56f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(1.180f,  0.125f, 0.140f), V(0.170f, 0.070f, 0.130f),  0.500f,  0.060f, 0.080f,  6601, 0.80f, 3, 0, 0.62f, 0, 0, 0.014f, 0},
	{V(0.700f, -0.560f, 1.240f), V(0.110f, 0.062f, 0.080f),  0.300f,  0.120f, 0.100f,  6602, 0.88f, 2, 0, 0.62f, 0, 0, 0, 0},
	{V(1.960f, -0.150f, 1.260f), V(0.090f, 0.055f, 0.070f), -0.400f,  0.100f, -0.120f, 6603, 0.88f, 2, 0, 0.60f, 0, 0, 0, 0},
	{V(3.060f,  0.480f, 0.900f), V(0.085f, 0.055f, 0.070f),  0.100f,  0.050f, 0.090f,  6604, 0.90f, 2, 0, 0.56f, 0, 0, 0, 0},
	{V(1.560f,  0.020f, 0.960f), V(0.060f, 0.040f, 0.050f),  0.700f,  0.050f, -0.050f, 6605, 0.90f, 1, 0, 0.60f, 0, 0, 0, 0},
	{V(2.140f,  0.120f, 1.200f), V(0.050f, 0.034f, 0.042f),  0.200f,  0.050f, 0.060f,  6606, 0.90f, 1, 0, 0.58f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
// 根：一条粗的横着过路，从沿口翻下去，悬了一段又扎回土里；分出两条细的顺着坡往下爬
static const v3 A0[] = {V(2.560f, 0.560f, -1.180f), V(2.440f, 0.640f, -0.820f), V(2.330f, 0.625f, -0.420f), V(2.285f, 0.610f, 0.020f), V(2.330f, 0.600f, 0.420f), V(2.300f, 0.585f, 0.780f), V(2.250f, 0.520f, 1.060f), V(2.160f, 0.330f, 1.170f), V(2.060f, 0.110f, 1.130f), V(1.990f, -0.080f, 0.980f)};
static const v3 A1[] = {V(2.300f, 0.600f, 0.300f), V(2.120f, 0.500f, 0.360f), V(1.900f, 0.430f, 0.300f), V(1.660f, 0.345f, 0.360f), V(1.440f, 0.240f, 0.320f)};
static const v3 A2[] = {V(2.720f, 0.560f, 0.860f), V(2.860f, 0.500f, 1.030f), V(3.040f, 0.420f, 1.080f), V(3.200f, 0.300f, 1.070f), V(3.300f, 0.140f, 1.100f)};          // 离它一截，另一根细的，贴着土皮往右爬
static const v3 A3[] = {V(2.110f, 0.220f, 1.130f), V(1.920f, 0.130f, 1.180f), V(1.700f, 0.080f, 1.150f), V(1.520f, -0.020f, 1.120f), V(1.440f, -0.160f, 1.140f)};
static const strand STRAND[] = {{A0, 10, 0.066f, 0.034f, 10, 6611}, {A1, 5, 0.026f, 0.010f, 10, 6612}, {A2, 5, 0.018f, 0.008f, 10, 6613}, {A3, 4, 0.014f, 0.008f, 10, 6614}};
static const bool STRUNG = (string_up(STRAND, 4, 0.45f), true);
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) {
	const on_cord o = cords(p); *k = 10; float d = o.d;
	if (p.y - 0.294f * (p.x - 0.30f) < -0.32f && p.z > 0.8f) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } }
	return d;
}
#include "way.hpp"
#include "dirt.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { const float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.05f, 0.24f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float extra_skin(v3 p, float d, int) { const on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { const on_cord o = cords(p); return o.which < 0 ? Paint{V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#include "dirtskin.hpp"
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 || AT.kind == 10 ? -0.5f : p.y - ramp(p.x) - mud_top(p); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.30f - 0.154f * (p.z + 1.1f) - p.y);
	}
}
