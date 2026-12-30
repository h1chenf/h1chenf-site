// 只剩硬芯的木头：一根一尺来粗的方料泡烂了大半。左头还是方的，往右外头那层一片片烂没了，只剩当中一根硬芯；
// 节疤比木头还硬，烂不掉，一轮一轮支棱在芯子外头。它们的头都断在从前那个方料的面上，所以看得出整根料原来有多粗。
// 影子：左边一大截实的，往右忽然只剩一副骨头，斜着翘在半空。
#include "core.hpp"
static const box BOX = {{-1.20f, -0.14f, -0.40f}, {1.24f, 1.00f, 0.42f}};
#include "erode.hpp"

static const float PITH[2] = {0.0f, 0.0f};
static const float RINGW = 0.017f, RELIEF = 0.0058f;
static tim frame(v3 p);
static tim grain(v3 p) { return frame(p); }
static float damp_at(v3 p, const tim& q);
#define RAW
static float raw(v3 p, const tim& q);
static const knot KNOT[] = {{0.34f, 82.0f, 0.030f}, {0.37f, 196.0f, 0.026f}, {0.64f, 14.0f, 0.030f}, {0.66f, 112.0f, 0.027f}};
static const split SPLIT[] = {
	{ 72.0f, -0.05f, 0.86f, 0.0120f, 0.110f, 1},
	{118.0f,  0.08f, 1.02f, 0.0095f, 0.095f, 2},
	{ 20.0f,  0.10f, 0.98f, 0.0110f, 0.100f, 3},
	{-80.0f, -0.05f, 0.80f, 0.0095f, 0.080f, 4},
	{ 95.0f,  1.10f, 1.90f, 0.0070f, 0.036f, 5},
	{160.0f,  1.30f, 2.10f, 0.0060f, 0.030f, 6},
};
#include "timber.hpp"

// 芯子的走法：左头趴在泥里，慢慢抬起来，到右头翘着；身子有点拧、有点弯
static const int N = 64;
static const float LONG = 2.26f;
static v3 C[N + 1], T_[N + 1], A[N + 1], B[N + 1];
static void setup() {
	v3 c = V(-1.080f, 0.040f, 0.030f);
	for (int i = 0; i <= N; i++) {
		float t = i * LONG / N, s = t / LONG, free = step01(0.40f, 0.70f, s);
		float rise = 0.225f + free * (0.045f * std::sin(t * 6.3f) + 0.03f * std::sin(t * 13.0f)), yaw = 0.07f + free * 0.055f * std::sin(t * 5.1f + 1.0f);      // 方料是直的，芯子也就是直的，只有一点点拧
		v3 d = V(std::cos(rise) * std::cos(yaw), std::sin(rise), std::cos(rise) * std::sin(yaw)), u = norm(V(0, 1, 0) - d * d.y), z = cross(d, u);
		float o = 0.30f;                                                        // 整根往镜头这边歪十几度，看得见两面
		C[i] = c; T_[i] = d; A[i] = u * std::cos(o) + z * std::sin(o); B[i] = z * std::cos(o) - u * std::sin(o);
		c = c + d * (LONG / N);
	}
}
static tim on(v3 p) {
	float best = 1e9f, t = 0;
	for (int i = 0; i < N; i++) {
		v3 e = p - C[i], k = C[i + 1] - C[i];
		float u = dot(e, k) / dot(k, k);
		if (i > 0) u = std::fmax(u, 0.0f);
		if (i < N - 1) u = std::fmin(u, 1.0f);
		v3 q = e - k * clampf(u, 0.0f, 1.0f);
		float d = dot(q, q);
		if (d < best) { best = d; t = i + u; }
	}
	int i = clampf(std::floor(t), 0, N - 1); float u = t - i;
	v3 c = mix(C[i], C[i + 1], u), a = norm(mix(A[i], A[i + 1], sat(u))), b = norm(mix(B[i], B[i + 1], sat(u))), e = p - c;
	return {t * (LONG / N), dot(e, a), dot(e, b)};
}
static float heart_r(float t) { return mix(0.074f, 0.034f, sat((t - 0.80f) / (LONG - 0.80f))); }
static float heart(const tim& q) {                                                  // 硬芯：顺着纹劈出来的几个长面，一道道筋拧着，粗细不匀
	float th = std::atan2(q.b, q.a) + 0.5f * q.t, r = heart_r(q.t);
	r *= 1.0f + 0.20f * gn(V(std::cos(th) * 1.6f, q.t * 4.5f, std::sin(th) * 1.6f), 11);
	float c = std::cos(0.6f * q.t), s = std::sin(0.6f * q.t), u = c * q.a + s * q.b, v = c * q.b - s * q.a;
	float d = std::sqrt(q.a * q.a + q.b * q.b) - r;
	d = smax(d, std::fmax(u * 0.92f + v * 0.39f, std::fmax(-u * 0.80f + v * 0.60f, -u * 0.35f - v * 0.94f)) - 0.80f * r, 0.006f);
	d += 0.0110f * chips(V(q.t * 0.22f, q.a, q.b), 0.050f, 14) + 0.0090f * gullies({q.t * 1.3f, q.a * 2.2f, q.b * 2.2f});
	return smax(d, (q.t - LONG + 0.09f - 0.6f * spikes(q.a, q.b, 0.016f, 0.16f, 13)) * 0.4f, 0.004f);
}
// 外头那层：还方着的那截，往右烂成一片片，越往右越薄
static const float HW = 0.168f, HH = 0.150f;
static float gone(const tim& q);                                                    // 大于 0 的地方烂没了
static float shell(const tim& q) {
	float w = HW * (1.0f + 0.05f * gn(V(q.t * 2.4f, 0.5f, 0.5f), 21)), h = HH * (1.0f + 0.05f * gn(V(q.t * 2.4f, 5.5f, 0.5f), 22));
	float d = smax(std::fabs(q.b) - w, std::fabs(q.a) - h, 0.020f);
	d = smax(d, 0.707f * (std::fabs(q.a) + std::fabs(q.b)) - 0.707f * (w + h) * 0.90f, 0.010f);
	d += 0.0090f * chips(V(q.t * 0.45f, q.a, q.b), 0.110f, 23) + 0.0130f * gullies({q.t + 2.0f, q.a, q.b});
	// 往右越烂越空：先是一道道长缺口，后来只剩几条长片，挂在节疤上
	d = smax(d, gone(q) * 0.036f, 0.0035f);
	// 芯子跟外层脱开了，靠断口那头张着一圈缝
	float gap = 0.022f * step01(0.60f, 1.00f, q.t);
	if (gap > 0) d = smax(d, heart_r(q.t) + gap - std::sqrt(q.a * q.a + q.b * q.b), 0.004f);
	// 左头烂的，一块块缺着
	d = smax(d, (0.050f - q.t + 0.06f * gn(V(q.a * 9.0f, 0.5f, q.b * 9.0f), 27) + 0.045f * facets(V(q.t, q.a, q.b), 0.080f, 28)) * 0.7f, 0.005f);
	return d;
}
static float stub(const tim& q) { return 0.075f - q.t + 0.03f * facets(V(q.t, q.a, q.b), 0.045f, 29); }
// 节疤：一轮三四根，都往梢上斜着长，越往外越粗；头断在从前方料的面上。t 从芯子哪儿长出来、朝哪边（度，0 朝上，90 朝镜头）、多粗、往梢上斜多少、断短了几成
struct peg { float t, ang, r, lean, left; int seed; float len; v3 p, d; };
static peg PEG[] = {
	{1.11f,  -24.0f, 0.0270f, 0.58f, 1.00f, 31, 0, {}, {}},
	{1.13f,   66.0f, 0.0250f, 0.62f, 1.00f, 32, 0, {}, {}},
	{1.09f, -120.0f, 0.0250f, 0.55f, 1.00f, 33, 0, {}, {}},
	{1.12f,  158.0f, 0.0260f, 0.50f, 0.96f, 34, 0, {}, {}},
	{1.29f,   12.0f, 0.0150f, 0.70f, 0.55f, 41, 0, {}, {}},
	{1.46f,   20.0f, 0.0250f, 0.66f, 1.00f, 35, 0, {}, {}},
	{1.49f,  118.0f, 0.0230f, 0.60f, 0.90f, 36, 0, {}, {}},
	{1.47f, -152.0f, 0.0240f, 0.56f, 1.00f, 37, 0, {}, {}},
	{1.44f,  -68.0f, 0.0200f, 0.66f, 0.62f, 38, 0, {}, {}},
	{1.66f, -176.0f, 0.0140f, 0.60f, 0.50f, 42, 0, {}, {}},
	{1.79f,  -34.0f, 0.0220f, 0.70f, 1.00f, 39, 0, {}, {}},
	{1.82f,   84.0f, 0.0200f, 0.66f, 0.80f, 40, 0, {}, {}},
	{1.80f, -158.0f, 0.0210f, 0.60f, 0.92f, 43, 0, {}, {}},
	{2.04f,   28.0f, 0.0150f, 0.74f, 0.60f, 44, 0, {}, {}},
};
static const int NPEG = sizeof(PEG) / sizeof(PEG[0]);
static float peg_d(v3 p, const peg& k, tim* at) {
	v3 e = p - k.p;
	float u = dot(e, k.d);
	v3 x = norm(cross(k.d, V(0.0f, 0.2f, 1.0f))), y = cross(x, k.d);
	float a = dot(e, x) + 0.006f * gn(V(u * 11.0f, 0.5f, (float)k.seed), 45), b = dot(e, y) + 0.006f * gn(V(u * 11.0f, 3.5f, (float)k.seed), 45), s = sat(u / k.len);
	if (at) *at = {u + k.t * 3.0f + 5.0f, a, b};
	float r = k.r * mix(0.80f, 1.0f, step01(0.2f, 0.7f, s)) * mix(1.0f, 0.62f, step01(0.72f, 1.02f, s)) * (1.0f + 0.22f * gn(V(u * 14.0f, a * 26.0f, b * 26.0f), k.seed)) + 0.016f * sqr(sat(1.0f - (u - 0.03f) / 0.045f));
	float d = std::sqrt(a * a + b * b) - r;
	d = std::fmax(d, -u - 0.01f);
	return smax(d, (u - k.len + 0.010f - 0.5f * spikes(a, b, 0.011f, 0.05f, k.seed + 20)) * 0.5f, 0.003f);
}
static float gone(const tim& q) {
	if (q.t < 0.55f) return -9.0f;
	float th = std::atan2(q.b, q.a), m = 1.15f * gn(V(q.a * 11.0f, q.t * 1.5f, q.b * 11.0f), 24) + 0.60f * gn(V(q.a * 27.0f, q.t * 3.2f, q.b * 27.0f), 25) + 0.22f * gn(V(q.a * 70.0f, q.t * 7.0f, q.b * 70.0f), 26);
	float hold = 0;
	for (const peg& k : PEG) if (k.r > 0.018f) {                                       // 节疤像钉子一样把外层钉住了，挨着它的留得久
		float a = k.ang * 0.01745329f, side = -q.a * std::sin(a) + q.b * std::cos(a), out = q.a * std::cos(a) + q.b * std::sin(a);
		if (out > 0) hold = std::fmax(hold, bell(side, 0.040f) * bell(q.t - k.t - 0.6f * out, 0.13f));
	}
	float bias = 0.32f * std::cos(th - 2.7f);                                          // 底下那面潮，泡得软可没人碰，留得长些
	return mix(-1.5f, 1.05f, sat((q.t - 0.50f) / 0.95f)) + 0.60f * sat((q.t - 1.45f) / 0.5f) - m - 0.95f * hold * step01(1.62f, 1.34f, q.t) - bias;
}
struct place { v3 p; tim q; int k; float d; };
static const place& where(v3 p) {                                                   // 0 外层，1 芯子，2 往后是节疤
	static thread_local place o{{1e9f, 0, 0}, {0, 0, 0}, 0, 0};
	if (o.p.x == p.x && o.p.y == p.y && o.p.z == p.z) return o;
	o.p = p;
	tim q = on(p); float s = shell(q), h = heart(q);
	s = s > 0.25f ? s : cracks(s, q);
	h = smax(h, stub(q) * 0.7f, 0.004f);
	o.q = q; o.k = s < h ? 0 : 1; o.d = std::fmin(s, h);
	for (int i = 0; i < NPEG; i++) { if (len(p - PEG[i].p) > PEG[i].len + 0.12f) continue; tim g; float d = peg_d(p, PEG[i], &g); if (d < o.d) { o.d = d; o.k = 2 + i; o.q = g; } }
	return o;
}
static tim frame(v3 p) { return where(p).q; }
static float base(v3 p) {
	const place& o = where(p);
	float d = o.d;
	for (int i = 0; i < NPEG; i++) if (len(p - PEG[i].p) < 0.10f) d = smin(d, smin(heart(on(p)), peg_d(p, PEG[i], nullptr), 0.018f), 0.002f);         // 节疤根上鼓一圈
	return d;
}
static float damp_at(v3 p, const tim& q) {
	float low = step01(0.11f, 0.01f, p.y + 0.03f * gn(p * 5.0f, 81));
	return std::fmax(low, where(p).k == 0 ? 0.80f * step01(0.22f, 0.04f, q.t) + 0.62f * step01(0.72f, 1.05f, q.t) : 0.0f);
}
static float raw(v3 p, const tim& q) { return 0.0f; }
static v3 along(v3 p) { tim q = on(p); return T_[(int)clampf(q.t / (LONG / N), 0, N)]; }
extern "C" void ready() {
	setup();
	for (peg& k : PEG) {
		int i = clampf(k.t / (LONG / N), 0, N - 1); float a = k.ang * 0.01745329f;
		k.p = C[i]; k.d = norm((A[i] * std::cos(a) + B[i] * std::sin(a)) + T_[i] * k.lean);
		float out = std::fmin(HH / std::fmax(std::fabs(std::cos(a)), 0.05f), HW / std::fmax(std::fabs(std::sin(a)), 0.05f));      // 往外走多远碰到从前的面
		k.len = k.left * out * std::sqrt(1.0f + k.lean * k.lean);
	}
}
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, 0.0036f, base, 2.5f);
	knock(G, 160, 0.006f, 0.022f, 12, [](v3 p, v3 n) { return where(p).k == 0 ? step01(-0.06f, 0.05f, p.y) * (n.y > -0.4f ? 1.0f : 0.4f) : 0.0f; }, false, 1.0f, along);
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
