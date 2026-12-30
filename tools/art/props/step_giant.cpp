// 三块大方石，四米下去两米：一级高到大腿，不是给人走的。后来的人每一级跟前垫了两块小石头，才上得去下得来。
// 谁做的：旧城墙根的基石，一块一两吨，不知道谁、怎么搬到这儿的。怎么坏的：底下的土走了，当中那块往右一沉，压裂了；有人想把它劈开搬走，沿上打了一排楔眼，劈下来前头一片，剩下的没劈动。
// 影子：三个又大又素的方台子往右下去，台子上搁着几块小得多的石头，大小差五六倍。
#define TAME
#include "core.hpp"
#include "block.hpp"
#define FLOOR_Y -2.60f
#define PLUG 0.10f
static const float LEN = 4.0f, RISE = -2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -2.82f, -1.16f}, {4.04f, 0.15f, 1.74f}};
static const int VAR = 36;
static const float CELL = 0.0066f;
static const slab S[] = {
	{0.02f, 0.40f, -0.12f, 0.99f, 0.155f,  0.003f, 0.010f, -0.010f,  0.00f,  0.04f},
	{3.70f, 3.99f, -0.13f, 1.01f, 0.160f, RISE + 0.003f, -0.010f, 0.010f, 0.03f, 0.00f},
	{0.34f, 0.50f, -1.02f, -0.16f, 0.150f, -0.005f, -0.010f, 0.004f, 0.02f, 0.00f},
	{3.66f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const float D1 = 0.82f, D2 = 1.93f, D3 = 3.00f, T1 = -0.625f, T2 = -1.365f;                      // 三处坎在哪儿，两个台面多高
static const block BLOCK[] = {
	// 三块半大方石：路头底下露出来的半块、头一级、压裂了的那一级、最底下那块
	{V(0.605f, -0.345f, -0.040f), V(0.215f, 0.345f, 1.070f),  0.010f, 0.020f, -0.014f, 3601, 0.34f, 1, 0, 0.98f, 0.010f, 0.03f, 0.007f, 0},
	{V(1.150f, -1.010f, -0.020f), V(0.780f, 0.385f, 1.090f), -0.014f, 0.022f, 0.016f,  3602, 0.36f, 2, 0, 1.04f, 0.016f, 0.02f, 0.013f, 0},
	{V(2.235f, -1.755f, -0.060f), V(0.765f, 0.390f, 1.050f),  0.018f, 0.030f, -0.046f, 3603, 0.38f, 1, 0, 0.92f, 0.018f, 0.045f, 0, 0.30f},
	{V(3.200f, -2.345f, -0.030f), V(0.510f, 0.345f, 1.075f), -0.010f, 0.018f, 0.010f,  3604, 0.34f, 2, 0, 1.00f, 0.014f, 0.03f, 0.010f, 0},
	// 后来垫的踏脚：每一级跟前两块，都是捡来的
	{V(1.105f, -0.522f, 0.060f), V(0.285f, 0.104f, 0.470f),  0.060f, 0.012f, 0.020f, 3611, 0.55f, 2, 0, 0.86f, 0.014f, 0.03f, 0.010f, 0},          // 扁的大片
	{V(0.965f, -0.315f, -0.030f), V(0.150f, 0.106f, 0.400f), -0.050f, 0.010f, -0.020f, 3612, 0.62f, 2, 0, 0.78f, 0.010f, 0.02f, 0, 0},
	{V(2.250f, -1.245f, 0.100f), V(0.310f, 0.130f, 0.440f), -0.090f, 0.014f, -0.030f, 3613, 0.85f, 3, 0, 0.80f, 0.012f, 0.03f, 0.016f, 0},           // 毛石头
	{V(2.085f, -0.990f, 0.020f), V(0.150f, 0.125f, 0.360f),  0.080f, 0.012f, 0.040f,  3614, 0.50f, 1, 0, 0.94f, 0.010f, 0.02f, 0, 0},
	{V(3.300f, -1.895f, 0.050f), V(0.290f, 0.105f, 0.500f),  0.040f, 0.010f, 0.014f,  3615, 0.45f, 1, 0, 0.88f, 0.014f, 0.03f, 0, 0},
	{V(3.150f, -1.685f, -0.050f), V(0.150f, 0.105f, 0.410f), -0.070f, 0.012f, -0.030f, 3616, 0.70f, 2, 0, 0.74f, 0.010f, 0.02f, 0.012f, 0},
	// 劈下来的那一片，立着歪在跟前；底下垫缝的、滚下来的
	{V(2.330f, -2.130f, 1.300f), V(0.400f, 0.210f, 0.066f),  0.100f, -0.360f, -0.240f, 3621, 0.55f, 2, 0, 0.96f, 0, 0, 0.0f, 0},
	{V(1.860f, -1.560f, 0.960f), V(0.105f, 0.066f, 0.110f),  0.300f, 0.050f, -0.100f, 3622, 0.88f, 1, 0, 0.60f, 0, 0, 0.012f, 0},
	{V(0.560f, -0.760f, 0.980f), V(0.190f, 0.075f, 0.130f), -0.200f, 0.080f, -0.120f, 3623, 0.85f, 2, 0, 0.56f, 0, 0, 0.012f, 0},
	{V(1.420f, -1.500f, 1.220f), V(0.120f, 0.074f, 0.096f),  0.600f, 0.120f, -0.180f, 3624, 0.90f, 2, 0, 0.62f, 0, 0, 0.014f, 0},
	{V(3.020f, -2.500f, 1.360f), V(0.090f, 0.058f, 0.074f), -0.500f, 0.120f, -0.150f, 3625, 0.90f, 1, 0, 0.60f, 0, 0, 0, 0},
	{V(3.480f, -2.655f, 1.250f), V(0.150f, 0.080f, 0.110f),  0.200f, 0.080f, -0.080f, 3626, 0.88f, 2, 0, 0.58f, 0, 0, 0.012f, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), BIG = 4, STEPS = 10;
static inline float stair(float x) { return x < D1 ? 0.0f : x < D2 ? T1 : x < D3 ? T2 : RISE; }          // 台面多高
static float dig(v3 p) { const float y = p.y - (p.x - R0) / (R1 - R0) * RISE; return 0.12f * bell(p.x - 1.90f, 0.26f) * bell(y + 0.52f, 0.16f) + 0.10f * bell(p.x - 0.86f, 0.22f) * bell(y + 0.56f, 0.14f); }
static float cut(v3 p) { return p.x > 0.40f && p.x < 3.72f ? std::fmax(stair(p.x) - 0.035f - p.y, std::fmax(0.44f - p.x, p.x - 3.70f)) : 9.0f; }          // 台面往上没有土
static float extra(v3, int* k) { *k = 10; return 9.0f; }
// 楔眼：裂开的那块前沿上一溜半圆的竖槽，隔一拃一个，少一个，深浅不一
static float wedge(v3 p, float d) {
	if (d > 0.09f || d < -0.09f || p.z < 0.80f || p.x < 1.5f || p.x > 3.0f) return d;
	const laid& q = LAID[2]; const v3 e = to_block(p, BLOCK[2], q); const v3 r = BLOCK[2].half; if (e.y < r.y - 0.16f) return d;
	for (int i = 0; i < 6; i++) {
		if (i == 3) continue;
		const float x = -0.60f + 0.155f * i + 0.022f * (rnd1(i, 3631) - 0.5f), w = 0.021f + 0.006f * rnd1(i, 3632), deep = 0.075f + 0.045f * rnd1(i, 3633);
		const float a = std::hypot(e.x - x - 0.10f * (r.y - e.y) * (rnd1(i, 3634) - 0.5f), (e.z - r.z + 0.030f) * 0.55f) - w * mix(0.62f, 1.0f, step01(r.y - deep, r.y, e.y));
		d = smax(d, -std::fmax(a, r.y - deep - e.y), 0.004f);
	}
	return d;
}
#define CARVE(p, d) wedge(p, d)
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.10f, 0.42f); }
static float FRESH(v3 p) { return 0.45f * step01(0.94f, 0.985f, p.z) * step01(0.80f, 0.70f, std::fabs(p.x - 2.20f)) * step01(-1.34f, -1.42f, p.y) * step01(-1.92f, -1.72f, p.y); }          // 劈开的那一面还是新茬
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 0.98f, 0.034f, -0.66f, -1.30f, 1}, {1, 1.62f, 0.024f, -0.66f, -1.20f, 2}, {1, 2.72f, 0.030f, -1.42f, -2.05f, 3}, {1, 3.36f, 0.022f, -2.02f, -2.45f, 4}, {1, 0.52f, 0.018f, -0.02f, -0.42f, 5}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < STEPS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - std::fmin(ramp(p.x), stair(p.x)); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), std::fmin(ramp(p.x), std::fmin(stair(p.x + 0.25f), ramp(p.x) + 0.30f)) - 0.24f - 0.150f * (p.z + 1.1f) - p.y);          // 斜着切掉看不见的底
	}
}
