// 泥路拾壹：往下的泥坡，让水冲出一条沟。车辙里的水往一边找，把靠外那道辙越掏越深，掏成一条弯弯的深沟；沟外头剩一溜薄薄的土埂子，断了两处，看得见沟里湿漉漉的底。人只好贴着里头走。四米下去一米。
// 谁做的：没人管过的路，雨水自己改的道。怎么坏的：还在坏，土埂子又歪出来一坨，快掉了。
// 影子：一条斜斜的软线；沿口一段有一段没有，缺口里一条弯弯的亮线往右下淌，到坡脚摊成一片。
#define TAME
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#define FLOOR_Y -1.60f
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 1.2f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = -1.0f, R0 = 0.30f, R1 = 3.70f;
static const box BOX = {{-0.44f, -1.80f, -1.16f}, {4.04f, 0.14f, 1.72f}};
static const int VAR = 61;
static const float CELL = 0.0062f;
static inline float path_z(float x) { return 0.560f + 0.075f * std::sin(2.6f * x - 1.2f) * step01(0.4f, 1.0f, x) * step01(3.7f, 3.1f, x) + 0.030f * gn(V(x * 3.0f, 0.5f, 0.5f), 6701); }          // 沟在哪儿
static inline float deep_(float x) { return 0.30f * step01(0.55f, 1.75f, x) * step01(3.70f, 2.95f, x) * (1.0f + 0.10f * gn(V(x * 2.6f, 0.5f, 0.5f), 6702)); }
static inline float gully(float x, float z) {
	const float w = 0.115f + 0.085f * step01(0.8f, 2.4f, x), t = (z - path_z(x)) / w + 0.10f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 6703);
	const float steps = 0.040f * (std::floor(x * 2.7f + 0.3f) - x * 2.7f + 0.2f) * step01(1.2f, 1.7f, x);               // 沟底一跌一跌的
	return (deep_(x) - steps * step01(0.9f, 0.4f, std::fabs(t))) * step01(1.40f, 0.55f, std::fabs(t)) + 0.05f * deep_(x) * step01(0.5f, 0.0f, std::fabs(t));
}
static inline float gap_(float x) { return std::fmax(step01(1.52f, 1.66f, x) * step01(2.16f, 2.02f, x), step01(2.74f, 2.88f, x) * step01(3.42f, 3.26f, x)); }          // 土埂子断了的两处
#define MUD_DEEP(x, k) 0.0f
#define MUD_RUT(x) (1.0f - step01(0.7f, 1.2f, x) * step01(3.5f, 3.1f, x) * 0.85f)
#define MUD_MORE(x, z, y) ((y) - gully(x, z) + 0.012f * loose(x) * gn(V((x) * 3.4f, 0.5f, (z) * 3.0f), 6704) - 0.05f * loose(x) * step01(0.05f, -0.75f, z) * -1.0f)
#define MUD_BITE(p, y) (gap_((p).x + 0.05f * gn(V((y) * 6.0f, 0.5f, (p).z * 4.0f), 6705)) * (0.36f + 0.06f * gn(V((p).x * 3.0f, (y) * 3.0f, 0.5f), 6706)) * step01(-0.360f, -0.270f, y) + 0.06f * bell((p).x - 2.45f, 0.30f) * bell((y) + 0.36f, 0.15f) - 0.05f * bell((p).x - 2.46f, 0.20f) * step01(-0.26f, -0.10f, y))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.30f, 0.018f, 0.01f, 0.095f}, {0.62f, -0.020f, -0.02f, 0.155f}, {1.04f, 0.030f, 0.02f, 0.080f}, {1.40f, -0.010f, -0.02f, 0.140f}, {1.62f, 0.000f, 0.00f, 0.060f}, {2.10f, 0.022f, -0.03f, 0.120f}, {2.50f, 0.052f, -0.05f, 0.150f}, {2.80f, 0.000f, 0.00f, 0.060f}, {3.38f, 0.014f, 0.00f, 0.110f}, {3.66f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(1.300f, -0.560f, 0.600f), V(0.120f, 0.070f, 0.080f),  0.500f,  0.060f, -0.280f, 6701, 0.84f, 3, 0, 0.60f, 0, 0, 0.014f, 0},          // 卡在沟里的
	{V(2.300f, -0.900f, 0.640f), V(0.090f, 0.055f, 0.070f), -0.300f,  0.100f, -0.200f, 6702, 0.86f, 2, 0, 0.62f, 0, 0, 0.012f, 0},
	{V(1.860f, -1.010f, 1.250f), V(0.115f, 0.064f, 0.085f),  0.200f,  0.120f, -0.300f, 6703, 0.88f, 2, 0, 0.62f, 0, 0, 0, 0},
	{V(3.080f, -1.420f, 1.300f), V(0.100f, 0.058f, 0.076f), -0.400f,  0.100f, -0.220f, 6704, 0.88f, 2, 0, 0.60f, 0, 0, 0, 0},
	{V(2.120f, -1.130f, 1.380f), V(0.060f, 0.038f, 0.050f),  0.700f,  0.050f, -0.250f, 6705, 0.90f, 1, 0, 0.60f, 0, 0, 0, 0},
	{V(0.900f, -0.520f, 0.920f), V(0.080f, 0.050f, 0.064f),  0.100f,  0.050f, 0.060f,  6706, 0.90f, 2, 0, 0.56f, 0, 0, 0, 0},
	{V(2.960f, -0.840f, -0.420f), V(0.120f, 0.060f, 0.100f), 0.300f,  0.000f, -0.080f, 6707, 0.80f, 3, 0, 0.60f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static const v3 A1[] = {V(1.400f, -0.420f, 0.860f), V(1.600f, -0.500f, 0.980f), V(1.780f, -0.620f, 1.000f), V(1.900f, -0.760f, 1.040f)};
static const v3 A2[] = {V(2.560f, -0.780f, 0.880f), V(2.720f, -0.820f, 0.980f), V(2.900f, -0.940f, 1.000f), V(2.940f, -1.080f, 1.050f), V(3.040f, -1.200f, 1.040f)};
static const strand STRAND[] = {{A1, 4, 0.016f, 0.008f, 10, 6711}, {A2, 5, 0.020f, 0.008f, 10, 6712}};
static const bool STRUNG = (string_up(STRAND, 2, 0.40f), true);
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) {
	const on_cord o = cords(p); *k = 10; float d = o.d;
	if (p.y + 0.294f * (p.x - 0.30f) < -0.32f && p.z > 0.8f) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } }
	return d;
}
#include "way.hpp"
#include "dirt.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { const float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z + 0.22f, 0.24f); }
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
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.42f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
