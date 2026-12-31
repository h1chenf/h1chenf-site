// 只剩硬芯的木头：一根一尺半粗的大方料泡烂了大半。左头还是方的，往右外头那层一片片烂没了，只剩当中一根硬芯；
// 节疤比木头还硬，烂不掉，一轮一轮支棱在芯子外头。它们的头都断在从前那个方料的面上，所以看得出整根料原来有多粗。
// 整根料一直平平地趴在泥里没人动过：烂空的那截，芯子靠朝下的几根节疤垫着，往右慢慢塌下去，梢头挨着泥。
// 影子：左边一大截实的，往右忽然只剩一副骨头，底下透着亮。脚别做高、梢头别翘，不然像一只长脚的活物。
#define SHELTER 0.30f
#include "core.hpp"
static const box BOX = {{-1.62f, -0.13f, -0.60f}, {1.56f, 0.62f, 0.66f}};
#include "erode.hpp"

static const float PITH[2] = {0.0f, 0.0f};
static const float RINGW = 0.017f, RELIEF = 0.0058f;
static tim frame(v3 p);
static tim grain(v3 p) { return frame(p); }
static float damp_at(v3 p, const tim& q);
#define RAW
static float raw(v3 p, const tim& q);
static const knot KNOT[] = {{0.13f, 80.0f, 0.034f}, {0.52f, 196.0f, 0.030f}, {0.55f, 24.0f, 0.036f}, {0.57f, 112.0f, 0.033f}};
static const split SPLIT[] = {
	{ 72.0f, -0.05f, 0.92f, 0.0140f, 0.140f, 1},
	{118.0f,  0.08f, 1.00f, 0.0100f, 0.120f, 2},
	{ 20.0f,  0.06f, 0.98f, 0.0120f, 0.130f, 3},
	{-80.0f, -0.05f, 0.80f, 0.0100f, 0.100f, 4},
	{ 95.0f,  1.20f, 2.10f, 0.0075f, 0.044f, 5},
	{160.0f,  1.50f, 2.50f, 0.0065f, 0.036f, 6},
};
#include "timber.hpp"

// 芯子的走法：左边平着，没了外层的那截自己往下塌一点，梢头着地
static const int N = 64;
static const float LONG = 2.74f;
static v3 C[N + 1], T_[N + 1], A[N + 1], B[N + 1];
static void setup() {
	v3 c = V(-1.330f, 0.150f, 0.030f);
	for (int i = 0; i <= N; i++) {
		float t = i * LONG / N, s = t / LONG, free = step01(0.40f, 0.70f, s);
		float rise = 0.006f - 0.088f * free + free * (0.050f * std::sin(t * 6.3f) + 0.03f * std::sin(t * 13.0f)), yaw = 0.07f + free * 0.055f * std::sin(t * 5.1f + 1.0f);      // 方料是直的，芯子也就是直的，只有一点点拧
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
static float heart_r(float t) { return mix(0.098f, 0.044f, sat((t - 0.70f) / (LONG - 0.70f))); }
static float heart(const tim& q) {                                                  // 硬芯：顺着纹劈出来的几个长面，一道道筋拧着，粗细不匀
	float th = std::atan2(q.b, q.a) + 0.5f * q.t, r = heart_r(q.t);
	r *= 1.0f + 0.20f * gn(V(std::cos(th) * 1.6f, q.t * 4.5f, std::sin(th) * 1.6f), 11);
	float c = std::cos(0.6f * q.t), s = std::sin(0.6f * q.t), u = c * q.a + s * q.b, v = c * q.b - s * q.a;
	float d = std::sqrt(q.a * q.a + q.b * q.b) - r;
	d = smax(d, std::fmax(u * 0.92f + v * 0.39f, std::fmax(-u * 0.80f + v * 0.60f, -u * 0.35f - v * 0.94f)) - 0.80f * r, 0.006f);
	d += 0.0085f * chips(V(q.t * 0.22f + 0.030f * gn(V(q.a * 16.0f, q.b * 16.0f, q.t * 2.0f), 16), q.a, q.b), 0.050f, 14) + 0.0090f * gullies({q.t * 1.3f, q.a * 2.2f, q.b * 2.2f});
	return smax(d, (q.t - LONG + 0.16f - 0.75f * spikes(q.a, q.b, 0.022f, 0.26f, 13) - 0.3f * spikes(q.a, q.b, 0.010f, 0.09f, 17)) * 0.38f, 0.004f);
}
// 外头那层：还方着的那截，往右烂成一片片，越往右越薄
static const float HW = 0.225f, HH = 0.198f;
static float gone(const tim& q);                                                    // 大于 0 的地方烂没了
static float shell(const tim& q) {
	float w = HW * (1.0f + 0.05f * gn(V(q.t * 2.4f, 0.5f, 0.5f), 21)), h = HH * (1.0f + 0.05f * gn(V(q.t * 2.4f, 5.5f, 0.5f), 22));
	float d = smax(std::fabs(q.b) - w, std::fabs(q.a) - h, 0.020f);
	d = smax(d, 0.707f * (std::fabs(q.a) + std::fabs(q.b)) - 0.707f * (w + h) * 0.90f, 0.010f);
	d += 0.0090f * chips(V(q.t * 0.45f, q.a, q.b), 0.110f, 23) + 0.0130f * gullies({q.t + 2.0f, q.a, q.b});
	// 往右越烂越空：先是一道道长缺口，后来只剩几条长片，挂在节疤上
	d = smax(d, gone(q) * 0.036f, 0.0035f);
	// 芯子跟外层脱开了，靠断口那头张着一圈缝
	float gap = 0.028f * step01(0.45f, 0.90f, q.t);
	if (gap > 0) d = smax(d, heart_r(q.t) + gap - std::sqrt(q.a * q.a + q.b * q.b), 0.004f);
	// 左头烂的，一块块缺着
	d = smax(d, (0.050f - q.t + 0.06f * gn(V(q.a * 9.0f, 0.5f, q.b * 9.0f), 27) + 0.045f * facets(V(q.t, q.a, q.b), 0.080f, 28)) * 0.7f, 0.005f);
	return d;
}
static float stub(const tim& q) { return 0.075f - q.t + 0.03f * facets(V(q.t, q.a, q.b), 0.045f, 29); }
// 节疤：一轮三四根，都往梢上斜着长，越往外越粗；头断在从前方料的面上。t 从芯子哪儿长出来、朝哪边（度，0 朝上，90 朝镜头）、多粗、往梢上斜多少、断短了几成
struct peg { float t, ang, r, lean, left; int seed; float len; v3 p, d; };
static peg PEG[] = {
	{0.90f,  -22.0f, 0.0370f, 0.50f, 1.00f, 31, 0, {}, {}},
	{0.94f,   74.0f, 0.0330f, 0.58f, 0.84f, 32, 0, {}, {}},
	{0.89f, -112.0f, 0.0330f, 0.52f, 1.00f, 33, 0, {}, {}},
	{0.92f,  166.0f, 0.0350f, 0.30f, 0.95f, 34, 0, {}, {}},
	{1.24f,   40.0f, 0.0370f, 0.46f, 0.78f, 35, 0, {}, {}},
	{1.28f,   -9.0f, 0.0240f, 0.86f, 0.93f, 36, 0, {}, {}},
	{1.27f,  124.0f, 0.0270f, 0.60f, 0.52f, 37, 0, {}, {}},
	{1.23f, -168.0f, 0.0350f, 0.34f, 1.00f, 38, 0, {}, {}},
	{1.26f,  -78.0f, 0.0280f, 0.62f, 0.60f, 48, 0, {}, {}},
	{1.55f,   64.0f, 0.0160f, 0.70f, 0.50f, 41, 0, {}, {}},
	{1.79f,  -26.0f, 0.0350f, 0.60f, 1.00f, 39, 0, {}, {}},
	{1.83f,   92.0f, 0.0270f, 0.60f, 0.45f, 40, 0, {}, {}},
	{1.77f,  156.0f, 0.0290f, 0.26f, 1.00f, 43, 0, {}, {}},
	{1.80f, -124.0f, 0.0260f, 0.55f, 0.95f, 45, 0, {}, {}},
	{2.12f,   30.0f, 0.0250f, 0.90f, 0.72f, 46, 0, {}, {}},
	{2.09f,  174.0f, 0.0250f, 0.40f, 1.00f, 47, 0, {}, {}},
	{2.14f, -112.0f, 0.0200f, 0.60f, 0.70f, 49, 0, {}, {}},
};
static const int NPEG = sizeof(PEG) / sizeof(PEG[0]);
static float peg_d(v3 p, const tim& q, const peg& k, tim* at) {
	v3 e = p - k.p;
	float u = dot(e, k.d);
	v3 x = norm(cross(k.d, V(0.0f, 0.2f, 1.0f))), y = cross(x, k.d);
	float s = sat(u / k.len), sag = (0.020f + 0.050f * rnd(mixh(k.seed * 7 + 3))) * s * (1.0f - s);                              // 节疤不是直的，出来以后往上弯一点
	float a = dot(e, x) + 0.010f * gn(V(u * 9.0f, 0.5f, (float)k.seed), 45), b = dot(e, y) + sag + 0.010f * gn(V(u * 9.0f, 3.5f, (float)k.seed), 45);
	if (at) *at = {u + k.t * 3.0f + 5.0f, a, b};
	// 从芯子出来细，往外粗起来，露在外头的那截又让雨啃细了，像个梭子；带几道顺着长的棱；根上连着一圈鼓起来的木头
	float th = std::atan2(b, a), full = k.left < 0.98f ? 0.52f : 0.80f, r = k.r * mix(0.74f, 1.06f, step01(0.08f, 0.50f, s)) * mix(1.0f, full, step01(0.52f, 1.0f, s)) * (1.0f + 0.16f * gn(V(std::cos(th) * 1.8f, u * 5.0f, std::sin(th) * 1.8f + k.seed), 46) + 0.10f * gn(V(u * 16.0f, a * 30.0f, b * 30.0f), k.seed)) + 0.022f * sqr(sat(1.0f - (u - 0.05f) / 0.060f));
	float d = std::sqrt(a * a + b * b) - r;
	d += 0.0050f * step01(0.30f, 0.0f, std::fabs(gn(V(std::cos(th) * 2.6f, u * 3.0f, std::sin(th) * 2.6f + k.seed), 47))) * step01(0.05f, 0.25f, s);
	d = std::fmax(d, -u - 0.01f);
	if (k.left < 0.98f) return smax(d, (u - k.len + 0.045f - 0.9f * spikes(a, b, 0.011f, 0.075f, k.seed + 20) + 1.1f * (a * std::cos((float)k.seed) + b * std::sin((float)k.seed))) * 0.5f, 0.003f);      // 半路断的，茬子朝外
	return smax(d, std::fmax(std::fabs(q.a) - HH, std::fabs(q.b) - HW) + 0.004f + 0.005f * gn(p * 38.0f, k.seed + 60), 0.004f);     // 头都齐着从前那根料的面锯断的
}
static float gone(const tim& q) {
	if (q.t < 0.36f) return -9.0f;
	float th = std::atan2(q.b, q.a), m = 1.15f * gn(V(q.a * 11.0f, q.t * 1.5f, q.b * 11.0f), 24) + 0.60f * gn(V(q.a * 27.0f, q.t * 3.2f, q.b * 27.0f), 25) + 0.22f * gn(V(q.a * 70.0f, q.t * 7.0f, q.b * 70.0f), 26);
	float hold = 0;
	for (const peg& k : PEG) if (k.r > 0.018f) {                                       // 节疤像钉子一样把外层钉住了，挨着它的留得久
		float a = k.ang * 0.01745329f, side = -q.a * std::sin(a) + q.b * std::cos(a), out = q.a * std::cos(a) + q.b * std::sin(a);
		if (out > 0) hold = std::fmax(hold, bell(side, 0.040f) * bell(q.t - k.t - 0.6f * out, 0.13f));
	}
	float bias = 0.32f * std::cos(th - 2.7f);                                          // 底下那面潮，泡得软可没人碰，留得长些
	return mix(-1.5f, 1.05f, sat((q.t - 0.34f) / 0.90f)) + 0.60f * sat((q.t - 1.20f) / 0.5f) - m - 0.95f * hold * step01(1.60f, 1.25f, q.t) - bias;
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
	for (int i = 0; i < NPEG; i++) { if (len(p - PEG[i].p) > PEG[i].len + 0.12f) continue; tim g; float d = peg_d(p, q, PEG[i], &g); if (d < o.d) { o.d = d; o.k = 2 + i; o.q = g; } }
	return o;
}
static tim frame(v3 p) { return where(p).q; }
// 泥：左头陷得深，四周挤起来一圈；往右是薄薄一道淤泥，节疤的脚陷在里头。别一只脚一小坨，太阳一照就是一个个亮点子
static v3 FOOT_[8]; static int NFOOT = 0;
static float mud_y(v3 p) {
	float x = p.x + 0.05f * gn(p * V(2.0f, 0, 2.0f), 191), z = p.z - 0.03f - 0.07f * (p.x + 1.33f) + 0.03f * gn(p * V(3.0f, 0, 3.0f), 192);
	float side = std::fabs(z), wide = 0.230f, n = gn(p * V(3.4f, 0, 3.4f), 193);
	float y = 0.105f * step01(-0.05f, -1.15f, x) * (1.0f + 0.7f * n) * std::exp(-sqr(std::fmax(side - wide, 0.0f) / (0.110f + 0.03f * n))) + 0.050f * std::exp(-sqr((x + 1.42f) / 0.13f) - sqr(z / 0.25f));
	y += 0.012f * gn(p * V(7.0f, 0, 7.0f), 194) + 0.005f * gn(p * V(21.0f, 0, 21.0f), 195);
	float r = std::fmax(-1.25f - x, x + 0.52f), w = side - 0.33f;
	y -= 0.012f + 0.10f * step01(0.0f, 0.22f, std::fmax(r, w) + 0.10f * gn(p * V(2.6f, 0, 2.6f), 196));
	for (int i = 0; i < NFOOT; i++) {
		float q = std::sqrt(sqr(p.x - FOOT_[i].x) + sqr(p.z - FOOT_[i].z)) * (1.0f + 0.35f * gn(p * V(14.0f, 0, 14.0f), 197 + i));
		y = std::fmax(y, (0.020f + std::fmax(FOOT_[i].y, 0.0f)) * step01(0.170f, 0.020f, q) - 0.006f - 0.10f * step01(0.130f, 0.220f, q));      // 泥要够着脚
	}
	{                                                                                   // 从断口到梢头，底下积着一道淤泥，节疤的脚都陷在里头
		int i = clampf((p.x - C[0].x) / (LONG / N), 0, N);
		float u = step01(-0.62f, -0.30f, p.x) * step01(1.44f, 1.12f, p.x), w = std::fabs(p.z - C[i].z - 0.04f * gn(p * V(2.0f, 0, 2.0f), 187)) / (0.150f + 0.070f * gn(p * V(2.3f, 0, 2.3f), 188));
		y = std::fmax(y, (0.036f + 0.024f * gn(p * V(4.2f, 0, 4.2f), 190)) * std::exp(-w * w) * u - 0.012f - 0.09f * step01(0.9f, 1.7f, w + 1.2f * (1.0f - u) + 0.45f * gn(p * V(7.0f, 0, 7.0f), 189)));
	}
	return y;
}
static inline float mud_d(v3 p) { return (p.y - mud_y(p)) * 0.80f; }
static bool is_mud(v3 p) { return p.y < 0.20f && mud_d(p) < where(p).d; }
static float timber(v3 p);
static float base(v3 p) { return std::fmin(timber(p), mud_d(p)); }
static float timber(v3 p) {
	const place& o = where(p);
	float d = o.d;
	for (int i = 0; i < NPEG; i++) if (len(p - PEG[i].p) < 0.10f) { tim q = on(p); d = smin(d, smin(heart(q), peg_d(p, q, PEG[i], nullptr), 0.020f), 0.002f); }         // 节疤根上鼓一圈
	return d;
}
static float damp_at(v3 p, const tim& q) {
	float low = 0.70f * step01(0.09f, 0.01f, p.y - std::fmax(mud_y(p), 0.0f) + 0.03f * gn(p * 5.0f, 81));
	return std::fmax(low, where(p).k == 0 ? 0.80f * step01(0.22f, 0.04f, q.t) + 0.62f * step01(0.60f, 0.95f, q.t) : 0.0f);
}
static float raw(v3 p, const tim& q) { return 0.0f; }
static v3 along(v3 p) { tim q = on(p); return T_[(int)clampf(q.t / (LONG / N), 0, N)]; }
extern "C" void ready() {
	setup(); NFOOT = 0;
	for (peg& k : PEG) {
		int i = clampf(k.t / (LONG / N), 0, N - 1); float a = k.ang * 0.01745329f;
		k.p = C[i]; k.d = norm((A[i] * std::cos(a) + B[i] * std::sin(a)) + T_[i] * k.lean);
		float out = std::fmin(HH / std::fmax(std::fabs(std::cos(a)), 0.05f), HW / std::fmax(std::fabs(std::sin(a)), 0.05f));      // 往外走多远碰到从前的面
		k.len = k.left * out * std::sqrt(1.0f + k.lean * k.lean) + (k.left > 0.98f ? 0.03f : 0.0f);
		v3 e = k.p + k.d * (k.len - 0.02f);
		if (k.t > 0.95f && k.left > 0.98f && e.y < 0.090f && NFOOT < 8) FOOT_[NFOOT++] = e;
	}
}
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, 0.0040f, base, 2.5f);
	knock(G, 160, 0.006f, 0.022f, 12, [](v3 p, v3 n) { return where(p).k == 0 && !is_mud(p) ? step01(-0.06f, 0.05f, p.y) * (n.y > -0.4f ? 1.0f : 0.4f) : 0.0f; }, false, 1.0f, along);
	soften(G, 1, 0.35f, [](v3) { return 1.0f; });
	keep_big(G);
	redistance(G, 6);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
#include "mud.hpp"
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.03f || d < -0.03f) return d;
	return is_mud(p) ? mud_skin(p, d) : wood_skin(p, d);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) { (void)ao; return is_mud(p) ? mud_paint(p, n, flow, cave, edge) : wood_paint(p, n, flow, cave, edge); }
#include "kernels.hpp"
