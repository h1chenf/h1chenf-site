// 陡石阶：不是铺的，是就着一道山石一錾一錾凿出来的，四米升两米，十二级。朝镜头那一整面还是山石本来的样子，让雨冲出一道道沟。
// 谁做的：头一个上山的人，没料可搬，就着石头凿。怎么坏的：石头里有一道斜的节理，雨水年年往里灌，外头一大块带着三级台阶崩下去，翻在下头。
// 低处有一级踩烂了，后来的人补了一块板，底下拿碎石塞着。
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.74f}};
static const int VAR = 3;
static const float CELL = 0.0068f;
static const slab S[] = {
	{0.02f, 0.46f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.58f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.03f, 0.00f},
	{0.36f, 0.60f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.56f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
// 十二级：立面在哪儿、踏面多高。有宽有窄，有高有矮，凿的时候没拿尺子
static const int NS = 12;
static const float SX[NS] = {0.415f, 0.672f, 0.960f, 1.205f, 1.492f, 1.735f, 2.020f, 2.262f, 2.548f, 2.800f, 3.085f, 3.330f};
static const float SY[NS] = {0.158f, 0.338f, 0.492f, 0.672f, 0.828f, 1.008f, 1.160f, 1.342f, 1.492f, 1.672f, 1.828f, 2.000f};
static inline float line(float x) { return clampf((x - 0.30f) * 0.625f, -0.15f, 2.0f); }
static const block BLOCK[] = {
	{V(0.830f, 0.292f, 0.300f), V(0.172f, 0.050f, 0.690f), 0.035f, 0.020f, -0.030f, 41, 0.30f, 1, 0, 1.00f, 0.006f, 0.10f, 0.012f, 0.30f},     // 补上去的板
	{V(0.700f, 0.225f, 0.840f), V(0.055f, 0.028f, 0.060f), 0.500f, 0.050f, 0.100f,  42, 0.80f, 1, 0, 0.60f, 0, 0, 0, 0},                       // 板底下塞的两块
	{V(0.915f, 0.222f, 0.900f), V(0.045f, 0.026f, 0.050f), -0.400f, 0.0f, -0.120f,  43, 0.80f, 1, 0, 0.55f, 0, 0, 0, 0},
	// 崩下来的碎块
	{V(1.960f, 0.500f, 1.330f), V(0.150f, 0.085f, 0.110f), 0.500f, 0.250f, 0.300f,  44, 0.75f, 2, 0, 0.85f, 0, 0, 0, 0},
	{V(0.560f, -0.450f, 1.360f), V(0.120f, 0.075f, 0.095f), -0.600f, 0.150f, 0.250f, 45, 0.80f, 2, 0, 0.70f, 0, 0, 0, 0},
	{V(2.380f, 0.690f, 1.300f), V(0.080f, 0.050f, 0.070f), 1.000f, 0.200f, 0.200f,  46, 0.85f, 1, 0, 0.80f, 0, 0, 0, 0},
	{V(2.860f, 0.990f, 1.340f), V(0.105f, 0.060f, 0.080f), 0.200f, 0.300f, 0.350f,  47, 0.85f, 1, 0, 0.65f, 0, 0, 0, 0},
	{V(1.020f, -0.215f, 1.560f), V(0.070f, 0.045f, 0.060f), 0.800f, 0.100f, 0.100f, 48, 0.85f, 1, 0, 0.70f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static inline float tread_wear(float z) { return bell(z - 0.10f, 0.50f); }

static float stairs(v3 p, int* on, float* over) {
	float d = 9.0f, wear = tread_wear(p.z);
	for (int i = 0; i < NS; i++) {
		float rude = std::fmax(SX[i] - p.x, p.y - SY[i]);
		if (rude - 0.07f > d || rude > 0.30f) { if (rude - 0.05f < d) { d = rude - 0.05f; if (on) *on = i; if (over) *over = p.y - SY[i]; } continue; }
		float X = SX[i] + 0.034f * gn(V(p.z * 1.4f, i * 3.1f, 0.5f), 401) + 0.011f * gn(V(p.z * 6.0f, i * 3.1f, p.y * 6.0f), 402) - (SY[i] - p.y) * 0.10f;
		float Y = SY[i] + 0.010f * gn(V(p.x * 2.0f, i * 1.7f, p.z * 2.2f), 403) + 0.006f * gn(V(p.x * 7.0f, i * 1.7f, p.z * 7.0f), 404) - 0.026f * wear * bell(p.x - SX[i] - 0.10f, 0.15f) - 0.012f * step01(0.55f, 1.0f, p.z);
		if (i == 1) Y -= 0.095f * step01(-0.40f, -0.30f, p.z);                          // 踩烂的那一级，上头搁着补的板
		float v = smax(X - p.x, p.y - Y, 0.010f + 0.034f * wear);
		if (v < d) { d = v; if (on) *on = i; if (over) *over = p.y - Y; }
	}
	return d;
}
// 雨从踏面沿上往下冲的几簇沟
static const rills RILL[] = {{0.62f, 1.34f, 7, 0.040f, 0.62f, 21}, {1.38f, 1.72f, 3, 0.030f, 0.40f, 22}, {2.92f, 3.56f, 6, 0.042f, 0.66f, 23}};
static inline float slant(v3 p) { return p.y * 0.96f + 0.25f * p.x + 0.10f * p.z; }              // 岩层往左下斜
// 山石：没崩以前的整块
static float rib(v3 p) {
	const float s = line(p.x) - p.y;
	v3 w = p + V(gn(p * 1.5f, 411), gn(p * 1.5f, 412), gn(p * 1.5f, 413)) * 0.055f;
	float out = 1.00f + 0.075f * step01(0.0f, 0.20f, s) - 0.150f * bell(s - 0.42f, 0.11f) * step01(-0.35f, 0.25f, gn(V(p.x * 1.3f, 0, 0), 415)) + 0.42f * sqr(step01(0.42f, 0.95f, s)) + 0.09f * gn(V(p.x * 1.15f, s * 0.9f, 0.3f), 416);
	float f = (w.z - out) * 0.84f;
	if (f > 0.35f) return f - 0.15f;
	if (f > -0.30f) {
		f += 0.052f * facets(p * V(1.0f, 0.8f, 1.0f), 0.40f, 421) + 0.018f * facets(p, 0.15f, 422);
		float y = slant(p), h = y - 0.11f * std::floor(y / 0.11f);                    // 斜着的几层，软的凹进去
		int i = (int)std::floor(y / 0.11f);
		f += 0.050f * sqr(rnd1(i, 423)) * step01(0.0f, 0.012f, h) * step01(0.11f, 0.085f, h) * step01(-0.3f, 0.2f, gn(V(p.x * 1.7f, i * 2.3f, 0), 424));
		for (const rills& r : RILL) f += rill_d(p.x, s + 0.06f, r);
	}
	float top = stairs(p, nullptr, nullptr);
	float hb = -0.03f + 0.26f * step01(-0.10f, 0.40f, gn(V(p.x * 1.25f, 0, 3.0f), 431)) + 0.03f * gn(V(p.x * 5.0f, 0, p.z * 5.0f), 432);          // 靠里那边没凿的山石，高高低低
	float back = smax(p.z + 0.86f + 0.07f * gn(V(p.x * 1.8f, p.y, 0), 433), (p.y - line(p.x) - hb) * 0.80f, 0.05f);
	if (back < 0.10f) back += 0.030f * facets(p, 0.17f, 434);
	top = std::fmin(top, back);
	float d = smax(f, top, 0.016f + 0.016f * step01(-0.1f, 0.3f, gn(p * 3.0f, 435)));
	d += 0.020f * std::fmax(chips(p, 0.11f, 436), 0.0f) * step01(-0.10f, 0.0f, std::fmin(f, top) + 0.03f) ;                       // 沿上磕掉的
	d = smax(d, dot(w - V(0.24f, -0.28f, 1.0f), V(-0.936f, 0.330f, 0.120f)), 0.05f);
	return smax(d, dot(w - V(3.61f, 1.90f, 0.96f), V(0.872f, 0.310f, 0.380f)) + 0.060f * facets(p, 0.30f, 437), 0.02f);           // 右头斜着收进土里
}
// 崩下去的那一块占的地方：外头一道斜节理，左右两个面，底下一个面。里头是负的
static float lost(v3 p) {
	float j = -dot(p - V(2.28f, 1.00f, 0.52f), V(-0.120f, 0.340f, 0.933f)), l = dot(p - V(1.755f, 1.0f, 1.0f), V(-0.930f, 0.150f, -0.335f)), r = dot(p - V(2.86f, 1.0f, 1.0f), V(0.955f, -0.180f, -0.235f)), b = dot(p - V(2.2f, 0.62f, 1.0f), V(-0.20f, -0.950f, -0.238f));
	return std::fmax(std::fmax(j, l), std::fmax(r, b)) ;
}
static const v3 C0 = {2.06f, 0.88f, 0.80f}, C1 = {1.300f, 0.215f, 1.405f};
static inline v3 back_home(v3 p) { return into(p - C1, -0.18f, 0.30f, -0.44f) + C0; }           // 翻在下头的那一块上的点，原来在哪儿。那一块只剩左边大半，右边摔碎了
static float mountain(v3 p) {
	float d = rib(p), h = lost(p);
	if (h < 0.10f) d = smax(d, -(h + 0.018f * chips(p, 0.15f, 441) + 0.006f * chips(p, 0.05f, 442)), 0.005f);
	v3 g = p - C1;
	float far = len(g) - 0.66f;
	if (far > d || far > 0.12f) return std::fmin(d, std::fmax(far, 0.10f));
	v3 q = back_home(p);
	float e = smax(rib(q), std::fmax(lost(q), dot(q - V(2.40f, 0.9f, 0.8f), V(0.93f, 0.20f, 0.31f))) + 0.014f + 0.018f * chips(q, 0.15f, 443) + 0.006f * chips(q, 0.05f, 444), 0.006f);
	return std::fmin(d, e);
}
static float dig(v3) { return 0.62f; }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 4; return mountain(p); }
#define OWN_PREPARE
#include "way.hpp"
// 先粗粗淋一遍，沟自己往下冲；再把崩口、碎棱加细，细细淋一遍。两头挨着石板路的地方不淋
extern "C" void prepare() {
	auto face = [](v3 p, v3 n) { return step01(0.50f, 0.75f, p.x) * step01(3.56f, 3.40f, p.x) * step01(0.02f, 0.10f, line(p.x) - p.y) * step01(-0.45f, -0.1f, n.y) * step01(0.55f, 0.75f, p.z) * (lost(p) < 0.05f ? 0.15f : 1.0f); };
	fill(G, BOX.lo, BOX.hi, 0.0125f, [](v3 p) { return base(p); }, 2.2f);
	erode(G, 60000, 260, 0.00034f, 0.032f, 0.34f, 0.55f, 31, face);
	redistance(G, 6);
	field big = G;
	fill(G, BOX.lo, BOX.hi, CELL, [&](v3 p) {
		float w = step01(0.50f, 0.75f, p.x) * step01(3.56f, 3.40f, p.x) * step01(0.0f, 0.05f, line(p.x) - p.y) * step01(0.55f, 0.75f, p.z), d = w < 1.0f ? base(p) : 0.0f;
		if (w > 0.0f) {
			float e = big.at(p);
			if (std::fabs(e) < 0.06f) e += 0.0055f * chips(p * V(1.5f, 0.8f, 1.5f), 0.062f, 451) * step01(-0.1f, 0.25f, gn(p * 3.0f, 452)) + 0.0020f * gn(p * 40.0f, 453);
			d = w < 1.0f ? mix(d, e, w) : e;
		}
		return d;
	}, 2.2f);
	erode(G, 150000, 240, 0.00024f, 0.0165f, 0.24f, 0.45f, 32, [&](v3 p, v3 n) { return std::fmax(face(p, n), 0.35f * step01(0.03f, -0.05f, p.y - ramp(p.x)) * step01(-0.3f, 0.0f, n.y) * step01(0.95f, 0.6f, n.y) * step01(0.5f, 0.7f, p.z)); });
	soften(G, 1, 0.40f, [](v3) { return 1.0f; });
	keep_big(G);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) {
	float w = hand(p.x);
	return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w);
}
static bool fallen(v3 p) { return len(p - C1) < 0.62f && p.z > 1.0f && rib(p) > 0.015f; }
static float walk(v3 p);
static float foot_worn(v3 p) { return tread_wear(p.z); }
static float FRESH(v3 p) { return lost(p) < 0.06f && p.z < 1.1f ? 0.55f : (fallen(p) ? 0.30f : 0.0f); }
#define FOOT(p) ((p).y - line((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.10f, 0.036f, 0.51f, -0.06f, 1}, {1, 3.12f, 0.046f, 1.84f, 1.14f, 3}, {1, 2.96f, 0.016f, 1.68f, 1.34f, 4}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#define ROCK_BED(p) slant(p)
#define ROCK_LIP(p) (-walk(p))
#include "stonework.hpp"
static float walk(v3 p) {
	if (AT.kind == 3 && AT.id == 0) return AT.e.y - BLOCK[0].half.y;
	if (AT.kind == 3 && AT.id > 2) return -0.5f;
	if (AT.kind != 4) return p.y - ramp(p.x);
	if (fallen(p)) return -0.5f;
	float o = 0; int i = 0; stairs(p, &i, &o);
	return p.z < -0.80f ? std::fmin(o, -0.08f) : o;
}
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.30f - 0.170f * (p.z + 1.1f) - p.y);          // 斜着切掉看不见的底
	}
}
