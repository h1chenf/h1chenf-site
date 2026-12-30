// 立着的石层：山里的石头一层一层竖着，往左歪一点，硬的站着、软的烂成一道道黑槽。四米下去一米，人就踩着硬的那几层的顶往下走，一层一级，宽的宽窄的窄。
// 谁做的：没人铺，走的人嫌哪层高就敲平一截，槽里塞了块石头。怎么坏的：软层年年往里烂，硬的没了靠头，一片一片往外倒，倒下来两片靠在脚下。
// 影子：左高右低，边上一格一格的，靠里有两层没敲过，戳起来一截；朝镜头是一条条竖的，有的往前凸、有的缩进去，凸出来的右边接着光，一道一道细亮边。
#define TAME
#include "core.hpp"
#include "block.hpp"
#define FLOOR_Y -1.60f
#define PLUG 0.10f
#define GULLY 0.5f
#define NICKS 120
static const float LEN = 4.0f, RISE = -1.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -1.78f, -1.16f}, {4.04f, 0.46f, 1.80f}};
static const int VAR = 41;
static const float CELL = 0.0068f;
static const slab S[] = {
	{0.02f, 0.45f, -0.12f, 1.00f, 0.150f,  0.002f, 0.010f, -0.008f,  0.00f, 0.05f},
	{3.60f, 3.99f, -0.13f, 1.01f, 0.160f, RISE + 0.003f, -0.010f, 0.008f, 0.04f, 0.00f},
	{0.38f, 0.58f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.58f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const block BLOCK[] = {
	{V(1.960f, -1.270f, 1.420f), V(0.085f, 0.270f, 0.215f), -0.420f, 0.300f, -0.660f, 4101, 0.88f, 3, 0.35f, 0.86f, 0, 0.08f, 0.012f, 0},          // 倒下来的一片，斜靠着
	{V(2.420f, -1.470f, 1.520f), V(0.330f, 0.058f, 0.210f),  0.300f, 0.180f, -0.240f, 4102, 0.66f, 2, 0, 0.92f, 0, 0.05f, 0.012f, 0.25f},       // 再一片，平躺在脚下，压裂了
	{V(1.345f, -0.372f, 0.180f), V(0.040f, 0.050f, 0.110f),  0.100f, 0.000f, 0.120f,  4103, 0.80f, 1, 0, 0.80f, 0, 0, 0, 0},                       // 槽里塞的石头
	{V(1.480f, -1.500f, 1.500f), V(0.110f, 0.070f, 0.090f),  0.700f, 0.200f, 0.300f,  4104, 0.85f, 2, 0, 0.70f, 0, 0, 0, 0},
	{V(3.060f, -1.560f, 1.440f), V(0.090f, 0.055f, 0.080f), -0.500f, 0.200f, 0.200f,  4105, 0.85f, 1, 0, 0.74f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
// 一层：左右在哪儿、顶多高、靠里那截戳起来多少、朝镜头伸到哪儿、前头那截从哪儿断下去、断多深；soft 是软的
struct leaf { float x0, x1, top, back, out, zc, drop; int soft; };
static const leaf L[] = {
	{0.36f, 0.76f, -0.125f, 0.050f, 1.000f, 0.80f, 0.10f, 0},
	{0.76f, 0.86f, -0.330f, -0.05f, 0.800f, 0.30f, 0.20f, 1},
	{0.86f, 1.30f, -0.285f, 0.190f, 1.210f, 0.74f, 0.42f, 0},
	{1.30f, 1.39f, -0.480f, -0.04f, 0.820f, 0.30f, 0.30f, 1},
	{1.39f, 1.66f, -0.425f, 0.090f, 0.940f, 0.86f, 0.06f, 0},
	{1.66f, 2.03f, -0.560f, -0.020f, 1.290f, 0.62f, 0.30f, 0},
	{2.03f, 2.13f, -0.800f, -0.05f, 0.860f, 0.20f, 0.25f, 1},
	{2.13f, 2.62f, -0.710f, 0.130f, 1.060f, 0.90f, 0.12f, 0},
	{2.62f, 2.71f, -0.930f, -0.03f, 0.860f, 0.40f, 0.20f, 1},
	{2.71f, 2.98f, -0.850f, 0.020f, 1.250f, 0.70f, 0.50f, 0},
	{2.98f, 3.07f, -1.060f, 0.000f, 0.880f, 0.40f, 0.10f, 1},
	{3.07f, 3.74f, -0.985f, 0.060f, 1.060f, 0.84f, 0.10f, 0},
};
static const int NL = sizeof(L) / sizeof(L[0]);
static inline float line(float x) { return -1.0f * clampf((x - 0.36f) / 3.10f, 0.0f, 1.0f); }
static inline float across(v3 p) { return p.x + 0.30f * (p.y - line(p.x)) + 0.05f * p.z + 0.030f * gn(p * V(0.9f, 1.4f, 1.4f), 4111) + 0.009f * gn(p * 5.0f, 4112); }          // 顺着哪一层：层往左歪十六七度
static inline float leaf_top(const leaf& q, int i, v3 p, float u) {
	// 靠里没敲过的那截：一头高一头低，斜着尖上去，不是平顶的一块
	const float t = clampf((u - q.x0) / (q.x1 - q.x0), 0.0f, 1.0f), lop = i & 2 ? t : 1.0f - t, z = p.z + 0.09f * gn(V(p.x * 1.6f, i * 3.7f, 0.5f), 4113);
	const float up = q.back * std::fmin(std::fmax(-0.44f - z, 0.0f) * 2.6f, 1.0f) * (0.55f + 0.55f * lop) * (0.70f + 1.0f * std::fabs(gn(V(p.x * 2.0f, i * 1.3f, p.z * 3.0f), 4114)));
	const float front = std::fmax(z - q.zc, 0.0f), worn = q.soft ? 0.0f : 0.024f * bell(p.z - 0.04f, 0.26f);          // 朝镜头那头顺着斜的节理断下去
	return q.top + up - std::fmin(front * (1.3f + 1.1f * rnd1(i, 4115)), q.drop) - 0.22f * front - worn + 0.010f * gn(V(p.x * 2.4f, i * 1.7f, p.z * 2.4f), 4116) + 0.005f * gn(V(p.x * 8.0f, i * 1.7f, p.z * 8.0f), 4117);
}
static float ledges(v3 p, int* who, float* over) {
	const float u = across(p); float d = 9.0f; if (who) *who = -1;
	for (int i = 0; i < NL; i++) {
		const leaf& q = L[i]; const float side = std::fabs(u - 0.5f * (q.x0 + q.x1)) - 0.5f * (q.x1 - q.x0) + (q.soft ? -0.004f : 0.003f);
		if (side > d || side > 0.10f) { if (side < d) d = side; continue; }
		const float top = leaf_top(q, i, p, u), deep = std::fmax(line(p.x) - p.y, 0.0f);
		const float out = q.out + 0.16f * step01(0.10f, 0.90f, deep) + 0.030f * gn(V(i * 2.7f, p.y * 1.6f, 0.4f), 4118) + (q.soft ? 0.05f * gn(p * V(3.0f, 4.0f, 3.0f), 4119) : 0.045f * gn(V(p.x * 2.2f + i, p.y * 2.6f, 0.7f), 4120));
		const float r = q.soft ? 0.030f : 0.016f;
		float v = smax(smax(side, p.y - top, r + 0.020f * bell(p.z, 0.4f)), p.z - out, r);
		if (v < d) { d = v; if (who) *who = i; if (over) *over = p.y - top; }
	}
	return d;
}
static float rib(v3 p, int* who = nullptr, float* over = nullptr) {
	if (p.x < 0.05f || p.x > 4.02f) return 9.0f;
	float d = ledges(p, who, over); if (d > 0.35f || d < -0.35f) return d;
	if (d < 0.12f && d > -0.12f) d += 0.030f * facets(p * V(1.0f, 0.7f, 1.0f), 0.26f, 4121) * (std::fabs(p.z) < 0.40f && p.y > line(p.x) - 0.16f ? 0.35f : 1.0f) + 0.007f * facets(p, 0.09f, 4122); else return d;          // 断面一片一片的，人踩的那一溜平些
	d += 0.028f * std::fmax(chips(p, 0.12f, 4123), 0.0f) * step01(-0.05f, 0.0f, d) * step01(-0.10f, 0.25f, gn(p * 2.2f, 4124)) * (std::fabs(p.z) < 0.42f ? 0.35f : 1.0f);          // 沿上磕掉的，走的那一溜少些
	const float y = across(p) + 0.004f * gn(p * 14.0f, 4125);
	d += 0.0065f * std::fabs(gn(V(y * 26.0f, 0.4f, 1.7f), 4126)) * step01(-0.15f, 0.25f, gn(p * 2.6f, 4127));                                                               // 层里头还有薄层
	d = smax(d, 0.36f - p.x + 0.04f * gn(p * 2.0f, 4128) + 0.10f * std::fmax(-p.y - 0.3f, 0.0f), 0.03f);                                                                // 两头收进土里、压在石板底下
	return smax(d, p.x - 3.70f + 0.04f * gn(p * 2.0f, 4129), 0.03f);
}
static float dig(v3) { return 0.22f; }
static float cut(v3 p) { return p.x > 0.36f && p.x < 3.74f ? std::fmax(std::fmax(line(p.x) - 0.24f - 0.10f * std::fmax(p.z, 0.0f) - p.y, 0.42f - p.x), p.x - 3.70f) : 9.0f; }
static float extra(v3 p, int* k) { *k = 4; return rib(p); }
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.02f, 0.30f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.02f, 0.026f, -0.40f, -0.95f, 1}, {1, 1.80f, 0.020f, -0.70f, -1.30f, 2}, {1, 2.34f, 0.030f, -0.76f, -1.30f, 3}, {1, 0.56f, 0.018f, -0.16f, -0.52f, 4}};
static thread_local int LEAF; static thread_local float ABOVE;
#define ROCK_BED(p) (across(p) * 1.0f + 0.6f)
#define ROCK_LIP(p) (-walk(p))
// 软的那几层是泥石头，黑的、糙的，不接光；里头汪着泥
#define LAST_COAT(p, n, c) { if (AT.kind == 4) { rib(p, &LEAF, &ABOVE); if (LEAF >= 0 && L[LEAF].soft) { c.alb = mix(c.alb * 0.45f, V(0.074f, 0.066f, 0.054f) * mix(1.0f, 0.5f, cave), 0.7f); c.rough = std::fmax(c.rough, 0.86f); c.damp *= 0.5f; } \
	else if (LEAF >= 0) c.alb = c.alb * (0.80f + 0.34f * rnd1(LEAF, 4131)); } }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) {
	if (AT.kind == 3) return -0.5f;
	if (AT.kind == 4) { int w; float o = -0.5f; rib(p, &w, &o); return w >= 0 && !L[w].soft ? o : -0.5f; }
	return p.y - ramp(p.x);
}
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), std::fmin(ramp(p.x), line(p.x)) - 0.42f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
