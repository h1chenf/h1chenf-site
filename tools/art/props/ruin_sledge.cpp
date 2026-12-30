// 陷在半路的石头橇：拉石头用的木橇，两根天生弯头的粗木头并着，横着绑几根档；上头一块刚凿出毛坯的方石头。
// 橇头栽进泥里，屁股翘起来，石头往前滑，顶在横档上，再也拖不动了。人把绳子扯断，走了。
// 影子靠橇头认：前头两根弯木头翘起来一米一，一前一后错开，头上横绑一根木头连着，拖绳就拴在横木当中，断了，垂下来拖在地上；石头又短又高，朝天的那个大角崩没了，不是一口长箱子。石头身上什么也不绑。
// 屁股底下还垫着一根滚木。
#include "core.hpp"
#ifndef LEAN
#define LEAN 9.0f
#endif
static const box BOX = {{-1.86f, -0.14f, -1.10f}, {2.16f, 1.62f, 1.26f}};
#ifndef CELL
#define CELL 0.0062f
#endif
#include "erode.hpp"
#define WOODY
#define MARKS
#define EXTRA
#ifndef WASH
#define WASH 0.12f
#endif
#define NICKS 40
enum { BLOCK = 9951 };
#define prepare rained_on               // 淋雨那套照走，走完把刚凿出来的石头的棱补利，见 prepare()
#include "rubble.hpp"
#undef prepare

// 橇自己的位置（平着、朝右）换成陷下去以后的：绕着头往前栽 15 度，再朝镜头拧 14 度。数写死，摆石头那会儿还没得算
static v3 sunk(v3 p) {
	const float c = 0.96593f, s = 0.25882f, C = 0.97030f, S = 0.24192f, x = 0.9f + (p.x - 0.9f) * c + p.y * s, y = p.y * c - (p.x - 0.9f) * s;
	return V(x * C - p.z * S - 0.28f, y - 0.13f, x * S + p.z * C - 0.10f);
}
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed != BLOCK) return d;
	// 毛坯：每面拿尖镐斜着剔过一遍，一道一道的沟，深浅不匀
	const float a = std::fabs(q.x) / s.r.x, b = std::fabs(q.y) / s.r.y, c = std::fabs(q.z) / s.r.z;
	const v3 f = c >= a && c >= b ? V(q.x, q.y, 1.3f) : (a >= b ? V(q.z, q.y, 5.1f) : V(q.x, q.z, 9.7f));
	const float w = (f.x * 0.50f + f.y * 0.87f) / 0.052f + 0.9f * gn(V(f.x * 3.0f, f.y * 3.0f, f.z), 701), k = w - std::floor(w);
	d += 0.0085f * std::pow(1.0f - std::fabs(2.0f * k - 1.0f), 1.5f) * step01(-0.45f, 0.20f, gn(V(std::floor(w) * 1.37f, (f.x * 0.87f - f.y * 0.50f) * 4.0f, f.z), 702)) + 0.010f * facets(u, 0.20f, 703);
	// 从石层上劈下来的那一排楔眼，留了半边：在前脸的上沿
	const float x = q.x - 0.10f, n = std::floor(x / 0.115f + 0.5f), e = x - n * 0.115f + 0.005f * gn(V(n * 3.1f, 0.5f, 0.5f), 551), deep = 0.095f + 0.040f * rnd1((int)n + 40, 8891);
	if (n > -4 && n < 4) d = smax(d, -std::fmax(std::hypot(e, q.z - s.r.z + 0.012f) - 0.027f, s.r.y - deep - q.y), 0.004f);
	return d;
}
static void lay() {
	{	// 石头：长一米零四、高八十六，长不到高的一又四分之一
		ash& s = crag(V(0.355f, 0.712f, 0.0f), V(0.54f, 0.44f, 0.42f), {{V(1, 0.05f, 0.06f), 0.515f}, {V(-1, 0.07f, -0.05f), 0.525f}, {V(0.05f, 0.955f, 0.255f), 0.418f}, {V(-0.04f, -1, 0), 0.430f}, {V(0.04f, 0.06f, 1), 0.400f}, {V(0, 0.05f, -1), 0.400f},
			{V(-0.72f, 0.68f, 0.14f), 0.425f}, {V(0.60f, -0.42f, 0.66f), 0.600f}, {V(0.45f, 0.70f, -0.55f), 0.640f}}, BLOCK);
		s.wear = 0.006f; s.tone = 0.86f; s.grime = 0.5f;
		swing(s, V(0.9f, 0, 0), 0, 0, -15.0f, V(0, 0, 0)); swing(s, V(0, 0, 0), -14.0f, 0, 0, V(-0.28f, -0.13f, -0.10f)); swing(s, s.at, 0, LEAN, 0, V(0, 0.025f, 0)); }      // 顶面往镜头这边斜二十来度，接得到右后上方来的光
	// 橇头前面拱起来的泥里翻出来的石头，垫过轮子似的塞在滚木底下的
	falling(V(1.62f, 0.45f, 0.78f), V(0.150f, 0.095f, 0.120f), 9961, 30.0f); falling(V(1.90f, 0.35f, 0.35f), V(0.110f, 0.075f, 0.095f), 9962, 80.0f); falling(V(1.28f, 0.55f, 0.98f), V(0.085f, 0.055f, 0.070f), 9963, 10.0f);
	falling(V(-1.22f, 0.25f, 0.42f), V(0.135f, 0.085f, 0.110f), 9964, 60.0f); falling(V(-1.52f, 0.30f, 0.16f), V(0.080f, 0.055f, 0.070f), 9965, 140.0f); falling(V(-0.48f, 0.25f, 0.86f), V(0.070f, 0.045f, 0.060f), 9966, 200.0f);
	for (int i = 0; i < 7; i++) { const float r = 0.030f + 0.035f * rnd1(i, 9971); falling(V(-0.10f + 1.15f * rnd1(i, 9972), 0.16f + 0.06f * i, 0.80f + 0.30f * rnd1(i, 9973)), V(r * 1.5f, r * 0.6f, r), 9980 + i, 360.0f * rnd1(i, 9974)); }      // 石头上磕下来的渣
	guard(V(-1.10f, -0.1f, -0.90f), V(-0.68f, 0.30f, 0.72f)); guard(V(0.2f, -0.1f, -0.60f), V(1.45f, 0.45f, 0.70f));
#ifndef UNSETTLED
	#include "settled/ruin_sledge.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.6f) return 9.0f;
	static const float M[][5] = {{1.10f, 0.26f, 0.52f, 0.78f, 0.150f}, {1.46f, 0.36f, 0.38f, 0.42f, 0.085f}, {0.45f, 0.06f, 0.85f, 0.75f, 0.060f}, {-0.84f, -0.05f, 0.50f, 0.95f, 0.055f}};      // 橇头拱起来一堆泥
	return mound(p, M);
}

// ---------------- 木头：两根弯头的橇腿、四根横档、一根滚木 ----------------
static const float PITH[2] = {0.012f, -0.010f};
static const float RINGW = 0.016f, RELIEF = 0.0050f;
static const knot KNOT[] = {{0.70f, 80.0f, 0.030f}, {1.62f, 200.0f, 0.026f}, {2.94f, 262.0f, 0.036f}, {10.90f, 100.0f, 0.028f}, {12.30f, 40.0f, 0.024f}, {13.36f, 285.0f, 0.030f}, {31.10f, 60.0f, 0.022f}};
static const split SPLIT[] = {{85.0f, 0.00f, 1.10f, 0.0100f, 0.055f, 1}, {70.0f, 2.35f, 3.55f, 0.0085f, 0.045f, 2}, {95.0f, 10.2f, 11.6f, 0.0095f, 0.050f, 3}, {60.0f, 12.6f, 13.6f, 0.0080f, 0.040f, 4}, {80.0f, 29.9f, 31.6f, 0.0110f, 0.060f, 5}, {90.0f, 20.0f, 20.9f, 0.0060f, 0.030f, 6}};
#include "poles.hpp"
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = []() {
		std::vector<pole> o;
		auto bar = [&](float x, float y, float w, float h, float z0, float z1, float t0, int torn, int seed, bool round) { o.push_back({sunk(V(x, y, z0)), sunk(V(x, y + 0.01f * (rnd1(seed, 5) - 0.5f), z1)), w, h, 0.0f, t0, torn, seed, round, V(0, 0, 0), V(0, 0, 0), 0.006f}); };
		bar(0.905f, 0.262f, 0.050f, 0.046f, -0.62f, 0.64f, 20.0f, 0, 111, true);                      // 石头顶着的那根，圆的
		bar(0.500f, 0.236f, 0.078f, 0.034f, -0.57f, 0.585f, 22.0f, 0, 112, false);
		bar(-0.130f, 0.232f, 0.072f, 0.034f, -0.58f, 0.565f, 24.0f, 0, 113, false);
		bar(-0.960f, 0.232f, 0.080f, 0.034f, -0.56f, 0.600f, 26.0f, 0, 114, false);
		o.push_back({sunk(V(1.527f, 1.326f, 0.467f)), sunk(V(1.844f, 1.414f, -0.477f)), 0.041f, 0.036f, 0.0f, 28.0f, 0, 115, true, V(0, 0, 0), V(0, 0, 0), 0.010f});      // 橇头上横绑的那根，拖绳拴它
		o.push_back({V(-0.655f, 0.136f, -0.93f), V(-1.035f, 0.130f, 0.66f), 0.148f, 0.140f, 0.0f, 30.0f, 0, 121, true, V(0, 0, 0), V(0, 0, 0), 0.010f});      // 垫着的滚木
		return o;
	}();
	return P;
}
// 两根橇腿：天生弯头的树干，一根到底，没有接头。弯的地方最粗，砍掉的枝子留着疙瘩。沿着一条顺的弯线扫出来，木纹跟着弯走
struct bent { std::vector<v3> c, t, x; std::vector<float> r, l; v3 lo, hi; };
static bent make_bent(int leg) {
	static const float PT[2][12][3] = {      // 长、高、半径
		{{-1.30f, 0.122f, 0.083f}, {-0.80f, 0.112f, 0.088f}, {-0.35f, 0.114f, 0.093f}, {0.20f, 0.110f, 0.094f}, {0.62f, 0.122f, 0.097f}, {0.93f, 0.168f, 0.104f}, {1.17f, 0.280f, 0.108f}, {1.335f, 0.455f, 0.098f}, {1.430f, 0.690f, 0.084f}, {1.475f, 0.960f, 0.075f}, {1.482f, 1.200f, 0.068f}, {1.462f, 1.440f, 0.061f}},
		{{-1.22f, 0.116f, 0.086f}, {-0.78f, 0.120f, 0.090f}, {-0.30f, 0.112f, 0.090f}, {0.25f, 0.116f, 0.093f}, {0.74f, 0.124f, 0.098f}, {1.08f, 0.180f, 0.106f}, {1.33f, 0.310f, 0.106f}, {1.490f, 0.510f, 0.092f}, {1.600f, 0.760f, 0.080f}, {1.675f, 1.020f, 0.074f}, {1.705f, 1.260f, 0.067f}, {1.712f, 1.500f, 0.060f}}};
	bent b; b.lo = V(9, 9, 9); b.hi = V(-9, -9, -9);
	const float z = leg ? -0.42f : 0.42f;
	auto at = [&](int i, int k) { return PT[leg][std::max(0, std::min(11, i))][k]; };
	for (int i = 0; i <= 55; i++) {
		const int a = std::min(i / 5, 10); const float u = i * 0.2f - a;
		auto curve = [&](int k) { const float A = at(a - 1, k), C = at(a, k), D = at(a + 1, k), E = at(a + 2, k); return 0.5f * (2 * C + (D - A) * u + (2 * A - 5 * C + 4 * D - E) * u * u + (3 * C - A - 3 * D + E) * u * u * u); };
		const float x = curve(0), h = curve(1);
		b.c.push_back(sunk(V(x, h, z + (leg ? 0.09f : -0.07f) * sat((h - 0.2f) / 1.3f) + 0.018f * std::sin(x * 2.3f + leg)))); b.r.push_back(curve(2));
	}
	const int n = (int)b.c.size(); float l = 0; v3 x = V(0, 0, 1);
	for (int i = 0; i < n; i++) {
		const v3 t = norm(b.c[std::min(n - 1, i + 1)] - b.c[std::max(0, i - 1)]);
		x = norm(x - t * dot(x, t));                                                                      // 架子顺着弯线一路带过去，不打拧
		if (i) l += len(b.c[i] - b.c[i - 1]);
		b.t.push_back(t); b.x.push_back(x); b.l.push_back(l);
		b.lo = V(std::fmin(b.lo.x, b.c[i].x), std::fmin(b.lo.y, b.c[i].y), std::fmin(b.lo.z, b.c[i].z)); b.hi = V(std::fmax(b.hi.x, b.c[i].x), std::fmax(b.hi.y, b.c[i].y), std::fmax(b.hi.z, b.c[i].z));
	}
	return b;
}
static float crook(int leg, v3 p, tim* q) {
	static const bent B[2] = {make_bent(0), make_bent(1)};
	const bent& b = B[leg]; const int n = (int)b.c.size();
	const v3 g = V(std::fmax(std::fmax(b.lo.x - p.x, p.x - b.hi.x), 0.0f), std::fmax(std::fmax(b.lo.y - p.y, p.y - b.hi.y), 0.0f), std::fmax(std::fmax(b.lo.z - p.z, p.z - b.hi.z), 0.0f));
	if (len(g) > 0.34f) return len(g) - 0.20f;
	int near = 0; float m = 1e9f;                                                                         // 先隔五个点找最近的，再在它左右细找
	for (int i = 0; i < n; i += 5) { const v3 e = p - b.c[i]; const float k = dot(e, e); if (k < m) { m = k; near = i; } }
	m = 1e9f; float h = 0; int at = 0;
	for (int i = std::max(0, near - 6); i < std::min(n - 1, near + 6); i++) {
		const v3 ba = b.c[i + 1] - b.c[i], e = p - b.c[i]; const float k = sat(dot(e, ba) / dot(ba, ba)); const v3 o = e - ba * k; const float x = dot(o, o);
		if (x < m) { m = x; h = k; at = i; }
	}
	const v3 c = mix(b.c[at], b.c[at + 1], h), t = norm(mix(b.t[at], b.t[at + 1], h)), x = norm(mix(b.x[at], b.x[at + 1], h)), y = cross(t, x), o = p - c;
	const float over = dot(o, t), z = mix(b.l[at], b.l[at + 1], h) + over, L = b.l[n - 1], r = mix(b.r[at], b.r[at + 1], h);
	if (std::sqrt(m) > r + 0.16f) return std::sqrt(m) - r - 0.05f;
	const float u = dot(o, x) + 0.014f * gn(V(z * 1.3f, 0.5f, 3.0f + leg), 71), v = dot(o, y) + 0.014f * gn(V(z * 1.3f, 4.5f, 3.0f + leg), 72), an = std::atan2(v, u);
	if (q) *q = {10.0f * leg + z, u, v};
	float d = std::hypot(u, v) - r * (1.0f + 0.10f * gn(V(z * 3.0f, u * 6.0f, v * 6.0f + 9 * leg), 73)) * (1.0f + 0.06f * std::cos(2.0f * an + leg) + 0.05f * gn(V(z * 1.9f, 2.0f * std::cos(an), 2.0f * std::sin(an)), 76 + leg));
	// 砍掉的枝子：留一小截，斧头口斜着。位置跟 KNOT 对着，木纹绕着它走
	static const float STUB[2][3][4] = {{{0.70f, 80.0f, 0.030f, 0.028f}, {1.62f, 200.0f, 0.026f, 0.020f}, {2.94f, 262.0f, 0.036f, 0.075f}}, {{0.90f, 100.0f, 0.028f, 0.022f}, {2.30f, 40.0f, 0.024f, 0.024f}, {3.36f, 285.0f, 0.030f, 0.060f}}};      // 沿着哪儿、朝哪边、多粗、伸出来多长
	for (const auto& s : STUB[leg]) {
		const float w = s[1] * 0.01745329f; const v3 way = norm(V(std::cos(w), std::sin(w), 0.45f)), e = V(u, v, z) - V(std::cos(w), std::sin(w), 0) * r - V(0, 0, s[0]);
		const float along = dot(e, way), off = len(e - way * along);
		d = smin(d, smax(off - s[2] * (1.0f - 0.5f * along), std::fmax(dot(e, norm(way + V(0.12f, 0.08f, 0.22f))) - s[3], -along - r), 0.004f), 0.022f);
	}
	d += 0.0035f * chips(V(z * 0.55f, u, v + 5 * leg), 0.070f, 74);
	d = smax(d, -z + 0.30f * u + 0.0025f * chips(V(z, u, v), 0.03f, 77), 0.004f);                         // 后头锯齐的
	d = smax(d, dot(V(u, v, z - L), leg ? norm(V(-0.38f, 0.42f, 1.0f)) : norm(V(0.45f, -0.30f, 1.0f))) + 0.0025f * chips(V(z, u, v), 0.03f, 77 + leg), 0.004f);                                  // 前头：斧头砍的斜口
	return d;
}
// 绳子：两股拧的，面上一道一道斜纹。p 离绳心多远 x，绕着绳心的角 an，沿着绳子的长 t
static float laid(float x, float an, float t, float r) { return x - r + 0.20f * r * std::fabs(std::sin(1.5f * an + t * 1.45f / r)) - 0.06f * r; }
// 横木绑在橇头上的十字扣：斜着绕，一边三道
static float lash(v3 p, int leg, tim* q) {
	struct knot2 { v3 c, o, g[2], k[2]; float A; };
	static const auto make = [](v3 nose, v3 up, v3 bar, float rn) { knot2 a; const v3 n = sunk(nose), b = sunk(bar), u = norm(sunk(up) - n), w = norm(sunk(V(1.844f, 1.414f, -0.477f)) - sunk(V(1.527f, 1.326f, 0.467f))); const float d = len(b - n); a.o = (b - n) * (1.0f / d); a.A = (rn + 0.038f + d) * 0.5f + 0.007f; a.c = n + a.o * ((d + 0.038f - rn) * 0.5f); for (int i = 0; i < 2; i++) { const float s = i ? 1.0f : -1.0f; a.g[i] = norm(u + w * s); a.k[i] = norm(cross(a.o, a.g[i])); } return a; };
	static const knot2 K[2] = {make(V(1.470f, 1.340f, 0.354f), V(1.462f, 1.440f, 0.350f), V(1.565f, 1.337f, 0.354f), 0.064f), make(V(1.709f, 1.400f, -0.355f), V(1.712f, 1.500f, -0.352f), V(1.803f, 1.402f, -0.355f), 0.063f)};
	const knot2& a = K[leg]; const v3 e = p - a.c;
	if (len(e) > 0.24f) return len(e) - 0.13f;
	float d = 9.0f;
	for (int i = 0; i < 2; i++) for (int j = -1; j < 2; j++) {
		const float x = dot(e, a.o), y = dot(e, a.g[i]), z = dot(e, a.k[i]) - j * 0.0215f - 0.10f * y * j, A = a.A + 0.004f * i, B = 0.071f + 0.003f * i, r = std::sqrt(sqr(x / A) + sqr(y / B)), f = r < 0.05f ? -0.05f : (r - 1.0f) * r / std::sqrt(sqr(x / (A * A)) + sqr(y / (B * B)));
		const float t = std::atan2(y / B, x / A) * 0.085f, an = std::atan2(z, f), h = laid(std::hypot(f, z), an, t, 0.0110f);
		if (h < d) { d = h; if (q) *q = {44.0f + 0.7f * i + 0.2f * j + t, 0.009f * std::cos(an + t * 60.0f), 0.009f * std::sin(an + t * 60.0f)}; }
	}
	return d;
}
// 断了的拖绳：在横木当中绕两道打个死结，断头垂下来，拖在地上，散开
static float rope(v3 p, tim* q) {
	static const v3 M = sunk(V(1.6855f, 1.370f, -0.005f)), W = norm(sunk(V(1.844f, 1.414f, -0.477f)) - sunk(V(1.527f, 1.326f, 0.467f))), FR = norm(V(-W.z, 0, W.x));      // 横木当中、横木朝哪边、朝前
	static const std::vector<v3> C = []() {
		std::vector<v3> k = {M + FR * 0.030f + V(0, 0.046f, 0), M + FR * 0.062f + V(0, 0.004f, 0), M + FR * 0.060f + V(0.002f, -0.17f, 0.004f), M + FR * 0.052f + V(0.010f, -0.42f, 0.012f), M + FR * 0.060f + V(0.004f, -0.66f, 0.020f), M + FR * 0.085f + V(0.012f, -0.80f, 0.030f)}, c;
		static const float G[][2] = {{1.835f, 0.500f}, {1.930f, 0.590f}, {2.035f, 0.575f}, {2.085f, 0.470f}, {2.040f, 0.375f}};
		for (const auto& g : G) { float y = 0.5f; for (int i = 0; i < 60; i++) { const float d = std::fmin(soil(V(g[0], y, g[1])), y); if (d < 0.001f) break; y -= d * 0.8f; } k.push_back(V(g[0], y + 0.012f, g[1])); }
		const int n = (int)k.size();
		for (int i = 0; i + 1 < n; i++) for (int j = 0; j < 4; j++) { const float u = j * 0.25f; const v3 A = k[std::max(0, i - 1)], B = k[i], D = k[i + 1], E = k[std::min(n - 1, i + 2)]; c.push_back((B * 2.0f + (D - A) * u + (A * 2.0f - B * 5.0f + D * 4.0f - E) * (u * u) + (B * 3.0f - A - D * 3.0f + E) * (u * u * u)) * 0.5f); }
		c.push_back(k[n - 1]);
		return c;
	}();
	float d = 9.0f, along = 0, t = 0; v3 o{}, w{};
	for (size_t i = 0; i + 1 < C.size(); i++) {
		const v3 ba = C[i + 1] - C[i]; const float l = len(ba), h = sat(dot(p - C[i], ba) / (l * l)); const v3 e = p - C[i] - ba * h; const float x = len(e);
		if (x < d) { d = x; t = along + h * l; o = e; w = ba * (1.0f / l); }
		along += l;
	}
	const v3 s = norm(cross(w, V(0.1f, 0.3f, 1.0f))), v = cross(w, s); const float an = std::atan2(dot(o, v), dot(o, s)), loose = step01(along - 0.14f, along, t);
	d = laid(d, an, t, 0.0155f * (1.0f + 0.7f * loose)) + 0.010f * loose * std::fabs(gn(V(an * 1.6f, 0.5f, 3.0f), 583));
	if (q) *q = {40.0f + t, 0.012f * std::cos(an + t * 55.0f), 0.012f * std::sin(an + t * 55.0f)};
	const v3 e = p - M; const float z = dot(e, W);                                                       // 绕在横木上的两道
	if (std::fabs(z) < 0.10f && len(e) < 0.16f) for (int i = -1; i < 2; i += 2) {
		const v3 r = e - W * z; const float a = std::atan2(r.y, dot(r, FR)), f = len(r) - 0.050f, g = z - i * 0.0165f - 0.006f * std::sin(a), an = std::atan2(g, f), h = laid(std::hypot(f, g), an, a * 0.050f, 0.0150f);
		if (h < d) { d = h; if (q) *q = {42.0f + 0.3f * i + a * 0.05f, 0.012f * std::cos(an + a * 2.75f), 0.012f * std::sin(an + a * 2.75f)}; }
	}
	return d;
}
static float extra(v3 p, float d, tim* q) {
	for (int leg = 0; leg < 2; leg++) { tim t{}; const float r = crook(leg, p, &t); if (r < d) { d = r; if (q) *q = t; } }
	if (p.x < 1.25f || p.z < -0.25f) return d;
	for (int leg = 0; leg < 2; leg++) { tim t{}; const float r = lash(p, leg, &t); if (r < d) { d = r; if (q) *q = t; } }
	tim t{}; const float r = rope(p, &t);
	if (r < d) { if (q) *q = t; return r; }
	return d;
}
static float damp_at(v3 p, const tim& q) { const float k = std::fmax(step01(0.40f, 0.02f, p.y + 0.06f * gn(p * 4.0f, 41)), 0.38f); return q.t < 19.0f ? std::fmin(k, 0.50f) : k; }      // 橇腿是硬木头，泡黑了没烂成小块（小块在弯处看着像履带）；垫着的滚木烂了
#include "timber.hpp"
static float woodwork(v3 p) {
	tim q; float d; which(p, &q, &d);
	if (d > 0.05f || q.t > 39.0f) return d;
	return cracks(d + 0.0055f * gullies({q.t + 5.0f, q.a * 1.6f, q.b * 1.6f}), q);
}
// 石头是刚凿下来的，雨还没磨过它：淋完了照原来凿好的样子补回来
extern "C" void prepare() {
	rained_on();
	if (std::getenv("TAPER_FORM")) return;
	const field wet = G;
	fill(G, BOX.lo, BOX.hi, CELL, [&](v3 p) {
		const float d = wet.at(p);
		if (std::fabs(d) > 0.05f) return d;
		touch t; const float k = pile_d(p, &t);
		return t.i >= 0 && STONES[t.i].seed == BLOCK ? std::fmin(d, k) : d;
	}, 1.6f);
	redistance(G, 2);
	humble(G);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.42f, 0.10f, 0.90f)), 0.46f, 0.030f, 0.9f, 341}};
static const seam SEAM[] = {{0.62f, 0.012f, 0.014f, 371}, {0.95f, 0.010f, 0.012f, 377}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define OWN_RELIEF
// 绳子是浅色麻绳：黑线只留给主角手上那一根
static float hemp(v3 p) { return frame(p).t > 39.0f ? 1.60f : 0.56f; }
#define WOODTONE hemp(p)
#define OWN_PAINT
#include "masonry_skin.hpp"
// 毛坯上尖镐啃的印子：一面一个斜向，一排一排，进得深出得浅。只在没崩掉的面上有
static float pecked(const ash& s, v3 q) {
	const float a = std::fabs(q.x) / s.r.x, b = std::fabs(q.y) / s.r.y, c = std::fabs(q.z) / s.r.z;
	const int f = c >= a && c >= b ? 0 : (a >= b ? 1 : 2); const float u = f == 1 ? q.z : q.x, v = f == 2 ? q.z : q.y, th = f == 0 ? 1.05f : (f == 1 ? -0.80f : 0.55f);
	const float x = (u * std::cos(th) + v * std::sin(th)) / 0.030f + 0.9f * gn(q * 4.0f, 661), y = v * std::cos(th) - u * std::sin(th), row = std::floor(x), g = x - row;
	const float beat = y / (0.060f + 0.035f * rnd1((int)row, 664 + f)) + 7.0f * rnd1((int)row, 667 + f), h = beat - std::floor(beat);
	const float hit = step01(-0.40f, -0.05f, gn(q * 5.0f, 662)) * (0.40f + 0.60f * rnd1((int)std::floor(beat), (int)row * 13 + 671 + f)) * step01(1.0f, 0.55f, h) * step01(0.0f, 0.10f, h);
	return hit * std::pow(std::fmax(1.0f - std::fabs(g - 0.45f) * 2.2f, 0.0f), 1.25f);
}
static float whole(v3 q) { return step01(0.02f, 0.05f, 0.425f - dot(q, norm(V(-0.72f, 0.68f, 0.14f)))); }      // 离崩掉的那个大角多远：崩口上没有镐印
static float own_relief(const touch& t, v3, v3, float, float r) {
	if (STONES[t.i].seed != BLOCK) return r;
	const float k = whole(t.q);
	return r + k * 0.0046f * pecked(STONES[t.i], t.q) + (1.0f - k) * 0.0060f * facets(t.q, 0.070f, 681) + 0.0012f * facets(t.q, 0.024f, 682);
}
static void own_paint(const touch& t, v3 p, v3, float cave, float, Paint& c) {      // 镐啃过的地方发白
	if (STONES[t.i].seed >= 9961 && STONES[t.i].seed <= 9963) { c.alb = c.alb * 0.58f; c.rough = mix(c.rough, std::fmax(c.rough, 0.92f), 0.85f); c.damp *= 0.28f; }      // 右边那三块散石头，湿亮的面过了八格
	if (STONES[t.i].seed != BLOCK) return;
	const float w = whole(t.q) * (0.55f * pecked(STONES[t.i], t.q) + 0.03f) + 0.08f * gn(t.q * 2.6f, 683);
	c.alb = c.alb * (1.0f + w * (1.0f - 0.6f * cave)); c.rough = mix(c.rough, 0.92f, sat(w));
	const float lay = dot(p, V(0.3148f, 0.8849f, 0.3432f)) - 1.0346f, k = step01(-0.075f, -0.035f, lay) * step01(0.075f, 0.055f, lay);      // 顶面正接着光，湿亮的地方压下来（跟 ruin_retone.py 里的 sledge() 是同一个公式）
	c.alb = c.alb * (1.0f - 0.48f * k); c.rough = mix(c.rough, std::fmax(c.rough, 0.92f), 0.80f * k); c.damp *= 1.0f - 0.68f * k;
}
