// 压折的粗木：两米多长、比大腿粗的一根，让重东西压折了。长的那截几乎贴着地躺着，左头烂成一块块的；短的那截往右一头戗进泥里。
// 上头受拉的那一层没跟着断，从折口往回一米整片揭起来，头上撕成一把长茬，支在折口上头；底下受压的那面还连着。
// 影子：一条长长的缓坡，到头张开一张嘴、炸开一蓬刺，再陡地落下去。看不出原来是干什么的。
#include "core.hpp"
static const box BOX = {{-1.36f, -0.12f, -0.36f}, {1.34f, 1.16f, 0.62f}};
#include "erode.hpp"

static const float PITH[2] = {-0.020f, 0.028f};
static const float RINGW = 0.022f, RELIEF = 0.0062f;
static tim frame(v3 p);
static tim grain(v3 p);
static float damp_at(v3 p, const tim& q);
#define RAW
static float raw(v3 p, const tim& q);
static const knot KNOT[] = {{-0.84f, 66.0f, 0.027f}, {-1.36f, 128.0f, 0.020f}, {0.30f, 97.0f, 0.021f}, {0.58f, 46.0f, 0.017f}};
static const split SPLIT[] = {
	{ 96.0f, -1.66f, -0.72f, 0.0085f, 0.075f, 1},
	{ 44.0f, -1.30f, -0.30f, 0.0100f, 0.080f, 2},
	{ 80.0f,  0.06f,  0.78f, 0.0095f, 0.080f, 3},
	{128.0f,  0.10f,  0.66f, 0.0080f, 0.070f, 4},
	{-88.0f, -1.40f,  0.90f, 0.0090f, 0.070f, 6},
};
#include "timber.hpp"

// 两截各自的轴，在折口 K 碰头；t 都从左往右数，折口是 0。左边那截还分两片：底下的主身（0）、揭起来的上一层（1）；右边那截是 2
static const v3 K = {0.46f, 0.450f, -0.030f};
struct limb { v3 t, a, b; };
static limb limb_of(float pitch, float yaw, float roll) {                            // 往上翘、往镜头扭、顶面往镜头这边歪（弧度）
	v3 t = V(std::cos(pitch) * std::cos(yaw), std::sin(pitch), std::cos(pitch) * std::sin(yaw)), u = norm(V(0, 1, 0) - t * t.y), z = cross(t, u);
	return {t, u * std::cos(roll) + z * std::sin(roll), z * std::cos(roll) - u * std::sin(roll)};
}
static const limb LEFT = limb_of(0.165f, -0.060f, 0.16f), RIGHT = limb_of(-0.610f, 0.340f, 0.20f);
static const float PEEL = -1.04f;                                                    // 从这儿开始揭
static float lift(float t) { return 0.150f * std::pow(std::fmax(t - PEEL, 0.0f) / 1.04f, 1.75f); }
static tim arm(v3 p, int k) {
	const limb& s = k == 2 ? RIGHT : LEFT;
	v3 e = p - K;
	float t = dot(e, s.t), a = dot(e, s.a), b = dot(e, s.b);
	a += k == 2 ? -0.030f * sqr(t) : 0.020f * sqr(t);                                // 都有点弯
	if (k == 1) a -= lift(t);
	return {t, a, b + 0.010f * std::sin(t * 2.4f)};
}
static float stem(const tim& q, bool left) {                                        // 没断以前的粗木：两面砍平过，两面还留着圆的
	float th = std::atan2(q.b, q.a), w = 0.150f + 0.012f * gn(V(q.t * 1.6f, 0.5f, 0.5f), 1) - 0.010f * q.t;
	float end = left ? step01(-1.08f, -1.70f, q.t) : 0.0f;
	w *= 1.0f - 0.24f * end * (0.7f + 0.9f * gn(V(std::cos(th) * 2.2f, q.t * 2.4f, std::sin(th) * 2.2f), 3));
	float d = std::sqrt(sqr(q.a) + sqr(q.b * 1.06f)) - w;
	d = smax(d, std::fabs(q.a + 0.010f) - w * 0.84f, 0.022f);
	d += 0.0060f * chips(V(q.t * 0.45f, q.a, q.b), 0.110f, 5);
	d += 0.0120f * gullies({q.t + (left ? 3.0f : 7.0f), q.a, q.b});
	// 顺着纹整条揭掉的：右半截顶上一条，左半截朝镜头那面一条，两头都是撕的茬
	float u = left ? q.b : q.a, v = left ? q.a : q.b, deep = left ? 0.108f : 0.086f;
	float t0 = left ? -1.30f : 0.16f, t1 = left ? -0.62f : 0.56f, jag = spikes(v, u, 0.030f, 0.16f, left ? 91 : 92);
	float strip = std::fmin(std::fmin(q.t - t0 - jag, t1 + jag - q.t) * 0.35f, std::fmin(u - deep - 0.010f * gn(V(q.t * 3.0f, v * 9.0f, 0.5f), 93), (left ? 0.055f : 0.090f) - std::fabs(v - (left ? -0.030f : 0.015f) - 0.020f * gn(V(q.t * 2.0f, 0.5f, 0.5f), 94))));
	return smax(d, strip, 0.004f);
}
// 撕开的那一层面：顺着纹走，一级一级的，越靠折口揭得越薄
static float line(const tim& q) {
	float s = sat((q.t - PEEL) / 1.04f);
	return 0.028f + 0.038f * s + 0.011f * gn(V(q.t * 2.6f, 0.5f, q.b * 6.0f), 51) + 0.005f * gn(V(q.t * 9.0f, 1.5f, q.b * 21.0f), 52) + 0.007f * facets(V(q.t * 0.20f, q.a * 0.3f, q.b), 0.034f, 53);
}
// 折口：上头（受拉的那面）撕成长短不齐的厚茬，底下（受压的那面）齐着、挤成褶。揭起来的那一层撕得最长
static float ends(const tim& q, int k) {
	float a = q.a, b = q.b + 0.25f * q.a;
	if (k == 1) return q.t - 0.150f - 0.30f * q.b - spikes(a * 1.2f, b, 0.050f, 0.36f, 7) - 0.45f * spikes(a * 1.3f, b, 0.018f, 0.15f, 9);
	float up = step01(-0.07f, 0.08f, q.a), jag = spikes(a * 1.6f, b, 0.046f, 0.24f, k ? 8 : 6) + 0.45f * spikes(a * 1.6f, b, 0.018f, 0.13f, k ? 10 : 11);
	return (k ? -q.t : q.t) - mix(0.045f, k ? 0.045f : 0.060f, up) - up * jag - 0.02f * gn(V(q.a * 20.0f, 0.5f, q.b * 20.0f), 21);
}
// 撕起来的厚木片：根长在木头里，顺着纹往外戳，头上翘着。从哪儿（t, a, b）到哪儿，半宽、半厚
struct shard { int k; v3 from, to; float w, h; int seed; };
static const shard S[] = {
	{1, {-0.14f, 0.082f,  0.036f}, { 0.400f, 0.092f,  0.050f}, 0.048f, 0.0165f, 31},                // 最长的一片，别的都比它短一大截
	{1, {-0.08f, 0.090f, -0.058f}, { 0.215f, 0.118f, -0.080f}, 0.036f, 0.0140f, 32},
	{1, {-0.10f, 0.070f,  0.000f}, { 0.255f, 0.012f,  0.012f}, 0.026f, 0.0110f, 34},                // 揭下来一半，往下耷拉着的
	{0, {-0.26f, 0.040f,  0.070f}, { 0.165f, 0.100f,  0.112f}, 0.032f, 0.0130f, 33},
	{0, {-0.18f, 0.034f, -0.060f}, { 0.110f, 0.105f, -0.088f}, 0.026f, 0.0115f, 35},
	{2, { 0.26f, 0.072f,  0.064f}, {-0.165f, 0.124f,  0.078f}, 0.040f, 0.0150f, 36},                // 右截上对着戗回来的
	{2, { 0.20f, 0.076f, -0.058f}, {-0.070f, 0.142f, -0.074f}, 0.032f, 0.0135f, 38},
	{2, { 0.15f, 0.066f,  0.006f}, {-0.110f, 0.096f,  0.012f}, 0.024f, 0.0120f, 39},
};
static float shards(const tim& q, int k_) {
	float best = 9;
	for (const shard& s : S) if (s.k == k_) {
		v3 p = V(q.t, q.a, q.b), d = s.to - s.from, e = p - s.from;
		float l = len(d), u = dot(e, d) / (l * l);
		if (u < -0.3f || u > 1.15f) continue;
		v3 k = d * (1.0f / l), side_ = norm(cross(k, V(0, 1, 0.35f * (rnd1(1, s.seed) - 0.5f)))), top = cross(side_, k);
		float curl = 0.010f * std::sin(3.14159f * sat(u)) * (rnd1(2, s.seed) - 0.25f);                    // 差不多是直的，弯了就像须子
		float taper = 0.30f * step01(1.02f, 0.94f, u) + 0.70f * std::pow(sat(1.02f - u), 0.75f), a = dot(e, side_) + 0.004f * gn(V(u * 9.0f, 0.5f, (float)s.seed), 41), b = dot(e, top) - curl;
		float w = s.w * taper * (1.0f + 0.55f * gn(V(u * 6.0f, 2.5f, (float)s.seed), 42)), h = s.h * (0.45f + 0.55f * taper);
		float r = smax(std::fabs(a) - w, std::fabs(b) - h, 0.004f);
		best = std::fmin(best, smax(r, (u - 0.90f - spikes(a, b, 0.013f, 0.30f, s.seed + 60)) * l * 0.30f, 0.002f));
	}
	return best;
}
static float part(v3 p, int k, tim* at = nullptr) {
	tim q = arm(p, k);
	if (at) *at = q;
	if (k == 2 ? q.t < -0.30f : q.t > 0.62f) return 0.3f;
	if (k == 1 && q.t < PEEL) return 0.3f;
	float d = stem(q, k != 2);
	if (d > 0.25f) return d;
	d = cracks(d, q);
	d = smax(d, ends(q, k) * 0.32f, 0.003f);
	if (k == 0 && q.t > PEEL) d = smax(d, q.a - line(q) - 0.0025f, 0.003f);
	if (k == 1) d = smax(d, line(q) - q.a - 0.0025f, 0.003f);
	d = std::fmin(d, shards(q, k));
	float th = std::atan2(q.b, q.a);                                                    // 左头烂的，一块块缺着；右头扎在泥里
	if (k == 0) d = smax(d, (-1.70f - q.t + 0.05f * gn(V(std::cos(th) * 1.8f, 0.5f, std::sin(th) * 1.8f), 61) + 0.045f * facets(V(q.t, q.a, q.b), 0.075f, 62)) * 0.7f, 0.006f);
	if (k == 2) d = smax(d, q.t - 0.98f, 0.02f);
	return d;
}
struct place { v3 p; tim q; int k; float d; };
static const place& where(v3 p) {                                                    // 归哪一片
	static thread_local place o{{1e9f, 0, 0}, {0, 0, 0}, 0, 0};
	if (o.p.x == p.x && o.p.y == p.y && o.p.z == p.z) return o;
	o.p = p; o.d = 9;
	for (int k = 0; k < 3; k++) { tim q; float d = part(p, k, &q); if (d < o.d) { o.d = d; o.k = k; o.q = q; } }
	return o;
}
static tim frame(v3 p) { return where(p).q; }
static tim grain(v3 p) { return where(p).q; }
static float base(v3 p) {
	float d = where(p).d;
	// 底下受压的那面没断：纤维挤成几道褶，把两截连着
	v3 q = p - K - LEFT.a * -0.080f;
	float fold = len(V(q.x * 0.66f, q.y * 1.15f, q.z * 0.62f)) - 0.070f + 0.010f * std::sin(q.x * 95.0f + 9.0f * gn(p * 9.0f, 71)) + 0.010f * gn(p * V(20.0f, 20.0f, 6.0f), 72);
	return smin(d, fold, 0.018f);
}
static float damp_at(v3 p, const tim& q) {
	float low = step01(0.13f, 0.01f, p.y + 0.03f * gn(p * 5.0f, 81));
	float ends_ = where(p).k == 2 ? 0.0f : step01(-1.34f, -1.60f, q.t);
	return std::fmax(std::fmax(low, ends_), 0.30f * step01(0.10f, 0.0f, std::fabs(q.t)));
}
static float raw(v3 p, const tim& q) {
	int k = where(p).k;
	float s = shards(q, k), e = std::fabs(ends(q, k)), split_ = k < 2 && q.t > PEEL ? step01(0.012f, 0.003f, std::fabs(q.a - line(q))) : 0.0f;
	return std::fmax(0.8f * std::fmax(step01(0.010f, 0.002f, s), step01(0.05f, 0.01f, e) * step01(-0.08f, 0.05f, q.a)), 0.6f * split_);
}
static v3 along(v3 p) { return where(p).k == 2 ? RIGHT.t : LEFT.t; }

extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, 0.0036f, base, 3.0f);
	knock(G, 260, 0.007f, 0.026f, 11, [](v3 p, v3 n) {                                // 棱上顺着纹掉的长片。折口、揭起来的那层不敲，敲了就漏成洞
		const place& o = where(p);
		return step01(0.14f, 0.32f, std::fabs(o.q.t)) * (o.k == 1 ? 0.0f : 1.0f) * (n.y > -0.4f ? 1.0f : 0.3f) * (o.k == 0 && o.q.t > PEEL ? step01(0.030f, 0.060f, std::fabs(o.q.a - line(o.q))) : 1.0f);
	}, false, 1.0f, along);
	soften(G, 1, 0.35f, [](v3) { return 1.0f; });
	keep_big(G);
	redistance(G, 6);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.03f || d < -0.03f) return d;
	return wood_skin(p, d);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) { (void)ao; return wood_paint(p, n, flow, cave, edge); }
#include "kernels.hpp"
