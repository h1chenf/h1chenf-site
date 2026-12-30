// 撕成两股的厚板：右头深深扎在泥里，斜着往左上戳出来，半当中顺着木纹撕开，像一把断了的叉。上头那股笔直，一直戳到天上，顶上还是当年锯平的板头；
// 下头那股从撕口上硬折下去，半道就断了。口子里还有两条木丝两头连着。撕口朝着逆光，一道一道的茬都亮。
// 它没有自己立着：根埋在土里半尺，歪过去的那边泥让它撅起来一道，另一边拉开一条缝；左边肚子底下塞着一块石头顶着，右前脚上还压着一块。
// 板边留着两个钉子眼，往下淌出黑印子。看不出原来是干什么的。
#include "core.hpp"
static const box BOX = {{-1.22f, -0.14f, -0.48f}, {1.10f, 1.74f, 0.56f}};
#include "erode.hpp"

static const float PITH[2] = {0.030f, -0.190f};                                     // 芯子在板子后头：板面上是一道一道近乎平行的纹
static const float RINGW = 0.019f, RELIEF = 0.0058f;
static tim frame(v3 p);
static tim grain(v3 p) { return frame(p); }
static float damp_at(v3 p, const tim& q);
#define RAW
static float raw(v3 p, const tim& q);
static const knot KNOT[] = {{1.52f, 62.0f, 0.021f}, {1.20f, 118.0f, 0.019f}, {0.24f, 96.0f, 0.024f}};
static const split SPLIT[] = {
	{ 66.0f, 0.02f, 0.66f, 0.0065f, 0.036f, 1},
	{108.0f, 0.18f, 1.02f, 0.0065f, 0.055f, 2},
	{ 48.0f, 1.10f, 1.90f, 0.0065f, 0.050f, 3},
	{ 72.0f, 1.66f, 2.30f, 0.0085f, 0.046f, 4},
	{-70.0f, 0.86f, 1.84f, 0.0065f, 0.040f, 5},
};
#include "timber.hpp"

// 两股各顺着自己的弯走：每一步朝哪边（上下、前后）、板面歪了多少，一段一段接起来。没撕开的那截两股走的是同一条线
static const int N = 90;
static const float W = 0.172f, H = 0.046f, FORK = 0.86f;                                        // 半边板子多宽、半厚、从哪儿撕开
struct strand { float end; v3 c[N + 1], t[N + 1], a[N + 1], b[N + 1]; float step; };
static strand UP_, DOWN_;
static float key(const float (*k)[2], int n, float t) {
	if (t <= k[0][0]) return k[0][1];
	for (int i = 1; i < n; i++) if (t < k[i][0]) return mix(k[i - 1][1], k[i][1], step01(k[i - 1][0], k[i][0], t));
	return k[n - 1][1];
}
static void lay(strand& s, float end, const float (*rise)[2], int nr, const float (*yaw)[2], int ny, const float (*roll)[2], int no) {
	s.end = end; s.step = end / N;
	v3 c = V(0.640f, -0.350f, 0.0f);                                                    // 埋进土里半尺多
	for (int i = 0; i <= N; i++) {
		float t = i * s.step, r = key(rise, nr, t) * 0.01745329f, y = key(yaw, ny, t) * 0.01745329f, o = key(roll, no, t) * 0.01745329f;
		v3 d = V(-std::cos(r) * std::cos(y), std::sin(r), std::cos(r) * std::sin(y)), u = norm(V(0, 1, 0) - d * d.y), z = cross(u, d);      // u 是朝上的那条板边，z 朝镜头
		s.c[i] = c; s.t[i] = d; s.a[i] = u * std::cos(o) + z * std::sin(o); s.b[i] = z * std::cos(o) - u * std::sin(o);                   // o 大于 0：上边那条板边往镜头这边歪，看得见它亮
		c = c + d * s.step;
	}
}
static void setup() {
	static const float ur[][2] = {{0.80f, 52.0f}, {1.00f, 54.5f}, {1.60f, 55.0f}, {2.40f, 55.0f}}, uy[][2] = {{0.70f, 0.0f}, {1.10f, -6.0f}, {2.4f, -8.0f}}, uo[][2] = {{0.0f, 16.0f}, {0.80f, 18.0f}, {2.40f, 25.0f}};
	static const float dr[][2] = {{0.885f, 52.0f}, {0.925f, 21.0f}, {1.26f, 20.0f}, {1.30f, 14.0f}, {1.60f, 13.0f}}, dy[][2] = {{0.82f, 0.0f}, {0.96f, 9.0f}, {1.60f, 10.0f}}, dn[][2] = {{0.0f, 16.0f}, {0.80f, 18.0f}, {1.00f, 23.0f}, {1.50f, 26.0f}};
	lay(UP_, 2.40f, ur, 4, uy, 3, uo, 3);
	lay(DOWN_, 1.66f, dr, 5, dy, 3, dn, 4);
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
static v3 spot(const strand& s, float t, float a, float b) {                         // 股上的一点在世界里是哪儿
	float f = clampf(t / s.step, 0, N - 0.001f); int i = f; float u = f - i;
	return mix(s.c[i], s.c[i + 1], u) + mix(s.a[i], s.a[i + 1], u) * a + mix(s.b[i], s.b[i + 1], u) * b;
}
// 撕开的那道线：顺着纹走，歪着往板子里斜，带着一级一级的碴
static float tear(const tim& q) {
	return 0.012f + 0.030f * gn(V(q.t * 1.7f, 0.5f, 0.5f), 11) + 0.013f * gn(V(q.t * 6.0f, 1.5f, 0.5f), 12) - 0.05f * q.b + 0.014f * facets(V(q.t * 0.20f, q.a * 0.4f, q.b), 0.024f, 13) + 0.006f * gn(V(q.t * 5.0f, 2.5f, q.b * 60.0f), 14);
}
static float board(const tim& q, bool up) {
	float w = W * (1.0f + 0.022f * gn(V(q.t * 1.8f, 0.5f, 0.5f), 1)), h = H * (1.0f + 0.08f * gn(V(q.t * 2.3f, q.a * 3.0f, 0.5f), 2));        // 锯出来的板：两条边是直的，两股都不越长越细
	float hi = up ? w + 0.004f * gn(V(q.t * 4.0f, 3.5f, q.b * 9.0f), 3) : tear(q) - 0.0015f, lo = up ? tear(q) + 0.0015f : -w + 0.004f * gn(V(q.t * 4.0f, 5.5f, q.b * 9.0f), 4);
	float d = smax(std::fmax(q.a - hi, lo - q.a), std::fabs(q.b) - h, 0.007f);
	d += 0.0040f * chips(V(q.t * 0.45f, q.a, q.b), 0.085f, 5);
	d += 0.0060f * gullies({q.t + 5.0f, q.a, q.b});
	return d;
}
// 钉子眼：两个，钉子早没了，眼让锈撑大了
static float nails(const tim& q) {
	float r = 9;
	for (int i = 0; i < 2; i++) { float t = q.t - (i ? 0.63f : 0.42f), a = q.a - (i ? 0.098f : 0.082f); r = std::fmin(r, std::sqrt(t * t * 0.7f + a * a) - 0.0068f - 0.0015f * i); }
	return r;
}
struct shard { bool up; v3 from, to; float w, h; int seed; };                        // 口子里、断头上翘着的木片：（t, a, b）
static const shard S[] = {
	{true,  {0.98f, 0.030f,  0.020f}, {1.420f, -0.052f,  0.040f}, 0.021f, 0.0095f, 31},             // 从长股底下撕下来的，垂在口子里
	{true,  {1.70f, 0.046f, -0.012f}, {2.060f, -0.030f, -0.030f}, 0.018f, 0.0085f, 34},
	{false, {0.98f, -0.016f, 0.016f}, {1.270f, 0.044f,  0.024f}, 0.026f, 0.0110f, 33},             // 短股上头戗起来的
	{false, {0.70f, -0.128f, 0.024f}, {0.935f, -0.158f,  0.036f}, 0.022f, 0.0100f, 38},             // 折口底下戗出来的两根
	{false, {1.10f, -0.140f, 0.010f}, {0.915f, -0.172f,  0.004f}, 0.017f, 0.0090f, 39},
	{false, {1.10f, -0.080f, 0.034f}, {1.500f, -0.060f, 0.064f}, 0.030f, 0.0085f, 35},
};
static float shards(const tim& q, bool up) {
	float best = 9;
	for (const shard& s : S) if (s.up == up) {
		v3 p = V(q.t, q.a, q.b), d = s.to - s.from, e = p - s.from;
		float l = len(d), u = dot(e, d) / (l * l);
		if (u < -0.3f || u > 1.1f) continue;
		v3 k = d * (1.0f / l), x = norm(cross(k, V(0, 1, 0.5f * (rnd1(1, s.seed) - 0.5f)))), y = cross(x, k);
		float curl = 0.010f * std::sin(3.14159f * sat(u)) * (rnd1(2, s.seed) - 0.3f), taper = 0.30f * step01(1.02f, 0.94f, u) + 0.70f * std::pow(sat(1.02f - u), 0.75f);
		float a = dot(e, x) + 0.004f * gn(V(u * 9.0f, 0.5f, (float)s.seed), 41), b = dot(e, y) - curl;
		float r = smax(std::fabs(a) - s.w * taper * (1.0f + 0.55f * gn(V(u * 6.0f, 2.5f, (float)s.seed), 42)), std::fabs(b) - s.h * (0.45f + 0.55f * taper), 0.004f);
		best = std::fmin(best, smax(r, (u - 0.90f - spikes(a, b, 0.012f, 0.28f, s.seed + 60)) * l * 0.30f, 0.002f));
	}
	return best;
}
// 口子里还连着的木丝：一头在长股底下，一头在短股的茬上，绷得差不多直。broke 大于 0 的已经断了，断在那儿
struct tie { float t0, a0, b0, t1, a1, b1, w, h, broke; int seed; v3 p, q, m; };
static tie TIE[] = {
	{1.10f, 0.026f,  0.014f, 1.02f, 0.000f,  0.016f, 0.0185f, 0.0080f, 0.0f, 71, {}, {}, {}},
	{1.30f, 0.024f, -0.014f, 1.16f, 0.004f, -0.012f, 0.0150f, 0.0075f, 0.0f, 72, {}, {}, {}},
};
static float ties(v3 p, v3* along_ = nullptr) {
	float best = 9;
	for (const tie& k : TIE) {
		if (len(p - k.m) > 0.40f) continue;
		v3 d = k.q - k.p; float l = len(d), u = sat(dot(p - k.p, d) / (l * l));
		v3 t = d * (1.0f / l), c = k.p + d * u + V(0, -0.10f * l * 4.0f * u * (1.0f - u) * (k.broke > 0 ? 1.6f : 0.5f), 0), e = p - c, z = norm(cross(t, V(0.2f, 0, 1))), x = cross(z, t);
		float thin = 1.0f + 0.9f * sqr(2.0f * u - 1.0f) + 0.35f * gn(V(u * 7.0f, 0.5f, (float)k.seed), 43);
		float r = smax(std::fabs(dot(e, z)) - k.h * thin, std::fabs(dot(e, x)) - k.w * thin, 0.003f);
		r = std::fmax(r, std::fabs(dot(e, t)) - 0.02f);
		if (k.broke > 0) r = smax(r, 0.020f + 0.4f * spikes(dot(e, x), dot(e, z), 0.008f, 0.09f, k.seed) - std::fabs(u - k.broke) * l, 0.002f);
		if (r < best) { best = r; if (along_) *along_ = t; }
	}
	return best;
}
static float tip(const tim& q, bool up) {                                            // 两股的头：长股是锯平的老板头，角上磕掉一块；短股杵断的
	return up ? std::fmax(q.t - 2.10f - 0.05f * q.a - 0.006f * gn(V(q.a * 16.0f, q.b * 16.0f, 0.5f), 21), 0.70f * (q.t - 2.075f) + 0.72f * (0.040f - q.a) - 0.010f * facets(V(q.t, q.a, q.b), 0.030f, 22)) / 0.32f * 0.8f
	          : q.t - 1.50f + 0.5f * (q.a + 0.08f) - spikes(q.a, q.b, 0.048f, 0.22f, 23) - 0.4f * spikes(q.a, q.b, 0.017f, 0.08f, 24);
}
// 短股折下去的那儿：硬木头不会像橡皮那样弯。上头那半边（受拉的）横着扯断了，断口一根根长短不齐，越往撕口那边张得越开；底下半边挤着，还连着
static v3 FOLD, ACROSS;                                                              // 折口在哪儿、两截的当中朝哪边
static float crease(v3 p, const tim& q) {
	float in = tear(q) - q.a, u = dot(p - FOLD, ACROSS), side = u > 0 ? 1.0f : 0.0f, fibre = q.a / 0.0140f + 0.7f * gn(V(q.b * 26.0f, side * 9.0f, 0.5f), 91);
	float jag = 0.050f * rnd1((int)std::floor(fibre), 92 + (int)side) + 0.010f * gn(V(q.a * 70.0f, q.b * 50.0f, side), 93);
	float gap = 0.0015f + 0.150f * std::fmax(0.105f - in, 0.0f) + jag * step01(0.115f, 0.070f, in);
	return std::fmax(std::fabs(u) - gap, in - 0.115f - 0.02f * gn(V(q.b * 30.0f, 0.5f, 0.5f), 94));
}
static float strand_d(v3 p, bool up, tim* at = nullptr) {
	tim q = on(up ? UP_ : DOWN_, p);
	if (at) *at = q;
	float d = board(q, up);
	if (d > 0.25f) return d;
	d = cracks(d, q);
	d = smax(d, -nails(q), 0.003f);
	if (!up) d = smax(d, -crease(p, q) * 0.7f, 0.002f);
	if (up) for (int i = 0; i < 2; i++) d = smax(d, 0.0032f * step01(1.88f + 0.09f * i, 2.10f, q.t) * (1.2f - 0.4f * i) - std::fabs(q.a - (0.078f + 0.050f * i) - 0.006f * gn(V(q.t * 9.0f, 0.5f, i * 3.0f), 28) - 0.10f * q.b * (i - 1)), 0.0015f);      // 板头上几道往里走的干裂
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
static float wood_d(v3 p) { return std::fmin(std::fmin(strand_d(p, true), strand_d(p, false)), ties(p)); }
// 脚下的两块石头：大的塞在板子肚子底下，斜面正好贴着板子；小的压在右前脚上。再就是一两块碎的
struct lump { v3 at, r; float yaw, pitch, roll; };
static const lump L[] = {
	{{-0.005f, 0.050f, 0.015f}, {0.190f, 0.100f, 0.165f},  0.26f,  0.06f,  0.46f},          // 左头扎进泥里，不然薄薄一片翘着接天光，亮得像张纸
	{{ 0.520f, 0.062f, 0.190f}, {0.128f, 0.074f, 0.092f}, -0.42f, -0.46f, -0.24f},
	{{ 0.800f, 0.012f, 0.120f}, {0.062f, 0.045f, 0.055f},  0.60f,  0.15f,  0.22f},
	{{-0.215f, 0.004f, 0.190f}, {0.052f, 0.036f, 0.046f}, -0.40f,  0.20f, -0.15f},
};
static float stones(v3 p, int* which = nullptr) {
	float d = 9.0f;
	for (int i = 0; i < 4; i++) {
		if (len(p - L[i].at) > 0.42f) continue;
		v3 g = into(p - L[i].at, L[i].yaw, L[i].pitch, L[i].roll);
		float r = L[i].r.y, h = brick(g, L[i].r, 0.009f);
		if (h < 0.12f) {
			h = smax(h, dot(norm(V(0.75f, 0.62f, 0.25f * (i - 1))), g) - 0.92f * L[i].r.x, 0.008f);
			h += 0.26f * r * facets(g + V(i * 2.3f, 0, 0), L[i].r.x * 1.1f, 165 + i) + 0.09f * r * facets(g, L[i].r.x * 0.4f, 185 + i) - 0.10f * r * strata(g.y + 3.0f * i, g, 0.055f, 175 + i, 0.3f);
		}
		if (h < d) { d = h; if (which) *which = i; }
	}
	return d;
}
static float mud_y(v3 p) {
	auto hill = [&](float x, float z, float rx, float rz) { return std::exp(-sqr((p.x - x) / rx) - sqr((p.z - z) / rz)); };
	float r = len(V((p.x - 0.30f) * 0.92f, 0, p.z * 1.42f)) + 0.09f * gn(p * V(2.4f, 0, 2.4f), 191);
	float y = 0.048f * hill(0.36f, 0.0f, 0.34f, 0.26f) + 0.050f * hill(0.205f, -0.02f, 0.085f, 0.17f) + 0.066f * hill(-0.175f, 0.01f, 0.110f, 0.170f) - 0.075f * hill(0.735f, 0.0f, 0.050f, 0.13f) + 0.020f * hill(0.82f, 0.0f, 0.07f, 0.16f);
	return y - 0.012f + 0.020f * gn(p * V(5.0f, 0, 5.0f), 192) + 0.008f * gn(p * V(15.0f, 0, 15.0f), 193) - 0.10f * step01(0.44f, 0.72f, r);
}
static float ground_d(v3 p) { return smin(stones(p), (p.y - mud_y(p)) * 0.8f, 0.016f); }
static float base(v3 p) { return std::fmin(wood_d(p), ground_d(p)); }
static bool is_rock(v3 p) { return p.y < 0.34f && ground_d(p) < wood_d(p); }
static bool is_mud(v3 p) { return p.y < 0.16f && (p.y - mud_y(p)) * 0.8f < stones(p); }
static float damp_at(v3 p, const tim& q) {
	float low = step01(0.20f, 0.02f, p.y + 0.04f * gn(p * 5.0f, 81));
	float rust = step01(0.030f, 0.004f, nails(q)) + 0.85f * step01(0.012f, 0.003f, std::fabs(q.t - 0.42f + 0.006f * gn(V(q.a * 30.0f, 0.5f, 0.5f), 82)) * 0.8f) * step01(0.082f, 0.070f, q.a) * step01(-0.10f, 0.05f, q.a)
	           + 0.85f * step01(0.012f, 0.003f, std::fabs(q.t - 0.63f + 0.006f * gn(V(q.a * 30.0f, 2.5f, 0.5f), 82)) * 0.8f) * step01(0.098f, 0.085f, q.a) * step01(-0.12f, 0.03f, q.a);
	return std::fmax(std::fmax(low, 0.70f * sat(rust)), 0.55f * step01(2.02f, 2.12f, q.t + 0.03f * gn(V(q.a * 40.0f, q.t * 3.0f, q.b * 40.0f), 83)));
}
static float raw(v3 p, const tim& q) {
	const place& o = where(p);
	float on_tear = step01(0.012f, 0.003f, std::fabs(q.a - tear(q))) * step01(FORK - 0.12f, FORK + 0.10f, q.t);
	return 0.75f * std::fmax(std::fmax(on_tear, step01(0.008f, 0.002f, std::fmin(shards(q, o.up), ties(p)))), o.up ? 0.0f : step01(0.06f, 0.01f, std::fabs(tip(q, false))));
}
static v3 along(v3 p) { const place& o = where(p); const strand& s = o.up ? UP_ : DOWN_; return s.t[(int)clampf(o.q.t / s.step, 0, N)]; }

extern "C" void ready() {
	setup();
	int k = (int)(0.905f / DOWN_.step); FOLD = DOWN_.c[k]; ACROSS = norm(DOWN_.t[k - 5] + DOWN_.t[k + 5]);
	for (tie& k : TIE) { k.p = spot(UP_, k.t0, k.a0, k.b0); k.q = spot(DOWN_, k.t1, k.a1, k.b1); k.m = (k.p + k.q) * 0.5f; }
}
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, 0.0036f, base, 2.5f);
	knock(G, 220, 0.006f, 0.018f, 12, [](v3 p, v3 n) {
		if (is_rock(p)) return 0.0f;
		const place& o = where(p);
		float seam = step01(0.035f, 0.060f, std::fabs(o.q.a - tear(o.q))) + step01(FORK + 0.10f, FORK + 0.25f, o.q.t);       // 没撕开的那截，缝边上不敲，敲了就漏成洞
		return step01(-0.06f, 0.05f, p.y) * (n.y > -0.4f ? 1.0f : 0.4f) * sat(seam) * step01(0.010f, 0.030f, ties(p));
	}, false, 1.0f, along);
	knock(G, 90, 0.008f, 0.034f, 13, [](v3 p, v3 n) { return is_rock(p) && stones(p) < 0.010f && p.y > 0.0f && n.y > -0.5f ? 1.0f : 0.0f; });
	soften(G, 1, 0.35f, [](v3) { return 1.0f; });
	keep_big(G);
	redistance(G, 6);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
// 石头那几样：跟别的石灰岩一个底子
static float bed(v3 p) { return p.y + 0.12f * p.x + 0.05f * p.z; }
static float fresh(v3 p) { (void)p; return 0.0f; }
static const crack CRACK[] = {{norm(V(0.80f, 0.30f, 0.52f)), 0.115f, 0.020f, 0.9f, 141}};
static const seam SEAM[] = {{0.120f, 0.010f, 0.012f, 171}};
static const float LOW = 0.085f;
#define FOOT(p) ((p).y - mud_y(p))
static const inkline INK[] = {{1, 0.0f, 0.0f, 0.0f, 0.0f, 1}};
static float crown(v3 p) { (void)p; return 0.0f; }
static float sore(v3 p) { return 0.25f; }
static const float FILM = 0.5f;
static const float PITS = 0.55f;
#define OWN_SKIN
#include "limestone.hpp"
#include "mud.hpp"
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.03f || d < -0.03f) return d;
	return is_rock(p) ? (is_mud(p) ? mud_skin(p, d) : rock_skin(p)) : wood_skin(p, d);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	if (!is_rock(p)) return wood_paint(p, n, flow, cave, edge);
	if (is_mud(p)) return mud_paint(p, n, flow, cave, edge);
	Paint c = rock_paint(p, n, flow, ao, cave, edge);
	if (p.x < -0.12f) c.alb = c.alb * 0.70f;                                                  // 最左边那颗小石子正好接着天光，糊一层泥压暗
	return c;
}
#include "kernels.hpp"
