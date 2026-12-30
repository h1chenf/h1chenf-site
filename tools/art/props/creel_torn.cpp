// 鱼篓：柳条编的，大肚子细脖子，口往外翻。往右歪了，左边瘪进去一块；右边让什么顶穿了，前后透亮，立着的条子露在外头，断的支棱着；口沿散了一截，背绳还拖着。
#include "core.hpp"
static const box BOX{V(-0.36f, -0.03f, -0.26f), V(0.34f, 0.56f, 0.36f)};
static const float CELL = 0.0032f, LOW = 0.07f;
#define OWNED
#include "goods.hpp"

static const int N = 26;                                              // 立着的条子几根
static const float P = 0.0098f;                                       // 横编的一行多高
static const int K = 12;
static const float YR[K][2] = {{0.000f, 0.142f}, {0.022f, 0.156f}, {0.068f, 0.175f}, {0.120f, 0.182f}, {0.192f, 0.171f}, {0.258f, 0.148f}, {0.318f, 0.122f}, {0.362f, 0.108f}, {0.396f, 0.105f}, {0.430f, 0.118f}, {0.455f, 0.136f}, {0.480f, 0.156f}};
static const float TOP = 0.456f;
static float radius(float y, float* slope = nullptr) {               // 肚子的线条
	int i = 0; while (i < K - 2 && y > YR[i + 1][0]) i++;
	auto at = [&](int k) { k = k < 0 ? 0 : k > K - 1 ? K - 1 : k; return YR[k]; };
	float x0 = at(i)[0], x1 = at(i + 1)[0], h = x1 - x0, t = clampf((y - x0) / h, -0.5f, 1.5f);
	float m0 = (at(i + 1)[1] - at(i - 1)[1]) / std::fmax(at(i + 1)[0] - at(i - 1)[0], 1e-4f), m1 = (at(i + 2)[1] - at(i)[1]) / std::fmax(at(i + 2)[0] - at(i)[0], 1e-4f);
	float a = at(i)[1], b = at(i + 1)[1], t2 = t * t, t3 = t2 * t;
	if (slope) *slope = ((6 * t2 - 6 * t) * (a - b)) / h + (3 * t2 - 4 * t + 1) * m0 + (3 * t2 - 2 * t) * m1;
	return (2 * t3 - 3 * t2 + 1) * a + (t3 - 2 * t2 + t) * h * m0 + (-2 * t3 + 3 * t2) * b + (t3 - t2) * h * m1;
}
struct along { float s[241]; along() { s[0] = 0; for (int i = 1; i < 241; i++) { float k; radius((i - 0.5f) * 0.002f, &k); s[i] = s[i - 1] + 0.002f * std::sqrt(1 + k * k); } } float at(float y) const { float u = clampf(y / 0.002f, 0.0f, 239.99f); int i = (int)u; return mix(s[i], s[i + 1], u - i); } };
static const along S;                                                 // 顺着肚子往上走了多远

static inline float lean(float y) { return 0.092f * std::pow(std::fmax(y, 0.0f) / 0.45f, 1.6f); }
static const float TIP = 0.24f;                                     // 口往右低多少
static inline float swell(float th, float y) {                       // 不是正圆：底下方一点，左边瘪进去，整个有点扁
	float left = std::cos(th - 2.55f), dent = 0.046f * step01(0.35f, 1.0f, left) * bell(y - 0.215f, 0.070f);
	return 0.045f * std::cos(4 * th) * step01(0.13f, 0.0f, y) * 0.12f + 0.0040f * std::cos(2 * th + 0.6f) + 0.0035f * gn(V(std::cos(th) * 1.7f, y * 9.0f, std::sin(th) * 1.7f), 771) - dent;
}
struct spot { float th, rho, y, R, cs, s, u; };
static spot place(v3 p) {
	spot q; q.y = p.y;
	float x = p.x - lean(p.y), k; q.rho = std::sqrt(x * x + p.z * p.z); q.th = std::atan2(p.z, x);
	q.R = radius(clampf(p.y, 0.0f, 0.476f), &k) + swell(q.th, p.y); q.cs = 1.0f / std::sqrt(1.0f + k * k);
	q.s = S.at(p.y); q.u = q.th * N / 6.2831853f;
	return q;
}
static v3 on(float th, float y, float out = 0.0f) { float r = radius(clampf(y, 0.0f, 0.476f)) + swell(th, y) + out; return V(r * std::cos(th) + lean(y), y, r * std::sin(th)); }

// 破洞：正中在哪个方向、顺着肚子走到哪儿、半宽半高
static const float HT = 0.05f, HS = 0.232f, HW = 0.140f, HH = 0.066f;            // 破在右边的轮廓上，前后透亮：涂黑了也看得出是编的，不是布袋子
static float hole(const spot& q, float grow = 0.0f) {                // 正的 = 在洞里，负的 = 在没断的地方，离断口多远；每一行断在不同的地方
	float x = wrapped(q.th - HT) * q.R, v = q.s / P;
	int j = (int)std::floor(v);
	auto gone = [&](int k) {                                            // 这一行在这儿断没断：正的 = 断了，离断头多远
		float e = 1.0f - sqr(((k + 0.5f) * P - HS) / (HH + grow));
		if (e <= 0) return -9.0f;
		float w = (HW + grow) * std::sqrt(e);
		return std::fmin(x + w * (0.70f + 0.65f * rnd1(k, 781)), w * (0.70f + 0.65f * rnd1(k, 782)) - x);
	};
	float in = gone(j), m = std::fabs(in);
	for (int k = -1; k <= 1; k += 2) {
		float dy = (k < 0 ? v - j : j + 1 - v) * P, g = gone(j + k);
		m = std::fmin(m, (g > 0) != (in > 0) ? dy : std::sqrt(dy * dy + g * g));
	}
	return in > 0 ? m : -m;
}
// 洞口里还立着的几根条子：两根齐的，一根断了往外翘
static strand stake(int i, float y0, float y1, float bow, int id) {
	std::vector<v3> c; float th = i * 6.2831853f / N;
	for (int k = 0; k <= 7; k++) { float t = k / 7.0f; c.push_back(on(th + 0.02f * gn(V(t * 2.0f, i, 0), 783), mix(y0, y1, t), -0.0075f + bow * t * t)); }
	return lay(c, 0.0056f, id, 0.80f, 0.0f, false, 3);
}
static const strand ST[8] = {stake(4, 0.115f, 0.300f, 0.0f, 11), stake(3, 0.115f, 0.300f, 0.003f, 12), stake(2, 0.115f, 0.212f, 0.045f, 13), stake(1, 0.300f, 0.205f, 0.012f, 14), stake(0, 0.115f, 0.300f, 0.0f, 15), stake(-1, 0.115f, 0.178f, 0.030f, 16), stake(-2, 0.115f, 0.300f, 0.002f, 17), stake(-3, 0.115f, 0.300f, 0.0f, 18)};
// 口沿：两股粗条子拧成的，左边散了一截，翘起来
static float brim(float a) { return TOP - TIP * radius(TOP) * std::cos(a); }
static strand rim() {
	std::vector<v3> c; const float a0 = 3.55f, a1 = 3.55f + 5.30f;
	for (int i = 0; i <= 30; i++) { float t = i / 30.0f, a = mix(a0, a1, t); c.push_back(on(a, brim(a) + 0.003f * gn(V(a, 0.5f, 0), 784), 0.004f)); }
	v3 e = c.back(), d = norm(c.back() - c[c.size() - 2]);
	c.push_back(e + d * 0.026f + V(-0.004f, 0.012f, 0.002f)); c.push_back(e + d * 0.050f + V(-0.016f, 0.034f, 0.002f)); c.push_back(e + d * 0.060f + V(-0.036f, 0.062f, -0.004f));
	return lay(c, 0.0112f, 21, 0.86f, 0.55f, false, 4);
}
static const strand RIM = rim();
static strand nub(int i, float up, float out, int id) { float th = i * 6.2831853f / N; float t = brim(th); return lay({on(th, t - 0.02f, -0.004f), on(th, t, -0.002f), on(th, t + up * 0.6f, out * 0.4f), on(th, t + up, out)}, 0.0066f, id, 0.80f, 0.0f, false, 4); }
static const strand NB[4] = {nub(11, 0.038f, 0.016f, 31), nub(12, 0.052f, 0.012f, 32), nub(13, 0.022f, 0.010f, 33), nub(14, 0.044f, 0.024f, 34)};
// 背绳：脖子上绕两圈打个结，垂下来拖到地上，另一头拴在肚子底下
static strand neck() { std::vector<v3> c; for (int i = 0; i <= 44; i++) { float a = 1.9f + i * 6.2831853f / 22; c.push_back(on(a, 0.372f + 0.0165f * i / 44.0f + 0.002f * gn(V(a, 3.5f, 0), 785), 0.0070f)); } return lay(c, 0.0082f, 41, 1.05f, 0.0f, false, 3); }
static const strand NK = neck();
static const v3 KN = on(1.95f, 0.381f, 0.018f), KB = on(1.05f, 0.052f, 0.010f);
static const strand KT = trefoil(KN, KN - V(lean(0.38f), 0.381f, 0), V(0, 1, 0), 0.0215f, 0.0082f, 42, 1.05f, 0.6f, 0.4f), KU = trefoil(KB, V(0.5f, 0.1f, 0.87f), V(0, 1, 0), 0.0190f, 0.0082f, 43, 0.90f, 0.6f, 1.0f);
static const strand SL = lay({KN + V(-0.006f, -0.008f, 0.008f), on(2.08f, 0.336f, 0.013f), on(2.24f, 0.284f, 0.011f), on(2.42f, 0.226f, 0.011f), on(2.56f, 0.172f, 0.011f), on(2.64f, 0.122f, 0.012f), on(2.66f, 0.066f, 0.022f), on(2.64f, 0.022f, 0.050f), V(-0.226f, 0.0085f, 0.150f), V(-0.262f, 0.0085f, 0.212f), V(-0.222f, 0.0085f, 0.266f), V(-0.140f, 0.0085f, 0.262f), V(-0.050f, 0.0085f, 0.240f), V(0.026f, 0.0100f, 0.226f), KB + V(-0.004f, -0.012f, 0.014f)}, 0.0092f, 44, 1.00f);

static void build(v3 p, hit& h) {
	spot q = place(p);
	hit w; w.mat = OWN; w.id = 1; w.t = q.u; w.a = q.s; w.b = q.R; w.W = q.cs;
	float d = (q.rho - q.R) * q.cs;
	w.d = smax(smax(d, p.y - TOP + TIP * (p.x - lean(TOP)), 0.004f), -p.y - 0.006f, 0.010f);
	if (w.d < 0.05f) {
		// 口里头、洞里头是空的
		float pit = std::fmax(q.rho - (q.R - 0.013f), 0.345f - p.y);
		if (d > -0.075f && std::fabs(wrapped(q.th - HT)) < 1.4f) {
			float open = -hole(q), wide = -hole(q, 0.020f), pocket = std::fmax(std::fmax(wide, d + 0.0125f), -0.085f - d);
			pit = std::fmin(pit, std::fmin(pocket, std::fmax(open, -0.030f - d)));
		}
		if (-pit > w.d) { w.d = -pit; if (d < -0.0105f) w.id = 2; }
	}
	put(h, w);
	auto rod = [&](const strand& k, int id) { hit r = rope(p, k); r.mat = OWN; r.b = (float)k.id; r.id = id; put(h, r); };        // 柳条：借绳子的走法，皮是自己的
	for (const strand& k : ST) rod(k, 3);
	for (const strand& k : NB) rod(k, 3);
	rod(RIM, 4);
	for (const strand* k : {&NK, &KT, &KU, &SL}) put(h, rope(p, *k));
	float foot = q.rho - q.R;
	if (p.y < 0.07f && foot < 0.14f) put(h, silt(p, std::fmax(foot, -0.02f), 0.012f, 0.060f, 95));
}
extern "C" void prepare() { cast(1.5f, true); }
// ==== 往下只管细处和颜色 ====
static inline float row_of(const hit& q) { float a = q.t * 6.2831853f / N; return q.a / P + 0.30f * gn(V(std::cos(a) * 1.8f, q.a * 11.0f, std::sin(a) * 1.8f), 791) + 0.10f * gn(V(std::cos(a) * 7.0f, q.a * 40.0f, std::sin(a) * 7.0f), 792); }
// 一上一下地编：条子从立条外头过、里头过，一行换一回。返回往外鼓多高（米），是横的还是立的
static float woven_up(const hit& q, int* row, bool* up) {
	float v = row_of(q); int j = (int)std::floor(v); float f = (v - j - 0.5f) * P, r = 0.0050f * (0.80f + 0.36f * rnd1(j, 793)) * (1.0f + 0.12f * gn(V(q.t * 0.8f, j, 0.5f), 794));
	float c = std::cos(3.14159265f * (q.t + j)), hw = std::fabs(f) < r ? 0.0040f * c + r * std::sqrt(1 - sqr(f / r)) : -9.0f;
	float i = std::floor(q.t + 0.5f), gap = 6.2831853f * q.b / N, du = (q.t - i) * gap, rs = 0.0058f, hs = std::fabs(du) < rs ? rs * std::sqrt(1 - sqr(du / rs)) - 0.0005f : -9.0f;
	*row = j; *up = hs > hw;
	return std::fmax(std::fmax(hw, hs), -0.0065f);
}
static float twist(const hit& q) { return std::pow(std::fabs(std::cos(q.a + q.t * 3.14159265f / 0.052f)), 0.55f); }      // 口沿：两根粗条子对着拧
static float own_in(v3 p, const hit& q) {
	if (q.id == 2) return 0.0f;
	if (q.id == 3) return 0.0006f * gn(V(q.a * 3.0f + q.b, q.t * 9.0f, 0.5f), 805) + 0.0006f * gn(V(q.a * 1.2f + q.b, q.t * 40.0f, 0.5f), 806) - 0.0009f * step01(0.0030f, 0.0f, std::fabs(q.t - 0.055f));
	if (q.id == 4) return 0.0050f * (1.0f - twist(q)) - 0.0010f + 0.0005f * gn(V(q.a * 5.0f, q.t * 30.0f, 0.5f), 807);
	int j; bool up; float h = woven_up(q, &j, &up);
	float fib = up ? gn(V(q.t * 60.0f, q.a * 30.0f, 0.5f), 795) : gn(V(q.t * 3.0f, q.a * 900.0f, 0.5f), 796);
	return 0.0088f - h + 0.00035f * fib + 0.0004f * gn(p * 90.0f, 797);
}
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) {
	(void)n;
	if (q.id == 2) { a = V(0.020f, 0.020f, 0.019f); rough = 0.95f; damp = 0.4f; return; }
	if (q.id >= 3) {
		float t = 0.31f * (0.75f + 0.5f * rnd1((int)q.b, 808)) * (q.id == 4 ? mix(0.30f, 1.05f, twist(q)) : 1.0f) * (1.0f + 0.25f * gn(V(q.a * 1.5f + q.b, q.t * 12.0f, 0.5f), 809) + 0.20f * gn(V(q.a * 12.0f, q.t * 6.0f + q.b, 0.5f), 810)) * (1.0f + 0.4f * edge) * mix(1.0f, 0.4f, cave);
		a = V(1.08f, 1.0f, 0.86f) * t; rough = 0.66f; damp = 0.35f; return;
	}
	int j; bool up; float h = woven_up(q, &j, &up), top = step01(-0.002f, 0.0085f, h);
	float t = 0.33f * (up ? 0.85f : 0.66f + 0.62f * rnd1(j, 798)) * (1.0f + 0.22f * gn(V(q.t * 1.1f, j * 3.1f, 0.5f), 799) + 0.14f * gn(V(q.t * 9.0f, q.a * 500.0f, 0.5f), 800));
	if (!up && ((j >= 36 && j < 41) || rnd1(j, 801) < 0.10f)) t *= 0.42f;                 // 肩上一道没剥皮的条子，颜色深
	t *= mix(0.30f, 1.10f, top) * (1.0f + 0.5f * edge) * mix(1.0f, 0.35f, cave * cave);
	float grey = step01(-0.1f, 0.4f, gn(p * 7.0f, 802)), w = sat(std::fmax(step01(0.30f, 0.75f, wet + 0.3f * gn(p * 26.0f, 803)), 0.8f * step01(0.5f, 1.3f, flow)));
	a = mix(V(1.12f, 1.0f, 0.80f), V(1.0f, 1.0f, 0.97f), grey) * t;
	a = mix(a, a * 0.36f, w);
	rough = mix(0.70f, 0.50f, w) + 0.10f * (1 - top); damp = 0.30f + 0.55f * w + 0.25f * sat(flow);
}
static float soak(v3 p) { return step01(0.080f, 0.015f, p.y + 0.030f * gn(p * V(9, 3, 9), 804)); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	(void)p; (void)n;
	if (q.mat == ROPE && q.id < 40) { c.alb = c.alb * 0.85f; c.rough = 0.80f; }            // 口沿和条子头是柳条，不是麻绳
}
#include "goods_end.hpp"
