// 泥路陆：坎老往下塌，早年有人在坎脚钉过一排矮木桩，拿细枝条编了两尺来宽一道拦泥的。如今泥从上头漫过来，埋了大半，露在外头的不到四十公分高，断的比好的多。
// 谁做的：修路的人，枝条是现砍的。怎么坏的：泥一年一年往前拱，桩子一根根顶歪、顶断，枝条绷断了往外支棱，新塌下来的土又从上头盖过去。
// 影子：一道往外淌的软泥坎，当中鼓着一大摊；泥里东一根西一根戳出几截歪桩子、断枝条，只有左边还剩一小片连着的。
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#define ROUND
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 1.2f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f;
static const box BOX = {{-0.44f, -0.76f, -1.16f}, {4.04f, 0.12f, 1.96f}};
static const int VAR = 43;
static const float CELL = 0.0056f;
static inline float fence(float x) { return step01(0.24f, 0.50f, x) * step01(3.80f, 3.50f, x); }
// 泥拱出来多少：坎脚一溜斜着的软泥，再加三摊从桩子上头漫过去的（当中那一摊最大）
static inline float ooze(v3 p) {
	const float x = p.x + 0.06f * gn(p * 3.0f, 4301), t = step01(-0.24f, -0.64f, p.y + 0.03f * gn(V(p.x * 3.1f, 0.5f, 0.5f), 4302));
	return 0.20f * t * t + (0.13f * bell(x - 1.16f, 0.17f) + 0.30f * bell(x - 2.22f, 0.44f) + 0.15f * bell(x - 3.22f, 0.20f)) * std::pow(step01(-0.20f, -0.60f, p.y), 1.3f) + 0.03f * gn(p * V(5.0f, 9.0f, 5.0f), 4303) * t;
}
#define MUD_RUT(x) 1.0f
#define MUD_DEEP(x, k) ((k) ? 0.026f * bell((x) - 2.20f, 0.55f) : 0.0f)
#define MUD_BITE(p, y) (-fence((p).x) * ooze(V((p).x, y, (p).z)))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.26f, -0.026f, -0.02f, 0.150f}, {0.72f, 0.024f, 0.03f, 0.070f}, {1.02f, 0.075f, 0.06f, 0.045f}, {1.34f, -0.022f, -0.01f, 0.130f}, {1.80f, 0.066f, 0.07f, 0.050f}, {2.24f, 0.092f, 0.09f, 0.045f}, {2.70f, -0.018f, 0.00f, 0.110f}, {3.10f, 0.060f, 0.05f, 0.060f}, {3.40f, 0.012f, 0.00f, 0.110f}, {3.80f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(2.560f, -0.600f, 1.600f), V(0.090f, 0.056f, 0.070f),  0.400f,  0.150f, 0.150f,  4301, 0.88f, 2, 0, 0.68f, 0, 0, 0, 0},             // 跟着泥一块儿下来的
	{V(1.940f, -0.480f, 1.330f), V(0.066f, 0.042f, 0.055f),  0.700f,  0.250f, 0.100f,  4303, 0.90f, 2, 0, 0.66f, 0, 0, 0, 0},
	{V(3.460f, -0.655f, 1.480f), V(0.056f, 0.036f, 0.046f), -0.300f,  0.100f, -0.120f, 4302, 0.90f, 1, 0, 0.72f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static const float RINGW = 0.013f, RELIEF = 0.0035f;
static const knot KNOT[] = {{0.52f, 40.0f, 0.016f}, {20.40f, 200.0f, 0.018f}, {40.62f, 100.0f, 0.015f}, {60.35f, 300.0f, 0.018f}, {90.50f, 60.0f, 0.017f}};
static const split SPLIT[] = {{100.0f, 0.55f, 1.02f, 0.0060f, 0.020f, 1}, {70.0f, 30.60f, 31.02f, 0.0050f, 0.020f, 2}, {130.0f, 50.50f, 50.98f, 0.0060f, 0.022f, 3}, {90.0f, 70.45f, 70.95f, 0.0060f, 0.020f, 4}, {110.0f, 100.50f, 101.0f, 0.0060f, 0.020f, 5}};
#include "beams.hpp"
// 桩子：没有两根一样直，疏的疏、密的密；顶上都不到路面一半高
const beam BEAM[] = {
	{V(0.560f, -0.96f, 1.205f), V(0.520f, -0.345f, 1.165f), 0.034f, 0.031f, 0.3f, 71, 0.95f, 0.0f, 0, 1, 0.0f, 0.034f, 0.95f, 0.16f},
	{V(0.850f, -0.96f, 1.215f), V(0.915f, -0.420f, 1.260f), 0.030f, 0.029f, 1.1f, 72, 0.95f, 0.0f, 0, 2, 0.0f, 0.030f, 0.88f, 0.24f},
	{V(1.330f, -0.96f, 1.230f), V(1.275f, -0.300f, 1.330f), 0.037f, 0.033f, 0.7f, 73, 0.95f, 0.0f, 0, 1, 0.0f, 0.036f, 1.04f, 0.14f},
	{V(1.640f, -0.96f, 1.250f), V(1.720f, -0.480f, 1.370f), 0.031f, 0.031f, 0.0f, 74, 0.95f, 0.0f, 0, 3, 0.0f, 0.045f, 1.00f, 0.22f},             // 断了的
	{V(2.420f, -0.90f, 1.330f), V(2.780f, -0.415f, 1.640f), 0.034f, 0.031f, 1.6f, 75, 0.95f, 0.0f, 0, 1, 0.0f, 0.034f, 0.96f, 0.18f},             // 顶得倒出来的
	{V(2.980f, -0.96f, 1.250f), V(2.985f, -0.530f, 1.300f), 0.036f, 0.035f, 0.5f, 76, 0.95f, 0.0f, 0, 3, 0.0f, 0.050f, 0.92f, 0.26f},
	{V(3.480f, -0.96f, 1.200f), V(3.410f, -0.365f, 1.200f), 0.033f, 0.032f, 0.9f, 77, 0.95f, 0.0f, 0, 1, 0.0f, 0.036f, 1.02f, 0.12f},
};
const int NBM = 7;
const slot SLOT[] = {{-1, 0, 0, 0, 0, 0, 0}};
const int NSL = 1;
static const bool SET = pose();
// 枝条：只有左边那三根桩当中还连着几层，都往下坠；别处剩的是从泥里支棱出来的断头
static std::vector<v3> PT[40]; static std::vector<strand> WITHE;
static v3 stake(int i, float y) { const beam& b = BEAM[i]; const float t = (y - b.a.y) / (b.b.y - b.a.y); return b.a + (b.b - b.a) * clampf(t, 0.0f, 1.10f); }
static bool weave() {
	int c = 0;
	for (int j = 0; j < 8; j++) {
		if (j == 5) continue;                                                                                                     // 有一层整根没了
		const float y0 = -0.640f + 0.0345f * j; const bool flip = j & 1; const int last = j < 2 || j == 3 ? 3 : (j == 6 ? 1 : 2);
		std::vector<v3>& q = PT[c];
		for (int i = -1; i <= last; i++) {
			const int k = std::max(i, 0); const float y = y0 + 0.016f * (rnd1(j * 31 + i + 9, 4312) - 0.5f) - 0.018f * std::max(i - 1, 0); v3 s = stake(k, y);
			if (i < 0) { s.x -= 0.15f + 0.09f * rnd1(j, 4314); s.z -= 0.060f; }                                                          // 左头插进土里
			const float side = (((i + j) & 1) ? 1.0f : -1.0f) * (0.033f + 0.012f * rnd1(j * 17 + i + 5, 4315));
			q.push_back(V(s.x, y, s.z + (i < 0 ? 0.0f : side)));
			if (i >= 0 && i < last) { const v3 n = stake(k + 1, y); q.push_back(V(0.5f * (s.x + n.x) + 0.05f * (rnd1(j * 13 + i, 4316) - 0.5f), y - 0.010f - 0.030f * rnd1(j * 7 + i, 4317), 0.5f * (s.z + n.z) + 0.02f * (rnd1(j * 5 + i, 4324) - 0.5f))); }
		}
		const v3 e = q.back(); const float a = 0.25f + 0.50f * rnd1(j, 4318), up = -0.25f + 0.75f * rnd1(j, 4319), l = 0.13f + 0.21f * rnd1(j, 4320);            // 绷断的头：往外翘、往下耷拉
		q.push_back(e + V(0.45f * l, 0.35f * up * l, a * l)); q.push_back(e + V(0.90f * l, up * l, 1.8f * a * l)); q.push_back(e + V(1.10f * l, (up * 1.5f - 0.15f) * l, 2.6f * a * l));
		const float r = 0.0125f + 0.0055f * rnd1(j, 4321);
		if (flip) std::reverse(q.begin(), q.end());
		WITHE.push_back({q.data(), (int)q.size(), r, r * (flip ? 1.05f : 0.62f), 11, j + 1}); c++;
	}
	auto loose_ = [&](std::initializer_list<v3> l, float r0, float r1, int s) { PT[c] = l; WITHE.push_back({PT[c].data(), (int)PT[c].size(), r0, r1, 11, s}); c++; };
	loose_({V(1.780f, -0.560f, 1.330f), V(1.900f, -0.440f, 1.480f), V(2.010f, -0.375f, 1.600f), V(2.090f, -0.360f, 1.680f)}, 0.0165f, 0.0080f, 21);             // 从大泥摊里戳出来的
	loose_({V(2.060f, -0.660f, 1.560f), V(2.330f, -0.585f, 1.690f), V(2.600f, -0.565f, 1.740f), V(2.900f, -0.625f, 1.690f), V(3.080f, -0.675f, 1.620f)}, 0.0180f, 0.0090f, 22);     // 压弯在倒桩子底下的
	loose_({V(2.680f, -0.560f, 1.400f), V(2.840f, -0.500f, 1.440f), V(3.000f, -0.490f, 1.350f), V(3.200f, -0.475f, 1.300f), V(3.430f, -0.470f, 1.165f), V(3.640f, -0.500f, 1.060f)}, 0.0095f, 0.0170f, 23);
	loose_({V(3.060f, -0.600f, 1.350f), V(3.260f, -0.555f, 1.350f), V(3.450f, -0.560f, 1.245f), V(3.660f, -0.580f, 1.100f)}, 0.0100f, 0.0160f, 24);
	loose_({V(1.420f, -0.670f, 1.560f), V(1.640f, -0.645f, 1.640f), V(1.860f, -0.665f, 1.700f)}, 0.0130f, 0.0080f, 25);
	loose_({V(3.300f, -0.400f, 1.140f), V(3.420f, -0.395f, 1.245f), V(3.540f, -0.360f, 1.290f), V(3.650f, -0.300f, 1.310f)}, 0.0150f, 0.0085f, 26);
	string_up(WITHE.data(), (int)WITHE.size(), 0.09f);
	return true;
}
static const bool WOVEN = weave();
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) {
	int w; float d = beams(p, &w); *k = 20 + std::max(w, 0);
	if (p.z > 0.90f) { const on_cord o = cords(p); if (o.d < d) { d = o.d; *k = 10; } }
	if (p.y < -0.32f && p.z > 0.8f) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } }
	return d;
}
#include "way.hpp"
#include "dirt.hpp"
static float soil_near(v3 p) { return earth(p); }
static float trodden(v3) { return 0.0f; }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { const float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.05f, 0.24f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float extra_skin(v3 p, float d, int k) { if (k >= 20) return beam_skin(p, d, k - 20, G.up(p, 0.010f)); const on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) {
	if (k >= 20) return beam_paint(p, n, flow, cave, edge, k - 20);
	const on_cord o = cords(p); if (o.which < 0) return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f};
	Paint c = bark_paint(p, o, cave, edge); const float s = CORDS[o.which].seed;                              // 皮剥了的、没剥的，新的、旧的
	c.alb = c.alb * (0.60f + 0.85f * rnd1((int)s, 4331)) * (1.0f + 0.35f * step01(0.0f, 0.35f, gn(V(o.along * 2.2f, s * 1.7f, 0.5f), 4332))); c.rough = 0.80f; c.damp = 0.55f; return c;
}
#include "dirtskin.hpp"
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 || AT.kind == 10 || AT.kind >= 20 ? -0.5f : p.y - mud_top(p); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), -0.25f - 0.154f * (p.z + 1.1f) - p.y);
	}
}
