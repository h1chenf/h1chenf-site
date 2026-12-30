// 木杆、方木、厚板：撑墙的、断木架的。一件里好几根，各顺各的纹，断口撕着长刺。包它的 .cpp 先写好：
//   poles()       一根一行（见 pole）
//   KNOT[] SPLIT[] PITH RINGW RELIEF damp_at(p, q)   跟 timber.hpp 要的一样；KNOT、SPLIT 里的长度从每根自己的 t0 起算
// 写之前先 #define WOODY，再包 rubble.hpp。细处和颜色都是 timber.hpp 的。
#pragma once
#include "core.hpp"

struct pole {
	v3 a, b;                          // 从 a 到 b
	float w, h, roll;                 // 方的：半宽、半厚、绕着自己拧多少度。圆的：a 头半径、b 头半径
	float t0;                         // 从哪个数起算长：每根岔开，纹和节疤就不一样
	int torn;                         // 0 两头都是锯的，1 = b 头撕断，2 = a 头撕断，3 = 两头都断
	int seed;
	bool round;
	v3 na, nb;                        // 两头锯成什么斜面（朝外；写 0 就是齐着锯）
	float bow;                        // 弯多少（米）：没有一根木头是直的
	float melt = 0;                   // 从前头那根身上长出来的（树杈）：接口抹多圆（米）
};
static const std::vector<pole>& poles();
static float spikes(float a, float b, float big, float tall, int s);
// 不是直杆的（绕着的绳子）、要再抠掉一点的（磨出来的槽）：写之前 #define EXTRA，自己给 extra(p, d, q)，d 是杆子算出来的，返回改过的
#ifdef EXTRA
static float extra(v3 p, float d, tim* q);
#endif

static float one_pole(const pole& k, v3 p, tim* q) {
	const v3 ba = k.b - k.a; const float l = len(ba); const v3 t = ba * (1.0f / l), x = norm(cross(std::fabs(t.y) < 0.9f ? V(0, 1, 0) : V(1, 0, 0), t)), y = cross(t, x), e = p - k.a;
	const float z = dot(e, t), big = std::fmax(k.w, k.h);
	float u = dot(e, x), v = dot(e, y);
	const float far0 = std::fmax(std::hypot(u, v) - big * 1.7f - std::fabs(k.bow), std::fmax(-z, z - l) - 0.16f);
	if (far0 > 0.12f) { if (q) *q = {k.t0 + z, u, v}; return far0; }
	const float m = sat(z / l), way = 6.28f * rnd1(k.seed, 961), sag = k.bow * 4.0f * m * (1.0f - m);
	u -= sag * std::cos(way) + 0.018f * gn(V(z * 1.3f, 0.5f, (float)k.seed), 71); v -= sag * std::sin(way) + 0.018f * gn(V(z * 1.3f, 4.5f, (float)k.seed), 72);
	const float c = std::cos(k.roll * 0.01745329f), s = std::sin(k.roll * 0.01745329f), a = c * u + s * v, b = -s * u + c * v;
	if (q) *q = {k.t0 + z, a, b};
	float d, W = 1.0f + 0.10f * gn(V(z * 3.0f, a * 6.0f, b * 6.0f + k.seed), 73);
	if (k.round) {                                                              // 圆木：一头粗一头细，有鼓有瘪；砍掉的枝子留着个疙瘩
		const float r = mix(k.w, k.h, m), an = std::atan2(b, a);
		d = std::hypot(a, b) - r * W * (1.0f + 0.07f * std::cos(2.0f * an + k.seed) + 0.05f * gn(V(z * 1.9f, 2.0f * std::cos(an), 2.0f * std::sin(an)), 76 + k.seed));
		for (int i = 0; i < 3; i++) {
			const float zi = l * (0.18f + 0.30f * i + 0.14f * rnd1(i, k.seed + 40)), ai = 6.2831853f * rnd1(i, k.seed + 41), g = r * (0.36f + 0.22f * rnd1(i, k.seed + 42));
			const v3 at = V(std::cos(ai) * r, std::sin(ai) * r, zi), w = V(a, b, z) - at, way2 = norm(V(std::cos(ai), std::sin(ai), 0.35f));
			const float along = dot(w, way2), off = len(w - way2 * along);
			d = smin(d, smax(off - g, std::fmax(along - 0.006f, -along - 0.8f * r), 0.006f), 0.022f);
		}
	} else {
		d = smax(std::fabs(a) - k.w * W, std::fabs(b) - k.h * W, 0.012f);
		d = smax(d, (std::fabs(a) / k.w + std::fabs(b) / k.h - 1.86f) * std::fmin(k.w, k.h) * 0.72f, 0.008f);              // 四条棱磨圆、磕掉
	}
	d += 0.0035f * chips(V(z * 0.55f, a, b + k.seed), 0.070f, 74);
	auto cut = [&](v3 n, v3 at, float dull) { const v3 g = len(n) > 0.1f ? norm(n) : t * dull; return dot(p - at, g) + 0.0025f * chips(V(z, a, b) , 0.03f, 77); };
	d = smax(d, k.torn & 2 ? (-z - spikes(a, b, 0.017f, 0.12f, 85 + k.seed) - 0.7f * b) * 0.35f : cut(k.na, k.a, -1.0f), 0.004f);
	d = smax(d, k.torn & 1 ? (z - l - spikes(a, b, 0.017f, 0.15f, 75 + k.seed) + 0.9f * a) * 0.35f : cut(k.nb, k.b, 1.0f), 0.004f);
	return d;
}
static int which(v3 p, tim* q, float* d) {
	int w = 0; float m = 9.0f;
	const std::vector<pole>& P = poles();
	for (size_t i = 0; i < P.size(); i++) { tim t; const float e = one_pole(P[i], p, &t); if (e < m) { w = (int)i; if (q) *q = t; } m = P[i].melt > 0 ? smin(m, e, P[i].melt) : std::fmin(m, e); }
#ifdef EXTRA
	m = extra(p, m, q);
#endif
	if (d) *d = m;
	return w;
}
static tim frame(v3 p) { tim q{}; which(p, &q, nullptr); return q; }
static tim grain(v3 p) { return frame(p); }
