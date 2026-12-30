// 撕成两股的厚板：一头深深扎在泥里，斜着往右上戳出来，当中顺着木纹撕开，两股岔着，像一把断了的叉。
// 长的那股快到头的地方又折了，头上那截连着一层皮耷拉下来，板面翻到迎光的那边；短的那股半道就断了。口子里还连着几条木丝。看不出原来是干什么的。
#include "core.hpp"
static const box BOX = {{-0.98f, -0.16f, -0.36f}, {1.16f, 1.24f, 0.36f}};
#include "erode.hpp"

static const float PITH[2] = {0.030f, -0.190f};                                     // 芯子在板子后头：板面上是一道一道近乎平行的纹
static const float RINGW = 0.019f, RELIEF = 0.0058f;
static tim frame(v3 p);
static tim grain(v3 p) { return frame(p); }
static float damp_at(v3 p, const tim& q);
#define RAW
static float raw(v3 p, const tim& q);
static const knot KNOT[] = {{0.46f, 64.0f, 0.026f}, {1.22f, 60.0f, 0.020f}, {0.98f, 118.0f, 0.018f}};
static const split SPLIT[] = {
	{ 66.0f, 0.02f, 0.62f, 0.0065f, 0.036f, 1},
	{108.0f, 0.18f, 0.92f, 0.0065f, 0.055f, 2},
	{ 48.0f, 0.95f, 1.54f, 0.0060f, 0.050f, 3},
	{ 70.0f, 1.66f, 1.98f, 0.0050f, 0.040f, 4},
	{-70.0f, 0.86f, 1.54f, 0.0065f, 0.040f, 5},
};
#include "timber.hpp"

// 两股各顺着自己的弯走：每一步朝哪边（上下、前后）、板面拧了多少，一段一段接起来。没撕开的那截两股走的是同一条线
static const int N = 84;
static const float W = 0.172f, H = 0.044f, FORK = 0.78f, KINK = 1.60f;                           // 半边板子多宽、半厚、从哪儿撕开
struct strand { float end; v3 c[N + 1], t[N + 1], a[N + 1], b[N + 1]; float step; };
static strand UP_, DOWN_;
static float key(const float (*k)[2], int n, float t) {
	if (t <= k[0][0]) return k[0][1];
	for (int i = 1; i < n; i++) if (t < k[i][0]) return mix(k[i - 1][1], k[i][1], step01(k[i - 1][0], k[i][0], t));
	return k[n - 1][1];
}
static void lay(strand& s, float end, const float (*rise)[2], int nr, const float (*yaw)[2], int ny, const float (*roll)[2], int no) {
	s.end = end; s.step = end / N;
	v3 c = V(-0.780f, -0.210f, 0.0f);
	for (int i = 0; i <= N; i++) {
		float t = i * s.step, r = key(rise, nr, t) * 0.01745329f, y = key(yaw, ny, t) * 0.01745329f, o = key(roll, no, t) * 0.01745329f;
		v3 d = V(std::cos(r) * std::cos(y), std::sin(r), std::cos(r) * std::sin(y)), u = norm(V(0, 1, 0) - d * d.y), z = cross(d, u);
		s.c[i] = c; s.t[i] = d; s.a[i] = u * std::cos(o) - z * std::sin(o); s.b[i] = z * std::cos(o) + u * std::sin(o);
		c = c + d * s.step;
	}
}
static void setup() {
	static const float ur[][2] = {{0.70f, 35.0f}, {0.96f, 44.0f}, {1.30f, 46.0f}, {KINK - 0.035f, 43.0f}, {KINK + 0.035f, -27.0f}, {2.06f, -33.0f}}, uy[][2] = {{0.70f, 0.0f}, {1.00f, -7.0f}, {KINK, -7.0f}, {KINK + 0.05f, 16.0f}}, uo[][2] = {{0.0f, 12.0f}, {0.80f, 15.0f}, {1.50f, 24.0f}, {KINK - 0.03f, 26.0f}, {KINK + 0.05f, 56.0f}, {2.06f, 62.0f}};
	static const float dr[][2] = {{0.70f, 35.0f}, {0.94f, 19.0f}, {1.40f, 15.0f}}, dy[][2] = {{0.70f, 0.0f}, {0.98f, 9.0f}, {1.40f, 10.0f}}, dn[][2] = {{0.0f, 12.0f}, {0.80f, 15.0f}, {1.40f, 6.0f}};
	lay(UP_, 2.06f, ur, 6, uy, 4, uo, 6);
	lay(DOWN_, 1.50f, dr, 3, dy, 3, dn, 3);
}
static tim on(const strand& s, v3 p) {
	float best = 1e9f, t = 0;
	for (int i = 0; i < N; i++) {
		v3 e = p - s.c[i], k = s.c[i + 1] - s.c[i];
		float u = dot(e, k) / dot(k, k);
		if (i > 0) u = std::fmax(u, 0.0f);
		if (i < N - 1) u = std::fmin(u, 1.0f);
		v3 q = e - k * clampf(u, 0.0f, 1.0f);
		float d = dot(q, q);
		if (d < best) { best = d; t = i + u; }
	}
	int i = clampf(std::floor(t), 0, N - 1); float u = t - i;
	v3 c = mix(s.c[i], s.c[i + 1], u), a = norm(mix(s.a[i], s.a[i + 1], sat(u))), b = norm(mix(s.b[i], s.b[i + 1], sat(u)));
	v3 e = p - c;
	return {t * s.step, dot(e, a), dot(e, b)};
}
// 撕开的那道线：顺着纹走，歪着往板子里斜，带着一级一级的碴
static float tear(const tim& q) {
	return 0.018f + 0.030f * gn(V(q.t * 1.7f, 0.5f, 0.5f), 11) + 0.011f * gn(V(q.t * 6.0f, 1.5f, 0.5f), 12) + 0.30f * q.b + 0.010f * facets(V(q.t * 0.22f, q.a, q.b), 0.030f, 13);
}
static float board(const tim& q, bool up) {
	float w = W * (1.0f + 0.05f * gn(V(q.t * 1.8f, 0.5f, 0.5f), 1)), h = H * (1.0f - 0.10f * q.t + 0.10f * gn(V(q.t * 2.3f, q.a * 3.0f, 0.5f), 2));
	float slim = up ? 0.18f * step01(1.00f, 1.60f, q.t) + 0.16f * step01(1.62f, 2.0f, q.t) : 0.24f * step01(0.85f, 1.40f, q.t);          // 越往头上撕得越窄
	float hi = up ? w * (1.0f - slim) + 0.010f * gn(V(q.t * 4.0f, 3.5f, q.b * 9.0f), 3) : tear(q) - 0.0015f, lo = up ? tear(q) + 0.0015f + 0.008f * step01(1.0f, 1.9f, q.t) : -w * (1.0f - slim * 0.6f) + 0.010f * gn(V(q.t * 4.0f, 5.5f, q.b * 9.0f), 4);
	h *= 1.0f - (up ? 0.34f : 0.10f) * step01(1.00f, 2.00f, q.t);
	float d = smax(std::fmax(q.a - hi, lo - q.a), std::fabs(q.b) - h, 0.007f);
	d += 0.0040f * chips(V(q.t * 0.45f, q.a, q.b), 0.085f, 5);
	d += 0.0085f * gullies({q.t + 5.0f, q.a, q.b});
	return d;
}
struct shard { bool up; v3 from, to; float w, h; int seed; };                        // 口子里、断头上翘着的木片：（t, a, b）
static const shard S[] = {
	{true,  {0.80f, 0.024f,  0.010f}, {1.240f, -0.028f,  0.026f}, 0.021f, 0.0095f, 31},             // 从长股底下撕下来的一条，垂在口子里
	{true,  {1.30f, 0.104f,  0.012f}, {1.570f, 0.176f,  0.022f}, 0.024f, 0.0100f, 32},             // 折口上头戗出来的，两边对着
	{true,  {1.36f, 0.080f, -0.022f}, {1.585f, 0.118f, -0.044f}, 0.020f, 0.0085f, 36},
	{true,  {1.84f, 0.070f,  0.006f}, {1.645f, 0.142f,  0.010f}, 0.019f, 0.0085f, 37},
	{false, {0.70f, 0.000f,  0.020f}, {1.000f, 0.088f,  0.036f}, 0.024f, 0.0100f, 33},             // 短股上头戗起来的
	{false, {0.92f, -0.060f, 0.034f}, {1.300f, -0.030f, 0.062f}, 0.030f, 0.0075f, 35},
};
static float shards(const tim& q, bool up) {
	float best = 9;
	for (const shard& s : S) if (s.up == up) {
		v3 p = V(q.t, q.a, q.b), d = s.to - s.from, e = p - s.from;
		float l = len(d), u = dot(e, d) / (l * l);
		if (u < -0.3f || u > 1.1f) continue;
		v3 k = d * (1.0f / l), x = norm(cross(k, V(0, 1, 0.5f * (rnd1(1, s.seed) - 0.5f)))), y = cross(x, k);
		float curl = 0.022f * std::sin(3.14159f * sat(u)) * (rnd1(2, s.seed) - 0.3f), taper = 0.30f * step01(1.02f, 0.94f, u) + 0.70f * std::pow(sat(1.02f - u), 0.75f);
		float a = dot(e, x) + 0.004f * gn(V(u * 9.0f, 0.5f, (float)s.seed), 41), b = dot(e, y) - curl;
		float r = smax(std::fabs(a) - s.w * taper * (1.0f + 0.55f * gn(V(u * 6.0f, 2.5f, (float)s.seed), 42)), std::fabs(b) - s.h * (0.45f + 0.55f * taper), 0.004f);
		best = std::fmin(best, smax(r, (u - 0.90f - spikes(a, b, 0.012f, 0.28f, s.seed + 60)) * l * 0.30f, 0.002f));
	}
	return best;
}
static float tip(const tim& q, bool up) {                                            // 断头：长股撕成一把，短股杵断的
	return up ? q.t - 1.96f - 0.9f * (q.a - 0.10f) - spikes(q.a, q.b, 0.030f, 0.26f, 21) - 0.4f * spikes(q.a, q.b, 0.012f, 0.12f, 22)
	          : q.t - 1.36f + 0.5f * (q.a + 0.08f) - spikes(q.a, q.b, 0.034f, 0.17f, 23) - 0.4f * spikes(q.a, q.b, 0.013f, 0.09f, 24);
}
// 长股折的那儿：上沿（受拉的）撕开一个豁，茬子对着茬子；底下一层皮还连着
static float snap(const tim& q) {
	float a = q.a - 0.070f - 0.012f * gn(V(q.b * 30.0f, q.t * 9.0f, 0.5f), 26), jag = q.t < KINK ? 25 : 27;
	return smax(std::fabs(q.t - KINK) - 0.012f - 0.55f * std::fmax(a, 0.0f) - 0.9f * std::fmax(spikes(q.a * 1.3f, q.b, 0.026f, 0.14f, (int)jag), -0.03f), -a, 0.004f);
}
static float strand_d(v3 p, bool up, tim* at = nullptr) {
	tim q = on(up ? UP_ : DOWN_, p);
	if (at) *at = q;
	float d = board(q, up);
	if (d > 0.25f) return d;
	d = cracks(d, q);
	if (up) d = smax(d, -snap(q) * 0.45f, 0.003f);
	d = smax(d, tip(q, up) * 0.32f, 0.003f);
	d = std::fmin(d, shards(q, up));
	return smax(d, -q.t - 0.02f, 0.01f);
}
struct place { v3 p; tim q; bool up; };
static const place& where(v3 p) {                                                    // 归哪一股
	static thread_local place o{{1e9f, 0, 0}, {0, 0, 0}, true};
	if (o.p.x == p.x && o.p.y == p.y && o.p.z == p.z) return o;
	tim a, b; float da = strand_d(p, true, &a), db = strand_d(p, false, &b);
	o.p = p; o.up = da < db; o.q = o.up ? a : b;
	return o;
}
static tim frame(v3 p) { const place& o = where(p); return o.q; }
static float base(v3 p) { return std::fmin(strand_d(p, true), strand_d(p, false)); }
static float damp_at(v3 p, const tim& q) {
	float low = step01(0.20f, 0.02f, p.y + 0.04f * gn(p * 5.0f, 81));
	return std::fmax(low, 0.65f * std::fmax(step01(1.80f, 2.0f, q.t), step01(0.05f, 0.0f, std::fabs(q.a - tear(q))) * step01(0.70f, 0.95f, q.t)));
}
static float raw(v3 p, const tim& q) {
	const place& o = where(p);
	float on_tear = step01(0.010f, 0.002f, std::fabs(q.a - tear(q))) * step01(FORK - 0.10f, FORK + 0.10f, q.t);
	return 0.75f * std::fmax(std::fmax(on_tear, step01(0.008f, 0.002f, shards(q, o.up))), step01(0.06f, 0.01f, std::fabs(tip(q, o.up))));
}
static v3 along(v3 p) { const place& o = where(p); const strand& s = o.up ? UP_ : DOWN_; return s.t[(int)clampf(o.q.t / s.step, 0, N)]; }

extern "C" void ready() { setup(); }
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, 0.0034f, base, 2.5f);
	knock(G, 200, 0.006f, 0.018f, 12, [](v3 p, v3 n) {
		const place& o = where(p);
		float seam = step01(0.035f, 0.060f, std::fabs(o.q.a - tear(o.q))) + step01(FORK + 0.10f, FORK + 0.25f, o.q.t);       // 没撕开的那截，缝边上不敲，敲了就漏成洞
		return step01(-0.06f, 0.05f, p.y) * (n.y > -0.4f ? 1.0f : 0.4f) * sat(seam) * step01(0.08f, 0.16f, std::fabs(o.q.t - KINK) + (o.up ? 0.0f : 1.0f));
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
