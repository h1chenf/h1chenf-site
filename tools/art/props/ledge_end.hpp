#pragma once
// 探石层的后半：形状、淋雨、颜色。见 ledge.hpp
static const int N_T = sizeof(T) / sizeof(T[0]);
static float stepped(float x, float wide, int seed) {        // 下沿、上沿不是一条线：隔半米一米错一个小台阶
	float c = x / wide + 0.4f * gn(V(x * 0.7f, 0, 0), seed), f = std::floor(c); int i = (int)f; c -= f;
	return mix(rnd1(i, seed), rnd1(i + 1, seed), step01(0.86f, 1.0f, c)) * 2 - 1;
}
static float bed_d(v3 p, const bed& b, int i) {
	const float s = level(p) + b.tip * (p.x - 0.5f * (b.x0 + b.x1)), k = 1.0f / std::sqrt(1 + DIP * DIP + BACKFALL * BACKFALL), thick = b.s1 - b.s0, thin = step01(0.45f, 0.22f, thick);
	const float zf = b.z + 0.055f * gn(V(p.x * 0.55f, i * 3.1f, 0), 11) * (1 - 0.5f * thin);
	float top = b.s1 + 0.028f * gn(V(p.x * 0.8f, p.z * 0.8f, i * 5.0f), 12) + 0.018f * stepped(p.x + 0.4f * p.z, 0.9f, 100 + i), bot = b.s0 + 0.045f * stepped(p.x - 0.3f * p.z, 0.7f, 200 + i) * (1 - 0.6f * thin) + (thin > 0 && b.s0 < -1.9f ? 0.30f * std::fmax(zf - p.z, 0.0f) : 0.0f);      // 只有最底下吊着的薄片往后往上收；别的往后收了，层和层中间就看得穿
	float up = (s - top) * k, low = (bot - s) * k, mid = (s - 0.5f * (top + b.s0)) / (0.5f * thick);
	float front = p.z - zf + (0.060f * mid * mid + 0.035f * std::fmax(-mid, 0.0f)) * std::fmin(thick, 1.0f);                      // 前脸鼓一点，底下收得多一点
	const float y0 = 0.5f * (b.s0 + b.s1) - DIP * b.x0, y1 = 0.5f * (b.s0 + b.s1) - DIP * b.x1;
	float l = (b.x0 - (p.x + b.lean0 * (p.y - y0) + b.skew0 * (p.z - b.z))) / std::sqrt(1 + b.lean0 * b.lean0 + b.skew0 * b.skew0);
	float r = ((p.x + b.lean1 * (p.y - y1) + b.skew1 * (p.z - b.z)) - b.x1) / std::sqrt(1 + b.lean1 * b.lean1 + b.skew1 * b.skew1);
	if (b.knock > 0) { const v3 n = norm(V(0.82f, 0.46f, 0.34f)), c = V(b.x1, b.s1 - DIP * b.x1, b.z); r = smax(r, dot(p - c, n) + b.knock, 0.02f); }      // 右上角崩掉一块：断口朝右朝上，接得着后头来的光
	return smax(smax(up, low, b.round), smax(smax(l, r, b.round), front, b.round * 1.2f), b.round);
}
static float gone(v3 p) {
	float d = 9;
	for (const bite& b : GONE) { v3 q = p - b.at; float x = q.x + b.turn * q.y; d = std::fmin(d, std::fmax(std::fmax(std::fabs(x) - b.half.x, std::fabs(q.y + b.rise * q.x) - b.half.y), std::fabs(q.z) - b.half.z)); }
	return d;
}
static float form(v3 z) {
	float d = 9;
	for (int i = 0; i < N_T; i++) { const bed& b = T[i]; if (std::fabs(z.x - 0.5f * (b.x0 + b.x1)) - 0.5f * (b.x1 - b.x0) > std::fmin(d, 1.0f) + 0.6f) continue; d = std::fmin(d, bed_d(z, b, i)); }
#ifdef MORE                                                  // 石层以外另外添的（压顶那件右边的腿）
	d = std::fmin(d, MORE(z));
#endif
#ifdef LESS                                                  // 从石头上另外切掉的（整块大石那件缺的角）
	d = smax(d, LESS(z), 0.04f);
#endif
	return carve(d, gone(z), 0.02f);
}
static float torn(v3 p) {                                    // 哪儿碎：两头、下沿的断口碎成小块，厚层中间整的
	float r = std::fabs(gone(p)) + 0.05f;
	for (const bed& b : T) {
		if (b.s1 - b.s0 < 0.30f) continue;                       // 薄石板的断口自己画，别再劈，劈出来都是渣
		const float s = level(p), in = std::fmax(std::fmax(b.s0 - s, s - b.s1), 0.0f); float x = std::fmin(std::fabs(p.x - b.x0), std::fabs(p.x - b.x1));
#ifdef SOLID
		for (const bed& o : T) if (&o != &b && o.s0 < b.s1 - 0.1f && o.s1 > b.s0 + 0.1f) { if (std::fabs(o.x0 - b.x1) < 0.12f && std::fabs(p.x - b.x1) < 0.6f) x = 9; if (std::fabs(o.x1 - b.x0) < 0.12f && std::fabs(p.x - b.x0) < 0.6f) x = 9; }       // 两大块中间那道竖缝：干干净净一道，两边不碎
#endif
		r = std::fmin(r, x + in + 0.06f);
	}
	return step01(0.42f, 0.06f, r);
}
#ifndef BREAK_AT
#define BREAK_AT V(0, -1.2f, -2.6f), V(4.6f, 2.2f, 2.2f)      // 断口碎成小块的那一片：正中、半个多大
#endif
static const shards S = shatter(BREAK_AT, LAY, -6, {V(4.2f, 1.5f, 1.7f), V(0.34f, 0.17f, 0.30f), 0.035f, 2.5f, 0.16f, 0.06f}, SEED, torn);
static float base(v3 p) {
	v3 w = warped(p, 1.6f, 0.050f, 1);
#ifdef SOLID
	const float t = torn(w); float d = t < 0.98f ? form(w) : 0.0f; if (t > 0.02f) d = mix(d, cracked(w, S, form), t);      // 厚层是整的：只有断口那一截劈碎，别处一道多的缝都没有。劈多了缝自己会围成框，像砌的
#else
	float d = cracked(w, S, form);
#endif
	d += 0.030f * chips(p * V(0.8f, 1.5f, 0.9f), 0.90f, 21) + 0.026f * fbm(p * 0.8f, 2, 77);
	return d;
}
#ifndef GRID_
#define GRID_ 0.024f, 0.0095f, 1.7f, 500, 0.0008f, 0.070f, 1.0f      // 栈道后头八米一段的；高的、宽的件写粗些，不然内存不够
#endif
#ifndef TOP_RAIN
#define TOP_RAIN 1.0f
#endif
static float fresh(v3 p) { return step01(0.14f, 0.02f, gone(p)) * step01(-0.35f, 0.1f, gn(p * 0.9f, 91)); }
extern "C" void prepare() {
	EDGE = 0.75f; SHUT = 0.07f;
	hew(BOX, {GRID_}, base, [](v3 p, v3 n) { return TOP_RAIN * step01(-0.05f, 0.40f, n.y) * (1 - 0.8f * fresh(p)); });      // 栈道和上头的崖挡着雨，立着的面淋不着：只刻朝天的面。斜着十来度、露在外头的石板面要把 TOP_RAIN 写小，不然满面一道道细沟，像木板
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
#ifndef TONE_
#define TONE_ 0.72f
#endif
static const float TONE = TONE_;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
