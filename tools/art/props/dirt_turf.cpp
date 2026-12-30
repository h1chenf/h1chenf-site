// 泥路玖：草根网着的厚皮从沿口耷拉下来，像几床旧褥子搭在床沿上；皮底下的土让雨水掏走了，是黑的。一条整皮早撕成了四片，一片比一片坠得低，右边那片快掉下去了。
// 谁做的：草自己长的。怎么坏的：底下空了，皮越坠越长，自己把自己撕开。
// 影子：路沿一段高一段低，都是圆的，没有尖角；底边毛毛糙糙的，长一块短一块，垂着一缕一缕的细根。
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 1.1f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f;
static const box BOX = {{-0.44f, -0.76f, -1.16f}, {4.04f, 0.14f, 1.66f}};
static const int VAR = 46;
static const float CELL = 0.0060f;
static inline float span_(float x) { return step01(0.10f, 0.50f, x) * step01(3.90f, 3.50f, x); }
#define MUD_RUT(x) (1.0f - 0.55f * bell((x) - 2.0f, 1.1f))
#define MUD_BITE(p, y) (span_((p).x) * ((0.150f + 0.05f * gn(V((p).x * 1.4f, 0.5f, 0.5f), 4601)) * bell((y) + 0.33f, 0.18f) + 0.150f * step01(-0.30f, -0.16f, y)))         // 原来的沿口退进去，让耷拉的皮当沿口
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.30f, 0.000f, 0.02f, 0.060f}, {3.70f, 0.000f, 0.00f, 0.125f}}
#define MUD_BLACK(p) flap_is(p)
#define SPARE(p) ((p).z > 0.80f && (p).y > -0.46f ? 0.12f : step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static float flap(v3 p);
static inline float flap_is(v3 p) { return step01(0.030f, 0.004f, flap(p)); }
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(3.080f, -0.640f, 1.280f), V(0.085f, 0.050f, 0.066f),  0.400f,  0.100f, 0.120f,  4601, 0.90f, 2, 0, 0.64f, 0, 0, 0, 0},
	{V(1.020f, -0.655f, 1.220f), V(0.060f, 0.040f, 0.050f), -0.300f,  0.100f, -0.100f, 4602, 0.90f, 1, 0, 0.60f, 0, 0, 0, 0},
	{V(1.880f, -0.360f, 0.840f), V(0.075f, 0.048f, 0.060f),  0.200f,  0.050f, 0.080f,  4603, 0.90f, 2, 0, 0.56f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
// 垂着的根：一缕一缕三五根，长短不一；一条粗的从皮底下横过去
static const v3 A1[] = {V(0.62f, -0.150f, 0.92f), V(1.05f, -0.255f, 0.93f), V(1.48f, -0.330f, 0.96f), V(1.96f, -0.300f, 0.98f), V(2.40f, -0.350f, 0.95f), V(2.86f, -0.260f, 0.90f), V(3.22f, -0.180f, 0.86f)};
static const v3 A2[] = {V(1.70f, -0.318f, 0.97f), V(1.78f, -0.410f, 1.02f), V(1.75f, -0.500f, 1.06f), V(1.83f, -0.600f, 1.12f)};
static std::vector<v3> HAIR[48]; static std::vector<strand> ROOTS;
struct lap { float a, b, drop, tip, out, sag; };                          // 从哪儿到哪儿；整片往下坠了多少、右头比左头再低多少；往外探多少；底边再长多少
static const lap LAP[] = {{0.26f, 1.15f, 0.004f, 0.020f, 0.000f, -0.020f}, {1.20f, 2.42f, 0.030f, -0.030f, 0.032f, 0.045f}, {2.50f, 3.08f, 0.090f, 0.050f, 0.075f, 0.030f}, {3.17f, 3.76f, 0.010f, -0.010f, 0.004f, -0.045f}};
static int lap_at(float x) { return x < 1.175f ? 0 : x < 2.46f ? 1 : x < 3.125f ? 2 : 3; }
static float hem(float x) {
	const lap& l = LAP[lap_at(x)]; const float t = (x - 0.5f * (l.a + l.b)) / (0.5f * (l.b - l.a));
	return -0.265f - l.sag - l.drop - 0.080f * gn(V(x * 1.7f, 0.5f, 0.5f), 4611) - 0.060f * gn(V(x * 5.1f, 0.5f, 0.5f), 4612) + 0.085f * sqr(sqr(clampf(t, -1.2f, 1.2f))) + 0.16f * (1.0f - step01(0.16f, 0.55f, x) * step01(3.84f, 3.45f, x));
}
static float out_(float x, float y) {                                    // 皮耷拉到哪儿：上头鼓，往下收，一道一道竖着的软褶子
	const lap& l = LAP[lap_at(x)]; const float u = clampf(-(y + l.drop) / 0.34f, 0.0f, 1.3f);
	return 0.985f + l.out * step01(0.0f, 0.5f, u + 0.25f) + 0.080f * std::sin(2.4f * std::fmin(u, 1.0f)) + u * (0.055f * gn(V(x * 2.1f, 0.5f, 0.5f), 4613) + 0.030f * gn(V(x * 6.2f, y * 1.2f, 0.5f), 4614)) - 0.035f * (1.0f - span_(x));
}
static bool hairs() {
	int c = 0; ROOTS.push_back({A1, 7, 0.0210f, 0.0120f, 10, 1}); ROOTS.push_back({A2, 4, 0.0110f, 0.0075f, 10, 2});
	const float at[] = {0.62f, 0.94f, 1.48f, 1.86f, 2.22f, 2.66f, 2.92f, 3.46f};
	for (int g = 0; g < 8; g++) for (int k = 0; k < 3 + (g & 1); k++) {
		const int s = g * 7 + k; const float x = at[g] + 0.10f * (rnd1(s, 4621) - 0.5f) + 0.035f * (k - 1), y = hem(x) + 0.035f, l = 0.07f + 0.17f * std::pow(rnd1(s, 4622), 1.6f), z = out_(x, y) - 0.012f; std::vector<v3>& q = HAIR[c++];
		q = {V(x, y, z), V(x + 0.012f * (rnd1(s, 4623) - 0.5f), y - 0.4f * l, z - 0.004f), V(x + 0.030f * (rnd1(s, 4624) - 0.5f), y - 0.75f * l, z - 0.012f), V(x + 0.040f * (rnd1(s, 4625) - 0.5f), y - l, z - 0.010f)};
		ROOTS.push_back({q.data(), 4, 0.0100f, 0.0072f, 10, 10 + s});
	}
	string_up(ROOTS.data(), (int)ROOTS.size(), 0.35f); return true;
}
static const bool STRUNG = hairs();
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float flap(v3 p) {
	if (p.z < 0.50f || p.y > 0.06f || p.y < -0.60f || p.x < 0.10f || p.x > 3.90f) return 9.0f;
	const float x = p.x + 0.030f * gn(p * V(4.0f, 9.0f, 4.0f), 4615) + 0.010f * gn(p * 19.0f, 4620); const lap& l = LAP[lap_at(x)];
	const float y = std::fmin(p.y, -0.02f), zc = out_(x, y), th = 0.038f + 0.012f * gn(p * V(3.0f, 3.0f, 3.0f), 4616), down = l.drop + l.tip * ((x - l.a) / (l.b - l.a) - 0.5f);
	const float up = -0.034f - 0.034f * p.z - down * step01(0.66f, 0.80f, p.z) + 0.022f * gn(V(p.x * 2.3f, 0.5f, p.z * 2.3f), 4617) + 0.013f * gn(V(p.x * 7.0f, 0.5f, p.z * 7.0f), 4622) - 0.075f * sqr(sat((p.z - 0.80f) / 0.26f));      // 沿口上头：顺着路面圆过去，后头接着路，不许有缝
	float d = std::fmax((p.z - zc - th) * 0.92f, -(p.z - zc + th + 0.30f * step01(-0.20f - down, -0.07f - down, p.y)) * 0.92f);
	d = smax(d, p.y - up, 0.080f); d = smax(d, hem(x) + 0.045f * gn(V(p.x * 11.0f, 0.5f, p.z * 9.0f), 4618) + 0.012f * gn(p * 34.0f, 4621) - p.y, 0.026f);
	const float open = 0.09f * sqr(step01(-0.07f, -0.34f, p.y));                                   // 两片当中的口子：上头一条细缝，往下越来越敞
	d = smax(d, std::fmax(l.a - x, x - l.b) + open + 0.018f * facets(p, 0.07f, 4619), 0.030f);
	return d + 0.007f * std::fmax(chips(p, 0.045f, 4623), 0.0f);
}
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) {
	on_cord o = cords(p); *k = 10; float d = o.d;
	const float f = flap(p); if (f < d) { d = f; *k = 2; }
	if (p.y < -0.32f && p.z > 0.8f) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } }
	return d;
}
#include "way.hpp"
#include "dirt.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { const float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.05f, 0.24f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float extra_skin(v3 p, float d, int) { on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { on_cord o = cords(p); return o.which < 0 ? Paint{V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#include "dirtskin.hpp"
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 || AT.kind == 10 ? -0.5f : p.y - mud_top(p); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), -0.25f - 0.154f * (p.z + 1.1f) - p.y);
	}
}
