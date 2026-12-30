// 压折的粗木：两米七长、比大腿粗的一根，当中让什么压折了，没全断：底下还连着，上头一把长茬炸开。两头着地，折的地方拱起来，像个很扁的“人”字。
// 看不出原来是干什么的。左半截从折口往回裂开一道长缝，上头那片翘起来；左头烂成一块块的陷在泥里，右头是一道老断口。
#include "core.hpp"
static const box BOX = {{-1.46f, -0.10f, -0.36f}, {1.44f, 0.92f, 0.36f}};
#include "erode.hpp"

static const float PITH[2] = {-0.020f, 0.028f};
static const float RINGW = 0.022f, RELIEF = 0.0062f;
static tim frame(v3 p);
static tim grain(v3 p);
static float damp_at(v3 p, const tim& q);
#define RAW
static float raw(v3 p, const tim& q);
static const knot KNOT[] = {{-0.84f, 66.0f, 0.027f}, {-1.28f, 128.0f, 0.020f}, {0.52f, 97.0f, 0.023f}, {0.80f, 40.0f, 0.018f}};
static const split SPLIT[] = {
	{ 96.0f, -1.62f, -0.62f, 0.0085f, 0.075f, 1},
	{ 30.0f, -1.20f, -0.10f, 0.0110f, 0.090f, 2},
	{ 80.0f,  0.12f,  0.96f, 0.0095f, 0.080f, 3},
	{142.0f,  0.25f,  1.02f, 0.0080f, 0.070f, 4},
	{-88.0f, -1.40f,  0.90f, 0.0090f, 0.070f, 6},
};
#include "timber.hpp"

// 两半截各自的轴：左边那截从左头爬上来，右边那截从右头爬上来，在 KX 那儿碰头。t 都是从左往右数，折口是 0
static const float KX = 0.30f, KY = 0.445f;
static const float LA = 0.200f, RA = -0.400f;                                    // 各翘多少（弧度）
static tim arm(v3 p, bool left) {
	float r = left ? LA : RA, x = p.x - KX, y = p.y - KY, c = std::cos(r), s = std::sin(r);
	float t = x * c + y * s, a = -x * s + y * c;
	a += left ? 0.020f * sqr(t) : -0.030f * sqr(t);                                  // 都有点弯
	return {t, a, p.z + (left ? 0.055f : -0.035f) * t + 0.010f * std::sin(t * 2.4f)};
}
static float stem(const tim& q, bool left) {                                        // 没断以前的粗木：两面砍平过，两面还留着圆的
	float th = std::atan2(q.b, q.a), w = 0.150f + 0.012f * gn(V(q.t * 1.6f, 0.5f, 0.5f), 1) - 0.010f * q.t;
	float end = left ? step01(-1.05f, -1.66f, q.t) : step01(0.66f, 1.04f, q.t);
	w *= 1.0f - 0.24f * end * (0.7f + 0.9f * gn(V(std::cos(th) * 2.2f, q.t * 2.4f, std::sin(th) * 2.2f), 3));
	float d = std::sqrt(sqr(q.a) + sqr(q.b * 1.06f)) - w;
	d = smax(d, std::fabs(q.a + 0.010f) - w * 0.84f, 0.022f);
	d += 0.0060f * chips(V(q.t * 0.45f, q.a, q.b), 0.110f, 5);
	d += 0.0120f * gullies({q.t + (left ? 3.0f : 7.0f), q.a, q.b});
	// 顺着纹整条揭掉的：右半截顶上一条，左半截朝镜头那面一条，两头都是撕的茬
	float u = left ? q.b : q.a, v = left ? q.a : q.b, deep = left ? 0.108f : 0.086f;
	float t0 = left ? -1.12f : 0.20f, t1 = left ? -0.42f : 0.70f, jag = spikes(v, u, 0.030f, 0.16f, left ? 91 : 92);
	float strip = std::fmin(std::fmin(q.t - t0 - jag, t1 + jag - q.t) * 0.35f, std::fmin(u - deep - 0.010f * gn(V(q.t * 3.0f, v * 9.0f, 0.5f), 93), (left ? 0.055f : 0.090f) - std::fabs(v - (left ? -0.020f : 0.015f) - 0.020f * gn(V(q.t * 2.0f, 0.5f, 0.5f), 94))));
	return smax(d, strip, 0.004f);
}
// 折口：上头（受拉的那面）撕成一排长短不齐的厚茬，越靠外皮越长；底下（受压的那面）齐着、挤成褶
static float ends(const tim& q, bool left) {
	float up = step01(-0.07f, 0.10f, q.a), a = q.a, b = q.b + 0.25f * q.a;
	float jag = spikes(a * 1.6f, b, 0.052f, 0.34f, left ? 7 : 8) + 0.45f * spikes(a * 1.6f, b, 0.020f, 0.16f, left ? 9 : 10);
	float reach = left ? mix(0.050f, 0.110f, up) : mix(0.050f, 0.030f, up);
	return (left ? q.t : -q.t) - reach - up * jag - 0.02f * gn(V(q.a * 20.0f, 0.5f, q.b * 20.0f), 21);
}
// 撕起来的厚木片：根长在木头里，顺着纹往外戳，头上翘着。从哪儿（t, a, b）到哪儿，半宽、半厚
struct shard { bool left; v3 from, to; float w, h; int seed; };
static const shard S[] = {
	{true,  {-0.26f, 0.092f,  0.030f}, {0.360f, 0.128f,  0.050f}, 0.046f, 0.0170f, 31},
	{true,  {-0.20f, 0.098f, -0.055f}, {0.225f, 0.178f, -0.075f}, 0.036f, 0.0135f, 32},
	{true,  {-0.14f, 0.040f,  0.098f}, {0.190f, 0.050f,  0.128f}, 0.030f, 0.0130f, 33},
	{true,  {-0.08f, 0.112f,  0.005f}, {0.120f, 0.210f,  0.012f}, 0.022f, 0.0100f, 35},
	{false, { 0.22f, 0.070f,  0.075f}, {-0.175f, 0.140f,  0.085f}, 0.034f, 0.0140f, 36},
	{false, { 0.18f, 0.074f, -0.060f}, {-0.110f, 0.160f, -0.080f}, 0.028f, 0.0120f, 38},
};
static float shards(const tim& q, bool left, float* along = nullptr) {
	float best = 9;
	for (const shard& s : S) if (s.left == left) {
		v3 p = V(q.t, q.a, q.b), d = s.to - s.from, e = p - s.from;
		float l = len(d), u = dot(e, d) / (l * l);
		if (u < -0.3f || u > 1.15f) continue;
		v3 k = d * (1.0f / l), side_ = norm(cross(k, V(0, 1, 0.35f * (rnd1(1, s.seed) - 0.5f)))), top = cross(side_, k);
		float curl = 0.028f * std::sin(3.14159f * sat(u)) * (rnd1(2, s.seed) - 0.25f);                    // 微微弓着
		float taper = 0.30f * step01(1.02f, 0.94f, u) + 0.70f * std::pow(sat(1.02f - u), 0.75f), a = dot(e, side_) + 0.004f * gn(V(u * 9.0f, 0.5f, (float)s.seed), 41), b = dot(e, top) - curl;
		float w = s.w * taper * (1.0f + 0.55f * gn(V(u * 6.0f, 2.5f, (float)s.seed), 42)), h = s.h * (0.45f + 0.55f * taper);
		float r = smax(std::fabs(a) - w, std::fabs(b) - h, 0.004f);
		r = smax(r, (u - 0.90f - spikes(a, b, 0.013f, 0.30f, s.seed + 60)) * l * 0.30f, 0.002f);
		if (r < best) { best = r; if (along) *along = u; }
	}
	return best;
}
// 左半截从折口往回裂开：上头一片翘起来，越靠折口张得越大
static float gape(const tim& q) {
	float t = sat((q.t + 0.98f) / 1.05f), open = 0.002f + 0.036f * t * t;
	return std::fabs(q.a - 0.030f - 0.055f * t - 0.012f * gn(V(q.t * 2.6f, 0.5f, q.b * 5.0f), 51) - 0.004f * gn(V(q.t * 11.0f, 1.5f, q.b * 16.0f), 52)) - open * step01(-1.02f, -0.80f, q.t);
}
static float half_d(v3 p, bool left, bool skin_ = true) {
	tim q = arm(p, left);
	if (left ? q.t > 0.55f : q.t < -0.30f) return 0.3f;
	float d = stem(q, left);
	if (skin_) d = cracks(d, q);
	d = smax(d, ends(q, left) * 0.32f, 0.003f);
	if (left) d = smax(d, -gape(q), 0.004f);
	d = std::fmin(d, shards(q, left));
	// 两头：左头烂的，一块块缺着；右头斜着断的
	float th = std::atan2(q.b, q.a);
	if (left) d = smax(d, (-1.66f - q.t + 0.05f * gn(V(std::cos(th) * 1.8f, 0.5f, std::sin(th) * 1.8f), 61) + 0.045f * facets(V(q.t, q.a, q.b), 0.075f, 62)) * 0.7f, 0.006f);
	else d = smax(d, (q.t - 1.03f + 0.70f * q.a - 0.25f * q.b - spikes(q.a, q.b, 0.036f, 0.13f, 63)) * 0.40f, 0.004f);
	return d;
}
static bool is_left(v3 p) { return half_d(p, true, false) < half_d(p, false, false); }
static tim frame(v3 p) { return arm(p, p.x < KX - 0.24f ? true : (p.x > KX + 0.42f ? false : is_left(p))); }
static tim grain(v3 p) { return frame(p); }
static float base(v3 p) {
	float a = p.x < KX + 0.55f ? half_d(p, true) : 9, b = p.x > KX - 0.40f ? half_d(p, false) : 9;
	float d = std::fmin(a, b);
	// 底下受压的那面没断：纤维挤成几道褶，把两截连着
	v3 q = V(p.x - KX + 0.01f, p.y - KY + 0.075f, p.z);
	float fold = len(V(q.x * 0.62f, q.y * 1.15f, q.z * 0.62f)) - 0.075f + 0.011f * std::sin(q.x * 95.0f + 9.0f * gn(p * 9.0f, 71)) + 0.010f * gn(p * V(20.0f, 20.0f, 6.0f), 72);
	return smin(d, fold, 0.018f);
}
static float damp_at(v3 p, const tim& q) {
	float low = step01(0.13f, 0.01f, p.y + 0.03f * gn(p * 5.0f, 81));
	float ends_ = std::fmax(step01(-1.30f, -1.56f, q.t), 0.7f * step01(0.80f, 1.00f, q.t));
	return std::fmax(std::fmax(low, ends_), 0.35f * step01(0.10f, 0.0f, std::fabs(q.t)));
}
static float raw(v3 p, const tim& q) {
	bool left = q.t < 0 ? true : half_d(p, true, false) < half_d(p, false, false);
	float s = shards(q, left), e = std::fabs(ends(q, left));
	return 0.8f * std::fmax(step01(0.010f, 0.002f, s), step01(0.05f, 0.01f, e) * step01(-0.08f, 0.05f, q.a));
}
static v3 along(v3 p) { float r = p.x < KX ? LA : RA; return V(std::cos(r), std::sin(r), 0.0f); }

extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, 0.0036f, base, 3.0f);
	knock(G, 260, 0.007f, 0.026f, 11, [](v3 p, v3 n) { float x = std::fabs(p.x - KX); return step01(0.10f, 0.30f, x) * (n.y > -0.4f ? 1.0f : 0.3f); }, false, 1.0f, along);      // 棱上顺着纹掉的长片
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
