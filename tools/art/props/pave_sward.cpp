// 平路肆肆，崖顶上用的：草皮从崖边上翻过来，把石板的外沿整个盖住了，再从沿口上耷拉下去，撕成长短不一的四片，挂着一缕一缕的根。左边撕开一个口子，露出底下石板的一个角；右边一小片已经滑下去一拃。
// 谁做的：草自己长的，路早没人修了。怎么坏的：底下没有土托着，草皮越坠越长，自己把自己撕开。
// 影子：路沿没有石头的齐边，全是毛的、软的：一段厚一段薄，底边一长一短，断开两处；沿上立着几把矮草。
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#define TAME
#define RAGGED
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.80f, -1.16f}, {4.04f, 0.17f, 1.62f}};
static const int VAR = 174;
static const slab S[] = {
	{0.02f, 0.44f, -0.12f, 0.99f, 0.150f,  0.002f, 0.010f, -0.004f,  0.00f, -0.03f},
	{0.49f, 1.40f, -0.10f, 1.00f, 0.140f, -0.003f, 0.004f, 0.010f,  0.03f,  0.02f},
	{1.45f, 2.02f, -0.13f, 0.90f, 0.140f,  0.004f, -0.006f, 0.012f, -0.02f,  0.04f},
	{2.07f, 3.18f, -0.11f, 0.92f, 0.145f, -0.004f, 0.004f, 0.008f, -0.04f, -0.02f},
	{3.23f, 3.99f, -0.12f, 0.98f, 0.150f,  0.001f, 0.006f, 0.004f,  0.02f,  0.00f},
	{0.36f, 0.98f, -1.02f, -0.17f, 0.150f, -0.003f, 0.004f, 0.006f,  0.03f,  0.03f},
	{1.03f, 2.26f, -0.98f, -0.18f, 0.150f,  0.004f, -0.004f, 0.004f, -0.03f,  0.02f},
	{2.31f, 2.98f, -1.03f, -0.16f, 0.150f, -0.006f, 0.008f, -0.004f, -0.02f, -0.03f},
	{3.03f, 4.32f, -1.00f, -0.18f, 0.150f, -0.004f, 0.006f, -0.004f, 0.03f,  0.03f},
};
static const int N = 9, FRONT = 5;
static const block BLOCK[] = {
	{V(1.180f, -0.360f, 0.800f), V(0.190f, 0.075f, 0.120f), 0.100f, 0.060f, 0.080f, 17401, 0.84f, 2, 0, 0.52f, 0, 0, 0, 0},
	{V(3.180f, -0.640f, 1.240f), V(0.095f, 0.050f, 0.070f), 0.400f, 0.100f, 0.120f, 17402, 0.90f, 2, 0, 0.58f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), PAVE = 0;
static inline float span_(float x) { return step01(0.10f, 0.50f, x) * step01(3.90f, 3.50f, x); }
static float flap(v3 p);
static inline float flap_is(v3 p) { return step01(0.030f, 0.004f, flap(p)); }
// 横着的一条粗根、垂着的细根
static const v3 A1[] = {V(1.36f, -0.230f, 0.90f), V(1.72f, -0.330f, 0.96f), V(2.12f, -0.370f, 1.00f), V(2.48f, -0.335f, 0.98f), V(2.90f, -0.400f, 0.95f), V(3.30f, -0.300f, 0.90f), V(3.62f, -0.210f, 0.84f)};
static const v3 A2[] = {V(2.30f, -0.362f, 0.99f), V(2.40f, -0.460f, 1.04f), V(2.36f, -0.560f, 1.07f), V(2.45f, -0.660f, 1.13f)};
static std::vector<v3> HAIR[64]; static std::vector<strand> ROOTS;
struct lap { float a, b, la, lb, drop, out, sag, sk; };                  // 沿口上从哪儿到哪儿；两头的口子往下走每米歪多少；整片滑下去多少；往外探多少；底边再长多少、右头比左头再长多少
static const lap LAP[] = {{0.14f, 0.98f, 0.06f, -0.52f, 0.000f, 0.010f, 0.050f, 0.090f}, {1.42f, 2.60f, -0.62f, 0.30f, 0.004f, 0.040f, 0.110f, -0.120f}, {2.67f, 3.14f, 0.44f, -0.30f, 0.105f, 0.085f, 0.030f, 0.070f}, {3.24f, 3.86f, 0.10f, -0.50f, 0.000f, 0.000f, -0.060f, -0.080f}};
static int lap_at(float x, float y) { const float q = std::fmax(-y, 0.0f); int i = 0; while (i < 3 && x > 0.5f * (LAP[i].b + LAP[i].lb * q + LAP[i + 1].a + LAP[i + 1].la * q)) i++; return i; }
static float hem_of(const lap& l, float x) {
	const float t = clampf((x - 0.5f * (l.a + l.b)) / (0.5f * (l.b - l.a)), -1.3f, 1.3f);
	return -0.265f - l.sag - l.drop - l.sk * t - 0.080f * gn(V(x * 1.9f, 0.5f, 0.5f), 17411) - 0.060f * gn(V(x * 5.6f, 0.5f, 0.5f), 17412) - 0.032f * gn(V(x * 14.0f, 0.5f, 0.5f), 17424) + 0.060f * sqr(sqr(t)) + 0.13f * (1.0f - span_(x));
}
static float hem(float x) { return hem_of(LAP[lap_at(x, -0.28f)], x); }
static float out_of(const lap& l, float x, float y) {
	const float u = clampf(-(y + l.drop) / 0.34f, 0.0f, 1.3f);
	return 1.010f + 0.045f * gn(V(x * 1.7f, 0.5f, 0.5f), 17430) * span_(x) + 0.024f * gn(V(x * 4.6f, 0.5f, 0.5f), 17431) * span_(x) + l.out * step01(0.0f, 0.5f, u + 0.25f) + 0.070f * std::sin(2.4f * std::fmin(u, 1.0f)) + 0.5f * u * (0.055f * gn(V(x * 2.3f, 0.5f, 0.5f), 17413) + 0.030f * gn(V(x * 6.6f, y * 1.2f, 0.5f), 17414)) - 0.030f * (1.0f - span_(x));
}
static float out_(float x, float y) { return out_of(LAP[lap_at(x, y)], x, y); }
static bool hairs() {
	int c = 0; ROOTS.push_back({A1, 7, 0.0200f, 0.0115f, 10, 1}); ROOTS.push_back({A2, 4, 0.0105f, 0.0072f, 10, 2});
	const float at[] = {0.36f, 0.72f, 0.90f, 1.58f, 1.92f, 2.20f, 2.50f, 2.88f, 3.42f, 3.66f};
	for (int g = 0; g < 10; g++) for (int k = 0; k < 3 + (g % 3); k++) {
		const int s = g * 7 + k; const float x = at[g] + 0.10f * (rnd1(s, 17421) - 0.5f) + 0.035f * (k - 1), y = hem(x) + 0.035f, l = 0.06f + 0.19f * std::pow(rnd1(s, 17422), 1.6f), z = out_(x, y) - 0.012f; std::vector<v3>& q = HAIR[c++];
		q = {V(x, y, z), V(x + 0.012f * (rnd1(s, 17423) - 0.5f), y - 0.4f * l, z - 0.004f), V(x + 0.030f * (rnd1(s, 17424) - 0.5f), y - 0.75f * l, z - 0.012f), V(x + 0.040f * (rnd1(s, 17425) - 0.5f), y - l, z - 0.010f)};
		ROOTS.push_back({q.data(), 4, 0.0098f, 0.0070f, 10, 10 + s});
	}
	string_up(ROOTS.data(), (int)ROOTS.size(), 0.35f); return true;
}
static const bool STRUNG = hairs();
static float tuft_(v3 p) {
	const cell c = worley(V(p.x + 0.03f * gn(p * 7.0f, 17425), p.y * 0.9f, p.z) * 6.8f, 17426); const float k = rnd(c.id);
	return k < 0.40f ? 0.0f : k * sqr(sat(1.0f - sqr(c.f1 * (1.55f - 0.35f * k)))) * (1.0f + 0.35f * gn(p * 21.0f, 17433));
}
static inline float creep(float x) { return 0.50f + 0.17f * gn(V(x * 1.3f, 0.5f, 0.5f), 17434) + 0.08f * gn(V(x * 4.1f, 0.5f, 0.5f), 17435) + 0.03f * gn(V(x * 12.0f, 0.5f, 0.5f), 17436); }          // 草皮往路上爬到哪儿
static float flap(v3 p) {
	if (p.z < 0.24f || p.y > 0.12f || p.y < -0.66f || p.x < 0.08f || p.x > 3.92f) return 9.0f;
	const float x = p.x + 0.034f * gn(V(p.x * 2.0f, p.y * 5.0f, p.z * 4.0f), 17427) + 0.020f * gn(p * V(5.0f, 11.0f, 5.0f), 17415) + 0.010f * gn(p * 23.0f, 17420), q = std::fmax(-p.y, 0.0f);
	const lap& l = LAP[lap_at(x, p.y)]; const float tf = tuft_(p);
	const float y = std::fmin(p.y, -0.02f), zc = out_of(l, x, y), th = 0.040f + 0.012f * gn(p * V(3.0f, 3.0f, 3.0f), 17416);
	const float s = p.z - creep(p.x), on = step01(0.0f, 0.10f, s), slip = l.drop * step01(0.64f, 0.76f, p.z + 0.05f * gn(V(p.x * 4.0f, 0.5f, 0.5f), 17428));
	const float up = -0.030f + on * (0.046f + 0.018f * step01(0.10f, 0.40f, s) + 0.016f * gn(V(p.x * 2.3f, 0.5f, p.z * 2.3f), 17417) + 0.034f * tf) - slip - 0.115f * sqr(sat((p.z - 0.80f) / 0.28f)) + sat((p.z - 0.72f) / 0.18f) * (0.030f * gn(V(p.x * 2.4f, 0.5f, p.z * 2.4f), 17429) + 0.016f * gn(V(p.x * 6.8f, 0.5f, p.z * 6.8f), 17432));
	float d = std::fmax((p.z - zc - th - 0.026f * tf - 0.009f * gn(p * V(9.0f, 5.0f, 9.0f), 17434)) * 0.92f, -(p.z - zc + th + 0.62f * step01(-0.20f - l.drop, -0.07f - l.drop, p.y)) * 0.92f);
	d = smax(d, p.y - up, 0.030f + 0.080f * step01(0.70f, 0.95f, p.z)); d = smax(d, hem_of(l, x) + 0.040f * gn(V(p.x * 11.0f, 0.5f, p.z * 9.0f), 17418) + 0.014f * gn(p * 34.0f, 17421) - p.y, 0.026f);
	const float open = 0.05f * sqr(step01(-0.05f, -0.34f, p.y)), back = step01(0.90f, 0.62f, p.z);          // 两片当中的口子：上头一条细缝，往下越来越敞；往路里头走慢慢合上
	const int i = (int)(&l - LAP); const float a = l.a + l.la * q - (i == 1 ? 0.22f : 0.04f) * back, b = l.b + l.lb * q + (i == 0 ? 0.20f : 0.04f) * back;
	d = smax(d, std::fmax(a - x, x - b) + open + 0.020f * facets(p, 0.07f, 17419), 0.026f);
	return d + 0.007f * std::fmax(chips(p, 0.045f, 17423), 0.0f);
}
static float dig(v3 p) { return 0.14f * span_(p.x) * step01(-0.12f, -0.24f, p.y); }          // 草皮底下的土让水掏走了，是黑的
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) {
	on_cord o = cords(p); *k = 10; float d = o.d;
	const float f = flap(p); if (f < d) { d = f; *k = 2; }
	return d;
}
#define PLUG 0.045f
#define GULLY 0.7f
#define SPARE(p) ((p).z > 0.80f && (p).y > -0.46f ? 0.10f : 1.0f)
#define SOIL_STONES 0.0f
#define OTHER_SKIN
static float extra_skin(v3 p, float d, int) { on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { on_cord o = cords(p); return o.which < 0 ? Paint{V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
static float sod_skin(v3 p, float d) {                                    // 带草根的黑土：一坨一坨，根一丝一丝露着
	const float f = flap_is(p); if (f <= 0.0f) return d;
	const v3 r = V(p.x * 55.0f + 5.0f * gn(p * V(7.0f, 7.0f, 7.0f), 2121), p.y * 9.0f, p.z * 55.0f + 5.0f * gn(p * V(7.0f, 7.0f, 7.0f), 2122));
	return d + f * (0.0110f * chips(p, 0.060f, 2123) + 0.0060f * gn(p * 30.0f, 2124) - 0.0040f * step01(0.095f, 0.015f, std::fabs(gn(r, 2125))));
}
#define SOIL_SKIN(p, d) d = sod_skin(p, d)
static Paint sod_coat(v3 p, float cave, float edge, Paint c) {
	const float f = flap_is(p); if (f <= 0.0f) return c;
	const float g = 1.0f + 0.30f * fbm(p * V(4.0f, 9.0f, 4.0f), 3, 2141) + 0.22f * gn(p * 33.0f, 2142) + 0.7f * edge;
	c.alb = mix(c.alb, V(1.06f, 1.0f, 0.88f) * (0.044f * g * mix(1.0f, 0.42f, cave)), f); c.rough = mix(c.rough, 0.96f, f); c.damp = mix(c.damp, 0.30f, f); return c;
}
#define SOIL_COAT(p, n, c) c = sod_coat(p, cave, edge, c)
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "pave.hpp"
// 沿上立着的矮草，搭在沿口外头的几缕（表里高写成负的是往下搭的：歪到 1.0，straw.py 就让它挂下去）
extern "C" int stubs(float* out, int cap) {
	static const float T[][4] = {{0.30f, 0.74f, 0.026f, 0.090f}, {0.62f, 0.86f, 0.034f, 0.140f}, {0.80f, 0.66f, 0.022f, 0.070f}, {1.62f, 0.72f, 0.030f, 0.110f}, {1.86f, 0.92f, 0.036f, 0.160f}, {2.24f, 0.78f, 0.028f, 0.100f}, {2.46f, 0.94f, 0.030f, 0.120f}, {2.92f, 0.70f, 0.024f, 0.080f}, {3.40f, 0.84f, 0.034f, 0.150f}, {3.66f, 0.72f, 0.026f, 0.090f},
		{0.48f, 1.02f, 0.030f, -0.16f}, {1.72f, 1.05f, 0.034f, -0.20f}, {2.10f, 1.04f, 0.030f, -0.15f}, {2.94f, 1.06f, 0.028f, -0.14f}, {3.54f, 1.01f, 0.030f, -0.17f}};
	const int n = sizeof(T) / sizeof(T[0]); int c = 0;
	for (int i = 0; i < n; i++) {                                          // cap 写 0 是先来问一共几丛
		const float x = T[i][0], z = T[i][1]; float y = 0.12f; while (y > -0.40f && flap(V(x, y, z)) > 0.0f) y -= 0.004f; if (y <= -0.40f) continue;
		const float r[8] = {x, y - 0.012f, z, T[i][2], std::fabs(T[i][3]), T[i][3] < 0 ? 1.0f : 0.20f + 0.25f * rnd1(i, 17441), T[i][3] < 0 ? 1.57f + 0.7f * (rnd1(i, 17442) - 0.5f) : 6.28f * rnd1(i, 17442), -(17450.0f + i)}; if (c < cap) for (int k = 0; k < 8; k++) out[8 * c + k] = r[k]; c++;
	}
	return c;
}
