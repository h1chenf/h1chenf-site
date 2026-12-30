// 一捆拐杖：走到塔跟前的人用不着了，七根扎在一起，脚叉开自己立着。每根不一样：弯头的、丫杈的、丁字把的、裹布的、疙瘩头的、断了又绑过的，还有一根是孩子的。
#include "core.hpp"
static const box BOX{V(-0.52f, -0.03f, -0.46f), V(0.52f, 1.46f, 0.46f)};
static const float CELL = 0.0046f, LOW = 0.10f;
#include "goods.hpp"
#include "rods.hpp"

// 都从腰上那个扎口过：foot 在地上，过了扎口再往上长
static const float TIEY = 0.735f;
static v3 past(v3 foot, v3 waist, float y) { float t = (y - foot.y) / (waist.y - foot.y); return foot + (waist - foot) * t; }
static limb cane(int id, v3 foot, v3 waist, float top, float r0, float r1, float bow, float tone, std::vector<v3> head = {}, std::vector<float> hr = {}) {
	std::vector<v3> p; std::vector<float> r; const int n = 7;
	for (int i = 0; i <= n; i++) {
		float t = i / (float)n, y = mix(foot.y, top, t); v3 q = past(foot, waist, y);
		float w = bow * std::sin(t * 3.0f + id) * (1.0f - bell(y - waist.y, 0.10f));
		q = q + V(w + 0.010f * gn(V(t * 3.0f, id, 0.5f), 751), 0, 0.8f * w + 0.010f * gn(V(t * 3.0f, id, 7.5f), 752)) * (1.0f - bell(y - waist.y, 0.07f));
		p.push_back(q); r.push_back(mix(r0, r1, t));
	}
	v3 e = p.back(); for (size_t i = 0; i < head.size(); i++) { p.push_back(e + head[i]); r.push_back(hr[i]); }
	return grow(p, r, id, tone);
}
static const v3 W0 = V(0.004f, TIEY, 0.0f);
static const limb A1 = cane(1, V(-0.330f, 0.004f, 0.090f), W0 + V(-0.012f, 0, 0.026f), 1.250f, 0.0135f, 0.0165f, 0.012f, 1.05f, {V(0.030f, 0.052f, -0.006f), V(0.072f, 0.068f, -0.012f), V(0.112f, 0.050f, -0.018f), V(0.126f, 0.008f, -0.020f)}, {0.0170f, 0.0172f, 0.0165f, 0.0150f});            // 弯头
static const limb A2 = cane(2, V(0.310f, 0.004f, 0.130f), W0 + V(0.022f, 0, 0.020f), 1.120f, 0.0145f, 0.0185f, -0.014f, 0.80f, {V(-0.052f, 0.070f, -0.010f), V(-0.082f, 0.150f, -0.014f)}, {0.0140f, 0.0118f});                                                                          // 丫杈
static const limb A2b = grow({A2.k.q[(size_t)(7 * 6) - 4], A2.k.q[(size_t)(7 * 6)] + V(0.012f, 0.050f, 0.004f), A2.k.q[(size_t)(7 * 6)] + V(0.034f, 0.122f, 0.010f)}, {0.0150f, 0.0135f, 0.0115f}, 22, 0.80f);
static const limb A3 = cane(3, V(0.090f, 0.004f, -0.330f), W0 + V(0.006f, 0, -0.030f), 1.325f, 0.0130f, 0.0150f, 0.010f, 1.18f);                                                                                                       // 丁字把
static const limb A4 = cane(4, V(-0.200f, 0.004f, -0.250f), W0 + V(-0.026f, 0, -0.010f), 1.060f, 0.0150f, 0.0190f, 0.016f, 0.92f, {V(0.022f, 0.030f, 0.008f)}, {0.0290f});                                                                 // 疙瘩头
static const limb A5 = cane(5, V(0.060f, 0.004f, 0.310f), W0 + V(0.004f, 0, 0.052f), 1.180f, 0.0135f, 0.0155f, -0.010f, 1.00f);                                                                                                       // 头上裹布
static const limb A6 = cane(6, V(0.360f, 0.004f, -0.120f), W0 + V(0.040f, 0, -0.012f), 0.900f, 0.0110f, 0.0118f, 0.006f, 1.25f);                                                                                                      // 孩子的，矮一大截
static const limb A7 = cane(7, V(-0.120f, 0.004f, 0.240f), W0 + V(-0.036f, 0, 0.016f), 1.010f, 0.0140f, 0.0160f, 0.012f, 0.72f);                                                                                                      // 断过，绑了一截细枝
static const v3 TT = A3.k.q.back();
static const limb BAR = grow({TT + V(-0.098f, 0.010f, 0.022f), TT + V(-0.030f, 0.024f, 0.004f), TT + V(0.036f, 0.022f, -0.008f), TT + V(0.092f, 0.004f, -0.016f)}, {0.0150f, 0.0185f, 0.0180f, 0.0140f}, 31, 1.18f);
static const limb SP = grow({past(V(-0.120f, 0.004f, 0.240f), W0 + V(-0.036f, 0, 0.016f), 0.270f) + V(-0.016f, 0, 0.018f), past(V(-0.120f, 0.004f, 0.240f), W0 + V(-0.036f, 0, 0.016f), 0.400f) + V(-0.018f, 0, 0.020f), past(V(-0.120f, 0.004f, 0.240f), W0 + V(-0.036f, 0, 0.016f), 0.530f) + V(-0.015f, 0, 0.021f)}, {0.0085f, 0.0095f, 0.0080f}, 32, 1.10f);
// 扎口：细绳绕了五圈，打个结，绳头垂着
static strand waist() {
	std::vector<v3> c;
	for (int i = 0; i <= 90; i++) { float a = 1.1f + i * 6.2831853f / 18; c.push_back(V(0.000f + (0.058f + 0.003f * gn(V(a, 0.5f, 0), 753)) * std::cos(a), TIEY - 0.034f + 0.068f * i / 90.0f + 0.004f * std::sin(a * 1.0f + 0.4f), 0.011f + (0.060f + 0.003f * gn(V(a, 5.5f, 0), 754)) * std::sin(a))); }
	return lay(c, 0.0078f, 41, 1.15f, 0.0f, false, 3);
}
static const strand TIE = waist();
static const v3 KN = V(0.030f, TIEY + 0.004f, 0.078f);
static const strand KT = trefoil(KN, V(0.25f, 0.1f, 1), V(0.2f, 1, 0), 0.0220f, 0.0078f, 42, 1.15f, 0.6f, 0.5f);
static const strand E1 = lay({KN + V(0.006f, -0.006f, 0.014f), KN + V(0.022f, -0.022f, 0.026f), KN + V(0.030f, -0.075f, 0.026f), KN + V(0.026f, -0.140f, 0.022f)}, 0.0072f, 43, 1.10f, 1.1f), E2 = lay({KN + V(-0.008f, -0.004f, 0.014f), KN + V(-0.022f, -0.028f, 0.022f), KN + V(-0.024f, -0.070f, 0.022f)}, 0.0072f, 44, 1.10f, 1.1f);
static strand bind(v3 c, v3 dir, float r, float len_, int turns, int id) {           // 缠在一根棍子上的几圈
	std::vector<v3> q; dir = norm(dir); v3 x = norm(cross(dir, V(0, 0, 1))), y = cross(dir, x);
	for (int i = 0; i <= turns * 12; i++) { float a = i * 6.2831853f / 12; q.push_back(c + dir * (len_ * (i / (turns * 12.0f) - 0.5f)) + (x * std::cos(a) + y * std::sin(a)) * (r * (1.0f + 0.05f * gn(V(a, id, 0), 755)))); }
	return lay(q, 0.0056f, id, 1.05f, 0.0f, false, 3);
}
static const v3 D7 = norm(W0 + V(-0.036f, 0, 0.016f) - V(-0.120f, 0.004f, 0.240f)), D3 = norm(A3.k.q[42] - A3.k.q[36]);
static const strand B1 = bind(past(V(-0.120f, 0.004f, 0.240f), W0 + V(-0.036f, 0, 0.016f), 0.325f) + V(-0.007f, 0, 0.009f), D7, 0.0265f, 0.042f, 4, 45), B2 = bind(past(V(-0.120f, 0.004f, 0.240f), W0 + V(-0.036f, 0, 0.016f), 0.480f) + V(-0.007f, 0, 0.009f), D7, 0.0265f, 0.036f, 3, 46), B3 = bind(TT + V(0.000f, 0.006f, -0.002f), V(0.25f, 1.0f, 0.1f), 0.0250f, 0.044f, 4, 47);

// 裹在杖头上的布条：斜着一道压一道，尾巴耷拉下来
static hit wrap(v3 p, const limb& m, float from, float to) {
	hit h; h.mat = CLOTH; h.id = 51; h.d = 9.0f;
	const strand& k = m.k; float best = 1e9f; int at = 0; float tt = 0;
	if (off_box(p, k.lo, k.hi) > sqr(0.08f)) return h;
	for (int i = 0; i + 1 < (int)k.q.size(); i++) { v3 ba = k.q[i + 1] - k.q[i], pa = p - k.q[i]; float t = sat(dot(pa, ba) / dot(ba, ba)), d = len(pa - ba * t); if (d < best) { best = d; at = i; tt = t; } }
	float t = k.s[at] + tt * (k.s[at + 1] - k.s[at]); v3 e = p - mix(k.q[at], k.q[at + 1], tt);
	float al = std::atan2(e.z, e.x), v = (t - from) / 0.030f + al / 6.2831853f, f = v - std::floor(v);
	float r = m.r[at] + 0.0052f + 0.0042f * f + 0.0016f * gn(V(al * 1.5f, t * 40.0f, 0.5f), 756);
	h.d = smax(best - r, std::fmax(from - t, t - to), 0.004f) * 0.7f; h.t = al * 0.022f; h.a = t; h.tone = 0.80f;
	return h;
}
static const v3 HD = A5.k.q.back();
static const float LEN5 = A5.k.s.back();

static void build(v3 p, hit& h) {
	for (const limb* m : {&A1, &A2, &A2b, &A3, &A4, &A5, &A6, &A7, &BAR, &SP}) put(h, branch(p, *m));
	hit c = wrap(p, A5, LEN5 - 0.150f, LEN5 + 0.02f); put(h, c);
	{   // 布尾巴：窄窄一条，耷拉着
		v3 a = HD + V(0.020f, -0.120f, 0.020f), q = p - a; float t = -q.y, sway = 0.020f * std::sin(t * 9.0f) + 0.08f * t;
		if (t > -0.03f && t < 0.22f && std::fabs(q.x) < 0.12f && std::fabs(q.z) < 0.12f) {
			hit s; s.mat = CLOTH; s.id = 52; s.t = q.x - sway; s.a = t; s.tone = 0.80f;
			float w = 0.017f * (1.0f + 0.25f * gn(V(t * 12.0f, 0.5f, 0), 757)), fold = 0.006f * std::sin(s.t * 160.0f + t * 20.0f);
			s.d = smax(std::fmax(std::fabs(s.t) - w, std::fabs(q.z - 0.012f - fold) - 0.0042f), std::fmax(-t - 0.01f, t - 0.165f - 0.020f * gn(V(s.t * 90.0f, 1.5f, 0), 758)), 0.003f) * 0.7f; put(h, s);
		}
	}
	for (const strand* k : {&TIE, &KT, &E1, &E2, &B1, &B2, &B3}) put(h, rope(p, *k));
	if (p.y < 0.05f) for (const limb* m : {&A1, &A2, &A3, &A4, &A5, &A6, &A7}) { v3 f = m->k.q[0]; float o = std::sqrt(sqr(p.x - f.x) + sqr(p.z - f.z)); if (o < 0.10f) put(h, silt(p, o - 0.014f, 0.020f, 0.036f, 95)); }
}
extern "C" void prepare() { cast(1.5f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return step01(0.10f, 0.02f, p.y + 0.04f * gn(p * V(9, 2, 9), 761)); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	(void)n;
	if (q.mat != WOOD) return;
	// 手攥的那一截磨得发亮；树皮留在下半截，深
	float grip = 0.0f;
	if (q.id < 10) grip = step01(q.L - 0.20f, q.L - 0.10f, q.t); else if (q.id == 31 || q.id == 22) grip = 0.8f;
	float bark = (q.id == 2 || q.id == 7 || q.id == 22 || q.id == 4) ? step01(-0.05f, 0.15f, gn(V(q.a * 40.0f, q.t * 5.0f + q.id, q.b * 40.0f), 762) - 0.25f * (q.t / q.L)) : 0.0f;
	c.alb = mix(c.alb, V(0.105f, 0.098f, 0.088f) * (1.0f + 0.5f * gn(p * V(150, 60, 150), 763)), 0.75f * bark * (1 - grip));
	c.alb = c.alb * mix(1.0f, 1.18f, grip); c.rough = mix(c.rough, 0.46f, 0.7f * grip);
}
#include "goods_end.hpp"
