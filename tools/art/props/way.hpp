// 路和石阶共用的：两头收在石板路（ground.hpp）那个断面上，接哪一截都对得上；中间各是各的。
// 走的那条线从左头 y = 0 到右头 y = RISE，路肩、土坡跟着它一起升。用它的 .cpp 先写好：
//   BOX、LEN、RISE、R0、R1     盒子；多长、升多高、从哪儿升到哪儿
//   CELL                       格子多密（米），四米一截的用 0.006
//   VAR                        第几截，零头的噪声各是各的（从 2 起，0 和 1 是 zc_road 的）
//   S[]、N、FRONT               两头的路面石板（同 ground.hpp）；中间要路面也写在这儿
//   BLOCK[]、NB                 自己这一截的石料（block.hpp）
//   float dig(v3 p)            土在这儿往里掏多少米（正的是掏进去，负的是堆出来）
//   float cut(v3 p)            哪儿没有土：掏空的那一块里头是负的，没有就返回 9（小沟、断头路用）
//   DIRT(x)                    泥路用：见 mud.hpp
//   float extra(v3 p, int* k)  别的东西，没有就返回 9；k 从 10 起编号（根、草根……颜色自己写），4 = 整块的山石（跟石头一样上料子）
#pragma once
#ifndef FLOOR_Y
#define FLOOR_Y -0.60f
#endif
#ifndef CARVE
#define CARVE(p, d) (d)                                              // 大形定了以后再挖掉一点什么（楔眼……）
#endif
#ifndef NICKS
#define NICKS 240                                                    // 棱上磕几口
#endif
#ifndef GULLY
#define GULLY 1.0f                                                   // 雨把路肩冲得多狠，几倍
#endif
#ifndef SPARE
#define SPARE(p) 1.0f                                                // 哪儿少冲一点（0 不冲）
#endif
#ifndef PLUG
#define PLUG 0.14f                                                   // 中间那截的土比石板面矮多少
#endif
#ifndef POND_ENDS
#define POND_ENDS(x) ((x) < 0.03f || (x) > LEN - 0.03f)                // 水洼到两头的接缝就收住（water.hpp）
#endif
#include "core.hpp"
#include "block.hpp"
#include "erode.hpp"

static const bool AWAKE = (lay(BLOCK, NB, BOX), true);              // 一装进来就把石料摆好：淋过雨的形状存着，下回不走 prepare

#ifndef HUMP
#define HUMP(x) 0.0f                                              // 路在这儿翻过一个小坡，高出多少（两头是 0）
#endif
static inline float ramp(float x) { float t = (x - R0) / (R1 - R0); return HUMP(x) + (RISE == 0.0f ? 0.0f : RISE * clampf(smax(smin(t, 1.0f, 0.08f), 0.0f, 0.08f), 0.0f, 1.0f)); }
#ifdef FREE_RIGHT                                                     // 右头是断的，不接下一截（断头路）
static inline float hand(float) { return 0.0f; }
static const bool OPEN = true;
#else
static inline float hand(float x) { return step01(LEN - 0.40f, LEN - 0.02f, x); }
static const bool OPEN = false;
#endif
#ifdef FREE_LEFT                                                      // 左头是断的（沟那边，路又起头的地方）
static const bool OPEN_L = true;
#else
static const bool OPEN_L = false;
#endif
#ifdef DIRT                                                           // 泥路：DIRT(x) 答这儿是不是泥路（0 石板路，1 泥路）；路面多高、路沿多靠外写在 mud.hpp
static float mud_top(v3 p);
static float mud_lean(v3 p, float y);
static float crumbs(v3 p);
#else
#define DIRT(x) 0.0f
static inline float mud_top(v3) { return 0.0f; }
static inline float mud_lean(v3, float) { return 0.0f; }
static inline float crumbs(v3) { return 9.0f; }
#endif
#ifndef MELT
#define MELT 2                                                       // 雨冲完揉几遍（泥路的沿口要碎，揉一遍就够）
#endif
static inline float own(float x) { return step01(0.06f, 0.46f, x); }
static inline float inner(v3 p) { return own(p.x) * (1.0f - hand(p.x)); }          // 只动中间：挨着接缝的地方原样留着，跟下一截才对得上
template <class T> static inline auto vary(v3 p, T f) -> decltype(f(p, 0)) {
	float w = own(p.x);
	if (w <= 0) return f(p, 0);
	auto b = f(p, VAR * 1000);
	return w >= 1 ? b : mix(f(p, 0), b, w);
}
template <class T> static inline auto loop(v3 p, T f) -> decltype(f(p, 0)) {
	float w = hand(p.x);
	if (w <= 0) return vary(p, f);
	auto b = vary(p - V(LEN, RISE, 0), f);
	return w >= 1 ? b : mix(vary(p, f), b, w);
}
static inline float gnl(v3 p, float k, int s) { return loop(p, [&](v3 q, int o) { return gn(q * k, s + o); }); }
static inline float facetl(v3 p, v3 k, float big, int s) { return loop(p, [&](v3 q, int o) { return facets(q * k, big, s + o); }); }
static inline float groove(v3 p) { return bell(p.z - 0.30f - 0.06f * gnl(V(p.x, 0, 0), 1.0f, 5), 0.27f); }

// ---------------- 路面石板：和 ground.hpp 一样的写法，接头那半块完全一样 ----------------
static float slabs(v3 p, int* which, float* over) {
	float d = 0.40f; int w = -1; float o = 9;
	v3 e = p; bool got = false; float dip = 0, bump = 0, thick = 0, rag = 0;
	for (int i = 0; i < N; i++) for (int r = -1; r <= 1; r++) {
		const slab& s = S[i];
		if ((OPEN || DIRT(LEN) > 0.5f) && (s.x1 > LEN ? r != -1 : r != 0)) continue;      // 断头、右头是泥路：跨过接缝的那块只在左头出现
		if ((OPEN_L || DIRT(0.0f) > 0.5f) && r == -1) continue;                          // 左头断开、左头是泥路：上一截的石板不会伸过来
		float x = p.x - (s.x0 + s.x1) * 0.5f - r * LEN, z = p.z - (s.z0 + s.z1) * 0.5f, y = p.y - s.up - r * RISE;
		float hx = (s.x1 - s.x0) * 0.5f, hz = (s.z1 - s.z0) * 0.5f, out = std::fmax(std::fmax(std::fabs(x) - hx, std::fabs(z) - hz), std::fmax(y - 0.03f, -y - s.thick * 1.4f - 0.03f));
		if (out > 0.24f) { if (out - 0.18f < d) { d = out - 0.18f; w = -1; } continue; }
		if (!got) {
			got = true;
			e = p + V(gnl(p, 3.0f, 11), 0, gnl(p, 3.0f, 12)) * 0.050f;
			dip = 0.015f * groove(p); bump = 0.005f * gnl(p, 2.3f, 13) + 0.0025f * gnl(p, 7.0f, 17); thick = 0.90f + 0.45f * gnl(p, 2.7f, 14);
			rag = 0.006f * facetl(p, V(1, 1, 1), 0.075f, 23) + 0.009f * loop(p, [](v3 u, int k) { return chips(u, 0.060f, 24 + k); });
		}
		v3 q = V(e.x - (s.x0 + s.x1) * 0.5f - r * LEN, y, e.z - (s.z0 + s.z1) * 0.5f);
		bool front = i < FRONT;
		float t = s.roll * q.x + s.pitch * q.z - (front ? dip : 0.0f) + bump;
		t += front ? 0.015f * step01(-0.34f, -0.10f, q.z - hz) : 0.012f * step01(-0.68f, -0.92f, p.z);
		float brk = 0.0f;
		if (front && q.z > hz - 0.30f) brk = loop(p, [&](v3 u, int k) { return 0.120f * chips(V(u.x, u.y * 0.6f, 0.31f * i + 0.15f * u.z), 0.25f, 21 + k) + 0.034f * chips(V(u.x, u.y, 0.31f * i + 0.3f * u.z), 0.090f, 22 + k); });
		float side = std::fmax(std::fmax(q.x - hx - s.sr * q.z, -q.x - hx + s.sl * q.z), std::fmax(-q.z - hz, q.z - hz + brk));
		float a = 0.785f + 0.5f * (rnd1(i, 31) - 0.5f), cx = (rnd1(i, 32) < 0.5f ? -1.0f : 1.0f);
		if (front) side = std::fmax(side, (cx * q.x - hx) * std::cos(a) + (q.z - hz) * std::sin(a) + 0.05f + 0.17f * rnd1(i, 33));
		side += rag;
		float v = smax(side, std::fmax(y - t, t - s.thick * thick - y), 0.020f);
		if (v < d) { d = v; w = i; o = y - t; }
	}
	if (which) *which = w;
	if (over) *over = o;
	return d;
}
// 路基的石头只留两头挨着接缝的那几块，和 zc_road 同一个号，拼上去是同一块石头
static float hewn(v3 e, v3 r, uint32_t h) {
	float v = brick(e, r, 0.018f);
	for (int q = 0; q < 4; q++) {
		v3 n = norm(V((rnd(mixh(h + 21 + q * 5)) - 0.5f) * 1.6f, (rnd(mixh(h + 22 + q * 5)) - 0.45f) * 1.5f, 0.15f + 0.8f * rnd(mixh(h + 23 + q * 5))));
		float far = std::fabs(n.x) * r.x + std::fabs(n.y) * r.y + std::fabs(n.z) * r.z;
		v = smax(v, dot(e, n) - far * (0.70f + 0.16f * rnd(mixh(h + 24 + q * 5))), 0.008f);
	}
	return v;
}
static float rubble(v3 p) {
	float r = 0.30f;
	if (p.x > 0.62f && p.x < LEN - 0.62f) return r;
	bool right = p.x > LEN * 0.5f;
	if ((OPEN && right) || (OPEN_L && !right) || DIRT(right ? LEN : 0.0f) > 0.5f) return r;
	v3 g = right ? p - V(LEN, RISE, 0) : p;                                       // 右头当成下一截的左头
	for (int row = 0; row < 2; row++) {
		const int M = row ? 7 : 8;
		const float W = 4.0f / M;
		for (int i = -2; i <= 1; i++) {
			int k = ((i % M) + M) % M;
			if (!(row ? (k == 6 || k == 0 || k == 5) : (k == 0 || k == 7))) continue;
			uint32_t h = hsh(k, row, 7, 600);
			if (rnd(mixh(h + 9)) < (row ? 0.45f : 0.20f)) continue;
			v3 half = V(W * (0.26f + 0.30f * rnd(h)), (row ? 0.070f : 0.066f) + 0.075f * rnd(mixh(h + 1)), 0.16f);
			v3 at = V((i + row * 0.5f + 0.5f + 0.30f * (rnd(mixh(h + 2)) - 0.5f)) * W, (row ? -0.490f : -0.300f) + 0.10f * (rnd(mixh(h + 3)) - 0.5f), (row ? 0.80f : 0.665f) + 0.11f * (rnd(mixh(h + 4)) - 0.5f));
			v3 e = into(g - at, 0.55f * (rnd(mixh(h + 5)) - 0.5f), 0.34f * (rnd(mixh(h + 6)) - 0.5f), 0.62f * (rnd(mixh(h + 7)) - 0.5f));
			r = std::fmin(r, hewn(e, half, h));
		}
	}
	if (r > 0.08f || r < -0.10f) return r;
	return r + 0.012f * facetl(p, V(1, 1.2f, 1), 0.105f, 53) + 0.004f * facetl(p, V(1, 1, 1), 0.040f, 54);
}
// 土坡：两头和 zc_road 一样，中间照 dig 掏或者堆
static float earth(v3 p) {
	float y = p.y - ramp(p.x);
	float lean = 0.50f + 0.17f * step01(-0.17f, -0.34f, y) + 0.60f * sqr(step01(-0.32f, -0.72f, y)) + 0.030f * gnl(V(p.x, p.y, 0), 3.3f, 42);
	float ends = 1.0f - (OPEN_L ? 1.0f : step01(0.30f, 0.75f, p.x)) * (OPEN ? 1.0f : step01(LEN - 0.30f, LEN - 0.75f, p.x));
	lean += (0.27f * step01(-0.12f, 0.36f, gnl(V(p.x, 0, 0), 1.25f, 44)) + 0.05f * gnl(V(p.x, 0, 0), 2.6f, 45)) * bell(y + 0.47f, 0.20f) * mix(0.55f, 1.0f, ends);
	lean -= dig(p) * (1.0f - ends);
	float plug = -0.032f + 0.030f * step01(0.52f, 0.70f, p.z) + 0.022f * step01(-0.70f, -0.90f, p.z);
	plug = mix(plug - PLUG, plug, ends);                                          // 台阶底下的土比踏面矮，让石头自己露出来
	const float mud = DIRT(p.x);
	if (mud > 0.0f) { plug = mix(plug, mud_top(p), mud); lean = mix(lean, mud_lean(p, y), mud); }
	float d = smax(std::fmax((p.z - lean) * 0.72f, y - plug - 0.006f * gnl(p, 6.0f, 43)), -cut(p), 0.05f);
	return mud > 0.5f ? smax(d, -crumbs(p), 0.012f) : d;
}
// 土里嵌着的石子：有棱有角，多数一两厘米，偶尔一块拳头大的，露半个
static float pebbles(v3 p) {
	const float W = 0.140f;
	v3 q = p * (1.0f / W) - V(0.5f, 0.5f, 0.5f);
	int ix = (int)std::floor(q.x), iy = (int)std::floor(q.y), iz = (int)std::floor(q.z);
	float d = 0.05f;
	for (int k = 0; k < 2; k++) for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) {
		uint32_t h = hsh(ix + i, iy + j, iz + k, 57);
		if (rnd(h) > 0.55f) continue;
		float s = 0.012f + 0.046f * std::pow(rnd(mixh(h + 1)), 3.0f);
		v3 e = p - V(ix + i + 0.5f + 0.7f * (rnd(mixh(h + 2)) - 0.5f), iy + j + 0.5f + 0.7f * (rnd(mixh(h + 3)) - 0.5f), iz + k + 0.5f + 0.7f * (rnd(mixh(h + 4)) - 0.5f)) * W;
		if (len(e) > s * 1.9f + 0.03f) continue;
		d = std::fmin(d, hewn(into(e, 6.28f * rnd(mixh(h + 5)), 1.2f * rnd(mixh(h + 6)), 1.2f * rnd(mixh(h + 7))), V(s, s * (0.5f + 0.4f * rnd(mixh(h + 8))), s * (0.6f + 0.4f * rnd(mixh(h + 9)))), h));
	}
	return d;
}

// 离谁最近：0 路面石板，1 路基石头，2 土，3 自己的石料，4 整块的山石，10 往上是 extra 的
struct hit { float d; int kind, id; v3 e; float over; };
static hit nearest(v3 p) {
	hit h{9, 2, -1, p, 9};
	int w; float o; v3 e = p;
	float s = slabs(p, &w, &o); h = {s, 0, w, p, o};
	float r = rubble(p); if (r < h.d) h = {r, 1, -1, p, 9};
	float b = blocks(BLOCK, p, &w, &e); if (b < h.d && w >= 0) h = {b, 3, w, e, 9}; else if (b < h.d) h.d = b;
	int k = 10; float x = extra(p, &k); if (x < h.d) h = {x, k, -1, p, 9};
	float g = earth(p); if (g < h.d - 0.004f && h.d > 0.008f) h = {g, 2, -1, p, 9};
	return h;
}
static float base(v3 p) {
	float d = std::fmin(std::fmin(slabs(p, nullptr, nullptr), rubble(p)), blocks(BLOCK, p, nullptr, nullptr)), b = earth(p);
	if (b < 0.16f && b > -0.18f) {
		float s = p.y - ramp(p.x);
		b += 0.020f * gnl(p, 6.0f, 55) + 0.010f * gnl(p, 15.0f, 56) + 0.005f * gnl(p, 33.0f, 59) + 0.010f * gnl(V(p.x * 0.10f, s, p.z * 0.10f), 15.0f, 60);
		if (b < 0.05f && b > -0.05f && s < (DIRT(p.x) > 0.5f && p.z > 0.85f ? -0.045f : -0.10f)) b = smin(b, loop(p, [](v3 q, int) { return pebbles(q); }) + 0.002f, 0.008f);
	}
	d = smin(d, b, 0.016f);
	int k; d = std::fmin(d, extra(p, &k));
	return CARVE(p, d);
}
#ifndef OWN_PREPARE
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, 2.2f);
	// 雨只冲路肩和石头的迎雨面，走的面不冲
	auto where = [](v3 p, v3 n) { return step01(0.03f, -0.05f, p.y - ramp(p.x)) * step01(-0.3f, 0.0f, n.y) * step01(0.95f, 0.6f, n.y) * step01(0.5f, 0.7f, p.z) * SPARE(p); };
	erode(G, 110000, 220, 0.00010f * GULLY, 0.016f, 0.32f, 0.45f, 2 + VAR, where);
	soften(G, MELT, 0.35f, [](v3) { return 1.0f; });
	redistance(G, 4);
	knock(G, NICKS, 0.010f, 0.050f, 500 + VAR, [](v3 p, v3) { return inner(p) * step01(-0.45f, -0.25f, p.y - ramp(p.x)); }, true);          // 棱上磕出来的新茬，浅的
	keep_big(G, 0, 0);
	redistance(G, 5);
}
#endif
