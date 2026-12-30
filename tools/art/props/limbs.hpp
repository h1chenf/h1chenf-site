// 弯木头：树干、枝子、根。一根给几个点（位置、那儿多粗），顺着弯线扫过去；从别的枝上长出来的，接口抹圆。
// 用它的 .cpp：先包 poles.hpp（要用 spikes），自己写 limbs() 列出每一根，extra() 里调 limbs_near(p, d, q)。
#pragma once
#include "core.hpp"

struct knob { float x, y, z, r; };
struct limb { std::vector<v3> c, t, x; std::vector<float> r, l; v3 lo, hi; int seed, torn; float t0, melt, lobes, spin; };      // t0 = 木纹从哪个数起算；melt = 接口抹多圆；lobes = 一瓣一瓣鼓多少；spin = 木纹一米拧多少弧度
static const std::vector<limb>& limbs();

static limb grow(const std::vector<knob>& P, int seed, float t0, float melt, int torn = 0, float gnarl = 0.020f, float lobes = 0.0f, float spin = 0.0f, float hard = 0.0f) {      // hard：弯折得多硬，0 是圆弯，1 是直来直去（枯枝子拐弯是硬的，全是圆弯像橡皮管子）
	limb b; b.seed = seed; b.torn = torn; b.t0 = t0; b.melt = melt; b.lobes = lobes; b.spin = spin; b.lo = V(99, 99, 99); b.hi = V(-99, -99, -99);
	const int n = (int)P.size(); float run = 0;
	for (int i = 0; i + 1 < n; i++) {
		const knob a = P[std::max(i - 1, 0)], s = P[i], e = P[i + 1], f = P[std::min(i + 2, n - 1)]; const float l = len(V(e.x - s.x, e.y - s.y, e.z - s.z)); const int m = std::max(2, (int)(l / 0.028f));
		for (int j = 0; j < m + (i + 2 == n); j++) {
			const float t = (float)j / m, t2 = t * t, t3 = t2 * t; auto cr = [&](float A, float B, float C, float D) { return 0.5f * (2 * B + (C - A) * t + (2 * A - 5 * B + 4 * C - D) * t2 + (3 * B - A - 3 * C + D) * t3); };
			v3 p = V(cr(a.x, s.x, e.x, f.x), cr(a.y, s.y, e.y, f.y), cr(a.z, s.z, e.z, f.z)); p = mix(p, V(mix(s.x, e.x, t), mix(s.y, e.y, t), mix(s.z, e.z, t)), hard); const float loose = sat((run + l * t) / 0.12f);      // 头一截不动，才接得上
			p = p + (V(gn(p * 2.7f, seed), 0.6f * gn(p * 2.7f, seed + 1), gn(p * 2.7f, seed + 2)) * gnarl + V(gn(p * 8.0f, seed + 3), 0.6f * gn(p * 8.0f, seed + 4), gn(p * 8.0f, seed + 5)) * (0.5f * gnarl)) * loose;
			b.c.push_back(p); b.r.push_back(mix(s.r, e.r, t));
		}
		run += l;
	}
	const int k = (int)b.c.size(); float l = 0; const v3 k0 = norm(b.c[1] - b.c[0]); v3 x = norm(cross(k0, std::fabs(k0.z) < 0.9f ? V(0, 0, 1) : V(1, 0, 0)));
	for (int i = 0; i < k; i++) {
		const v3 t = norm(b.c[std::min(k - 1, i + 1)] - b.c[std::max(0, i - 1)]); x = norm(x - t * dot(x, t)); if (i) l += len(b.c[i] - b.c[i - 1]);
		b.t.push_back(t); b.x.push_back(x); b.l.push_back(l); const float r = b.r[i];
		b.lo = V(std::fmin(b.lo.x, b.c[i].x - r), std::fmin(b.lo.y, b.c[i].y - r), std::fmin(b.lo.z, b.c[i].z - r)); b.hi = V(std::fmax(b.hi.x, b.c[i].x + r), std::fmax(b.hi.y, b.c[i].y + r), std::fmax(b.hi.z, b.c[i].z + r));
	}
	return b;
}
static float one_limb(const limb& b, v3 p, tim* q) {
	const v3 g = V(std::fmax(std::fmax(b.lo.x - p.x, p.x - b.hi.x), 0.0f), std::fmax(std::fmax(b.lo.y - p.y, p.y - b.hi.y), 0.0f), std::fmax(std::fmax(b.lo.z - p.z, p.z - b.hi.z), 0.0f));
	if (dot(g, g) > 0.0225f) return len(g);
	const int n = (int)b.c.size(); int near = 0; float m = 1e9f;                                          // 先隔四个点找最近的，再在它左右细找
	for (int i = 0; i < n; i += 4) { const v3 e = p - b.c[i]; const float k = dot(e, e); if (k < m) { m = k; near = i; } }
	m = 1e9f; float h = 0; int at = 0;
	for (int i = std::max(0, near - 5); i < std::min(n - 1, near + 5); i++) {
		const v3 ba = b.c[i + 1] - b.c[i], e = p - b.c[i]; const float k = sat(dot(e, ba) / dot(ba, ba)); const v3 o = e - ba * k; const float x = dot(o, o);
		if (x < m) { m = x; h = k; at = i; }
	}
	const float r = mix(b.r[at], b.r[at + 1], h); if (std::sqrt(m) > r * 1.5f + 0.14f) return std::sqrt(m) - r * 1.25f;
	const v3 c = mix(b.c[at], b.c[at + 1], h), t = norm(mix(b.t[at], b.t[at + 1], h)), x = norm(mix(b.x[at], b.x[at + 1], h)), y = cross(t, x), o = p - c;
	const float over = dot(o, t), z = mix(b.l[at], b.l[at + 1], h) + over, L = b.l[n - 1], u = dot(o, x), v = dot(o, y), an = std::atan2(v, u), w = an + b.spin * z;
	const float rag = 1.0f + b.lobes * (0.6f * std::cos(3.0f * w + b.seed) + 0.4f * std::cos(5.0f * w + 2.0f * b.seed)) + 0.07f * gn(V(z * 2.6f, 1.6f * std::cos(w), 1.6f * std::sin(w) + b.seed), 76) + 0.10f * gn(V(z * 7.0f, b.seed * 1.7f, 0.5f), 77);
	float d = std::hypot(u, v) - r * rag;
	if (q) { const float R = std::hypot(u, v); *q = {b.t0 + z, R * std::cos(w), R * std::sin(w)}; }
	if (over < 0 && at == 0 && h <= 0) d = std::hypot(d + r, over) - r;
	if (b.torn && z > L - 0.5f) d = smax(d, (z - L - spikes(u, v, std::fmax(0.010f, 0.16f * r), 0.7f * r + 0.05f, 75 + b.seed) + 0.7f * u) * 0.35f, 0.004f); else if (over > 0 && at == n - 2) d = std::hypot(std::fmax(d + r, 0.0f), over) - r;
	return d;
}
static float limbs_near(v3 p, float d, tim* q) {
	const std::vector<limb>& B = limbs(); float m = 9.0f; tim best{0, 0, 0}; float hit = 9.0f;
	for (const limb& b : B) { tim t{}; const float e = one_limb(b, p, &t); if (e < hit) { hit = e; best = t; } m = b.melt > 0 && std::fabs(m - e) < b.melt * 4.0f ? smin(m, e, b.melt) : std::fmin(m, e); }
	if (m < d) { if (q) *q = best; return m; }
	return d;
}
