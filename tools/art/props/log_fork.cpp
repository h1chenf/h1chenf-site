// 独木桥：山上倒下来的一棵老树拖到这儿，枝子砍了，朝天那一面用锛子一下一下劈平，两头削薄了搭在石板上，拿石头卡着不让它滚。
// 谁做的：住在两边的人。怎么坏的：年头久了往下坠，树肚子里早就空了一块；后来找了一根带丫杈的树干从水里撑着，麻绳捆了几道。
// 影子：左头是一把断了的老根，粗；往右越来越细，往下坠；当中偏右一根歪丫杈。两根柱子顶一根横梁的样子不能有，所以只撑一根，还是歪的。
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
static const box BOX = {{-4.62f, -3.20f, -0.86f}, {4.62f, 0.30f, 0.92f}};
#define FLOOR_Y -3.2f
#include "erode.hpp"

// ---------------- 树干 ----------------
static inline float deck(float t) { return 0.120f - 0.155f * std::cos(1.5708f * clampf((t - 0.35f) / 4.9f, -1.0f, 1.0f)) + 0.012f * gn(V(t * 0.7f, 0.5f, 0), 601); }       // 劈平的那一面多高：两头高，当中坠
static inline float stout(float t) { return mix(0.345f, 0.205f, step01(-4.6f, 4.4f, t)) + 0.018f * gn(V(t * 0.8f, 1.5f, 0), 602) + 0.036f * bell(t - 1.95f, 0.34f) + 0.034f * bell(t + 1.62f, 0.30f) - 0.022f * bell(t - 0.35f, 0.7f); }
static inline float mid_y(float t) { return deck(t) - 0.50f * stout(t); }
static inline float mid_z(float t) { return 0.075f * std::sin(t * 0.62f + 0.8f) + 0.055f * std::tanh((t - 1.9f) * 2.2f) + 0.02f * gn(V(t * 1.1f, 2.5f, 0), 603); }

static const float PITH[2] = {0.020f, -0.030f};
static const float RINGW = 0.024f, RELIEF = 0.0070f;
static tim frame(v3 p);
static tim grain(v3 p);
static float damp_at(v3 p, const tim& q);
// t 是左右在哪儿；朝哪边：0 朝镜头，90 朝天，-90 朝下
static const knot KNOT[] = {{-0.72f, 12.0f, 0.040f}, {0.42f, -16.0f, 0.052f}, {3.05f, 6.0f, 0.034f}, {-3.02f, 24.0f, 0.044f}, {2.30f, -30.0f, 0.030f}};
static const split SPLIT[] = {
	{  14.0f, -1.55f, 2.90f, 0.0135f, 0.120f, 1},                // 朝镜头一道长的，从树洞一直裂到右头
	{ -12.0f, -4.30f, -2.55f, 0.0110f, 0.090f, 2},
	{  88.0f, -0.40f, 3.30f, 0.0100f, 0.070f, 3},                // 面上一道
	{  36.0f, 1.90f, 4.30f, 0.0080f, 0.060f, 4},
	{ 190.0f, -3.00f, 1.80f, 0.0120f, 0.090f, 5},
	{ -48.0f, 0.10f, 2.10f, 0.0090f, 0.060f, 6},
};
#include "timber.hpp"

// 根、枝桩、撑着的丫杈、绳头、漂来的枯枝
static const v3 R1[] = {V(-3.52f, -0.24f, 0.10f), V(-3.44f, -0.52f, 0.24f), V(-3.30f, -0.80f, 0.34f), V(-3.32f, -1.04f, 0.36f)};
static const v3 R2[] = {V(-3.60f, -0.22f, 0.20f), V(-3.68f, -0.46f, 0.44f), V(-3.80f, -0.70f, 0.52f), V(-3.86f, -0.84f, 0.60f)};
static const v3 R3[] = {V(-3.46f, -0.20f, -0.05f), V(-3.12f, -0.50f, -0.18f), V(-2.92f, -0.72f, -0.22f)};
static const v3 R4[] = {V(-3.40f, -0.24f, 0.22f), V(-3.14f, -0.40f, 0.42f), V(-2.90f, -0.46f, 0.54f), V(-2.72f, -0.60f, 0.58f)};
static const v3 B1[] = {V(-1.62f, -0.30f, 0.12f), V(-1.56f, -0.50f, 0.26f), V(-1.44f, -0.64f, 0.34f)};
static const v3 B2[] = {V(2.72f, -0.18f, 0.0f), V(2.86f, -0.42f, -0.14f), V(3.08f, -0.58f, -0.20f), V(3.20f, -0.78f, -0.22f), V(3.42f, -0.90f, -0.20f)};
static const v3 F0[] = {V(0.50f, -3.30f, 0.34f), V(0.66f, -2.50f, 0.26f), V(0.92f, -1.80f, 0.24f), V(0.98f, -1.20f, 0.16f), V(1.10f, -0.72f, 0.12f), V(1.10f, -0.56f, 0.12f)};
static const v3 F1[] = {V(1.08f, -0.68f, 0.12f), V(0.95f, -0.50f, 0.30f), V(0.86f, -0.26f, 0.405f), V(0.80f, -0.05f, 0.415f), V(0.78f, 0.07f, 0.40f)};
static const v3 F2[] = {V(1.10f, -0.68f, 0.10f), V(1.28f, -0.52f, -0.10f), V(1.42f, -0.28f, -0.245f), V(1.52f, -0.08f, -0.27f)};
static const v3 T1[] = {V(0.862f, -0.32f, 0.470f), V(0.850f, -0.52f, 0.480f), V(0.885f, -0.78f, 0.470f), V(0.860f, -0.98f, 0.475f)};
static const v3 D1[] = {V(0.02f, -0.93f, 0.56f), V(0.62f, -0.88f, 0.42f), V(1.34f, -0.86f, 0.44f), V(1.72f, -0.90f, 0.56f)};
static const v3 D2[] = {V(0.40f, -0.97f, 0.36f), V(0.86f, -0.84f, 0.38f), V(1.10f, -0.70f, 0.50f), V(1.22f, -0.60f, 0.62f)};
static const v3 D3[] = {V(0.28f, -0.90f, 0.62f), V(0.80f, -0.92f, 0.40f), V(1.50f, -0.96f, 0.30f)};
static const strand STRAND[] = {{R1, 4, 0.150f, 0.050f, 10, 1}, {R2, 4, 0.120f, 0.042f, 10, 2}, {R3, 3, 0.135f, 0.055f, 10, 3}, {R4, 4, 0.105f, 0.034f, 10, 4},
	{B1, 3, 0.085f, 0.060f, 10, 5}, {B2, 5, 0.060f, 0.016f, 10, 6}, {F0, 6, 0.098f, 0.080f, 13, 7}, {F1, 5, 0.070f, 0.044f, 13, 8}, {F2, 4, 0.066f, 0.046f, 13, 9},
	{T1, 4, 0.019f, 0.017f, 12, 10}, {D1, 4, 0.020f, 0.011f, 11, 11}, {D2, 4, 0.016f, 0.008f, 11, 12}, {D3, 3, 0.013f, 0.008f, 11, 13}};
static const int CN = sizeof(STRAND) / sizeof(STRAND[0]);
static const bool STRUNG = (string_up(STRAND, CN, 0.30f), true);
// 两头卡着的石头
static const block BLOCK[] = {
	{V(-4.190f, 0.074f, 0.455f), V(0.120f, 0.074f, 0.090f),  0.300f, 0.0f, 0.060f,  101, 0.80f, 2, 0, 0.80f, 0, 0, 0, 0},
	{V(-3.990f, 0.062f, -0.500f), V(0.140f, 0.062f, 0.090f), -0.200f, 0.0f, -0.050f, 102, 0.85f, 1, 0, 0.70f, 0, 0, 0, 0},
	{V(4.080f, 0.060f, 0.395f), V(0.105f, 0.060f, 0.085f),  -0.400f, 0.0f, 0.040f,  103, 0.85f, 2, 0, 0.75f, 0, 0, 0, 0},
	{V(4.250f, 0.070f, -0.260f), V(0.120f, 0.070f, 0.080f),  0.150f, 0.0f, -0.080f, 104, 0.80f, 1, 0, 0.70f, 0, 0, 0, 0},
};
static const int NB = 4;
static const bool AWAKE = (lay(BLOCK, NB, BOX), true);

static tim frame(v3 p) { return {p.x, p.z - mid_z(p.x), p.y - mid_y(p.x)}; }
static tim grain(v3 p) {
	on_cord o = cords(p, 0.05f);
	if (o.which < 0) return frame(p);
	float r = o.r + o.d; return {o.along + 7.0f * o.which, r * std::cos(o.around) + 0.4f * o.which, r * std::sin(o.around)};
}
static float hollow(v3 p) { v3 e = p - V(-2.28f, mid_y(-2.28f) + 0.02f, mid_z(-2.28f) + 0.31f); e.y -= 0.10f * e.x; return (len(V(e.x / 0.30f, e.y / 0.085f, e.z / 0.20f)) - 1.0f) * 0.085f + 0.012f * gn(p * 7.0f, 611); }
// 树皮还剩在哪儿：肚子底下和右头多，朝镜头的大面多半掉光了
static float barked(const tim& q) {
	float up = q.b / (std::sqrt(q.a * q.a + q.b * q.b) + 0.001f);
	return step01(-0.06f, 0.06f, 0.55f * gn(V(q.t * 0.75f, up * 1.3f, q.a > 0 ? 0.0f : 9.0f), 621) + 0.25f * gn(V(q.t * 3.1f, up * 3.0f, 3.0f), 622) - 0.40f * up - 0.16f + 0.16f * step01(1.0f, 3.6f, q.t));
}
static inline float adze(const tim& q) {                                              // 锛子一下一下：横着一道道浅窝，一窝压一窝
	float s = q.t / 0.105f + 0.55f * gn(V(q.t * 1.7f, q.a * 1.2f, 0.5f), 631) + 0.9f * q.a + 0.25f * gn(V(q.t * 7.0f, q.a * 6.0f, 0.5f), 632);
	int i = (int)std::floor(s); float f = s - i;
	return (0.0040f + 0.0060f * rnd1(i, 633)) * (1.0f - sqr(2.0f * f - 1.0f)) * step01(-0.45f, 0.05f, gn(V(q.t * 1.3f, q.a * 4.0f, 7.0f), 634) + 0.25f);
}
static float trunk(v3 p) {
	const float t = p.x, at = std::fabs(t);
	tim q = frame(p);
	float r = std::sqrt(q.a * q.a + q.b * q.b), R = stout(t);
	float rude = std::fmax(r - R - 0.12f, at - 4.60f);
	if (rude > 0.10f) return rude;
	float c = q.a / (r + 1e-4f), s = q.b / (r + 1e-4f);
	float lobes = 1.0f + 0.070f * gn(V(c * 1.3f, t * 0.55f, s * 1.3f), 604) + 0.028f * gn(V(c * 3.4f, t * 1.3f, s * 3.4f), 605);
	float butt = step01(-2.70f, -3.75f, t);
	lobes += butt * 0.22f * std::fmax(0.0f, std::cos(3.0f * std::atan2(q.b, q.a) + 1.1f));
	float d = (r - R * lobes) * 0.86f;
	if (d > 0.09f) return d;
	d += 0.0100f * gullies(q);
	d = cracks(d, q);
	float bk = barked(q);
	if (bk > 0.0f) {
		float g = std::fabs(gn(V(q.a * 15.0f, t * 1.9f, q.b * 15.0f), 623) + 0.35f * gn(V(q.a * 34.0f, t * 6.0f, q.b * 34.0f), 624)), across = std::fabs(gn(V(q.a * 9.0f, t * 9.0f, q.b * 9.0f), 625));
		d -= bk * (0.009f + 0.015f * step01(0.0f, 0.16f, g) * mix(0.55f, 1.0f, step01(0.0f, 0.10f, across)));
	}
	// 树洞：口上一圈长出来的厚唇
	if (at < 2.9f && t < -1.7f) { float h = hollow(p); d = smax(d - 0.020f * bell(h - 0.020f, 0.030f), -h, 0.014f); }
	// 劈平的面
	float w = deck(t) - adze(q) + 0.0045f * gn(V(t * 3.0f, q.a * 6.0f, 0), 606);
	float lip = at > 4.22f ? 0.33f * (at - 4.22f) : 0.0f;                              // 两头削下去，好踩上来
	d = smax(d, p.y - w + lip, 0.007f);
	d += 0.012f * std::fmax(chips(V(t * 0.6f, p.y, p.z), 0.075f, 607), 0.0f) * step01(-0.045f, -0.004f, p.y - w) * step01(-0.03f, 0.0f, d);
	// 两头：底下削平，搁在石板上
	float sh = 3.70f + 0.05f * gn(V(t > 0 ? 3.0f : 0.0f, p.y * 5.0f, p.z * 4.0f), 608) - 0.35f * std::fmin(p.y + 0.05f, 0.0f), under = std::fmax(sh - at, p.y - 0.010f - 0.006f * gn(V(t * 5.0f, 0, p.z * 5.0f), 609));
	d = smax(d, -under, 0.010f);
	return smax(d, at - 4.50f + 0.05f * gn(V(p.z * 6.0f, t, 0.5f), 610) + spikes(q.a, q.b, 0.030f, 0.030f, 612), 0.008f);
}
static float wood(v3 p, int* kind, on_cord* on) {
	float d = trunk(p);
	*kind = 0;
	on_cord o = cords(p, 0.20f); *on = o;
	if (o.which >= 0) {
		float e = o.d;
		if (CORDS[o.which].kind == 10) { e -= 0.016f * gn(V(std::cos(o.around) * 1.8f + o.which, o.along * 3.0f, std::sin(o.around) * 1.8f), 641);
			const cord& k = CORDS[o.which]; float end = k.s.back() - o.along; if (end < 0.12f) e = smax(e, (spikes(p.x, p.z, 0.020f, 0.07f, 642) - end) * 0.4f, 0.003f); }      // 断头：撕开的茬
		if (e < d) *kind = 1 + o.which;
		d = smin(d, e, CORDS[o.which].kind == 10 ? 0.070f : (CORDS[o.which].kind == 13 ? 0.004f : 0.0015f));
	}
	return d;
}
// 捆在丫杈和树干上的麻绳：贴着木头绕，六道
static const float WRAP0 = 0.775f, PITCH = 0.0415f; static const int TURNS = 6;
static float rope(v3 p, float dw, float* along, float* phi) {
	if (p.x < WRAP0 - 0.06f || p.x > WRAP0 + PITCH * (TURNS + 1) + 0.06f || dw > 0.10f || dw < -0.06f) return 0.2f;
	float a = std::atan2(p.y - mid_y(p.x), p.z - mid_z(p.x)), u = (p.x - WRAP0 - 0.010f * gn(V(a * 1.7f, p.x * 9.0f, 0), 651)) / PITCH - a * 0.15915494f;
	float n = clampf(std::floor(u + 0.5f), 0.0f, (float)TURNS), dx = (u - n) * PITCH, up = dw - 0.0145f;
	*along = a * 0.33f + n * 2.1f; *phi = std::atan2(up, dx);
	return std::sqrt(up * up + dx * dx) - 0.0192f;
}
static float base(v3 p) {
	int k; on_cord o; float d = wood(p, &k, &o), a, f;
	d = std::fmin(d, rope(p, d, &a, &f));
	return std::fmin(d, blocks(BLOCK, p, nullptr, nullptr));
}
extern "C" void prepare() {
	fill(G, BOX.lo, BOX.hi, 0.0062f, [](v3 p) { return base(p); }, 2.2f);
	soften(G, 1, 0.35f, [](v3) { return 1.0f; });
	keep_big(G);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
struct hit { float d; int kind, id; v3 e; float over; };
static thread_local hit AT;
static thread_local on_cord ON;
static thread_local float RA, RF;
// 0 树干，1 根枝丫杈，2 麻绳，3 石头
static hit nearest(v3 p) {
	int k; float d = wood(p, &k, &ON), r = rope(p, d, &RA, &RF);
	hit h = {d, k ? 1 : 0, k - 1, p, 9};
	if (k && CORDS[k - 1].kind == 12) { h.kind = 2; RA = ON.along; RF = ON.around; }
	if (r < h.d) h = {r, 2, -1, p, 9};
	int w; v3 e; float b = blocks(BLOCK, p, &w, &e); if (w >= 0 && b < h.d) h = {b, 3, w, e, 9};
	return h;
}
static float bed(v3 p) { return p.y; }
static float fresh(v3) { return 0.0f; }
static const crack CRACK[] = {{V(1, 0, 0), 99.0f, 0.0f, 0.0f, 1}};
static const seam SEAM[] = {{9.0f, 0.014f, 0.015f, 171}};
static float crown(v3) { return 0.0f; }
static float sore(v3) { return 0.4f; }
static const float LOW = 0.03f, FILM = 0.5f, PITS = 0.5f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define OWN_SKIN
#include "limestone.hpp"
static float damp_at(v3 p, const tim& q) {
	float water = step01(-0.50f, -0.92f, p.y), under = 0.62f * step01(-0.10f, -0.85f, q.b / (std::sqrt(q.a * q.a + q.b * q.b) + 0.001f));
	float hole = 0.9f * step01(0.10f, 0.0f, hollow(p)), drip = 0.85f * bell(p.x + 2.20f + 0.03f * gn(V(p.y * 5.0f, 0, 0), 661), 0.10f) * step01(-0.05f, -0.16f, p.y);
	return std::fmax(std::fmax(water, under), std::fmax(hole, drip));
}
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.03f || d < -0.03f) return d;
	AT = nearest(p);
	if (AT.kind == 3) return rock_skin(p);
	if (AT.kind == 2) return d - 0.0036f * std::fabs(std::sin(RA * 62.0f + RF * 1.0f)) + 0.0012f * gn(V(RA * 260.0f, RF * 3.0f, 0.5f), 671) + 0.0010f;
	if (AT.kind == 1) return bark_skin(d, ON);
	tim q = frame(p);
	float top = step01(-0.030f, -0.012f, p.y - deck(p.x)), bk = barked(q) * (1.0f - top);
	if (top > 0.0f) {                                                                 // 劈平的面露着年轮，脚踩的当中磨光
		float worn = bell(q.a, 0.13f), r = ringr(q);
		return d + top * ((0.0040f - 0.0026f * worn) * (1.0f - hard(r, RINGW)) + 0.0010f * gn(V(q.a * 170.0f, q.t * 5.0f, q.b * 170.0f), 523) + 0.0035f * (1.0f - worn) * step01(0.05f, 0.0f, std::fabs(gn(V(q.a * 48.0f, q.t * 1.5f, 0.5f), 525))));
	}
	float w = wood_skin(p, d);
	return bk > 0.0f ? mix(w, d + 0.0030f * gn(V(q.a * 60.0f, q.t * 14.0f, q.b * 60.0f), 627) - 0.0040f * chips(V(q.a, q.t * 0.6f, q.b), 0.035f, 628), bk) : w;
}
static Paint blend(Paint a, Paint b, float t) { return {mix(a.alb, b.alb, t), mix(a.rough, b.rough, t), mix(a.damp, b.damp, t)}; }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	AT = nearest(p);
	if (AT.kind == 3) { Paint c = rock_paint(p, n, flow, ao, cave, edge); c.alb = c.alb * BLOCK[AT.id].tone * 0.8f; return c; }
	if (AT.kind == 2) {
		float t = 0.235f * (1.0f + 0.35f * gn(p * 30.0f, 672) + 0.25f * gn(V(RA * 260.0f, RF * 3.0f, 0.5f), 671)) * (0.55f + 0.55f * std::fabs(std::sin(RA * 62.0f + RF))) * mix(1.0f, 0.35f, cave);
		return {V(1.06f, 1.0f, 0.88f) * t, 0.93f, 0.45f};
	}
	float wet = step01(-0.62f, -0.92f, p.y);
	Paint c;
	if (AT.kind == 1) { c = bark_paint(p, ON, cave, edge); if (CORDS[ON.which].kind == 13) c.alb = c.alb * 1.35f; }
	else {
		tim q = frame(p);
		c = wood_paint(p, n, flow, cave, edge);
		float top = step01(-0.030f, -0.012f, p.y - deck(p.x)) * step01(0.4f, 0.8f, n.y), bk = barked(q) * (1.0f - top);
		if (bk > 0.0f) {
			float g = 1.0f + 0.35f * gn(V(q.a * 40.0f, q.t * 9.0f, q.b * 40.0f), 629) + 0.7f * edge;
			c = blend(c, {V(1.05f, 1.0f, 0.90f) * (0.115f * g * mix(1.0f, 0.25f, cave)), 0.95f, 0.40f}, bk);
		}
		if (top > 0.0f) {
			float worn = bell(q.a, 0.13f), h = hard(ringr(q), RINGW), film = step01(-0.10f, 0.35f, gn(V(p.x * 2.3f, 0, p.z * 5.0f), 662));
			float t = 0.200f * (0.65f + 0.55f * h) * (1.0f + 0.3f * gn(V(q.a * 150.0f, q.t * 4.0f, 0), 531)) * mix(1.0f, 0.4f, cave) * (1.0f + 0.5f * edge);
			c = blend(c, {V(1.03f, 1.0f, 0.93f) * t, mix(0.80f, 0.50f, std::fmax(worn, 0.6f * film)), 0.35f + 0.55f * film}, top);
		}
	}
	// 泡在水里的那一截：水线上一圈黑的，往上洇
	c.alb = c.alb * mix(1.0f, 0.45f, wet); c.damp = std::fmax(c.damp, 0.9f * wet); c.rough = mix(c.rough, 0.60f, wet);
	return c;
}
#include "kernels.hpp"
