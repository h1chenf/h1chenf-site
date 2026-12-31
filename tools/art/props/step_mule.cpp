// 骡马踩出来的泥坎：坡陡，牲口下坡每回都踩在老地方，几十年下来，自己踩出一道一道横着的泥坎，坎后头是一汪水。没有一块石头是人摆上去的，只有当中一级踩穿了，有人扔了块石板垫着。四米下去两米。
// 谁做的：骡子跟马。怎么坏的：一下雨坎后头的水就满，满了就从坎上最矮的地方漫下去，漫多了就冲出个豁口；靠外头的坎沿一坨一坨往下掉。
// 影子：一溜圆头的锯齿，每个齿后头一小片水光，中间插着一块平的。
#define TAME
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#define FLOOR_Y -2.60f
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 0.9f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = -2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -2.82f, -1.16f}, {4.04f, 0.15f, 1.78f}};
static const int VAR = 66;
static const float CELL = 0.0066f;
// 第 i 道坎的脚从哪儿起：牲口走路心，路心那儿的坎往坡下拱
static const int NT = 9;
static inline float foot_of(int i, float z) {
	const float mid = i == 0 || i == NT - 1 ? 0.35f : 1.0f;
	return 0.455f + 0.3580f * i + 0.120f * (rnd1(i, 7301) - 0.5f) * mid + 0.085f * (bell(z + 0.06f - 0.22f * (rnd1(i, 7302) - 0.5f), 0.46f) - 0.35f) * mid + 0.034f * gn(V(z * 2.6f, i * 3.7f, 0.5f), 7303) + 0.006f * gn(V(z * 7.0f, i * 3.7f, 0.5f), 7304);
}
static inline float level(int i) { return -0.2222f * (i + 1) + (i < NT - 1 ? 0.040f * (rnd1(i, 7305) - 0.5f) : 0.0f); }
static inline float crest(int i, float z) {                                                       // 坎有多高：高高低低，有一处让水漫矮了
	const float zn = 1.10f * (rnd1(i, 7306) - 0.55f); return 0.026f * (0.25f + 1.00f * rnd1(i, 7315)) + 0.012f * gn(V(z * 2.2f, i * 5.1f, 0.5f), 7307) + 0.007f * gn(V(z * 8.0f, i * 5.1f, 0.5f), 7308) - 0.044f * bell(z - zn, 0.075f) - (i == 3 ? 0.045f * bell(z - 0.62f, 0.13f) : 0.0f);
}
static float treads(float x, float z) {
	const float xx = x + 0.014f * gn(V(x * 4.0f, 0.5f, z * 4.0f), 7309);
	int i = -1; while (i < NT - 1 && xx > foot_of(i + 1, z)) i++;
	const float before = i < 0 ? 0.0f : (i == 0 ? 0.012f : level(i - 1) + crest(i - 1, z)); if (i < 0) return 0.012f * step01(0.30f, 0.44f, xx);
	const float a = foot_of(i, z), b = i < NT - 1 ? foot_of(i + 1, z) : 9.0f, u = xx - a, l = b - a;
	float y = i < NT - 1 ? level(i) - 0.030f + (0.030f + crest(i, z)) * std::pow(step01(0.30f * l, 0.80f * l, u), 1.10f) : level(i) - 0.012f * step01(0.35f, 0.10f, u);
	const float face = step01(0.0f, 0.095f + 0.070f * gn(V(z * 3.2f, i * 2.3f, 0.5f), 7310), u);                                // 坎脸：上头圆，下头让蹄子掏进去一点
	return mix(before, y, face);
}
// 坎脸不能是一道一道竖着的褶子：泥是一坨一坨的，横着有蹄子刨过的印。这一手跟着高低变，所以坎脸上下也有进有出
static inline float lumps(v3 p) { return 0.050f * gn(p * V(3.5f, 8.0f, 4.5f), 7341) + 0.030f * gn(p * V(9.0f, 19.0f, 8.0f), 7342) + 0.030f * chips(p * V(1.0f, 1.7f, 0.9f), 0.110f, 7343) + 0.012f * chips(p, 0.045f, 7344); }
#define MUD_RUT(x) (1.0f - step01(0.10f, 0.42f, x) * step01(3.90f, 3.58f, x))
#define MUD_MORE(x, z, y) (mix((y), 0.35f * (y) - 0.022f, step01(0.20f, 0.48f, x) * step01(3.86f, 3.60f, x)) + treads((x) + lumps(p), z) - ramp(x) + 0.010f * loose(x) * gn(V((x) * 6.0f, 0.5f, (z) * 6.0f), 7311) - 0.020f * loose(x) * hooves(x, z))
// 蹄印：一个一个往泥里陷的半圆坑，都在坎后头
static float hooves(float x, float z) {
	float got = 0.0f;
	for (int i = 0; i < NT - 1; i++) for (int k = 0; k < 2; k++) {
		const int h = i * 2 + k; const float cz = (k ? 0.20f : -0.24f) + 0.22f * (rnd1(h, 7312) - 0.5f), cx = foot_of(i, cz) + 0.165f + 0.05f * (rnd1(h, 7313) - 0.5f), u = x - cx, v = (z - cz) * (1.0f + 0.9f * step01(0.0f, -0.07f, u));
		const float r = std::sqrt(sqr(u / 0.078f) + sqr(v / 0.062f)) + 0.12f * gn(V(x * 14.0f, h * 2.0f, z * 14.0f), 7314); got = std::fmax(got, step01(1.10f, 0.62f, r));
	}
	return got;
}
#define MUD_BITE(p, y) (0.075f * bell((p).x - 1.74f, 0.17f) * step01(-0.10f, -0.30f, y) + 0.050f * bell((p).x - 2.94f, 0.30f) * bell((y) + 0.32f, 0.16f))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.42f, 0.010f, 0.00f, 0.120f}, {0.80f, 0.030f, 0.03f, 0.080f}, {1.10f, -0.010f, -0.02f, 0.150f}, {1.56f, 0.058f, 0.05f, 0.060f}, {1.90f, -0.008f, -0.01f, 0.130f}, {2.32f, 0.022f, 0.02f, 0.095f}, {2.62f, -0.012f, -0.03f, 0.145f}, {3.02f, 0.034f, 0.03f, 0.080f}, {3.30f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(2.045f, -1.118f, 0.430f), V(0.172f, 0.046f, 0.500f),  0.075f,  0.030f, -0.035f, 7321, 0.46f, 2, 0, 1.00f, 0.010f, 0, 0.010f, 0},          // 垫在踩穿了那一级上的石板，伸出沿口去
	{V(1.905f, -1.290f, 0.860f), V(0.075f, 0.055f, 0.120f),  0.300f,  0.060f,  0.060f, 7322, 0.82f, 2, 0, 0.62f, 0, 0, 0, 0},                 // 石板底下塞的两块
	{V(2.140f, -1.310f, 0.830f), V(0.060f, 0.050f, 0.090f), -0.200f,  0.050f, -0.080f, 7323, 0.84f, 2, 0, 0.60f, 0, 0, 0, 0},
	{V(1.330f, -1.090f, 0.985f), V(0.130f, 0.075f, 0.080f), -0.150f,  0.050f, -0.100f, 7324, 0.82f, 2, 0, 0.62f, 0, 0, 0.010f, 0},            // 土坎里自己露出来的
	{V(3.090f, -2.250f, 1.020f), V(0.155f, 0.070f, 0.090f),  0.200f,  0.080f,  0.060f, 7325, 0.80f, 2, 0, 0.64f, 0, 0, 0.010f, 0},
	{V(2.560f, -1.880f, 1.000f), V(0.070f, 0.045f, 0.055f),  0.500f,  0.050f,  0.020f, 7326, 0.88f, 2, 0, 0.58f, 0, 0, 0, 0},
	{V(0.830f, -0.720f, 1.000f), V(0.085f, 0.055f, 0.070f), -0.350f,  0.040f,  0.080f, 7327, 0.88f, 2, 0, 0.58f, 0, 0, 0, 0},
	{V(1.690f, -1.720f, 1.220f), V(0.100f, 0.060f, 0.075f),  0.650f,  0.140f, -0.160f, 7328, 0.86f, 2, 0, 0.60f, 0, 0, 0, 0},                 // 掉在坎脚的
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
// 沿口上断了的草根
static const v3 A1[] = {V(1.560f, -0.900f, 0.860f), V(1.610f, -0.930f, 1.010f), V(1.700f, -1.020f, 1.060f), V(1.720f, -1.150f, 1.070f), V(1.790f, -1.260f, 1.050f)};
static const v3 A2[] = {V(2.900f, -1.700f, 0.860f), V(2.960f, -1.740f, 1.020f), V(2.980f, -1.850f, 1.050f), V(3.060f, -1.940f, 1.040f)};
static const strand STRAND[] = {{A1, 5, 0.012f, 0.005f, 10, 7331}, {A2, 4, 0.009f, 0.004f, 10, 7332}};
static const bool STRUNG = (string_up(STRAND, 2, 0.40f), true);
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) {
	const on_cord o = cords(p); *k = 10; float d = o.d;
	if (p.y + 0.606f * (p.x - 0.35f) < -0.32f && p.z > 0.8f) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } }
	return d;
}
#include "way.hpp"
#include "dirt.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { const float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z + 0.02f, 0.42f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float extra_skin(v3 p, float d, int) { const on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { const on_cord o = cords(p); return o.which < 0 ? Paint{V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#include "dirtskin.hpp"
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id == 0 ? AT.e.y - BLOCK[0].half.y : -0.5f) : AT.kind == 10 ? -0.5f : p.y - ramp(p.x) - mud_top(p); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.52f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
