// 枯树、树桩、倒木、露在外头的根、藤的做法。一股一股的线（grow.hpp）并成一棵，横断面不是圆的，是一条条鼓着的肉；
// 皮一块一块掉，掉了的地方是风吹雨打的光木头，纹理拧着走、绕过枝疤；断头是顺着年轮撕开的尖茬；脚边的泥拱起来一圈。
// 用它的 .cpp 先写 BOX、plant()，再写三样：
//   static float cover(v3 at, const spot& h)   这一块皮还在不在，大于 0 在
//   static const hide HIDE                      皮是哪种（一块多宽多长多厚、缝多宽）
//   可选，写在 #include 这个文件之前：#define EXTRA，再写 static float extra(v3 p, float d, spot* h, bool thick)，这件自己独有的形（尖茬、土坨、石头）；
//   #define TRIM(t, p, a, b, r, d, end) 只切某一股的断口，返回切完离表面多远；#define MOSS(p, up) 哪儿长苔；#define FLESH(q, s, x, u, v, r) 粗细再乘几（藤的节）；#define REND(t, s, a, b, r, d, end) 照着表撕开的茬（见 rend.hpp）；
//   #define OTHER，再写 other_skin、other_paint：这件自己的料子（蘑菇、锯开的面），extra 里把 h->mat 写成 3 往上
#pragma once
#include "grow.hpp"

struct spot { float d = 9, s = 0, a = 0, b = 0, r = 0.05f, w = 0, end = 9, gap = 9; int t = -1, mat = 0; float burn = 0; bool raw = false; v3 k = {0, 1, 0}, N = {1, 0, 0}, B = {0, 0, 1}; };      // 离哪一股最近、顺着它走了多远、横着两向、那儿多粗、离断头多远、离第二近的还差多少；mat 0 木头，1 泥，2 石头；burn 烧焦了几成；raw 劈开、撕开的面，没皮，木头是白的
struct hide { float across = 0.045f, along = 0.16f, thick = 0.015f, crack = 0.008f, lift = 0.35f, flake = 1.0f, jit = 0.9f; };      // 一种皮
struct mound { float x, z, rx, rz, h; };                                                          // 脚边拱起来的一堆泥
static std::vector<mound> SOIL;

// ---------------- 离最近的一股多远 ----------------
static const float WIDE = 0.10f, SEE = 0.07f;                                                     // 格子多大；格子里没东西就当离着这么远
static v3 HO; static int HX, HY, HZ;
struct pack { int n = 0; std::vector<int> t, j; std::vector<float> f; };                           // 一格里有哪几节：第几股、第几节；f 里一排一排放着 头 3、尖减头 3、长度平方分之一、头多粗、尖比头粗多少，八个一算
static std::vector<pack> HASH;
static std::vector<std::vector<int>> MARKS; static const std::vector<int> NONE;                    // 一格里有哪几个疤
static inline const std::vector<int>& marks_at(v3 p) {
	int x = (int)std::floor((p.x - HO.x) / WIDE), y = (int)std::floor((p.y - HO.y) / WIDE), z = (int)std::floor((p.z - HO.z) / WIDE);
	return x < 0 || y < 0 || z < 0 || x >= HX || y >= HY || z >= HZ ? NONE : MARKS[((size_t)z * HY + y) * HX + x];
}
static void hash_raw(const box& b) {
	HO = b.lo; HX = (int)std::ceil((b.hi.x - b.lo.x) / WIDE); HY = (int)std::ceil((b.hi.y - b.lo.y) / WIDE); HZ = (int)std::ceil((b.hi.z - b.lo.z) / WIDE);
	HASH.assign((size_t)HX * HY * HZ, {}); MARKS.assign((size_t)HX * HY * HZ, {});
	for (int i = 0; i < (int)SCAR.size(); i++) {
		const scar& c = SCAR[i]; float R = std::max(c.r * (1.8f + 1.2f * c.tall), c.r * 5.0f + 0.02f) + WIDE * 0.87f;
		int x0 = std::max(0, (int)((c.p.x - R - HO.x) / WIDE)), x1 = std::min(HX - 1, (int)((c.p.x + R - HO.x) / WIDE)), y0 = std::max(0, (int)((c.p.y - R - HO.y) / WIDE)), y1 = std::min(HY - 1, (int)((c.p.y + R - HO.y) / WIDE)), z0 = std::max(0, (int)((c.p.z - R - HO.z) / WIDE)), z1 = std::min(HZ - 1, (int)((c.p.z + R - HO.z) / WIDE));
		for (int z = z0; z <= z1; z++) for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) if (len(HO + V(x + 0.5f, y + 0.5f, z + 0.5f) * WIDE - c.p) < R) MARKS[((size_t)z * HY + y) * HX + x].push_back(i);
	}
	for (int t = 0; t < (int)T.size(); t++) for (int i = 0; !T[t].dead && i + 1 < (int)T[t].p.size(); i++) {
		v3 A = T[t].p[i], B = T[t].p[i + 1];
		float R = std::max(T[t].r[i], T[t].r[i + 1]) * 1.55f + 0.02f + SEE + WIDE * 0.87f;
		int lo[3], hi[3]; const float a[3] = {A.x, A.y, A.z}, c[3] = {B.x, B.y, B.z}, o[3] = {HO.x, HO.y, HO.z}; const int m[3] = {HX, HY, HZ};
		for (int k = 0; k < 3; k++) { lo[k] = std::max(0, (int)std::floor((std::min(a[k], c[k]) - R - o[k]) / WIDE)); hi[k] = std::min(m[k] - 1, (int)std::floor((std::max(a[k], c[k]) + R - o[k]) / WIDE)); }
		for (int z = lo[2]; z <= hi[2]; z++) for (int y = lo[1]; y <= hi[1]; y++) for (int x = lo[0]; x <= hi[0]; x++) {
			v3 q = HO + V(x + 0.5f, y + 0.5f, z + 0.5f) * WIDE;
			if (seg(q, A, B, 0, 0) < R) { pack& c = HASH[((size_t)z * HY + y) * HX + x]; c.t.push_back(t); c.j.push_back(i); }
		}
	}
	for (pack& c : HASH) if ((c.n = (int)c.t.size())) {
		int m = (c.n + 7) & ~7; c.f.assign(m * 9, 0.0f);
		for (int i = 0; i < m; i++) { int e = std::min(i, c.n - 1); const strand& q = T[c.t[e]]; int j = c.j[e]; v3 a = q.p[j], d = q.p[j + 1] - a; float v[9] = {a.x, a.y, a.z, d.x, d.y, d.z, 1.0f / std::max(dot(d, d), 1e-12f), q.r[j], q.r[j + 1] - q.r[j]}; for (int k = 0; k < 9; k++) c.f[k * m + i] = v[k]; }
	}
}
#ifndef FLESH
#define FLESH(q, s, x, u, v, r) 1.0f                                                               // 这件自己要的粗细（藤的节疤）
#endif
// 一股的横断面：几条鼓着的肉，中间是一道道收进去的沟，顺着往上拧；再一节一节地粗一点、细一点。u、v 朝哪边，x 走了几个半径
static inline float girth(const strand& q, float s, float x, float u, float v, float r) {
	float big = step01(0.014f, 0.09f, r) * q.bulk, z = q.seed * 0.731f, c = std::cos(q.twist * s + z), e = std::sin(q.twist * s + z), U = u * c + v * e, W = v * c - u * e;
	float m = big > 0.01f ? 0.66f * std::min(std::fabs(gn(V(U * 1.30f, x * 0.15f + z, W * 1.30f), 601)), 0.42f) + 0.26f * std::min(std::fabs(gn(V(U * 2.8f, x * 0.21f, W * 2.8f + z), 602)), 0.40f) - 0.17f : 0.0f;
	float lump = 0.15f * gn(V(U * 0.8f + z, x * 0.42f, W * 0.8f), 603) + 0.07f * gn(V(U * 2.1f, x * 1.2f + z, W * 2.1f), 604);
	return r * (1.0f + big * m + lump) * FLESH(q, s, x, u, v, r);
}
#ifndef FLESH_TOP
#define FLESH_TOP 1.0f                                                                             // FLESH 最多乘几
#endif
static float bunch(v3 p, spot* out, bool thick_only = false) {
	int x = (int)std::floor((p.x - HO.x) / WIDE), y = (int)std::floor((p.y - HO.y) / WIDE), z = (int)std::floor((p.z - HO.z) / WIDE);
	if (out) { *out = spot(); out->d = SEE; }
	if (x < 0 || y < 0 || z < 0 || x >= HX || y >= HY || z >= HZ) return SEE;
	const pack& L = HASH[((size_t)z * HY + y) * HX + x];
	if (!L.n) return SEE;
	struct hit { int t, bi; float bt, r, s, lo, kk, d, end; v3 k, N, B; float a, b; bool use; } H[96]; int n = 0;
	float D = SEE, near = 9.0f, second = 9.0f, rD = 0.05f; bool any = false;
	const int m8 = (L.n + 7) & ~7, cap = std::min(m8, 512); alignas(32) float U[512], E[512];
	{                                                                                              // 头一遍：每一节离得多远，八节一算
		const float *ax = L.f.data(), *ay = ax + m8, *az = ay + m8, *bx = az + m8, *by = bx + m8, *bz = by + m8, *ib = bz + m8, *r0 = ib + m8, *dr = r0 + m8;
		#pragma GCC ivdep
		for (int i = 0; i < cap; i++) {
			const float X = p.x - ax[i], Y = p.y - ay[i], Z = p.z - az[i], u = (X * bx[i] + Y * by[i] + Z * bz[i]) * ib[i], v = std::min(std::max(u, 0.0f), 1.0f), ex = X - bx[i] * v, ey = Y - by[i] * v, ez = Z - bz[i] * v;
			U[i] = u; E[i] = std::sqrt(ex * ex + ey * ey + ez * ez) - r0[i] - dr[i] * v;
		}
	}
	for (int i = 0; i < std::min(L.n, cap) && n < 96;) {                                           // 每一股挑最近的那一节
		const int t = L.t[i]; const strand& q = T[t];
		if (thick_only && q.kind != 0) { while (i < L.n && L.t[i] == t) i++; continue; }
		const int last = q.torn ? (int)q.p.size() - 2 : -1; float best = 9.0f, bt = 0; int bi = -1;
		for (; i < std::min(L.n, cap) && L.t[i] == t; i++) {
			const int j = L.j[i]; float u = sat(U[i]), d = E[i];
			if (j == last && U[i] > 1.0f) { u = U[i]; d = len(p - q.p[j] - (q.p[j + 1] - q.p[j]) * u) - q.r[j + 1]; }      // 断了的头不收圆，留给茬去切
			if (d < best) { best = d; bt = u; bi = j; }
		}
		if (bi < 0) continue;
		if (best > 0.16f + 0.35f * q.r[bi]) { D = std::fmin(D, best - 0.35f * q.r[bi]); continue; }
		for (int z = 0; z < 3 && bi > 0 && dot(p - q.p[bi], q.k[bi]) < 0; z++) bi--;
		for (int z = 0; z < 3 && bi + 2 < (int)q.p.size() && dot(q.p[bi + 1] - p, q.k[bi + 1]) < 0; z++) bi++;
		{                                                                                          // 走到这一节的几成：两头各立一片对开的平面，按离两片多远分，过了节也接得上，不留一圈圈的印
			float d0 = dot(p - q.p[bi], q.k[bi]), d1 = dot(q.p[bi + 1] - p, q.k[bi + 1]);
			if (d0 > 0 && d1 > 0) bt = d0 / (d0 + d1); else if (!(bi == last && d1 <= 0)) bt = d0 <= 0 ? 0.0f : 1.0f;
		}
		float s = q.s[bi] + bt * (q.s[bi + 1] - q.s[bi]), r = mix(q.r[bi], q.r[bi + 1], sat(bt));
		if (thick_only && s > q.till + 0.06f) continue;
		if (best > 0.10f + 0.35f * r) { D = std::fmin(D, best - 0.35f * r); continue; }
		hit& h = H[n++]; h.t = t; h.bi = bi; h.bt = bt; h.r = r; h.s = s; h.use = false;
		h.kk = q.role == 1 ? clampf(1.25f * r, 0.010f, 0.13f) : clampf(0.80f * r, 0.004f, 0.08f); h.lo = (best - (2.13f * FLESH_TOP - 1.0f) * r) * 0.86f;
	}
	auto fine = [&](hit& h) {
		const strand& q = T[h.t]; const int bi = h.bi; const float bt = h.bt, r = h.r; h.use = true;
		v3 k = norm(mix(q.k[bi], q.k[bi + 1], sat(bt))), e = p - (q.p[bi] + (q.p[bi + 1] - q.p[bi]) * bt), N = mix(q.n[bi], q.n[bi + 1], sat(bt));
		N = norm(N - k * dot(N, k)); v3 B = cross(k, N);
		float a = dot(e, N), b = dot(e, B), l = std::sqrt(a * a + b * b) + 1e-7f;
		float collar = q.root > 0 && h.s < q.root * 0.9f + 12.0f * r ? 1.0f + (q.kind ? 0.12f : 0.42f) * std::exp(-std::max(h.s - q.root * 0.9f, 0.0f) / (r * 1.7f)) : 1.0f;      // 枝从母枝上长出来的地方粗一圈；扫出来的细枝这里少粗一点，不然 lib.py 会当它还埋在母枝里，从半空里起头
		float d = (std::sqrt(l * l + sqr(dot(e, k))) - girth(q, h.s, mix(q.x[bi], q.x[bi + 1], bt), a / l, b / l, r) * collar) * 0.86f;
		if (q.flat > 0) {                                                                          // 扁的：边是毛的，顺着丝裂成几缕，越近头裂得越开
			const float f = q.face + q.turn * h.s, c = std::cos(f), z = std::sin(f), y = b * c - a * z, sd = q.seed * 0.7f, head = q.torn ? sat(1.0f - (q.s.back() - h.s) / (0.45f * q.s.back())) : 0.0f;
			const float rag = std::min(1.0f, 0.065f / r), w = r * (0.88f + 0.50f * gn(V(h.s * 3.5f, sd, y > 0 ? 0.0f : 5.0f), 607) + rag * (0.34f * gn(V(h.s * 11.0f, sd, y > 0 ? 3.0f : 8.0f), 608) + 0.24f * gn(V(h.s * 34.0f, sd, y > 0 ? 3.0f : 8.0f), 610))), x = a * c + b * z + q.cup * y * y / r + 0.35f * r * q.flat * gn(V(h.s * 5.0f, sd, 2.0f * y / r), 617);
			const float t = std::max(r * q.flat * (1.0f + 0.6f * gn(V(h.s * 6.0f, sd, y * 1.6f / r), 609)), 0.0055f);
			const float rift = std::fabs(gn(V(y / r * 1.35f + sd, h.s * 1.1f, 0.0f), 618) + 0.10f * gn(V(y / r * 5.0f, h.s * 9.0f, sd), 619)) - 0.03f - 0.16f * head * head;      // 裂缝离这儿多远（按半边宽算）
			d = smax(std::fabs(y) - w, std::fabs(x) - t, 0.6f * t) * 0.92f;
			d = smax(d, -rift * r * 0.45f, 0.35f * t);
		}
		if (q.torn) d = smax(d, (h.s - q.s.back() + r * jag(a, b, r, q.seed, jag_tall(q.r.back()) * q.tear)) * 0.30f / std::max(q.tear, 1.0f), 0.002f);
		if (thick_only) d = smax(d, h.s - q.till, 0.002f);
		h.end = q.torn ? q.s.back() - h.s : 9.0f;
#ifdef REND
		d = REND(h.t, h.s, a, b, r, d, h.end);                                                     // 照着表撕开的茬（rend.hpp）：走到哪儿、横着在哪儿
#endif
#ifdef TRIM
		d = TRIM(h.t, p, a, b, r, d, h.end);                                                       // 这件自己的断口：只切这一股，别的股（断口上的木刺）不动
#endif
		h.d = d; h.k = k; h.N = N; h.B = B; h.a = a; h.b = b;
	};
	if (n) {                                                                                       // 第二遍：最近的先算准；别的要是够不着、揉也揉不到，就不算了
		int w = 0; for (int i = 1; i < n; i++) if (H[i].lo < H[w].lo) w = i;
		fine(H[w]); float m = H[w].d;
		for (int i = 0; i < n; i++) if (i != w) { if (H[i].lo < m + 1.3f * H[i].kk + 0.002f) { fine(H[i]); m = std::fmin(m, H[i].d); } }
	}
	for (int i = 0; i < n; i++) {
		const hit& h = H[i]; if (!h.use) { second = std::fmin(second, h.lo); continue; }
		const strand& q = T[h.t]; const float d = h.d, r = h.r;
		if (d < near) { second = near; near = d; if (out) { out->d = d; out->t = h.t; out->s = h.s; out->a = h.a; out->b = h.b; out->r = q.flat > 0 ? std::max(1.6f * r * q.flat, 0.010f) : r; out->w = mix(q.w[h.bi], q.w[h.bi + 1], h.bt); out->end = h.end; out->k = h.k; out->N = h.N; out->B = h.B; } }
		else second = std::fmin(second, d);
		float kk = q.role == 1 ? clampf(1.25f * std::fmin(r, any ? rD : r), 0.010f, 0.13f) : clampf(0.80f * std::fmin(r, any ? rD : r), 0.004f, 0.08f);
		if (!any || d < D) rD = r;
		D = any ? smin(D, d, kk) : std::fmin(D, d);
		any = true;
	}
	if (out) out->gap = second - near;
	return std::fmin(D, SEE);
}
// 枝疤：外头一圈愈合的唇，中间凹进去；deep 大的是烂空了的洞
static float scarred(v3 p, float d) {
	if (d > 0.09f) return d;
	for (int i_ : marks_at(p)) {
		const scar& c = SCAR[i_];
		v3 e = p - c.p; float R = c.r * (1.8f + 1.2f * c.tall);
		if (dot(e, e) > R * R) continue;
		v3 o = norm(c.n - c.k * dot(c.n, c.k)), u = cross(c.k, o);
		float y = dot(e, c.k) / c.tall, x = dot(e, u), z = dot(e, o), q = std::sqrt(x * x + y * y);
		d -= c.lip * bell(q - c.r * 0.95f, c.r * 0.36f) * bell(z, c.r * 1.8f);
		if (c.deep > 0) { float rim = c.r * 0.70f * (1.0f + 0.35f * gn(p * (0.9f / c.r), 671)); d = smax(d, -(std::sqrt(q * q + sqr(z * c.r / c.deep)) - rim) * std::fmin(1.0f, c.deep / c.r) * 0.8f, c.r * 0.28f); }
	}
	return d;
}
static inline float land(float x, float z) {                                                      // 泥面多高
	float y = 0;
	for (const mound& m : SOIL) y = std::max(y, m.h * bell(std::sqrt(sqr((x - m.x) / m.rx) + sqr((z - m.z) / m.rz)), 1.0f)) + 0.12f * std::min(y, m.h);
	return y * (1.0f + 0.7f * gn(V(x * 5.0f, 1.7f, z * 5.0f), 681)) + 0.012f * gn(V(x * 14.0f, 3.1f, z * 14.0f), 682) - 0.030f - 0.035f * step01(0.02f, 0.0f, y);
}
static inline float shore(float x, float z) {                                                     // 离这堆泥的边多远（正的 = 出去了）：泥只有脚边这一圈，出了圈就没有，不然一整片铺在地底下白费面和贴图
	float d = 9;
	for (const mound& m : SOIL) d = std::min(d, (std::sqrt(sqr((x - m.x) / m.rx) + sqr((z - m.z) / m.rz)) - 1.55f) * std::min(m.rx, m.rz));
	return d + 0.05f * gn(V(x * 4.0f, 0.3f, z * 4.0f), 688);
}
#ifdef EXTRA
static float extra(v3 p, float d, spot* h, bool thick);
#endif
// 干了又湿、一块一块崩开的硬土：大小不一的疙瘩，疙瘩和疙瘩之间是收紧的沟；有的地方崩成平茬，高低错开。amp 高低差多少（米），f 一米几个疙瘩
static float crumb(v3 p, float d, float amp, float f) {
	if (d > amp * 3.0f + 0.05f || d < -0.20f) return d;
	v3 q = p + V(gn(p * (f * 0.55f), 806), gn(p * (f * 0.55f), 807), gn(p * (f * 0.55f), 808)) * (0.55f / f);
	float a = std::fabs(gn(q * (f * 0.75f), 809)), b = std::fabs(gn(q * (f * 1.9f) + V(3.1f, 0, 1.7f), 810)), broke = step01(-0.05f, 0.25f, gn(p * (f * 0.32f), 811));
	float e = std::fabs(gn(q * (f * 4.7f) + V(0, 5.3f, 2.9f), 813));
	d += amp * (0.62f - 1.9f * std::fmin(a, 0.50f)) + amp * 0.46f * (0.42f - 1.7f * std::fmin(b, 0.45f)) + amp * 0.24f * (0.40f - 1.6f * std::fmin(e, 0.45f));
	if (broke > 0) { cell c = worley(q * (f * 1.15f), 812, 1.0f); uint32_t h = c.id; v3 o = (q * (f * 1.15f) - c.at), t = V(rnd(mixh(h + 1)) - 0.5f, rnd(mixh(h + 2)) - 0.5f, rnd(mixh(h + 3)) - 0.5f); d += amp * broke * ((rnd(h) - 0.5f) + 0.9f * dot(t, o)); }
	return d;
}
static float form(v3 p, spot* h, bool thick) {
	float d = scarred(p, bunch(p, h, thick));
#ifdef EXTRA
	d = extra(p, d, h, thick);
#endif
	if (!SOIL.empty() && p.y < 0.6f) {
		float e = (p.y - land(p.x, p.z)) * 0.75f;
		if (e < 0.06f) e = crumb(p, e, 0.022f, 7.0f) * 0.85f;                  // 一疙瘩一疙瘩的
		e = smax(e, shore(p.x, p.z) * 0.8f, 0.03f);
		if (e < d) h->mat = 1;
		d = smin(d, e, 0.022f);
	}
	return d;
}
// 夹在根里、散在泥里的石头：一面一面的断面，棱稍微磨圆
struct rock { v3 c; float r, sx, sy, sz; int seed; };
static float boulder(v3 p, const rock& q) {
	v3 e = p - q.c; float l = len(e); if (l > q.r * 2.2f) return l - q.r * 1.35f;
	e = roty(e, q.seed * 1.3f) * V(q.sx, q.sy, q.sz); float d = -9;
	for (int i = 0; i < 13; i++) {                                 // 十三个朝四面八方的面，远近不一
		float y = 1.0f - 2.0f * (i + 0.5f) / 13.0f, a = 2.39996f * i + 1.1f * rnd1(i, q.seed + 831); float w = std::sqrt(1.0f - y * y);
		d = smax(d, dot(e, norm(V(w * std::cos(a), y + 0.35f * (rnd1(i, q.seed + 832) - 0.5f), w * std::sin(a)))) - q.r * (0.66f + 0.30f * rnd1(i, q.seed + 833)), q.r * 0.10f);
	}
	return (d + q.r * 0.05f * gn(p * (2.2f / q.r), 834)) * 0.85f / std::max(q.sx, std::max(q.sy, q.sz));
}
#ifndef STONE_TONE
#define STONE_TONE 0.33f                                                                           // 石头多白
#endif
#ifndef STONE_RUN
#define STONE_RUN 0.46f                                                                            // 石头上雨水走过的几道有多黑（1 = 看不出来）
#endif
#ifndef STONE_PIT
#define STONE_PIT 0.0f                                                                             // 石头面上磨出来的浅窝、蚀坑多深（路面那种灰岩写 1）
#endif
#ifndef STONE_SPECK
#define STONE_SPECK 1.0f                                                                           // 石头面上的花斑多重（躺平了的石板镜头贴着看，花斑会挤成一条条的，像木板，写小些）
#endif
#ifndef STONE_DEEP
#define STONE_DEEP 1.0f                                                                            // 朝镜头里头那个方向的花纹拉长多少（躺平的石板从侧面看，深处全挤扁了：写 0.35，挤完正好是圆的）
#endif
#ifndef STONE_FINE
#define STONE_FINE 1.0f                                                                            // 石头面上细小的起伏多深（脚踩平了的写小些）
#endif
#ifndef STONE_CUT
#define STONE_CUT(p) 0.0f                                                                          // 这件自己要在石头面上添的（一道横着裂过去的缝……），往里是正
#endif
#ifndef STONE_WET
#define STONE_WET 1.0f                                                                             // 石头多湿、多滑（朝着逆光的大面写小些，不然一整片白）
#endif
#ifndef RAW_TONE
#define RAW_TONE 1.35f                                                                             // 撕开的生木头比风吹旧了的白几倍
#endif
#ifndef MUD
#define MUD(p) 1.0f                                                                                // 石头上糊不糊泥
#endif
#ifndef TEXEL
#define TEXEL 0.0f                                                                                 // 贴图一个像素摊到面上多大（米）。大树摊得薄，比像素还细的纹路画出来是一串黑点：写上它，太细的自己收掉、太窄的裂口放宽到画得出来
#endif
static inline float fits(float f) { return TEXEL > 0 ? step01(0.55f, 0.28f, f * TEXEL) : 1.0f; }       // 一米变 f 回的纹路，这张贴图画不画得出来
static float cover(v3 at, const spot& h);
extern const hide HIDE;
static inline float hide_thick(float r, int role = 0) { return std::min(HIDE.thick * clampf(std::sqrt(r / 0.20f), 0.22f, 1.2f) * (role == 1 ? 0.62f : 1.0f), 0.16f * r); }
static float body(v3 p) {
	spot h; float d = form(p, &h, false);
	if (d > 0.05f || h.mat || h.t < 0) return d;
	return d - 0.62f * hide_thick(h.r, T[h.t].role) * step01(-0.10f, 0.10f, cover(p, h));
}
static float limb(v3 p) {                                          // 只要粗的那一截，网格照它建
	spot h; float d = form(p, &h, true);
	if (d > 0.05f || h.mat || h.t < 0) return d;
	return d - 0.62f * hide_thick(h.r, T[h.t].role) * step01(-0.10f, 0.10f, cover(p, h));
}
static void hash_all(const box& b) {                               // 顺手把断口上的木刺坐实：根上没扎进木头的往里挪，挪不进去的不要
	hash_raw(b); bool moved = false;
	for (int t = (int)T.size(); t-- > 0;) {
		strand& q = T[t]; if (q.role != 3 || q.dead) continue;
		v3 c = q.from >= 0 ? q.p[0] : V(0, q.p[0].y, 0); if (q.from >= 0) { const strand& m = T[q.from]; float best = 1e9f; for (size_t i = 0; i + 1 < m.p.size(); i++) { v3 d = m.p[i + 1] - m.p[i]; v3 e = m.p[i] + d * sat(dot(q.p[0] - m.p[i], d) / std::max(dot(d, d), 1e-12f)); float l = len(e - q.p[0]); if (l < best) { best = l; c = e; } } }
		v3 in = norm(c - q.p[0]), k = norm(q.p[1] - q.p[0]); const v3 a0 = q.p[0]; float R = q.r[0], go = -1;
		for (int i = 0; i <= 14 && go < 0; i++) { v3 a = a0 + in * (0.005f * i) - k * (0.004f * i); if (limb(a) < -0.45f * R && limb(a + k * (0.8f * R)) < -0.25f * R) go = (float)i; }
		if (go < 0) { q.dead = true; moved = true; continue; }      // 只记一笔不要了，不真的拿掉：拿掉了后头的号全往前错，表里记的、这件自己记的号就都指错了
		if (go > 0) { v3 o = in * (0.005f * go) - k * (0.004f * go); for (v3& e : q.p) e = e + o; moved = true; }
	}
	if (moved) hash_raw(b);
}
// ==== 往下只管细处和颜色 ====

// ---------------- 木头的纹理：顺着长、绕着枝疤走 ----------------
struct fibre { float u, v, s, r, R0, R1, m; };
static fibre fibres(v3 p, const spot& h) {
	const strand& q = T[std::max(h.t, 0)];
	float a = h.a, b = h.b;
	for (int i_ : marks_at(p)) {
		const scar& c = SCAR[i_];                                    // 纹理碰上疤就让开，过了再合拢（水绕过石头那样）
		v3 e = p - c.p; if (dot(e, e) > sqr(c.r * 5.0f + 0.02f)) continue;
		v3 o = norm(c.n - c.k * dot(c.n, c.k)), u = cross(c.k, o);
		float y = dot(e, c.k) / std::max(c.tall, 1.0f), x = dot(e, u), q2 = std::max(x * x + y * y, sqr(c.r * 0.8f)), off = -0.95f * x * c.r * c.r / q2 * bell(dot(e, o), c.r * 3.0f);
		a += dot(u, h.N) * off; b += dot(u, h.B) * off;
	}
	float l = std::max(std::sqrt(a * a + b * b), 0.72f * h.r) + 1e-7f, f = q.twist * h.s + q.seed * 0.731f, cc = std::cos(f), ss = std::sin(f);      // 劈开、撕开的面在里头，那儿照真的位置走，不往芯子上收
	float lg = std::log2(std::max(h.r, 0.006f) / 0.2f), i = std::floor(lg);
	return {(a * cc + b * ss) / l, (b * cc - a * ss) / l, h.s + 3.7f * h.t, h.r, 0.2f * std::exp2(i), 0.4f * std::exp2(i), step01(0.55f, 1.0f, lg - i)};
}
static inline float gl(const fibre& g, float fx, float fy, int seed) {      // 顺着木纹拉长的噪声：横着一米变 fx 回，竖着一米变 fy 回
	float A = gn(V(g.u * g.R0 * fx, g.s * fy, g.v * g.R0 * fx), seed);
	return g.m <= 0.001f ? A : mix(A, gn(V(g.u * g.R1 * fx, g.s * fy, g.v * g.R1 * fx), seed), g.m);
}
static inline float calm(const fibre& g) { return step01(0.00f, 0.20f, gl(g, 5.0f, 0.60f, 661) + 0.28f * gl(g, 17.0f, 1.9f, 662)); }      // 三成多的面是素的，眼睛有地方歇
struct wear { float cut, crack, step; };                              // 往里去多少、是不是在裂缝里、是第几层
static wear wood_wear(const fibre& g) {
	float big = step01(0.010f, 0.09f, g.r), c = calm(g), loud = 1.0f - 0.88f * c;
	float bend = 0.10f * gl(g, 9.0f, 2.2f, 634);
	float A = 1.0f - std::min(1.0f, std::fabs(gl(g, 10.0f, 0.62f, 611) + 0.5f * bend) * 5.0f), B = 1.0f - std::min(1.0f, std::fabs(gl(g, 33.0f, 1.5f, 612) + bend) * (TEXEL > 0 ? std::min(3.6f, 0.0115f / TEXEL) : 3.6f));
	float C = mix(0.5f, std::fabs(gl(g, 92.0f, 3.0f, 613)), fits(92.0f)), D = gl(g, 190.0f, 6.0f, 614) * fits(190.0f);
	// 外头一层层起了皮：层和层的交界拖着一条条长刺
	float lay = gl(g, 6.5f, 0.85f, 641) + 0.42f * gl(g, 44.0f, 2.1f, 642) + 0.16f * fits(125.0f) * gl(g, 125.0f, 4.6f, 643);
	const float soft = 4.0f * TEXEL; float st = step01(0.07f - soft, 0.10f + soft, lay) + step01(0.33f - soft, 0.36f + soft, lay);      // 坎子太陡，坎脚下那一线看天是黑的，大树上就成了一串点
	// 深的裂口：少，长，头尾收尖
	float z = std::fabs(gl(g, 6.2f, 0.30f, 631) + 0.8f * bend), there = step01(0.03f, 0.22f, gl(g, 4.2f, 0.75f, 632)), wide = std::max(0.026f + 0.060f * step01(-0.1f, 0.4f, gl(g, 6.0f, 1.3f, 633)), 10.0f * TEXEL), k = step01(wide, wide * 0.22f, z) * there;
	wear w;
	w.crack = k * big; w.step = st;
	w.cut = loud * (0.0070f * big * A * A + mix(0.0007f, 0.0030f, big) * B * std::sqrt(B)) + mix(0.0005f, 0.0013f, big) * (1.0f - 0.45f * c) * (0.5f - C) + 0.00035f * D + mix(0.0006f, 0.0050f, big) * st + 0.022f * big * k;
	return w;
}

// ---------------- 皮：一块一块的，边是真的边 ----------------
struct plate { float e = 9; uint32_t id = 0, id2 = 0; v3 at = {0, 0, 0}, at2 = {0, 0, 0}; };      // 离这块的边多远（米）、这块和边那头那块的号、正中
static plate plates(v3 q, v3 K, int s, float jit) {                 // q = 位置乘过 K 的；K 是横竖各一米几块
#ifdef HAVE_CROWD
	crowd g; gather(q, s, jit, g);
	int b = 0; float f = 1e9f;
	for (int i = 0; i < 27; i++) { const bool a = g.d[i] < f; b = a ? i : b; f = a ? g.d[i] : f; }
	const float X = g.x[b], Y = g.y[b], Z = g.z[b]; alignas(32) float e[32];
	#pragma GCC ivdep
	for (int i = 0; i < 32; i++) { const float x = (g.x[i] - X) * K.x, y = (g.y[i] - Y) * K.y, z = (g.z[i] - Z) * K.z; e[i] = 0.5f * (g.d[i] - f) / std::sqrt(x * x + y * y + z * z + 1e-12f); }      // 中垂面离这儿真有多远
	plate c; c.id = g.id[b]; c.at = V(X, Y, Z); int o = b;
	for (int i = 0; i < 27; i++) { const bool a = i != b && e[i] < c.e; o = a ? i : o; c.e = a ? e[i] : c.e; }
	c.id2 = g.id[o]; c.at2 = V(g.x[o], g.y[o], g.z[o]);
	return c;
#else
	int ix = (int)std::floor(q.x), iy = (int)std::floor(q.y), iz = (int)std::floor(q.z);
	v3 P[27]; uint32_t H[27]; int n = 0, b = 0; float f = 1e9f;
	for (int k = -1; k <= 1; k++) for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++, n++) {
		uint32_t h = H[n] = hsh(ix + i, iy + j, iz + k, s);
		P[n] = V(ix + i + 0.5f + (rnd(h) - 0.5f) * jit, iy + j + 0.5f + (rnd(mixh(h + 1)) - 0.5f) * jit, iz + k + 0.5f + (rnd(mixh(h + 2)) - 0.5f) * jit);
		v3 e = P[n] - q; float d = dot(e, e); if (d < f) { f = d; b = n; }
	}
	plate c; c.id = H[b]; c.at = P[b];
	for (int i = 0; i < 27; i++) if (i != b) {
		v3 g = P[i] - P[b]; float d = dot((P[i] + P[b]) * 0.5f - q, g) / len(g * K);      // 中垂面离这儿真有多远
		if (d < c.e) { c.e = d; c.id2 = H[i]; c.at2 = P[i]; }
	}
	return c;
#endif
}
struct crust { float on, h, e, id, edge, cr; };                        // 有没有皮、皮面多高、离缝多远、这块的号、是不是掉皮的边、缝多宽
static crust bark_at(v3 p, const spot& h) {
	crust c{0, 0, 9, 0, 0, 0.01f};
	float rough = cover(p, h);
	if (rough < -0.55f) return c;
	const strand& q = T[h.t];
	float f = q.twist * h.s + q.seed * 0.731f, cc = std::cos(f), ss = std::sin(f), hs = hide_scale(h.r), al = HIDE.along * (q.role == 1 ? 2.3f : 1.0f);      // 根的皮是一缕一缕的，长
	v3 K = V(hs / HIDE.across, hs / al, hs / HIDE.across), u = V((h.a * cc + h.b * ss) * K.x, h.w / al + h.t * 5.3f, (h.b * cc - h.a * ss) * K.z);
	v3 w = V(gn(p * (3.2f * hs), 641), gn(p * (3.2f * hs), 642), gn(p * (3.2f * hs), 643));
	u = u + w * 0.55f + V(gn(p * (17.0f * hs), 644), 0, gn(p * (17.0f * hs), 645)) * 0.16f;
	plate a = plates(u, K, 647, HIDE.jit);
	auto world = [&](v3 at) { v3 o = at - u; float A = o.x / K.x, B = o.z / K.z; return p + h.N * (A * cc - B * ss) + h.B * (A * ss + B * cc) + h.k * (o.y / K.y); };      // 那块的正中在哪儿
	auto left = [&](uint32_t id, v3 at) { return cover(world(at), h) + 0.24f * (rnd(mixh(id + 3)) - 0.5f) > 0.0f; };
	c.on = left(a.id, a.at); c.e = a.e; c.id = rnd(mixh(a.id + 7));
	if (!c.on) return c;
	bool other = left(a.id2, a.at2);
	c.edge = other ? 0.0f : 1.0f;
	float t = hide_thick(h.r, q.role), cr = HIDE.crack * clampf(std::sqrt(h.r / 0.2f), 0.35f, 1.1f);
	c.cr = cr;
	float top = std::sqrt(sat(a.e / cr)), tilt = dot(a.at - u, V(rnd(mixh(a.id + 21)) - 0.5f, 0.7f * (rnd(mixh(a.id + 22)) - 0.5f), rnd(mixh(a.id + 23)) - 0.5f)) * 0.55f;
	float fl = fbm(p * (38.0f * hs) + V(0, c.id * 9.0f, 0), 3, 651), terr = (std::floor(fl * 5.0f) + step01(0.25f, 0.75f, fl * 5.0f - std::floor(fl * 5.0f))) * 0.2f;      // 面上一层层剥
	plate m = plates(u * V(2.3f, 1.7f, 2.3f), K * V(2.3f, 1.7f, 2.3f), 653, 0.95f);
	float small = step01(cr * 0.55f, cr * 0.08f, m.e);
	c.h = t * ((other ? mix(0.22f, 1.0f, top) : top * (1.0f + HIDE.lift * bell(a.e, cr * 2.2f))) * (0.84f + 0.32f * c.id) + (tilt + 0.42f * HIDE.flake * terr - 0.30f * small) * top);
	return c;
}

// ---------------- 苔和癣 ----------------
static inline float upness(const spot& h) { float l = std::sqrt(h.a * h.a + h.b * h.b) + 1e-6f; return (h.N.y * h.a + h.B.y * h.b) / l; }      // 这个面朝上几成
#ifndef MOSS
#define MOSS(p, up) (0.55f * (up) + 0.9f * step01(0.7f, 0.0f, (p).y) - 0.78f)                      // 哪儿长苔：朝上的、挨着地的
#endif
static float moss_at(v3 p, const spot& h) {
	float w = MOSS(p, upness(h)); if (w < -0.6f) return 0.0f;
	return step01(0.0f, 0.22f, w + 0.55f * gn(p * 4.5f, 691) + 0.30f * gn(p * 17.0f, 692) + 0.12f * gn(p * 60.0f, 693));
}
static inline float lichen_at(v3 p, float* in = nullptr) {           // 一朵一朵的癣，边是一圈小圆齿
	cell c = worley(p * 15.0f + V(gn(p * 60.0f, 695), gn(p * 60.0f, 696), gn(p * 60.0f, 697)) * 0.10f, 694, 0.8f);
	float there = rnd(mixh(c.id + 31)), size = 0.12f + 0.30f * rnd(mixh(c.id + 32));
	if (there > 0.34f || gn(p * 1.6f, 698) < -0.02f) return 0.0f;
	if (in) *in = c.f1 / size;
	return step01(size, size - 0.05f, c.f1);
}
#ifdef OTHER                                                                                       // 这件自己的料子（蘑菇、锯开的面）：extra 里把 h->mat 写成 3 往上
static float other_skin(v3 p, const spot& h, float d);
static Paint other_paint(v3 p, v3 n, const spot& h, float cave, float edge);
#endif
#ifndef EXTRA_SKIN
#define EXTRA_SKIN(p, h, d) (d)
#endif
static plate char_at(v3 p, const spot& h) { v3 w = V(gn(p * 9.0f, 661), gn(p * 9.0f, 662), gn(p * 9.0f, 663)) * 0.35f; return plates(V(h.a * 42.0f, h.s * 24.0f, h.b * 42.0f) + w, V(42.0f, 24.0f, 42.0f), 664, 0.75f); }
static float skin(v3 p) {
	spot h; float d = form(p, &h, false);
	if (d > 0.05f || (h.t < 0 && !h.mat)) return d;                    // 离根远的泥和石头也要有细处
	if (h.mat == 1) {                                                  // 泥：碎土、细缝、夹着小石子
		cell c = worley(p * 34.0f, 683, 1.0f);
		return d + 0.0075f * fbm(p * 30.0f, 4, 684, 0.62f) + 0.0045f * std::fabs(gn(p * 60.0f, 685)) - 0.0065f * step01(0.32f, 0.20f, c.f1) * (rnd(c.id) < 0.22f ? 1.0f : 0.0f) + 0.0014f * gn(p * 170.0f, 686);
	}
	if (h.mat == 2) {                                                  // 石头：直来直去、断断续续的裂纹，不是弯弯绕绕的虫道
		const v3 K = V(4.2f, 2.6f, 4.2f), q = p * V(1.0f, 1.0f, STONE_DEEP); plate c = plates(q * K + V(gn(q * 3.0f, 861), gn(q * 3.0f, 862), gn(q * 3.0f, 863)) * 0.10f, K, 836, 0.95f);
		return d + STONE_FINE * 0.0028f * fbm(q * 24.0f, 3, 835) + 0.0038f * step01(0.0055f, 0.0008f, c.e + 0.0016f * gn(q * 45.0f, 839)) * step01(0.02f, 0.30f, gn(q * 2.3f, 838)) - STONE_FINE * 0.0008f * gn(q * 150.0f, 837)
			+ (STONE_PIT > 0 ? STONE_PIT * (0.0042f * step01(0.62f, 0.10f, worley(q * 17.0f, 843).f1) * step01(-0.10f, 0.25f, gn(q * 3.1f, 844)) + 0.0052f * step01(0.34f, 0.60f, fbm(q * 46.0f, 2, 845, 0.5f)) * step01(0.0f, 0.30f, gn(q * 4.3f, 846))) : 0.0f) + STONE_CUT(p);
	}
#ifdef OTHER
	if (h.mat >= 3) return other_skin(p, h, d);
#endif
	if (d < -0.05f) return d;
	fibre g = fibres(p, h); crust c = bark_at(p, h);
	float wd = d + wood_wear(g).cut * (h.raw ? 0.40f : 1.0f);          // 撕开的生木头平一些，只有一条条细长的丝
	if (h.raw) wd += 0.0016f * step01(0.10f, 0.30f, gl(g, 58.0f, 1.1f, 646)) - 0.0022f * step01(0.22f, 0.34f, gl(g, 24.0f, 0.8f, 647));
	if (h.burn > 0.01f) { plate k = char_at(p, h); wd += h.burn * (0.0065f * step01(0.0065f, 0.0006f, k.e) + 0.0045f * (rnd(k.id) - 0.4f)); }      // 烧焦的木头裂成一方一方的炭块
	if (c.on > 0) wd = std::min(wd, d + 0.25f * wood_wear(g).cut - c.h);
	float m = moss_at(p, h);
	if (m > 0.0f) wd -= m * (0.0050f + 0.0045f * gn(p * 42.0f, 687) + 0.0022f * gn(p * 130.0f, 688)) * clampf(h.r / 0.05f, 0.3f, 1.0f);
	return EXTRA_SKIN(p, h, wd);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	(void)ao;
	spot h; form(p, &h, false);
	float low = step01(0.45f, 0.0f, p.y);
#ifdef OTHER
	if (h.mat >= 3) return other_paint(p, n, h, cave, edge);
#endif
	if (h.mat == 1 || (h.t < 0 && h.mat != 2)) {                       // 泥：黑的，低处汪着水
		cell c = worley(p * 34.0f, 683, 1.0f); float grit = rnd(c.id) < 0.22f && c.f1 < 0.26f ? 1.6f : 0.0f, dry = step01(-0.10f, 0.35f, gn(p * 3.7f, 704) + 0.35f * n.y + 0.4f * edge - 0.3f * cave);
		float t = 0.074f * mix(1.0f, 1.65f, dry) * (1.0f + 0.5f * gn(p * 11.0f, 701) + 0.6f * gn(p * 70.0f, 702) + grit) * mix(1.0f, 0.34f, cave) * (1.0f + 0.7f * edge);      // 底下湿的是黑的，翘起来那层干了，浅一点
		return {V(1.10f, 1.0f, 0.86f) * t, mix(0.98f, 0.74f, step01(0.05f, 0.40f, gn(p * 6.0f, 703) + 0.4f * cave)), 0.55f};
	}
	if (h.mat == 2) {                                                  // 石头：灰白；糊着泥的地方黑；一朵朵的癣；雨水老走的那几道是黑的
		const v3 q = p * V(1.0f, 1.0f, STONE_DEEP); float t = STONE_TONE * (1.0f + 0.34f * fbm(q * 2.4f, 3, 837) + STONE_SPECK * (0.42f * fbm(q * 13.0f, 4, 838) + 0.14f * gn(q * 140.0f, 841))) * mix(1.0f, 0.36f, cave) * (1.0f + 0.5f * edge) * mix(1.0f, 0.20f, sat(150.0f * STONE_CUT(p))), mud = MUD(p) * step01(-0.05f, 0.30f, gn(p * 9.0f, 839) + 0.35f * gn(p * 31.0f, 840) - 0.25f * n.y + 0.5f * cave - 0.05f);
		float run = step01(0.20f, 0.85f, flow + 0.25f * gn(p * V(7.0f, 1.2f, 7.0f), 842)), in = 1, li = lichen_at(p, &in) * step01(-0.55f, 0.1f, n.y);
		v3 o = mix(V(1.02f, 1.0f, 0.94f) * t, V(0.94f, 1.0f, 0.88f) * (0.52f * (0.72f + 0.42f * in)), 0.6f * li) * mix(1.0f, STONE_RUN, run);
		return {mix(o, V(1.10f, 1.0f, 0.86f) * 0.10f, mud), mix(mix(mix(0.97f, 0.80f, STONE_WET), mix(0.92f, 0.62f, STONE_WET), run), 0.94f, mud), std::max(mix(0.45f * STONE_WET, 0.8f, mud), 0.85f * STONE_WET * run)};
	}
	fibre g = fibres(p, h); wear w = wood_wear(g); crust c = bark_at(p, h);
	if (h.raw) { w.crack *= 0.30f; w.step *= 0.4f; cave *= 0.55f; }
	float thin = T[h.t].role == 3 ? 0.0f : step01(0.050f, 0.014f, h.r);
	// 光木头：银灰的底，一条条深浅；裂口里黑，棱上亮；外头那层剥了的地方颜色暖一点、浅一点
	float tone = 0.420f * (1.0f + 0.42f * gl(g, 3.6f, 0.5f, 705) + 0.40f * gl(g, 30.0f, 1.3f, 706) + 0.34f * fits(120.0f) * gl(g, 120.0f, 3.2f, 707) + 0.22f * fbm(p * 7.0f, 3, 708));
	if (h.raw || T[h.t].role == 3) tone *= RAW_TONE;                      // 撕开的面比风吹了几十年的白
	tone *= mix(1.0f, 1.22f, sat(w.step)) * mix(1.0f, 0.30f, sat(1.3f * cave)) * (1.0f + 0.85f * edge) * mix(1.0f, 0.16f, w.crack);
	Paint o{V(1.05f, 1.0f, 0.90f) * tone, mix(0.86f, 0.70f, calm(g)), 0.40f};
	o.alb = o.alb * mix(1.0f, 0.42f, step01(0.25f, 0.95f, flow)); o.damp = mix(o.damp, 0.9f, step01(0.2f, 0.9f, flow));      // 雨水老走的那几条是黑的
	if (h.end < 9.0f) {                                                 // 断茬是旧的：灰里透一点浅，尖上黑
		float old = step01(5.0f * h.r, 1.5f * h.r, h.end); o.alb = o.alb * mix(1.0f, h.r > 0.05f ? 0.80f : 0.42f, old); o.rough = mix(o.rough, 0.96f, old); o.damp = mix(o.damp, 0.15f, old);
	}
	if (c.on > 0 && c.h > 0.0f) {
		float t = 0.265f * (0.68f + 0.75f * c.id) * (1.0f + 0.55f * fbm(p * 26.0f, 3, 711) + 0.25f * fits(160.0f) * gn(p * 160.0f, 712)) * mix(0.14f, 1.0f, step01(0.0f, c.cr * 1.1f, c.e)) * (1.0f + 1.05f * edge) * mix(1.0f, 0.42f, cave);
		o.alb = V(1.08f, 1.0f, 0.90f) * t; o.rough = 0.94f; o.damp = mix(0.42f, 0.95f, step01(0.2f, 0.9f, flow));
	}
	if (h.burn > 0.01f) {                                              // 炭：黑的，迎着光有一点亮
		plate k = char_at(p, h); float t = 0.030f * (0.7f + 0.9f * rnd(mixh(k.id + 5))) * mix(0.35f, 1.0f, step01(0.0f, 0.006f, k.e)) * (1.0f + 1.6f * edge), b = step01(0.25f, 0.75f, h.burn + 0.35f * gl(g, 14.0f, 1.2f, 716));
		o.alb = mix(o.alb, V(1.0f, 1.0f, 1.02f) * t, b); o.rough = mix(o.rough, 0.58f, b); o.damp = mix(o.damp, 0.5f, b);
	}
	float in = 1; float li = lichen_at(p, &in) * step01(0.012f, 0.05f, h.r) * step01(0.65f, 0.25f, cave) * step01(-0.55f, 0.1f, n.y);
	if (li > 0) { o.alb = mix(o.alb, V(0.94f, 1.0f, 0.86f) * (0.440f * (0.72f + 0.42f * in) * (1.0f + 0.5f * gn(p * 210.0f, 713))), 0.82f * li); o.rough = mix(o.rough, 0.97f, li); o.damp *= 1.0f - 0.5f * li; }
	float m = moss_at(p, h) * step01(0.010f, 0.035f, h.r);
	if (m > 0) { o.alb = mix(o.alb, V(0.92f, 1.0f, 0.55f) * (0.135f * (1.0f + 0.7f * gn(p * 48.0f, 714) + 0.5f * gn(p * 170.0f, 715)) * (1.0f + 0.9f * edge) * mix(1.0f, 0.5f, cave)), m); o.rough = mix(o.rough, 0.99f, m); o.damp = mix(o.damp, 0.55f, m); }
	o.alb = o.alb * mix(1.0f, 0.66f, low) * mix(1.0f, 0.20f, thin); o.damp = std::max(o.damp, 0.75f * low);      // 挨着地的泡黑了；细梢是黑的，衬着雾才像墨线
#ifdef TINT
	o = TINT(p, n, h, o);                                              // 这件自己的颜色（水印、霉斑）
#endif
	return o;
}
#include "kernels.hpp"
// 网格只照粗的那一截建
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) out[((size_t)k * ny + j) * nx + i] = limb(V(ox + i * h, oy + j * h, oz + k * h));
}
extern "C" void around(int n, const float* in, float* out) {  // 每行：第几股、走了多远、角度、粗；返回那个方向上多粗
	for (int i = 0; i < n; i++) {
		const float* q = in + i * 4; const strand& t = T[ID[(int)q[0]]]; size_t j = 1;
		while (j + 1 < t.s.size() && t.s[j] < q[1]) j++;
		float x = mix(t.x[j - 1], t.x[j], sat((q[1] - t.s[j - 1]) / std::max(t.s[j] - t.s[j - 1], 1e-6f)));
		out[i] = girth(t, q[1], x, std::cos(q[2]), std::sin(q[2]), q[3]) * (t.root > 0 ? 1.0f + 0.42f * std::exp(-std::max(q[1] - t.root * 0.9f, 0.0f) / (q[3] * 1.7f)) : 1.0f);
	}
}
