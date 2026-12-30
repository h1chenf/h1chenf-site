// 汲水的吊杆：一根天生带叉的木桩，叉口里架着一根长杆，粗的那头穿着一块凿了眼的石头当坠子。人把细的那头拽下去打水，石头再把它坠起来。
// 架井边上的。没人管了，销子断了，长杆顺着叉口往下出溜了一截，坠石头的那头杵在地上，另一头斜斜地翘在井口上头。
// 叉口里磨出一道光溜溜的槽；杆子上原来磨细的那一圈滑到叉口外头来了。绳子早断了，剩几圈缠在杆头上，一截秃头。桩子往右歪，脚下拿石头塞着。
#include "core.hpp"
static const box BOX = {{-1.86f, -0.14f, -1.92f}, {2.06f, 4.02f, 1.02f}};
#ifndef CELL
#define CELL 0.0075f
#endif
#include "erode.hpp"
#define WOODY
#define MARKS
#define EXTRA
#include "rubble.hpp"

enum { WEIGHT = 8601 };
// 摆石头的时候这几个数就要有了，所以写死成数，不现算：长杆往下斜 46 度，坠石头的那头往后去 33 度
static const v3 FOOT = {-0.68f, 0.0f, 0.05f}, CROTCH = {-0.585f, 2.40f, 0.03f};                      // 桩子的脚、叉口的底
static const v3 DIR = {0.582590f, -0.719340f, -0.378338f}, SIDE = {0.544639f, 0.0f, 0.838671f};      // 杆子朝哪边（从细头到粗头）；叉口往哪两边张
static const v3 REST = {-0.585f, 2.512f, 0.03f};                                                      // 杆子的芯从叉口里过的那一点
static inline v3 along_(float s) { return REST + DIR * s; }                                            // 杆子上离叉口 s 米的地方；负的是翘着的那头
static const float TIP = -1.76f, BUTT = 3.44f, HANG = 2.98f;                                          // 细头、粗头、坠石头在哪儿
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed == WEIGHT) d = smax(d, -(std::hypot(q.x, q.z) - 0.086f - 0.030f * sat(std::fabs(q.y) / s.r.y - 0.45f) - 0.006f * gn(u * 9.0f, 581)), 0.012f);      // 凿出来的眼，两头喇叭口
	return d;
}
static void lay() {
	{ ash& s = crag(along_(HANG), V(0.330f, 0.155f, 0.275f), {{V(0.05f, 1, 0.08f), 0.148f}, {V(-0.05f, -1, 0.04f), 0.150f}, {V(1, 0.06f, 0.10f), 0.318f}, {V(-1, 0.10f, 0.12f), 0.300f}, {V(0.08f, 0.05f, 1), 0.262f}, {V(0.10f, 0, -1), 0.255f}, {V(0.8f, 0.1f, 0.6f), 0.318f}, {V(-0.7f, 0.1f, -0.7f), 0.300f}}, WEIGHT);
	  s.ay = DIR; s.az = norm(cross(V(1, 0, 0), s.ay)); s.ax = cross(s.ay, s.az); s.tone = 0.95f; s.grime = 0.6f; }
	// 桩子脚下塞的石头：斜着楔进去的
	static const float K[][8] = {{8.0f, 0.20f, 0.17f, 0.115f, 0.20f, -24.0f, 0.10f, 1}, {78.0f, 0.19f, 0.15f, 0.10f, 0.17f, -18.0f, 0.07f, 2}, {150.0f, 0.21f, 0.16f, 0.12f, 0.14f, -20.0f, 0.06f, 3}, {214.0f, 0.18f, 0.13f, 0.10f, 0.13f, -14.0f, 0.05f, 4}, {292.0f, 0.20f, 0.15f, 0.11f, 0.16f, -22.0f, 0.08f, 5}, {42.0f, 0.36f, 0.13f, 0.075f, 0.10f, -6.0f, 0.02f, 6}};
	for (const float* k : K) {
		const float a = k[0] * 0.01745329f;
		ash& s = lump(FOOT + V(std::cos(a) * k[1], k[6], std::sin(a) * k[1]), V(k[2], k[4], k[3]), 8610 + (int)k[7]); s.mud = 0;
		swing(s, s.at, -k[0], 0, k[5], V(0, 0, 0));
	}
	lump(V(0.32f, 0.02f, 0.34f), V(0.12f, 0.06f, 0.09f), 8621, 30.0f).mud = 0; lump(V(-1.15f, 0.00f, 0.30f), V(0.09f, 0.05f, 0.07f), 8622, 80.0f).mud = 0;
	lump(along_(HANG) + V(0.10f, -0.22f, 0.36f), V(0.15f, 0.08f, 0.11f), 8623, 15.0f).mud = 0; lump(along_(HANG) + V(-0.42f, -0.24f, 0.22f), V(0.09f, 0.06f, 0.08f), 8624, 65.0f).mud = 0;
}
static float soil(v3 p) {
	if (p.y > 0.6f) return 9.0f;
	static const float M[][5] = {{-0.66f, 0.05f, 0.52f, 0.48f, 0.095f}, {along_(HANG).x, along_(HANG).z, 0.56f, 0.50f, 0.075f}};
	return mound(p, M);
}

// ---------------- 木头 ----------------
#define ROUND
static const float PITH[2] = {0.008f, -0.005f};
static const float RINGW = 0.017f, RELIEF = 0.0044f;
static const knot KNOT[] = {{0.95f, 70.0f, 0.026f}, {1.75f, 215.0f, 0.022f}, {21.3f, 60.0f, 0.018f}, {23.1f, 190.0f, 0.020f}, {24.2f, 100.0f, 0.020f}};
static const split SPLIT[] = {
	{ 82.0f, 1.55f, 2.95f, 0.0120f, 0.075f, 1}, {200.0f, 0.55f, 1.70f, 0.0090f, 0.055f, 2}, {-40.0f, 0.20f, 1.35f, 0.0080f, 0.05f, 3},
	{ 70.0f, 20.35f, 21.9f, 0.0075f, 0.035f, 4}, {250.0f, 21.4f, 23.2f, 0.0085f, 0.040f, 5}, {110.0f, 22.9f, 24.9f, 0.0095f, 0.050f, 6}, {-20.0f, 23.6f, 24.7f, 0.0070f, 0.04f, 7},
};
#include "poles.hpp"
static const std::vector<pole>& poles() {
	static const v3 UPA = norm(V(0, 1, 0) + SIDE * 0.56f + V(0.05f, 0, 0)), UPB = norm(V(0, 1, 0) - SIDE * 0.66f + V(0.05f, 0, 0));
	static const std::vector<pole> P = {
		{FOOT + V(-0.015f, -0.34f, 0), CROTCH + V(0.002f, -0.03f, 0), 0.150f, 0.110f, 0, 0.0f, 0, 51, true, {}, {}, 0.055f},                                      // 桩子
		{CROTCH + V(0, -0.10f, 0), CROTCH + V(0, -0.10f, 0) + UPA * 0.70f, 0.088f, 0.066f, 0, 6.0f, 0, 53, true, {}, norm(V(0.35f, 1.0f, 0.2f)), 0.020f, 0.055f},      // 两根杈，砍齐的
		{CROTCH + V(0, -0.10f, 0), CROTCH + V(0, -0.10f, 0) + UPB * 0.60f, 0.080f, 0.060f, 0, 9.0f, 1, 55, true, {}, {}, 0.015f, 0.055f},                              // 后头那根让风撕断了
		{along_(TIP), along_(BUTT), 0.048f, 0.082f, 0, 20.0f, 0, 57, true, norm(V(-0.8f, 0.5f, 0.1f)), {}, 0.055f},                                                  // 长杆
		{along_(BUTT - 0.115f) - SIDE * 0.150f, along_(BUTT - 0.115f) + SIDE * 0.165f, 0.021f, 0.018f, 0, 28.0f, 0, 59, true, {}, {}, 0.0f},                         // 粗头上别着的销子，挡着石头
		{CROTCH + V(0, -0.10f, 0) + UPA * 0.56f - SIDE * 0.03f, CROTCH + V(0, -0.10f, 0) + UPA * 0.56f + SIDE * 0.155f, 0.019f, 0.017f, 0, 31.0f, 1, 61, true, {}, {}, 0.0f},      // 叉口上的横销，断了，剩个头
	};
	return P;
}
// 槽、磨细的那一圈、杆头上缠的绳子
static float rope(v3 p, tim* q) {
	const v3 e = p - REST; const float s = dot(e, DIR), s0 = TIP + 0.155f;
	if (s < s0 - 0.10f || s > s0 + 0.26f) return 0.3f;
	const v3 up = norm(cross(SIDE, DIR)), r = e - DIR * s;                                                // 杆子在这儿弯了一点，绳子跟着它
	const float m = (s - TIP) / (BUTT - TIP), sag = 0.055f * 4.0f * m * (1.0f - m), way = 6.28f * rnd1(57, 961);
	const v3 X = norm(cross(std::fabs(DIR.y) < 0.9f ? V(0, 1, 0) : V(1, 0, 0), DIR)), Y = cross(DIR, X);
	const float u = dot(r, X) - sag * std::cos(way) - 0.018f * gn(V((s - TIP) * 1.3f, 0.5f, 57.0f), 71), v = dot(r, Y) - sag * std::sin(way) - 0.018f * gn(V((s - TIP) * 1.3f, 4.5f, 57.0f), 72);
	const float an = std::atan2(v, u), R = 0.050f + 0.0135f, thick = 0.0135f, pitch = 0.029f;
	float d = 9.0f, t = 0, ang = 0;
	for (int k = -1; k < 6; k++) {                                                                      // 一圈挨一圈，绕了四圈多
		const float turn = an / 6.2831853f + k, at = s0 + turn * pitch + 0.004f * std::sin(3.0f * an + k);
		if (turn < 0.0f || turn > 4.4f) continue;
		const float a = std::hypot(u, v) - R - 0.003f * std::sin(5.0f * an + 2.0f * k), b = s - at, x = std::hypot(a, b);
		if (x - thick < d) { d = x - thick; t = turn * 6.2831853f * R; ang = std::atan2(b, a); }
	}
	// 秃头：从最后一圈上支出来一拃，松散开
	const float a4 = 0.4f * 6.2831853f; const v3 c0 = along_(s0 + 4.4f * pitch) + X * (sag * std::cos(way)) + Y * (sag * std::sin(way)), root = c0 + (X * std::cos(a4) + Y * std::sin(a4)) * R, tail = root + norm(V(-0.55f, -0.75f, 0.45f)) * 0.135f;
	{ const v3 ba = tail - root, w = p - root; const float h = sat(dot(w, ba) / dot(ba, ba)), x = len(w - ba * h), fat = thick * (1.0f + 0.9f * sqr(h));
	  if (x - fat < d) { d = x - fat; t = 2.0f + h * 0.135f; const v3 o = w - ba * h; ang = std::atan2(dot(o, up), dot(o, SIDE)); d += 0.35f * thick * sqr(h) * gn(V(ang * 1.6f, 0.5f, 3.0f), 583); } }
	d += 0.0030f * std::fabs(std::sin(1.5f * ang + t * 95.0f)) - 0.0010f;                                     // 三股拧的
	if (q) *q = {40.0f + t, 0.012f * std::cos(ang + t * 60.0f), 0.012f * std::sin(ang + t * 60.0f)};
	return d;
}
static float extra(v3 p, float d, tim* q) {
	const v3 e = p - REST; const float s = dot(e, DIR), r = len(e - DIR * s);
	if (s < -0.55f && s > TIP - 0.05f) { tim t; const float c = rope(p, &t); if (c < d) { if (q) *q = t; return c; } return d; }
	if (std::fabs(s) < 0.9f && d < 0.12f) {
		const tim k = q ? *q : tim{};
		const bool rod = q && k.t > 19.0f && k.t < 27.0f;
		if (rod) d += 0.017f * std::exp(-sqr((s + 0.34f) / 0.085f)) + 0.004f * std::exp(-sqr((s - 0.02f) / 0.10f));       // 原来磨细的那一圈，现在在叉口上头
		else if (r < 0.17f) d = smax(d, -(std::hypot(dot(e, SIDE) * 0.82f, dot(e, norm(cross(SIDE, DIR)))) - 0.094f), 0.012f);                  // 叉口里磨出来的槽，比杆子宽
	}
	return d;
}
static float damp_at(v3 p, const tim&) { return std::fmax(step01(0.42f, 0.02f, p.y + 0.10f * gn(p * 3.0f, 41)), 0.25f); }
#include "timber.hpp"
static float woodwork(v3 p) {
	tim q; float d; which(p, &q, &d);
	if (d > 0.05f || q.t > 39.0f) return d;
	return cracks(d + 0.0055f * gullies({q.t + 5.0f, q.a * 1.6f, q.b * 1.6f}), q);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.58f, 0.10f)), 0.62f, 0.040f, 0.9f, 241}};
static const seam SEAM[] = {{0.05f, 0.014f, 0.015f, 271}, {0.35f, 0.011f, 0.012f, 277}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define RETONE {8601, 0.66f}
#include "masonry_skin.hpp"
