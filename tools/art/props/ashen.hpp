// 湿灰共用的几样：平面上先算好的图、雨在灰坡上冲出来的沟、碎壳和小石子、断口的毛边。ash.hpp（灰地的路）、ash_bank（灰坎）、ash_field（路前头一大片）都用它。
#pragma once
#include "core.hpp"
#include <algorithm>
struct gully { float x, run, wide, lean; };                                                    // 沿口上咬进来的一道小沟：在哪儿、往里吃多长、口子半宽、往右歪多少（每米）
struct spill { float x, z, rx, rz; int n; float lo, hi; };                                    // 一摊碎壳：在哪、摊多大、几块、多小到多大
struct lump { v3 c, X, Y, Z, r; uint32_t h; bool flat; };
struct inflow { float x, z, much; };                                                         // 上头淌下来的水从哪儿进来、有多少（格）
static std::vector<lump> PEB, LUMP;                                                           // 嵌在灰里的小石子；碎壳

// 平面上的一张图：x、z 每走 h 米记一个数
struct sheet2 { float x0 = 0, z0 = 0, h = 0.005f; int nx = 0, nz = 0; std::vector<float> y;
	void size(float x0_, float z0_, float x1, float z1, float h_) { x0 = x0_; z0 = z0_; h = h_; nx = (int)((x1 - x0) / h) + 2; nz = (int)((z1 - z0) / h) + 2; y.assign((size_t)nx * nz, 0.0f); }
	template <class T> void draw(T f) {
		#pragma omp parallel for schedule(dynamic, 4)
		for (int j = 0; j < nz; j++) for (int i = 0; i < nx; i++) y[(size_t)j * nx + i] = f(x0 + i * h, z0 + j * h);
	}
	float at(float x, float z) const { const float u = clampf((x - x0) / h, 0.0f, nx - 1.001f), w = clampf((z - z0) / h, 0.0f, nz - 1.001f); const int i = (int)u, j = (int)w; const float a = u - i, b = w - j; const float* q = &y[(size_t)j * nx + i]; return mix(mix(q[0], q[1], a), mix(q[nx], q[nx + 1], a), b); } };

// 塌口的边：大小三层，一豁一豁的，米
static inline float ragged(float x, float z, int s) { const v3 q = V(x, 0.5f, z); return 0.085f * gn(q * 2.1f, s) + 0.075f * chips(q, 0.240f, s + 1) + 0.026f * chips(q, 0.080f, s + 2); }
static inline float flaked(v3 q, int s) { return 0.55f * gn(q * 1.7f, s) + 0.75f * chips(q + V(5, 0, 0), 0.200f, s + 1) + 0.25f * chips(q, 0.070f, s + 2); }          // 面上揭掉的一层皮：过了 0.06 的揭掉，占两成，边是一折一折断的
static inline float flutes(v3 p) { return 0.0060f * gn(V(p.x * 40.0f, p.y * 5.0f, p.z * 40.0f), 898); }                                  // 断口上让水淌出来的竖道

// 雨水往低处汇：每一格的水流到旁边最陡的那一格，水越多、坡越陡，带走得越多。来回几十遍，沟自己分岔、自己并到一起；冲到石头（B）就停。
// bite 一遍带走多少；least 水要汇到多少才冲得动：大一点，沟和沟当中就留着原来平的壳，边是利的，小了满坡都是圆棱，像蜡；
// deep 最深冲到几米（小股的只有一厘米出头）；soft(x, z) 这儿冲得动几成（0 不动，接缝上写 0）；rough 原来坡面有几成不平
template <class T> static void wash(sheet2& H, const sheet2& B, int rounds, float bite, float least, float deep, int seed, const std::vector<inflow>& in, T soft_, float full = 2600.0f) {
	const float h = H.h; const int nx = H.nx, nz = H.nz; const size_t all = H.y.size(); std::vector<float> soft(all), flow(all), old(all), was, from(all, 0.0f), rain(all), sway(all), way(all); std::vector<int> order(all), to(all);
	#pragma omp parallel for
	for (int j = 0; j < nz; j++) for (int i = 0; i < nx; i++) {
		const float x = H.x0 + i * h, z = H.z0 + j * h, s = soft_(x, z); const v3 q = V(x, 0.5f, z); const size_t c = (size_t)j * nx + i; soft[c] = s * std::exp(1.1f * gn(q * 5.0f, 931) + 0.9f * gn(q * 19.0f, 932));
		H.y[c] += std::fmin(1.0f, s) * (0.007f * gn(q * V(6.0f, 1, 3.6f), 933) + 0.006f * chips(q, 0.075f, 934) + 0.0016f * gn(q * 60.0f, 935)); sway[c] = 0.020f * gn(q * 7.0f, 939) + 0.010f * gn(q * 19.0f, 940); rain[c] = 0.12f + 0.9f * step01(0.05f, 0.45f, gn(V(x * 1.3f, 0.5f, z * 0.8f), 938 + seed));      // 有的地方沟密，有的地方没有
	}
	for (const inflow& g : in) { const int i = (int)((g.x - H.x0) / h), j = (int)((g.z - H.z0) / h); if (i > 1 && i < nx - 2 && j > 1 && j < nz - 2) from[(size_t)j * nx + i] += g.much; }
	for (size_t c = 0; c < all; c++) order[c] = (int)c;
	was = H.y; auto floor_ = [&](size_t c, float f) { return std::fmax(B.y[c] - 0.004f, was[c] - 0.012f - deep * step01(0.058f * full, full, f)); };
	static const int DX[8] = {1, 1, 0, -1, -1, -1, 0, 1}, DZ[8] = {0, 1, 1, 1, 0, -1, -1, -1};
	for (int r = 0; r < rounds; r++) {
		for (size_t c = 0; c < all; c++) way[c] = H.y[c] + sway[c];                               // 走哪条路，照坡面加一点看不见的高低来定：不加，平坡上的水就顺着格子直直地走
		std::sort(order.begin(), order.end(), [&](int a, int b) { return way[a] > way[b]; });
		for (size_t c = 0; c < all; c++) flow[c] = rain[c] + from[c];
		for (int c : order) {
			const int i = c % nx, j = c / nx; to[c] = -1; if (i < 1 || j < 1 || i >= nx - 1 || j >= nz - 1) continue; float best = 0;
			for (int k = 0; k < 8; k++) { const int m = c + DZ[k] * nx + DX[k]; const float s = (way[c] - way[m]) * (k & 1 ? 0.7071f : 1.0f) * (0.55f + 0.9f * rnd(hsh(c, k, r, 936))); if (s > best) { best = s; to[c] = m; } }
			if (to[c] >= 0) flow[to[c]] += flow[c];
		}
		old = H.y;
		#pragma omp parallel for
		for (int c = 0; c < (int)all; c++) { if (to[c] < 0 || soft[c] <= 0) continue; const float drop = std::fmax(old[c] - old[to[c]], 0.0f); H.y[c] -= std::fmin(std::fmin(bite * soft[c] * std::fmax(std::sqrt(std::fmin(flow[c], 2500.0f)) - least, 0.0f) * drop / h, 0.8f * drop), std::fmax(old[c] - floor_(c, flow[c]), 0.0f)); }
		for (int turn = 0; turn < 2; turn++) {                                                     // 沟边太陡就塌下去：最陡六十五度
			old = H.y;
			#pragma omp parallel for
			for (int j = 1; j < nz - 1; j++) for (int i = 1; i < nx - 1; i++) { const size_t c = (size_t)j * nx + i; if (soft[c] <= 0) continue; float y = old[c]; for (int k = 0; k < 8; k++) y = std::fmin(y, old[c + DZ[k] * nx + DX[k]] + 2.1f * h * (k & 1 ? 1.414f : 1.0f)); H.y[c] = std::fmax(y, std::fmin(old[c], B.y[c] - 0.004f)); }
		}
	}
	#pragma omp parallel for
	for (int c = 0; c < (int)all; c++) { const float t = H.y[c] - B.y[c]; if (t < 0.008f) H.y[c] -= 0.05f * (1.0f - sat(t / 0.008f)); }      // 只剩一层皮的就算冲干净了，石头露出来
}

// 死草根：从断口底下垂下来，梢上分岔。a 到 b 到 c 两节，r 粗
struct root { v3 a, b, c; float r; };
static void grow_root(std::vector<root>& all, v3 a, float l, float r, uint32_t h) {
	const v3 b = a + V(0.10f * (rnd(mixh(h + 3)) - 0.5f), -0.52f * l, 0.08f * (rnd(mixh(h + 4)) - 0.2f)), c = b + V(0.16f * (rnd(mixh(h + 5)) - 0.5f), -0.48f * l, 0.07f * (rnd(mixh(h + 6)) - 0.5f)); all.push_back({a, b, c, r});
	if (l > 0.24f) all.push_back({b, b + V(0.07f * (rnd(mixh(h + 8)) - 0.5f), -0.16f * l, 0.03f), b + V(0.16f * (rnd(mixh(h + 9)) - 0.5f), -0.40f * l, 0.05f), 0.7f * r});
}
static float roots_d(const std::vector<root>& all, v3 p) { float d = 9.0f; for (const root& r : all) { d = std::fmin(d, seg(p, r.a, r.b, r.r, 0.8f * r.r)); d = std::fmin(d, seg(p, r.b, r.c, 0.8f * r.r, 0.35f * r.r)); } return d; }

// 一片碎壳：平的，四五个边
static float shard(v3 e, v3 r, uint32_t h) {
	float d = std::fabs(e.y) - r.y, a = 6.2832f * rnd(mixh(h + 31));
	for (int i = 0; i < 5; i++) { a += 0.80f + 0.90f * rnd(mixh(h + 32 + i)); const v3 n = norm(V(std::cos(a), 0.30f * (rnd(mixh(h + 38 + i)) - 0.35f), std::sin(a))); d = smax(d, dot(e, n) - r.x * (0.50f + 0.50f * rnd(mixh(h + 44 + i))), 0.004f); }
	return d;
}
#ifndef HAVE_HEWN
// 一块敲过的石头：大致方的，随便削掉几刀（和 ground.hpp 里的一样）
static float hewn(v3 e, v3 r, uint32_t h) {
	float v = brick(e, r, 0.018f);
	for (int q = 0; q < 4; q++) {
		v3 n = norm(V((rnd(mixh(h + 21 + q * 5)) - 0.5f) * 1.6f, (rnd(mixh(h + 22 + q * 5)) - 0.45f) * 1.5f, 0.15f + 0.8f * rnd(mixh(h + 23 + q * 5)))); const float far = std::fabs(n.x) * r.x + std::fabs(n.y) * r.y + std::fabs(n.z) * r.z;
		v = smax(v, dot(e, n) - far * (0.70f + 0.16f * rnd(mixh(h + 24 + q * 5))), 0.008f);
	}
	return v;
}
#endif
static float boxes(const std::vector<lump>& all, v3 p) {
	float d = 9.0f;
	for (const lump& b : all) { const v3 e = p - b.c; const float l = len(e) - 1.25f * b.r.x; if (l > std::fmin(d, 0.06f)) { d = std::fmin(d, l + 0.02f); continue; } const v3 q = V(dot(e, b.X), dot(e, b.Y), dot(e, b.Z)); d = std::fmin(d, b.flat ? shard(q, b.r, b.h) : hewn(q, b.r, b.h)); }
	return d;
}
static inline lump stood(v3 at, v3 up, v3 r, float turn, uint32_t h, bool flat) { lump b; b.Y = norm(up); b.X = norm(cross(b.Y, V(std::cos(turn), 0, std::sin(turn)))); b.Z = cross(b.X, b.Y); b.r = r; b.c = at; b.h = h; b.flat = flat; return b; }
// 小石子：撒在灰坡上，护着底下那点灰。周围让雨砸低了，它顶在一根小柱子上
static void sow(sheet2& H, int n, int seed, float x0, float x1, float z0, float z1, float hi) {
	for (int i = 0; i < n; i++) { const uint32_t h = hsh(i, 9, seed, 933); const float x = mix(x0, x1, rnd(h)), z = mix(z0, z1, rnd(mixh(h + 1))), r = 0.009f + hi * sqr(sqr(rnd(mixh(h + 2)))); PEB.push_back(stood(V(x, H.at(x, z) - 0.1f * r, z), V(0.7f * (rnd(mixh(h + 4)) - 0.5f), 1, 0.7f * (rnd(mixh(h + 5)) - 0.5f)), V(r, r * 0.62f, r * 0.78f), 6.2832f * rnd(mixh(h + 3)), h, false)); }
}
static void pedestals(sheet2& H) {
	for (lump& b : PEB) {
		const float y = H.at(b.c.x, b.c.z); b.c.y = clampf(b.c.y, y + 0.2f * b.r.y, y + 0.022f + 0.3f * b.r.y);
		const int R = (int)(1.3f * b.r.x / H.h) + 1, ci = (int)((b.c.x - H.x0) / H.h), cj = (int)((b.c.z - H.z0) / H.h);
		for (int j = cj - R; j <= cj + R; j++) for (int i = ci - R; i <= ci + R; i++) if (i > 0 && j > 0 && i < H.nx && j < H.nz) { const float q = std::hypot(H.x0 + i * H.h - b.c.x, H.z0 + j * H.h - b.c.z) / b.r.x; float& v = H.y[(size_t)j * H.nx + i]; v = std::fmax(v, mix(b.c.y - 0.2f * b.r.y, v, step01(0.62f, 1.15f, q))); }
	}
}
// 碎壳：片的多，疙瘩少，从 top 高的地方落到底下的东西上，照那儿的坡歪着
template <class T> static void strew(const spill* all, int m, int seed, float top, float bottom, T under, v3 lo, v3 hi) {
	std::vector<lump> drop; int c = 0;
	for (int q = 0; q < m; q++) { const spill& s = all[q]; for (int j = 0; j < s.n; j++) {
		const uint32_t h = hsh(j, ++c, seed, 907); const float a = 6.2832f * rnd(h), u = std::sqrt(-0.55f * std::log(1.0f - 0.92f * rnd(mixh(h + 1)))), big = s.lo * std::pow(s.hi / s.lo, std::pow(rnd(mixh(h + 2)), 2.0f));
		v3 p = V(s.x + s.rx * u * std::cos(a), top, s.z + s.rz * u * std::sin(a)); if (p.x < lo.x || p.x > hi.x || p.z < lo.z || p.z > hi.z) continue;
		float d = 1; for (int t = 0; t < 200 && p.y > bottom; t++) { d = under(p); if (d < 0.003f) break; p.y -= std::fmax(0.6f * d, 0.002f); } if (d >= 0.003f) continue;
		const float e = 0.02f; v3 n = norm(V(under(p + V(e, 0, 0)) - under(p - V(e, 0, 0)), under(p + V(0, e, 0)) - under(p - V(0, e, 0)), under(p + V(0, 0, e)) - under(p - V(0, 0, e))));
		n = norm(mix(V(0, 1, 0), n, 0.55f) + V(rnd(mixh(h + 3)) - 0.5f, 0, rnd(mixh(h + 4)) - 0.5f) * 0.7f); const bool flat = big > 0.045f || rnd(mixh(h + 8)) < 0.60f;
		const v3 r = flat ? V(big, std::fmin(0.42f * big, 0.013f + 0.013f * rnd(mixh(h + 6))), big) : V(big * 0.8f, big * (0.30f + 0.20f * rnd(mixh(h + 6))), big * (0.45f + 0.30f * rnd(mixh(h + 7)))); drop.push_back(stood(p + n * (0.45f * r.y), n, r, 6.2832f * rnd(mixh(h + 5)), h, flat));
	} }
	LUMP.insert(LUMP.end(), drop.begin(), drop.end());
}

// ==== 湿灰的皮：雨砸的坑、断口上一层一层、碎渣。灰是哑的，吃饱了水只是变黑，不反光 ====
// 坑：一个一个小碗，沿口鼓一圈；大的稀，小的密，朝天的面上才有
static float pock(v3 p, float many, int s, float share, float* in) {
	const cell c = worley(V(p.x, 0.5f * p.y, p.z) * many + V(gn(p * 30.0f, s + 1), 0, gn(p * 30.0f, s + 2)) * 0.12f, s, 0.95f); const float r = 0.22f + 0.20f * rnd(mixh(c.id + 7)), q = c.f1 / r; *in = step01(1.0f, 0.6f, q);
	if (rnd(c.id) > share) { *in = 0; return 0.0f; }
	return r / many * (0.36f * std::fmax(1.0f - q * q, 0.0f) - 0.06f * bell(q - 1.15f, 0.25f));
}
static inline float layers(v3 p) { const float y = p.y + 0.02f * gn(p * V(2.0f, 1.0f, 2.0f), 47) + 0.05f * p.x; return 0.6f * gn(V(0.5f, y * 46.0f, 0.5f), 48) + 0.4f * gn(V(3.5f, y * 120.0f, 1.5f), 49); }
static inline float ash_cut(v3 n) { return step01(0.66f, 0.36f, n.y); }                       // 断口（1）还是朝天的面（0）
static inline float rained(v3 p) { return step01(-0.25f, 0.25f, gn(p * V(1.3f, 0.5f, 1.3f), 851)); }          // 坑一片密一片稀
template <class T> static float ash_skin(v3 p, float d, T at) {
	const float h = 0.009f; const v3 n = norm(V(at(p + V(h, 0, 0)) - at(p - V(h, 0, 0)), at(p + V(0, h, 0)) - at(p - V(0, h, 0)), at(p + V(0, 0, h)) - at(p - V(0, 0, h)))); float a, b, c; const float cut = ash_cut(n), up = 1.0f - cut, m = rained(p);
	float g = d + 0.0016f * fbm(p * 14.0f, 4, 163, 0.55f) + 0.0007f * fbm(p * 80.0f, 2, 162, 0.6f);
	g += up * (pock(p, 13.0f, 821, 0.02f + 0.08f * m, &a) + pock(p, 27.0f, 831, 0.16f + 0.40f * m, &b) + pock(p, 54.0f, 841, 0.55f, &c));
	const cell k = worley(p * 62.0f, 845); g -= 0.0026f * step01(0.34f, 0.16f, k.f1) * (rnd(k.id) < 0.05f + 0.16f * cut + 0.10f * (1.0f - m) ? 1.0f : 0.0f);        // 碎渣，米粒大
	return g - cut * (0.0040f * layers(p) + 0.0030f * fbm(p * V(30.0f, 12.0f, 30.0f), 2, 846));
}
// tone 朝天的面有多亮（0.14 上下）；wet 0 平常，1 吃饱了水
static Paint ash_paint(v3 p, v3 n, float cave, float edge, float tone, float wet) {
	const float facing = step01(0.02f, 0.32f, dot(n, V(0.45f, 0.55f, -0.70f))), cut = ash_cut(n), m = rained(p); float a, b, c; pock(p, 13.0f, 821, 0.02f + 0.08f * m, &a); pock(p, 27.0f, 831, 0.16f + 0.40f * m, &b); pock(p, 54.0f, 841, 0.55f, &c);
	float t = tone * (1.0f + 0.26f * fbm(p * 2.2f, 3, 191) + 0.16f * gn(p * 90.0f, 192)) * (1.0f + 0.35f * edge) * mix(1.0f, 0.42f, cave);
	t *= mix((1.0f - 0.30f * a) * (1.0f - 0.22f * b) * (1.0f - 0.12f * c), 0.80f * (1.0f + 0.60f * layers(p)), cut) * mix(1.0f, 0.34f, sat(wet)) * mix(1.45f, 1.0f, facing);
	Paint r; r.alb = V(1.0f, 0.99f, 0.97f) * std::fmin(t, 0.80f); r.rough = 0.97f; r.damp = 0.08f + 0.10f * a + 0.16f * sat(wet); return r;
}
