// 当中搭着跳板的石阶：中间五级底下的土走了，石头一块块掉进坑里；后来的人拆了两扇旧门板，斜着搭在剩下的石阶棱上，横着钉几根木条防滑。本来是三块，靠外那块踩断了，上半截掉在坑里，下半截还让一块石头压着，断茬支在半空。四米升两米。
// 谁做的：石阶是早年的，跳板是等着过路的人临时搭的，一搭搭了好些年。怎么坏的：坑还在往两头掏；木条掉了一根，松了一根。
// 影子：左右各剩三级石阶，当中两条细细的斜线架过去，底下一个透着天的豁口，豁口里乱石头、半截歪着的板子。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define PLUG 0.20f
#define GULLY 0.5f
#define NICKS 120
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.76f}};
static const int VAR = 54;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.42f, -0.14f, 0.99f, 0.150f,  0.004f, 0.010f, -0.010f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.12f, 1.02f, 0.160f, RISE + 0.002f, 0.010f, 0.010f, 0.02f, 0.00f},
	{0.36f, 0.58f, -1.02f, -0.18f, 0.150f, -0.006f, -0.006f, 0.006f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.16f, 0.150f, RISE - 0.004f, 0.008f, -0.006f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const int NS = 11, G0 = 3, G1 = 7;                                   // 掉了的是第几级到第几级
static inline float nose(int i) { return 0.388f + 0.2985f * i + (i == 2 || i == 8 ? 0.0f : 0.026f * (rnd1(i, 7001) - 0.5f)); }
static inline float high(int i) { return 0.1818f * (i + 1) + (i < NS - 1 && i != 2 && i != 8 ? 0.012f * (rnd1(i, 7002) - 0.5f) : 0.0f); }
// 跳板的坐标：s 从第三级的棱量起，顺坡往上；off 离两级棱连成的那条线多高
static const float TX = 0.85405f, TY = 0.52021f;
static constexpr v3 on_way(float s, float off, float z) { return {0.985f + TX * s - TY * off, 0.5454f + TY * s + TX * off, z}; }
static std::vector<block> make() {
	std::vector<block> q; int id = 7000;
	static const float OUT[NS] = {1.02f, 1.09f, 1.00f, 0, 0, 0, 0, 0, 1.06f, 0.99f, 1.04f};
	for (int i = 0; i < NS; i++) {
		if (i >= G0 && i <= G1) continue;
		const float w = i == 2 ? 0.350f : 0.440f + 0.050f * rnd1(i, 7003), h = 0.5f * (0.160f + 0.026f * rnd1(i, 7004)), j = -0.42f + 0.70f * rnd1(i, 7005);          // 一级两块，缝错开
		const float cut_[3] = {-1.03f, j, OUT[i]};
		for (int k = 0; k < 2; k++) {
			const int s = i * 4 + k; const float a = cut_[k] + 0.004f, b = cut_[k + 1] - 0.004f, sag = i == 8 && k == 1 ? 0.035f : 0.0f;                                // 坑边上那块往坑里低着头
			q.push_back({V(nose(i) + 0.5f * w + 0.012f * (rnd1(s, 7006) - 0.5f), high(i) - h - 0.5f * sag, 0.5f * (a + b)), V(0.5f * w, h, 0.5f * (b - a)), 0.030f * (rnd1(s, 7007) - 0.5f), 0.006f * (rnd1(s, 7008) - 0.5f), 0.010f * (rnd1(s, 7009) - 0.5f) + 1.4f * sag, id++, 0.40f + 0.24f * rnd1(s, 7010), 2, 0, 0.86f + 0.24f * rnd1(s, 7011), 0.026f, 0.03f, 0.012f, 0});
		}
	}
	// 两头底下干码的石头
	for (int row = 0; row < 12; row++) {
		const float hr = 0.098f + 0.020f * rnd1(row, 7012), y = 1.700f - 0.206f * row; float x = 0.16f + 0.36f * rnd1(row, 7013);
		for (int k = 0; k < 12; k++) {
			const int h = row * 40 + k; const float w = 0.24f + 0.36f * rnd1(h, 7014), cx = x + 0.5f * w; x += w + 0.010f;
			if (cx > 3.80f || cx < 0.44f || (cx > 1.22f - 0.10f * rnd1(row, 7015) && cx < 2.90f + 0.12f * rnd1(row, 7016))) continue;
			int s = 0; while (s + 1 < NS && nose(s + 1) < x - w + 0.03f) s++; if (s >= G0 && s <= G1) s = cx < 2.0f ? 2 : 8;
			const float top = high(s) - 0.176f, deep = top - y; if (deep < -0.5f * hr || deep > 0.80f) continue;
			const float up = std::fmin(y + hr, top), lo = y - hr; if (up - lo < 0.07f) continue;
			q.push_back({V(cx, 0.5f * (up + lo), 0.780f + 0.07f * (rnd1(h, 7017) - 0.5f) + 0.05f * step01(0.30f, 0.70f, deep)), V(0.5f * w - 0.004f, 0.5f * (up - lo) - 0.003f, 0.185f), 0.05f * (rnd1(h, 7018) - 0.5f), 0.020f * (rnd1(h, 7019) - 0.5f), 0.030f * (rnd1(h, 7020) - 0.5f), id++, 0.58f + 0.30f * rnd1(h, 7021), 1 + (int)(2.4f * rnd1(h, 7022)), 0, 0.62f + 0.26f * rnd1(h, 7023), 0, 0, 0.014f, 0});
		}
	}
	// 掉进坑里的五级，横七竖八；最后几块小的滚到外头
	static const float F[][10] = {
		{1.600f, 0.035f, 0.560f, 0.230f, 0.086f, 0.330f, 0.35f, 0.12f, -0.40f}, {2.020f, 0.060f, 0.140f, 0.300f, 0.080f, 0.230f, -0.25f, -0.10f, 0.26f}, {2.300f, 0.225f, 0.760f, 0.210f, 0.084f, 0.300f, 0.55f, 0.22f, 0.70f},
		{1.760f, 0.090f, -0.520f, 0.270f, 0.080f, 0.250f, 0.12f, 0.08f, -0.16f}, {2.500f, 0.380f, -0.280f, 0.220f, 0.082f, 0.310f, -0.35f, 0.04f, 0.86f}, {1.480f, -0.080f, 1.020f, 0.160f, 0.070f, 0.140f, 0.75f, 0.28f, 0.22f},
		{2.060f, -0.085f, 1.060f, 0.190f, 0.074f, 0.160f, -0.55f, 0.24f, -0.14f}, {2.560f, 0.170f, 1.060f, 0.120f, 0.060f, 0.100f, 0.30f, 0.20f, 0.30f}, {1.850f, -0.440f, 1.340f, 0.130f, 0.070f, 0.100f, -0.40f, 0.14f, -0.20f},
		{1.240f, -0.520f, 1.420f, 0.100f, 0.056f, 0.080f, 0.60f, 0.10f, 0.12f}, {2.280f, -0.360f, 1.240f, 0.080f, 0.048f, 0.066f, 0.20f, 0.18f, 0.24f},
	};
	for (int k = 0; k < 11; k++) q.push_back({V(F[k][0], F[k][1], F[k][2]), V(F[k][3], F[k][4], F[k][5]), F[k][6], F[k][7], F[k][8], id++, 0.58f + 0.26f * rnd1(k, 7031), 2, 0, 0.72f + 0.24f * rnd1(k, 7032), 0, k % 3 == 0 ? 0.05f : 0.0f, 0.012f, 0});
	const v3 w = on_way(-0.150f, 0.114f, 0.690f); q.push_back({w, V(0.110f, 0.054f, 0.100f), 0.20f, 0.04f, 0.50f, id++, 0.72f, 2, 0, 0.92f, 0, 0, 0.012f, 0});              // 压在断板子头上的
	const v3 e = on_way(-0.385f, 0.030f, 0.100f); q.push_back({e, V(0.050f, 0.045f, 0.120f), 0.10f, 0.0f, 0.20f, id++, 0.80f, 2, 0, 0.80f, 0, 0, 0, 0});                      // 顶住板子脚的
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static const float RINGW = 0.016f, RELIEF = 0.0042f;
static const knot KNOT[] = {{0.62f, 88.0f, 0.024f}, {1.70f, 93.0f, 0.020f}, {10.95f, 86.0f, 0.026f}, {12.20f, 95.0f, 0.018f}, {20.40f, 90.0f, 0.022f}, {30.30f, 84.0f, 0.020f}};
static const split SPLIT[] = {{95.0f, 1.55f, 2.75f, 0.0080f, 0.060f, 1}, {82.0f, 0.10f, 0.90f, 0.0050f, 0.030f, 2}, {99.0f, 9.95f, 11.10f, 0.0075f, 0.055f, 3}, {84.0f, 11.70f, 12.60f, 0.0050f, 0.030f, 4}, {92.0f, 20.30f, 21.20f, 0.0090f, 0.060f, 5}, {90.0f, 30.00f, 30.70f, 0.0080f, 0.050f, 6}};
#include "beams.hpp"
#define CLEAT(s, za, zb, turn, sd, tone) {on_way((s) - (turn), 0.0735f, za), on_way((s) + (turn), 0.0735f, zb), 0.024f, 0.0145f, 0.547f, sd, 0.55f, 0.0f, 1, 1, 0.012f, 0.014f, tone, 0.10f}
const beam BEAM[] = {
	{on_way(-0.300f, 0.031f, 0.290f), on_way(2.405f, 0.033f, 0.255f), 0.165f, 0.030f,  0.012f, 91, 0.06f, 0.016f, 0, 1, 0.00f, 0.030f, 1.00f, 0.10f},
	{on_way(-0.235f, 0.030f, -0.120f), on_way(2.330f, 0.029f, -0.075f), 0.178f, 0.028f, -0.022f, 92, 0.10f, 0.024f, 2, 0, 0.030f, 0.00f, 0.88f, 0.14f},
	{on_way(-0.330f, 0.031f, 0.672f), on_way(0.700f, 0.040f, 0.705f), 0.150f, 0.028f, 0.035f, 93, 0.06f, 0.006f, 0, 3, 0.00f, 0.085f, 0.94f, 0.14f},                // 断了的，下半截
	{V(1.780f, -0.055f, 0.900f), V(2.470f, 0.560f, 0.700f), 0.128f, 0.027f, 0.420f, 94, 0.06f, 0.0f, 0, 3, 0.00f, 0.095f, 0.90f, 0.14f},                               // 上半截，掉在坑里斜靠着，断茬朝上
	CLEAT(0.080f, -0.310f, 0.480f, 0.010f, 95, 1.06f), CLEAT(0.440f, -0.270f, 0.455f, -0.014f, 96, 0.92f), CLEAT(1.170f, -0.300f, 0.470f, 0.012f, 97, 1.02f),
	CLEAT(1.545f, -0.060f, 0.560f, 0.135f, 98, 0.96f), CLEAT(1.900f, -0.285f, 0.440f, -0.008f, 99, 1.08f), CLEAT(2.235f, -0.260f, 0.465f, 0.015f, 100, 0.90f),
};
const int NBM = 10;
const slot SLOT[] = {{0, 1, 1.105f, 0.060f, 0.007f, 0.007f, 0.05f}, {1, 1, 1.040f, -0.050f, 0.007f, 0.007f, 0.05f}, {0, 1, 1.880f, -0.070f, 0.007f, 0.007f, 0.05f}, {2, 1, 0.330f, 0.030f, 0.028f, 0.050f, 0.08f}, {1, 1, 2.160f, 0.080f, 0.026f, 0.052f, 0.08f}};          // 掉了的木条留下的钉眼；门板上的旧卯眼
const int NSL = 5;
static const bool SET = pose();
static float dig(v3 p) { const float y = p.y - (p.x - R0) / (R1 - R0) * RISE; return 0.14f * step01(-0.80f, -0.60f, y) + 0.05f; }
// 坑：从前到后都掏通了，后头透着天；底下是土和碎石头
static float pit(v3 p) {
	const float x = p.x + 0.060f * gn(V(p.y * 2.2f, 0.5f, p.z * 1.8f), 7041) + 0.024f * gn(V(p.y * 7.0f, 0.5f, p.z * 6.0f), 7042), y = p.y + 0.055f * gn(V(p.x * 2.0f, 0.5f, p.z * 1.6f), 7043) + 0.022f * gn(V(p.x * 6.0f, 0.5f, p.z * 5.0f), 7044);
	const float left = 1.270f + 0.050f * bell(p.y - 0.18f, 0.20f) * -1.0f + 0.20f * step01(0.20f, -0.12f, p.y), right = 2.860f - 0.30f * step01(1.10f, 0.35f, p.y), floor_ = -0.105f + 0.30f * step01(1.85f, 2.75f, p.x) - 0.30f * step01(0.85f, 1.45f, p.z);
	return std::fmax(std::fmax(left - x, x - right), floor_ - y);
}
static float cut(v3 p) { return pit(p); }
static float extra(v3 p, int* k) { int w; const float d = beams(p, &w); *k = 20 + std::max(w, 0); return d; }
#include "way.hpp"
static float soil_near(v3 p) { const float s = (p.x - 0.985f) * TX + (p.y - 0.5454f) * TY; return p.x > 1.7f && p.y < 0.80f * (p.x - 1.2f) ? 0.04f + 0.5f * std::fmax(p.y, 0.0f) : 0.03f + 0.32f * std::fmin(std::fmax(s + 0.30f, 0.0f), std::fmax(2.40f - s, 0.0f)); }          // 两头挨着石头和土，常年是湿的
static float trodden(v3 p) { return 0.95f * bell(p.z - 0.09f, 0.20f); }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.10f, 0.40f); }
static float FRESH(v3 p) { return 0.35f * step01(0.10f, 0.02f, std::fabs(pit(p))) * step01(-0.2f, 0.3f, gn(p * 3.0f, 7051)); }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float extra_skin(v3 p, float d, int k) { return beam_skin(p, d, k - 20, G.up(p, 0.010f)); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) { return beam_paint(p, n, flow, cave, edge, k - 20); }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < 12 ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : AT.kind >= 20 ? -0.5f : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		const float under = ramp(p.x) - 0.32f - 0.170f * (p.z + 1.1f), deep = step01(1.02f, 1.22f, p.x) * step01(3.06f, 2.86f, p.x);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), mix(under, std::fmin(under, -0.66f), deep) - p.y);
	}
}
