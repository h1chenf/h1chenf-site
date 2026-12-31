// 泥路拾壹：往下的泥坡，让水冲出一条沟。车辙里的水往一边找，把靠外那道辙越掏越深，掏成一条弯弯的深沟；到了坡的下半截，沟一拐，从路边豁出去，把前头的土坎冲出一道槽，坎脚摊了一滩淤泥。人只好贴着里头走。四米下去一米。
// 谁做的：没人管过的路，雨水自己改的道。怎么坏的：还在坏，沟沿还在一坨一坨往里掉；豁口上只剩一条老根横着。
// 影子：一条斜斜的软线，下半截让水啃出一个斜口子，口子里横着一条根；口子底下一道暗槽通到坎脚。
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
// 沟从哪儿走：左右、前后、半宽、多深。末了两个点已经出了路沿
struct bendy { float x, z, w, deep; };
static const bendy WAY[] = {{0.50f, 0.400f, 0.050f, 0.000f}, {0.92f, 0.470f, 0.085f, 0.090f}, {1.36f, 0.590f, 0.110f, 0.185f}, {1.78f, 0.490f, 0.120f, 0.240f}, {2.20f, 0.545f, 0.125f, 0.285f}, {2.56f, 0.740f, 0.135f, 0.320f}, {2.80f, 1.000f, 0.200f, 0.430f}, {2.95f, 1.340f, 0.290f, 0.600f}, {3.05f, 1.720f, 0.350f, 0.780f}};
static inline float gully(float x, float z) {
	const float qx = x + 0.030f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 6701), qz = z + 0.030f * gn(V(x * 5.0f, 1.5f, z * 5.0f), 6702);
	float best = 9.0f, w = 0.1f, deep = 0.0f, along = 0.0f;
	for (int i = 0; i + 1 < (int)(sizeof(WAY) / sizeof(WAY[0])); i++) {
		const bendy& a = WAY[i]; const bendy& b = WAY[i + 1]; const float ux = b.x - a.x, uz = b.z - a.z, t = sat(((qx - a.x) * ux + (qz - a.z) * uz) / (ux * ux + uz * uz));
		const float r = std::sqrt(sqr(qx - a.x - t * ux) + sqr(qz - a.z - t * uz)), ww = mix(a.w, b.w, t);
		if (r / ww < best) { best = r / ww; w = ww; deep = mix(a.deep, b.deep, t); along = i + t; }
	}
	(void)w;
	const float steps = 0.034f * (std::floor(along * 1.6f + 0.3f) - along * 1.6f + 0.2f) * step01(1.6f, 2.2f, along) * step01(6.6f, 5.8f, along);      // 沟底一跌一跌的
	const float wall = step01(1.36f, 0.66f, best);                                                                                                     // 沿口陡，底下平
	return (deep - steps * step01(0.9f, 0.4f, best)) * mix(wall, sat(1.36f - best) / 1.36f, step01(5.6f, 6.8f, along) * 0.55f) + 0.10f * deep * step01(0.55f, 0.0f, best);
}
static inline float chute(float y) { return 2.96f + 0.16f * step01(-0.35f, -1.0f, y); }                    // 前头土坎上那道槽在哪儿，越往下越往右
#define MUD_DEEP(x, k) 0.0f
#define MUD_RUT(x) (1.0f - step01(0.7f, 1.2f, x) * step01(3.5f, 3.1f, x) * 0.85f)
#define MUD_MORE(x, z, y) ((y) - gully(x, z) + 0.012f * loose(x) * gn(V((x) * 3.4f, 0.5f, (z) * 3.0f), 6704) - 0.05f * loose(x) * step01(0.05f, -0.75f, z) * -1.0f)
// 前头那面土坎：斜坡越往右越低，光从后头翻过来正好照在坎脚往外撇的那一溜上，亮成一条带子。中间这一段不让它往外撇，陡着一直下到坎脚，只鼓几个包
static inline float steep(float x) { return step01(0.25f, 0.85f, x) * step01(3.85f, 3.45f, x); }
static inline float bank(v3 p, float y) {
	const float low = step01(-0.55f, -1.55f, y);
	return steep(p.x) * (0.32f * sqr(step01(-0.34f, -0.74f, y)) - low * (0.13f + 0.10f * gn(V(p.x * 1.3f, y * 1.1f, 0.5f), 6731)) - 0.045f * step01(-0.40f, -0.65f, y) * gn(V(p.x * 3.1f, y * 2.6f, 0.5f), 6732));
}
#define MUD_BITE(p, y) (bank(p, y) + 0.150f * bell((p).x - chute(y) + 0.05f * gn(V((y) * 5.0f, 0.5f, 0.5f), 6705), 0.170f) * step01(-0.18f, -0.42f, y) + 0.07f * bell((p).x - 1.52f, 0.26f) * bell((y) + 0.30f, 0.14f))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.30f, 0.018f, 0.01f, 0.095f}, {0.58f, -0.022f, -0.02f, 0.155f}, {1.10f, 0.024f, 0.02f, 0.085f}, {1.34f, 0.050f, 0.05f, 0.060f}, {1.70f, -0.012f, -0.02f, 0.150f}, {2.16f, 0.016f, 0.00f, 0.100f}, {2.46f, -0.016f, -0.03f, 0.130f}, {2.70f, 0.000f, 0.00f, 0.050f}, {3.24f, 0.020f, 0.00f, 0.120f}, {3.62f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x) * std::fmax(step01(-0.62f, -0.30f, (p).y - ramp((p).x)), 0.8f * bell((p).x - 3.05f, 0.20f)))      // 土坎下半截少冲：直上直下的泥面冲多了是一道道竖沟，像淌蜡
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(1.420f, -0.525f, 0.600f), V(0.110f, 0.064f, 0.076f),  0.500f,  0.060f, -0.280f, 6701, 0.84f, 3, 0, 0.60f, 0, 0, 0.014f, 0},          // 卡在沟里的
	{V(2.760f, -1.165f, 0.990f), V(0.092f, 0.056f, 0.070f), -0.300f,  0.300f, -0.200f, 6702, 0.86f, 2, 0, 0.62f, 0, 0, 0.012f, 0},          // 正好卡在豁口上
	{V(3.040f, -1.520f, 1.420f), V(0.125f, 0.066f, 0.090f),  0.300f,  0.120f, -0.100f, 6703, 0.88f, 2, 0, 0.62f, 0, 0, 0, 0},
	{V(3.360f, -1.560f, 1.480f), V(0.080f, 0.046f, 0.062f), -0.400f,  0.100f, -0.120f, 6704, 0.88f, 2, 0, 0.60f, 0, 0, 0, 0},
	{V(2.820f, -1.570f, 1.560f), V(0.058f, 0.036f, 0.046f),  0.700f,  0.050f, 0.050f,  6705, 0.90f, 1, 0, 0.60f, 0, 0, 0, 0},
	{V(0.900f, -0.520f, 0.920f), V(0.080f, 0.050f, 0.064f),  0.100f,  0.050f, 0.060f,  6706, 0.90f, 2, 0, 0.56f, 0, 0, 0, 0},
	{V(1.960f, -0.545f, -0.420f), V(0.120f, 0.060f, 0.100f), 0.300f,  0.000f, -0.080f, 6707, 0.80f, 3, 0, 0.60f, 0, 0, 0, 0},
	{V(1.700f, -1.080f, 1.020f), V(0.095f, 0.060f, 0.070f), -0.200f,  0.050f, 0.100f,  6708, 0.90f, 2, 0, 0.56f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
// 横在豁口上的那条老根，中间断过一回又长上了；左边沿口上还耷拉着一根细的
static const v3 A1[] = {V(2.380f, -0.760f, 0.900f), V(2.540f, -0.830f, 1.050f), V(2.740f, -0.935f, 1.120f), V(2.950f, -1.010f, 1.110f), V(3.160f, -1.010f, 1.080f), V(3.360f, -1.060f, 0.920f)};
static const v3 A2[] = {V(2.760f, -0.945f, 1.115f), V(2.780f, -1.050f, 1.180f), V(2.830f, -1.150f, 1.180f), V(2.820f, -1.260f, 1.210f)};
static const v3 A3[] = {V(1.500f, -0.460f, 0.900f), V(1.580f, -0.520f, 1.030f), V(1.660f, -0.640f, 1.060f), V(1.680f, -0.780f, 1.080f), V(1.750f, -0.880f, 1.060f)};
static const strand STRAND[] = {{A1, 6, 0.026f, 0.014f, 10, 6711}, {A2, 4, 0.010f, 0.005f, 10, 6712}, {A3, 5, 0.013f, 0.006f, 10, 6713}};
static const bool STRUNG = (string_up(STRAND, 3, 0.40f), true);
// 坎脚摊开的淤泥：薄薄一滩，往右下淌，边上一圈一圈干的
static float silt_fan(v3 p) {
	const v3 e = p - V(3.120f, -1.60f, 1.140f); const float r = std::sqrt(sqr(e.x / (e.x > 0 ? 0.62f : 0.40f)) + sqr(e.z / 0.40f)) + 0.13f * gn(V(e.x * 4.0f, 0.5f, e.z * 4.0f), 6721) + 0.05f * gn(V(e.x * 12.0f, 0.5f, e.z * 12.0f), 6722);
	if (r > 1.5f) return 0.2f;
	return (e.y - 0.135f * (1.0f - r) - 0.012f * std::sin(26.0f * r) * step01(0.35f, 0.7f, r)) * 0.8f;
}
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) {
	const on_cord o = cords(p); *k = 10; float d = o.d;
	if (p.y + 0.294f * (p.x - 0.30f) < -0.32f && p.z > 0.8f) { float t = fallen_mud(p); if (p.y < -1.30f) t = std::fmin(t, silt_fan(p)); if (t < d) { d = t; *k = 2; } }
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
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), mix(ramp(p.x), RISE, step01(0.05f, 0.80f, p.x)) - 0.42f - 0.170f * (p.z + 1.1f) - p.y);      // 前头那面一直下到右头那么低
	}
}
