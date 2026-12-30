#pragma once
// 探石层的后半：形状、淋雨、颜色。见 ledge.hpp
static const int N_T = sizeof(T) / sizeof(T[0]);
static float flag_d(v3 p, const flag& s) {
	float top = s.y0 - s.dip * (p.x - s.x0) + BACKFALL * (p.z - s.z), k = 1.0f / std::sqrt(1 + s.dip * s.dip + BACKFALL * BACKFALL);
	float up = (p.y - top) * k, low = (top - s.thick - p.y - 0.30f * (p.z - s.z)) * 0.95f;                    // 底下往后往上收
	float l = (s.x0 - p.x - s.tilt0 * (p.y - s.y0 + 0.4f)) * 0.95f, r = (p.x - s.x1 - s.tilt1 * (p.y - s.y0 + 0.5f)) * 0.93f;
	return smax(smax(up, low, 0.02f), smax(smax(l, r, 0.02f), p.z - s.z - 0.05f * (p.y - top + s.thick * 0.5f), 0.02f), 0.025f);
}
static float gone(v3 p) {
	float d = 9;
	for (const bite& b : GONE) { v3 q = p - b.at; float x = q.x + b.turn * q.y; d = std::fmin(d, std::fmax(std::fmax(std::fabs(x) - b.half.x, std::fabs(q.y + b.rise * q.x) - b.half.y), std::fabs(q.z) - b.half.z)); }
	return d;
}
static float edge_of(v3 p) {                                 // 离断口多远：两头、下沿碎，前脸中间整块
	float r = std::fabs(gone(p)) + 0.05f;
	for (const flag& s : T) { float d = flag_d(p, s); if (d < 0.30f) r = std::fmin(r, std::fmin(std::fabs(p.x - s.x0), std::fabs(p.x - s.x1)) + std::fmax(d, 0.0f)); }
	return r;
}
static const shards S = shatter(V(0, -1.2f, -2.6f), V(4.6f, 2.2f, 2.2f), LAY, -6, {V(2.6f, 0.66f, 1.3f), V(0.36f, 0.20f, 0.30f), 0.045f, 3.0f, 0.22f, 0.08f}, SEED,
	[](v3 p) { return sat(step01(0.60f, 0.08f, edge_of(p)) + 0.30f * step01(0.10f, 0.35f, gn(p * 0.8f, 95))); });
static float form(v3 z) {
	float d = 9;
	for (const flag& s : T) d = std::fmin(d, flag_d(z, s));
	return carve(d, gone(z), 0.02f);
}
static float base(v3 p) {
	v3 w = warped(p, 1.6f, 0.060f, 1);
	float d = cracked(w, S, form);
	d += 0.050f * chips(p * V(0.8f, 1.5f, 0.9f), 0.90f, 21) + 0.032f * fbm(p * 0.8f, 2, 77);
	for (const lumpq& q : STUB) d = smin(d, lump_d(w, q, 0.012f) + 0.022f * chips(p, 0.24f, 43), 0.012f);
	// 层和层之间那道软的，雨抠进去一条缝，有深有浅
	float y = dot(p, LAY) + 0.02f * gn(p * 1.3f, 61);
	d += 0.050f * bell(std::fabs(std::fmod(y + 10.0f, 0.62f) - 0.31f) - 0.29f, 0.020f) * step01(0.0f, 0.30f, gn(p * V(0.7f, 2.0f, 0.7f), 63));
	return d;
}
static float fresh(v3 p) { return step01(0.14f, 0.02f, gone(p)) * step01(-0.35f, 0.1f, gn(p * 0.9f, 91)); }
#include "dress.hpp"
extern "C" void prepare() {
	EDGE = 0.75f; SHUT = 0.07f;
	quarry(BOX, {0.024f, 0.0095f, 1.7f, 500, 0.0008f, 0.070f, 1.0f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * (1 - 0.8f * fresh(p)); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const float TONE = 1.05f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
