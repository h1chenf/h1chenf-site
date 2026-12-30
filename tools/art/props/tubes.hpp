// 一股一股的线：每一股是一条弯弯曲曲的管子，粗细沿路变。枯树是几股拧在一起、到上头各自散开的，根也是它们散出去的。
// 粗的地方（几股挤在一起）照形状函数建网格；细枝一圈一圈扫出来（lib.py 的 sweep），面数全花在刀口上。
#pragma once
#include "core.hpp"

struct strand { std::vector<v3> p, n; std::vector<float> r, s; int kind; bool torn; float till; };   // kind 0 = 主股，1 = 枝，2 = 梢；torn = 头上是撕断的；till = 主股粗到哪儿为止照函数建网格
struct pin { float x, y, z, r; };                                                                 // 一股线上定下来的几个点
struct spot { float d, s, a, b, r, end; int t; v3 k; };                                          // 离哪一股最近：顺着它走了多远、横着两向、那儿多粗、离它的头多远
static std::vector<strand> T;

static void finish(strand& q) {                                                                   // 算出走了多远、横着的那根轴（一路带过去不打转）
	int n = (int)q.p.size();
	q.s.assign(n, 0.0f); q.n.assign(n, V(0, 0, 1));
	for (int i = 1; i < n; i++) q.s[i] = q.s[i - 1] + len(q.p[i] - q.p[i - 1]);
	v3 k0 = norm(q.p[1] - q.p[0]);
	v3 u = norm(cross(k0, std::fabs(k0.z) < 0.9f ? V(0, 0, 1) : V(1, 0, 0)));
	for (int i = 0; i < n; i++) {
		v3 k = norm(q.p[std::min(i + 1, n - 1)] - q.p[std::max(i - 1, 0)]);
		u = norm(u - k * dot(u, k)); q.n[i] = u;
	}
}
static void thread(const std::vector<pin>& c, float gnarl, bool torn, float thin, int seed) {      // 主股：从根到梢
	strand q; q.kind = 0; q.torn = torn;
	int n = (int)c.size();
	for (int i = 0; i + 1 < n; i++) {
		pin a = c[std::max(i - 1, 0)], b = c[i], e = c[i + 1], f = c[std::min(i + 2, n - 1)];
		float l = len(V(e.x - b.x, e.y - b.y, e.z - b.z));
		int m = std::max(2, (int)(l / 0.045f));
		for (int j = 0; j < m + (i + 2 == n); j++) {
			float t = (float)j / m, t2 = t * t, t3 = t2 * t;
			auto cr = [&](float A, float B, float C, float D) { return 0.5f * (2 * B + (C - A) * t + (2 * A - 5 * B + 4 * C - D) * t2 + (3 * B - A - 3 * C + D) * t3); };
			v3 p = V(cr(a.x, b.x, e.x, f.x), cr(a.y, b.y, e.y, f.y), cr(a.z, b.z, e.z, f.z));
			p = mix(p, V(mix(b.x, e.x, t), mix(b.y, e.y, t), mix(b.z, e.z, t)), 0.62f * step01(2.3f, 2.9f, b.y));      // 到了上头，弯都是硬折的
			p = p + V(gn(p * 2.7f, seed), 0.6f * gn(p * 2.7f, seed + 1), gn(p * 2.7f, seed + 2)) * gnarl + V(gn(p * 7.0f, seed + 3), 0.5f * gn(p * 7.0f, seed + 4), gn(p * 7.0f, seed + 5)) * (gnarl * 0.45f);
			q.p.push_back(p); q.r.push_back(std::fmax(mix(b.r, e.r, t), 0.0075f));
		}
	}
	finish(q);
	q.till = q.s.back() + 1.0f;
	for (size_t i = q.p.size(); i-- > 0;) if (q.r[i] >= thin) { if (i + 1 < q.p.size()) q.till = q.s[i]; break; }
	T.push_back(q);
}
// 从一股线上抽出一根枝：f 在哪儿（走到几成），az 往哪边（度，0 右、90 上），dz 往前往后，再从枝上抽梢
static void sprout(int from, float f, float az, float dz, float length, float r0, int seed, int kind, int twigs) {
	uint32_t h = mixh(seed * 7919 + 13);
	auto roll = [&]() { h = mixh(h + 0x9e3779b9U); return rnd(h); };
	const strand& P = T[from];
	float at = f * P.s.back(); size_t i = 1;
	while (i + 1 < P.s.size() && P.s[i] < at) i++;
	float t = sat((at - P.s[i - 1]) / (P.s[i] - P.s[i - 1]));
	v3 p = mix(P.p[i - 1], P.p[i], t), d = norm(V(std::cos(az * 0.01745329f), std::sin(az * 0.01745329f), dz));
	strand q; q.kind = kind; q.torn = roll() < 0.35f && r0 > 0.016f; q.till = -1.0f;
	int n = std::max(3, (int)(length / (r0 > 0.030f ? 0.115f : 0.080f)));
	float tip = q.torn ? 0.62f : r0 > 0.030f ? 0.21f : 0.36f;                                 // 中等粗的一路细下去，梢上再分叉，别收成一根刺
	if (q.torn) length *= 0.72f;
	for (int j = 0; j <= n; j++) {
		float g = (float)j / n;
		q.p.push_back(p); q.r.push_back(std::fmax(r0 * mix(1.0f, tip, std::pow(g, 0.8f)), 0.0078f));
		float bend = (j % 3 == 1 ? 1.15f : 0.26f);                                             // 隔几步拐一个硬弯
		v3 w = V(roll() - 0.5f, roll() - 0.5f, (roll() - 0.5f) * 0.7f) * bend + V(-0.10f, 0.07f, -0.10f * d.z);      // 常年的风往左，梢头往上勾
		d = norm(d + w);
		p = p + d * (length / n);
	}
	finish(q);
	int me = (int)T.size();
	T.push_back(q);
	int fork = r0 > 0.020f && !q.torn ? 2 : 0;                                                // 梢头上分两叉
	for (int k = 0; k < twigs + fork; k++) {
		float g = k < twigs ? 0.30f + 0.60f * (k + 0.2f + 0.6f * roll()) / twigs : 0.90f + 0.07f * (k - twigs);
		size_t j = std::min((size_t)(g * n), T[me].p.size() - 2);
		v3 e = norm(T[me].p[j + 1] - T[me].p[j]);
		float base = std::atan2(e.y, e.x) * 57.29578f, off = (k % 2 ? 1.0f : -1.0f) * (30.0f + 35.0f * roll());
		sprout(me, g, base + off, e.z + (roll() - 0.5f) * 0.9f, std::fmin(length, 0.95f) * (k < twigs ? 0.30f + 0.35f * roll() : 0.20f + 0.16f * roll()), std::fmax(T[me].r[j] * 0.62f, 0.0080f), seed * 31 + k + 1, 2, kind == 1 && k < twigs ? (int)(roll() * 2.1f) : 0);
	}
}

// ---------------- 离最近的一股多远 ----------------
static const float WIDE = 0.085f, SEE = 0.055f;                                                   // 格子多大；格子里没东西就当离着这么远
static v3 HO; static int HX, HY, HZ;
static std::vector<std::vector<std::pair<int, int>>> HASH;
static void hash_all(const box& b) {
	HO = b.lo; HX = (int)std::ceil((b.hi.x - b.lo.x) / WIDE); HY = (int)std::ceil((b.hi.y - b.lo.y) / WIDE); HZ = (int)std::ceil((b.hi.z - b.lo.z) / WIDE);
	HASH.assign((size_t)HX * HY * HZ, {});
	for (int t = 0; t < (int)T.size(); t++) for (int i = 0; i + 1 < (int)T[t].p.size(); i++) {
		v3 A = T[t].p[i], B = T[t].p[i + 1];
		float R = std::max(T[t].r[i], T[t].r[i + 1]) * 1.5f + 0.02f + SEE + WIDE * 0.87f;
		int lo[3], hi[3]; const float a[3] = {A.x, A.y, A.z}, c[3] = {B.x, B.y, B.z}, o[3] = {HO.x, HO.y, HO.z}; const int m[3] = {HX, HY, HZ};
		for (int k = 0; k < 3; k++) { lo[k] = std::max(0, (int)std::floor((std::min(a[k], c[k]) - R - o[k]) / WIDE)); hi[k] = std::min(m[k] - 1, (int)std::floor((std::max(a[k], c[k]) + R - o[k]) / WIDE)); }
		for (int z = lo[2]; z <= hi[2]; z++) for (int y = lo[1]; y <= hi[1]; y++) for (int x = lo[0]; x <= hi[0]; x++) {
			v3 q = HO + V(x + 0.5f, y + 0.5f, z + 0.5f) * WIDE;
			if (seg(q, A, B, 0, 0) < R) HASH[((size_t)z * HY + y) * HX + x].push_back({t, i});
		}
	}
}
// 一股线横断面不是圆的：几道肉棱顺着往上拧。u、v 是朝哪边（单位长）
static inline float girth(int t, float s, float u, float v, float r) {
	float th = std::atan2(v, u), big = mix(0.35f, 1.0f, step01(0.010f, 0.05f, r)), i = t * 1.7f;
	return r * (1.0f + big * (0.13f * std::cos(2 * th + 1.9f * s + i) + 0.09f * std::cos(3 * th - 2.7f * s + 2 * i) + 0.05f * std::cos(5 * th + 3.4f * s + i) + 0.16f * gn(V(u * 1.4f, s * 3.6f, v * 1.4f + i), 601)));
}
static inline float swell(int kind, float r) { return kind ? 0.0f : 0.004f * step01(0.02f, 0.05f, r); }      // 主股外头那层木头
static float bunch(v3 p, spot* out, bool thick_only = false) {
	int x = (int)std::floor((p.x - HO.x) / WIDE), y = (int)std::floor((p.y - HO.y) / WIDE), z = (int)std::floor((p.z - HO.z) / WIDE);
	if (out) { out->d = SEE; out->t = -1; out->r = 0.05f; out->s = out->a = out->b = 0; out->end = 1; out->k = V(0, 1, 0); }
	if (x < 0 || y < 0 || z < 0 || x >= HX || y >= HY || z >= HZ) return SEE;
	const auto& L = HASH[((size_t)z * HY + y) * HX + x];
	float D = SEE, near = 9.0f; bool any = false; float lastr = 0;
	for (size_t i = 0; i < L.size();) {
		int t = L[i].first; const strand& q = T[t];
		float best = 9.0f, bt = 0; int bi = -1;
		for (; i < L.size() && L[i].first == t; i++) {
			int j = L[i].second;
			v3 ba = q.p[j + 1] - q.p[j], pa = p - q.p[j];
			float u = dot(pa, ba) / dot(ba, ba);
			if (j + 2 == (int)q.p.size() && q.torn) u = std::fmax(u, 0.0f); else u = sat(u);          // 撕断的头不收圆，留给茬去切
			float d = len(pa - ba * u) - mix(q.r[j], q.r[j + 1], sat(u));
			if (d < best) { best = d; bt = u; bi = j; }
		}
		if (bi < 0) continue;
		float L0 = q.s[bi + 1] - q.s[bi], s = q.s[bi] + bt * L0, r = mix(q.r[bi], q.r[bi + 1], sat(bt));
		if (thick_only && (q.kind != 0 || s > q.till + 0.06f)) continue;
		if (best > 0.09f + 0.3f * r) { D = std::fmin(D, best - 0.3f * r); continue; }
		v3 k = (q.p[bi + 1] - q.p[bi]) * (1.0f / L0), e = p - (q.p[bi] + (q.p[bi + 1] - q.p[bi]) * bt), N = mix(q.n[bi], q.n[bi + 1], sat(bt));
		N = norm(N - k * dot(N, k));
		float a = dot(e, N), b = dot(e, cross(k, N)), l = std::sqrt(a * a + b * b) + 1e-7f, end = q.s.back() - s;
		float collar = q.kind ? 1.0f + 0.55f * std::exp(-s / (r * 2.2f)) : 1.0f;                      // 枝从股上长出来的地方粗一圈
		float d = (std::sqrt(l * l + sqr(dot(e, k))) - girth(t, s, a / l, b / l, r) * collar) * 0.88f;
		if (q.torn) { cell c = worley(V(a / (r * 0.80f), t * 3.1f, b / (r * 0.80f)), 611, 0.85f); d = smax(d, (s - q.s.back() + r * (0.5f + 5.5f * sqr(rnd(c.id)) + 2.2f * c.f1)) * 0.30f, 0.002f); }
		if (thick_only) d = smax(d, s - q.till, 0.002f);
		if (out && d < near) { near = d; out->d = d; out->t = t; out->s = s; out->a = a; out->b = b; out->r = r; out->end = end; out->k = k; }
		float kk = clampf(0.55f * std::fmin(r, any ? lastr : r), 0.004f, 0.022f);
		D = any ? smin(D, d, kk) : std::fmin(D, d);
		any = true; lastr = r;
	}
	return std::fmin(D, SEE);
}

// ---------------- 给 Python 扫细枝用 ----------------
extern "C" int tubes(float* out, int cap) {                 // 一行一个点：第几股、哪种、撕没撕、从多远起扫、位置 3、粗、走了多远、横轴 3
	int n = 0;
	for (int t = 0; t < (int)T.size(); t++) for (size_t i = 0; i < T[t].p.size(); i++, n++) {
		if (!out || n >= cap) continue;
		const strand& q = T[t]; float* o = out + n * 12;
		o[0] = (float)t; o[1] = (float)q.kind; o[2] = q.torn; o[3] = q.till; o[4] = q.p[i].x; o[5] = q.p[i].y; o[6] = q.p[i].z; o[7] = q.r[i]; o[8] = q.s[i]; o[9] = q.n[i].x; o[10] = q.n[i].y; o[11] = q.n[i].z;
	}
	return n;
}
extern "C" void around(int n, const float* in, float* out) {  // 每行：第几股、走了多远、角度、粗；返回那个方向上多粗
	for (int i = 0; i < n; i++) {
		const float* q = in + i * 4; int t = (int)q[0];
		float collar = T[t].kind ? 1.0f + 0.55f * std::exp(-q[1] / (q[3] * 2.2f)) : 1.0f;
		out[i] = girth(t, q[1], std::cos(q[2]), std::sin(q[2]), q[3]) * collar + swell(T[t].kind, q[3]);
	}
}
