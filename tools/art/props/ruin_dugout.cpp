// 挖到一半的独木槽：一根大圆木，右头垫高一点，搁在枕木和石头上，左头杵在泥里。右边这半截已经劈平、凿空了，槽口朝着人；当中还留着几道横着的斧口，一块一块正要劈掉；左边还是带皮的圆木。
// 凿子竖着插在凿到的地方，底下一地木片。人走了，活停在这一下上。
// 别平放，平放的空心木头像棺材；别挖到两头都空。也别翘得高、右头齐齐一刀：一根粗筒子翘在垫木上，涂黑了就是炮。所以只翘八度上下，右头砍成船头：底下那道边一出垫木就往上收，收到顶上只剩巴掌厚。圆木也别笔直、别左粗右细，要弯着一点，左头留一根断了的枝杈，一眼是棵树；枝杈边上别再有结疤和小断茬，凑一起像眼睛和角。影子靠五样：枝杈，左半截是整根、右半截只剩半根，背上几道斧口，冒出来的凿子把，右头底下摞着的石头和方木。
#include "core.hpp"
static const box BOX = {{-2.02f, -0.12f, -0.86f}, {1.96f, 1.72f, 1.30f}};
#ifndef CELL
#define CELL 0.0070f
#endif
#include "erode.hpp"
#define WOODY
#define EXTRA
#ifndef WASH
#define WASH 0.16f
#endif
#define NICKS 30
#define CROWN 0.35f
#include "rubble.hpp"

static void lay() {
	{ ash& s = flag(V(0.84f, 0.030f, -0.05f), 0.36f, 0.42f, 0.170f, 9401, 12.0f, 1.0f, -2.0f); s.tone = 0.85f; }                                                    // 枕木底下垫的平石头
	falling(V(-1.62f, 0.42f, 0.62f), V(0.170f, 0.115f, 0.140f), 9402, 20.0f); falling(V(-1.28f, 0.36f, 0.70f), V(0.120f, 0.080f, 0.100f), 9403, 75.0f); falling(V(-1.80f, 0.36f, -0.34f), V(0.140f, 0.095f, 0.115f), 9404, 130.0f);      // 左头塞着的石头，不让它滚
	falling(V(1.40f, 0.30f, 0.44f), V(0.105f, 0.070f, 0.090f), 9405, 45.0f);
	for (int i = 0; i < 6; i++) { const float r = 0.028f + 0.030f * rnd1(i, 9411); falling(V(-1.0f + 2.5f * rnd1(i, 9412), 0.16f + 0.05f * i, 0.78f + 0.36f * rnd1(i, 9413)), V(r * 1.5f, r * 0.7f, r), 9420 + i, 360.0f * rnd1(i, 9414)); }
	guard(V(-1.85f, -0.1f, -0.28f), V(-0.70f, 0.55f, 0.46f)); guard(V(0.62f, -0.1f, -0.50f), V(1.10f, 0.36f, 0.46f));
#ifndef UNSETTLED
	#include "settled/ruin_dugout.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.5f) return 9.0f;
	static const float M[][5] = {{-1.40f, 0.10f, 0.75f, 0.70f, 0.110f}, {0.86f, 0.00f, 0.70f, 0.70f, 0.050f}, {-0.40f, 0.35f, 0.90f, 0.55f, 0.030f}};
	return mound(p, M);
}

// ---------------- 木头 ----------------
static const float PITH[2] = {-0.016f, 0.012f};
static const float RINGW = 0.017f, RELIEF = 0.0052f;
static const knot KNOT[] = {{0.48f, 215.0f, 0.046f}, {0.78f, 118.0f, 0.030f}, {2.45f, 205.0f, 0.040f}, {2.85f, 150.0f, 0.034f}};
static const split SPLIT[] = {{20.0f, -0.10f, 1.00f, 0.0130f, 0.110f, 1}, {140.0f, 0.00f, 0.90f, 0.0100f, 0.080f, 2}, {70.0f, 9.70f, 11.2f, 0.0120f, 0.110f, 4}, {200.0f, 10.3f, 11.1f, 0.0090f, 0.080f, 5}};
// 斧子砍出来、凿出来的面和锯断的头：年轮压平一点，不然像一摞胶合板
static float worked(const tim& q);
#define CALM(q) worked(q)
#include "poles.hpp"
// 大圆木自己的架子：T 顺着长往右上，O 槽口朝哪边（朝上往镜头偏 34 度：再正就看不见槽里头，再偏影子里就看不出只剩半根），S 槽口的左右（往下往镜头）
static const v3 LA = {-1.62f, 0.300f, 0.100f}, LB = {1.58f, 0.752f, -0.160f};
static const v3 T = norm(LB - LA), UPL = norm(V(0, 1, 0) - T * T.y), FRL = cross(T, UPL), O = UPL * 0.8290f + FRL * 0.5592f, S = UPL * -0.5592f + FRL * 0.8290f;
static v3 bend(float m) { return UPL * (-0.085f * 4.0f * m * (1.0f - m) + 0.022f * std::sin(9.0f * m + 0.4f)) + FRL * (0.035f * std::sin(5.2f * m)); }      // 树本来就长弯了
static const float LEN = len(LB - LA), FLAT = 0.068f;                                          // 劈平到离木头芯子多远
static float adze(float t, float s, int seed) {                                              // 锛子一下一下啃的浅窝：横着一排排，中间凹、边上一道棱
	const float x = t / 0.085f + 0.35f * gn(V(t * 5.0f, s * 9.0f, 0.3f), seed), i = std::floor(x), y = s / 0.062f + 0.5f * ((int)i & 1) + 0.3f * gn(V(t * 9.0f, s * 5.0f, 2.3f), seed + 1), j = std::floor(y);
	const float u = x - i - 0.5f, v = y - j - 0.5f; return (0.55f + 0.6f * rnd1((int)i * 37 + (int)j, seed + 2)) * (1.0f - 2.6f * (u * u + v * v)) + 0.35f * u;
}
struct inlog { float t, o, s, r, R; };
static inlog in_log(v3 p) {
	v3 e = p - LA; inlog k; k.t = dot(e, T); const float m = sat(k.t / LEN); e = e - bend(m);
	k.o = dot(e, O) + 0.012f * gn(V(k.t * 1.2f, 0.5f, 3.0f), 71); k.s = dot(e, S) + 0.012f * gn(V(k.t * 1.2f, 4.5f, 3.0f), 72); k.r = std::hypot(k.o, k.s);
	const float c = k.r > 1e-4f ? k.o / k.r : 1.0f, n = k.r > 1e-4f ? k.s / k.r : 0.0f;
	k.R = mix(0.305f, 0.312f, m) * (1.0f + 0.035f * (2.0f * c * c - 1.0f) + 0.055f * gn(V(k.t * 1.7f, c * 1.6f, n * 1.6f), 73)) + 0.018f * sqr(step01(0.55f, -0.05f, k.t)) * (1.0f + 0.8f * gn(V(0.3f, c * 2.6f, n * 2.6f), 74));
	return k;
}
static float worked(const tim& q) { if (q.t > 9.5f && q.t < 12.0f) return 0.75f * step01(10.96f, 11.01f, q.t); return q.t < 4.0f ? 0.82f * step01(0.285f, 0.255f, std::hypot(q.a, q.b)) : 0.0f; }
static float peeled(const inlog& k) { return step01(0.02f, 0.05f, gn(V(k.t * 1.5f, k.o * 3.2f, k.s * 3.2f), 751) + 0.12f * gn(V(k.t * 9.0f, k.o * 9.0f, k.s * 9.0f), 752) + 0.16f * step01(0.9f, 1.3f, k.t) - 0.17f); }      // 树皮掉了的地方
static float ridges(const inlog& k) {                                                        // 树皮：顺着长的一条条厚棱，断成一截一截
	const float an = std::atan2(k.s, k.o); const cell c = worley(V(std::cos(an) * k.R / 0.050f, k.t / 0.165f, std::sin(an) * k.R / 0.050f) + V(0.45f * gn(V(k.t * 7.0f, an * 2.0f, 0), 753), 0, 0.45f * gn(V(k.t * 7.0f, an * 2.0f, 5.0f), 754)), 755, 0.9f);
	return step01(0.02f, 0.30f, c.f2 - c.f1);
}
static float hollowing(float t) {                                                            // 槽凿到多深（米，从劈平的面往下）：右头那边跟着船头往上收，当中到底了，往左一级一级浅上来
	const float w = 0.010f * gn(V(t * 11.0f, 1.0f, 0.0f), 756);
	return std::fmin(0.255f, 0.255f - 0.60f * (t - 2.66f - w)) * (t > 1.965f + w ? 1.0f : (t > 1.785f + w ? 0.66f : (t > 1.600f + w ? 0.33f : 0.0f)));
}
static float bigone(v3 p, tim* q) {
	inlog k = in_log(p);
	const float far0 = std::hypot(std::fmax(k.r - 0.42f, 0.0f), std::fmax(std::fmax(-k.t - 0.06f, k.t - LEN - 0.06f), 0.0f));
	if (far0 > 0.10f) return far0;
	if (q) *q = {k.t, k.o, k.s};
	const float bark = 1.0f - peeled(k); float d = k.r - k.R + 0.020f * (1.0f - bark) + 0.013f * bark * (1.0f - ridges(k)) - 0.004f * bark;
	d += 0.0030f * chips(V(k.t * 0.6f, k.o, k.s), 0.070f, 757);
	// 劈平的面：从第四道斧口往右都劈平了；再往左那几块还留着，当中那块劈掉一半
	const float shed = 0.34f * std::fmax(-k.s - 0.03f, 0.0f), flat = k.o - FLAT + shed - 0.0045f * adze(k.t, k.s, 760);              // 往后头溜着一点劈的
	const float ragged = k.o - FLAT + shed - 0.030f - 0.50f * std::fmax(1.36f - k.t, 0.0f) - 0.35f * spikes(k.s, k.t * 0.25f, 0.030f, 0.05f, 97);      // 顺着纹撕起来的
	if (k.t > 1.46f) d = smax(d, flat, 0.004f); else if (k.t > 1.180f) d = smax(d, ragged, 0.004f);
	static const float CUTS[][2] = {{0.66f, 0.42f}, {0.915f, 1.0f}, {1.180f, 1.0f}, {1.455f, 1.0f}};                        // 斧口：在哪儿、砍到几成深。口子窄、中间留的木头宽，口子一宽剩下的就成了一排尖牙
	for (auto& c : CUTS) { const float lean = 0.06f * (rnd1((int)(c[0] * 100), 761) - 0.5f), deep = k.R - (k.R - FLAT) * c[1] - 0.62f * std::fmax(-k.s - 0.02f, 0.0f), x = k.t - c[0] - lean * k.s; d = smax(d, -std::fmax(std::fabs(x) - 0.010f - 0.185f * std::fmax(k.o - deep, 0.0f) - 0.0025f * chips(V(k.t, k.o, k.s), 0.035f, 762), deep - k.o), 0.003f); }
	// 左头一根断了的枝杈，朝上往左
	for (int i = 0; i < 1; i++) {
		static const v3 AT[1] = {LA + T * 0.42f + bend(0.42f / LEN)}, W[1] = {norm(UPL * 0.87f - T * 0.40f - FRL * 0.20f)};
		static const float L[1] = {0.66f}, RR[1] = {0.084f};
		const v3 g = p - AT[i], X = norm(cross(W[i], T)), Y = cross(W[i], X); const float u = dot(g, W[i]), crook = 0.05f * sqr(std::fmax(u - 0.28f, 0.0f) / 0.3f), x = dot(g, X) - crook, y = dot(g, Y), r = std::hypot(x, y), w = RR[i] * (1.0f + 0.75f * sqr(step01(0.46f, 0.26f, u))) * (1.0f + 0.10f * gn(V(u * 9.0f, x * 9.0f, y * 9.0f + i), 768));
		if (r > 0.30f || u < 0.05f || u > L[i] + 0.12f) continue;
		const float bk = std::atan2(y, x), rough = 0.0045f * std::fabs(std::sin(bk * 7.0f + 1.4f * gn(V(u * 14.0f, bk, (float)i), 769)));
		float a = r - w + rough; const float end = u - L[i] + (i ? 0.004f * chips(V(u, x, y), 0.03f, 766) - 0.25f * x : 0.75f * spikes(x, y, 0.026f, 0.11f, 767) - 0.30f * y); a = smax(a, end, 0.003f);
		if (q && a < d) *q = {30.0f + (float)i * 2.0f + std::fmax(end + 0.02f, 0.0f) + 0.5f * u, x, y};
		d = smin(d, a, 0.035f);
	}
	// 槽：口宽四十多公分，底圆，壁留六七公分
	const float h = hollowing(k.t); if (h > 0.01f) { const float a = std::fabs(k.s) / 0.212f, b = std::fmax(FLAT + 0.02f - k.o, 0.0f) / (h + 0.02f), e = std::pow(std::pow(a, 2.7f) + std::pow(b, 2.7f), 1.0f / 2.7f); d = smax(d, -((e - 1.0f) * std::fmin(0.20f, h) - 0.0060f * adze(k.t * 1.15f + 0.4f, std::atan2(k.s, FLAT - k.o + 0.06f) * 0.20f, 763)), 0.005f); }
	// 右头砍成船头：底下一刀往上收，前后两边再各削一刀，斧子印一溜一溜的
	{ const float u = k.o * 0.8290f - k.s * 0.5592f, f = k.o * 0.5592f + k.s * 0.8290f, t = k.t;
	  if (t > 2.40f) { d = smax(d, -0.866f * u + 0.50f * (t - 2.56f) - 0.268f - 0.0070f * adze(t * 0.8f, f, 771), 0.006f);
		d = smax(d, -0.45f * u + 0.72f * f + 0.53f * (t - 2.84f) - 0.247f - 0.0065f * adze(t * 0.8f + 0.3f, u + 0.4f * f, 773), 0.006f); d = smax(d, -0.45f * u - 0.72f * f + 0.53f * (t - 2.80f) - 0.247f - 0.0065f * adze(t * 0.8f + 0.7f, u - 0.4f * f, 775), 0.006f); } }
	// 槽的两头和一级一级的坎：直着剁下去的
	d = smax(d, -k.t + 0.10f * k.o - 0.16f * k.s + 0.003f * chips(V(k.t, k.o, k.s), 0.04f, 764), 0.005f);                                     // 左头锯断的，斜着一点
	return smax(d, k.t - LEN - 0.10f * k.s + 0.05f * k.o + 0.010f * facets(V(0, k.o, k.s) + V(3, 0, 0), 0.09f, 765), 0.005f);
}
// 一地木片：弯的、一头薄，一层压一层；中间堆起来一掌高，往外越来越稀
static float litter(v3 p, tim* q) {
	static const v3 C = {0.42f, 0.0f, 0.66f};
	const float x = p.x - C.x, z = p.z - C.z, e = std::sqrt(sqr(x / 0.95f) + sqr(z / 0.52f)), far0 = std::fmax((e - 1.0f) * 0.52f, p.y - 0.25f);
	if (far0 > 0.12f) return far0;
	float best = 0.12f; const float c = 0.088f; const int i0 = (int)std::floor(p.x / c), j0 = (int)std::floor(p.z / c);
	for (int l = 0; l < 4; l++) for (int i = i0 - 1; i <= i0 + 1; i++) for (int j = j0 - 1; j <= j0 + 1; j++) {
		const uint32_t h = hsh(i, j, l, 771); auto r = [&](int k) { return rnd(mixh(h + k)); };
		const v3 at0 = V((i + r(1)) * c, 0, (j + r(2)) * c); const float g = std::sqrt(sqr((at0.x - C.x) / 0.95f) + sqr((at0.z - C.z) / 0.52f)), pile = 0.165f * step01(0.95f, 0.05f, g);
		if (r(3) > (l == 0 ? 0.95f - 0.75f * g : 0.95f - 1.25f * g)) continue;
		const float a = 6.2831853f * r(4), pit = (r(5) - 0.5f) * 0.75f * (1.0f - 0.55f * (l == 0)), rol = (r(6) - 0.5f) * 0.8f * (1.0f - 0.55f * (l == 0));
		const v3 X = norm(V(std::cos(a), std::sin(pit), std::sin(a))), Y = norm(V(0, 1, 0) - X * X.y + cross(X, V(0, 1, 0)) * std::sin(rol)), Z = cross(X, Y);
		const float lx = 0.034f + 0.068f * r(7) * r(7), lz = 0.015f + 0.021f * r(8); const v3 at = at0 + V(0, std::fmax(soil(at0 + V(0, 0.2f, 0)) > 1.0f ? 0.0f : 0.2f - soil(at0 + V(0, 0.2f, 0)), 0.0f) + 0.012f + pile * (l + 0.4f) / 3.6f, 0), w = p - at;
		const float u = dot(w, X), v = dot(w, Y) - (r(9) - 0.3f) * 5.0f * u * u, k = dot(w, Z), thin = 0.0066f + 0.0030f * u / lx;
		const float d = smax(std::fmax(std::fabs(u) - lx - 0.25f * k * (r(10) - 0.5f), std::fabs(k) - lz * (1.0f - 0.25f * u / lx)), std::fabs(v) - thin, 0.003f);
		if (d < best) { best = d; if (q) *q = {90.0f + 7.0f * r(11) + u, k, v + 0.05f}; }
	}
	return best;
}
// 凿子：铁的一截插在木头里，木把上头箍着、砸秃了
static float chisel_(v3 p, tim* q) {
	static const v3 AT = LA + T * 1.765f + bend(1.765f / LEN) + O * (FLAT - 0.090f) + S * -0.015f, W = norm(V(-0.235f, 0.955f, 0.180f)), X = norm(cross(W, FRL)), Y = cross(W, X);
	const v3 e = p - AT; const float z = dot(e, W), x = dot(e, X), y = dot(e, Y), r = std::hypot(x, y);
	if (std::fmax(r - 0.06f, std::fmax(-z - 0.05f, z - 0.52f)) > 0.08f) return std::fmax(r - 0.06f, std::fmax(-z - 0.05f, z - 0.52f));
	const float iron = std::fmin(smax(std::fmax(std::fabs(x) - mix(0.030f, 0.014f, step01(0.06f, 0.15f, z)), std::fabs(y) - mix(0.0065f, 0.014f, step01(0.05f, 0.15f, z))), std::fmax(-z - 0.04f, z - 0.17f), 0.003f), smax(r - 0.0215f - 0.010f * sat((z - 0.15f) / 0.08f), std::fmax(0.14f - z, z - 0.225f), 0.003f));
	const float wood = smax(r - 0.0245f - 0.0045f * std::sin(sat((z - 0.22f) / 0.24f) * 3.14159f) - 0.007f * step01(0.445f, 0.480f, z) - 0.0015f * chips(V(z * 0.6f, x, y), 0.03f, 781), std::fmax(0.21f - z, z - 0.488f + 0.004f * chips(V(z, x, y), 0.02f, 782)), 0.004f);
	if (q) *q = iron < wood ? tim{110.0f + z, x, y} : tim{100.0f + z, x, y};
	return std::fmin(iron, wood);
}
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = []() {
		std::vector<pole> o;
		o.push_back({V(0.815f, 0.186f, -0.54f), V(0.885f, 0.180f, 0.46f), 0.140f, 0.074f, 3.0f, 10.0f, 0, 91, false, V(0, 0, 0), V(0.10f, 0.05f, 1.0f), 0.0f});                // 垫着的方木头：断面朝着人
		o.push_back({V(0.58f, 0.242f, 0.06f), V(1.12f, 0.316f, 0.02f), 0.190f, 0.024f, 0.0f, 14.0f, 0, 92, false, V(0, 0, 0), V(0, 0, 0), 0.0f});                                  // 再塞一片木板垫平
		o.push_back({V(-1.02f, 0.050f, 0.86f), V(-0.26f, 0.040f, 1.02f), 0.075f, 0.0090f, 12.0f, 20.0f, 3, 93, false, V(0, 0, 0), V(0, 0, 0), 0.05f}); o.push_back({V(-0.60f, 0.075f, 0.74f), V(-0.02f, 0.030f, 0.80f), 0.060f, 0.0085f, -16.0f, 22.0f, 3, 94, false, V(0, 0, 0), V(0, 0, 0), 0.04f});      // 剥下来的两条树皮
		return o;
	}();
	return P;
}
static float extra(v3 p, float d, tim* q) {
	auto take = [&](float r, const tim& t) { if (r < d) { d = r; if (q) *q = t; } };
	{ tim t{}; const float r = bigone(p, &t); take(r, t); }
	{ tim t{}; const float r = chisel_(p, &t); take(r, t); }
	{ tim t{}; const float r = litter(p, &t); take(r, t); }
	return d;
}
static float damp_at(v3 p, const tim& q) { return q.t > 80.0f ? 0.36f : clampf(step01(0.46f, 0.04f, p.y + 0.07f * gn(p * 3.5f, 41)), 0.34f, 0.62f); }
#include "timber.hpp"
static float woodwork(v3 p) {
	tim q; float d; which(p, &q, &d);
	if (d > 0.05f || q.t > 39.0f) return d;
	if (q.t < 4.0f) return cracks(d, q);
	return cracks(d + 0.0045f * gullies({q.t + 5.0f, q.a * 1.6f, q.b * 1.6f}), q);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.42f, 0.10f, 0.90f)), 0.46f, 0.030f, 0.9f, 341}};
static const seam SEAM[] = {{0.62f, 0.012f, 0.014f, 371}, {0.95f, 0.010f, 0.012f, 377}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
// 树皮黑，劈开的茬浅，铁更黑
static float tone(v3 p) {
	const tim q = frame(p); if (q.t > 105.0f) return 0.30f; if (q.t > 95.0f) return 0.62f; if (q.t > 80.0f) return 0.95f; if (q.t > 29.0f && q.t < 34.0f) return 0.44f; if (q.t > 19.0f && q.t < 24.0f) return 0.40f; if (q.t > 4.0f) return 0.56f;
	const inlog k = in_log(p); return k.r > k.R - 0.035f && k.o < FLAT + 0.02f + 9.0f * step01(1.2f, 1.1f, k.t) ? mix(0.40f, 0.56f, peeled(k)) : 0.78f;
}
#define WOODTONE tone(p)
#define WOODRUNS 0.35f                  // 槽壁上的水印子别一道一道像栅栏
#include "masonry_skin.hpp"
