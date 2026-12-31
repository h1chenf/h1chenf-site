// 河卵石：一颗一颗摆进去的圆石头，挤着、不叠。水滚出来的，光，细麻点；三成带一道石筋；偶尔一颗摔裂过，露一面平茬。
// 用法：在 way.hpp 后头写一个 sow()，里头用 egg_put 一颗一颗放，放完叫 egg_sort()；extra() 里问 eggs()，编号用 30。
#pragma once
#include "core.hpp"
struct egg { v3 at, r; float yaw, pitch, roll, tone, flat, top; int seed; float R; };       // top：脚和蹄子把顶磨平到多高（世界里的高低，9 = 没磨）
static std::vector<egg> EGGS;
#ifndef EGG_GRID                                                       // 摆在哪一片地上：不写就是一截路；别处用的自己写
#define EGG_GRID static const int EGG_NX = 64, EGG_NZ = 24; static const float EGG_X = -0.44f, EGG_Z = -1.16f, EGG_CELL = 0.125f, EGG_STEP = 0.07f;
#endif
EGG_GRID
static std::vector<uint16_t> EGG_BIN[EGG_NX * EGG_NZ];
static bool egg_put(v3 at, float r, int s, float tight, float roll = 0.0f, float squat = 1.0f, float top = 9.0f) {
	const float a = 0.72f + 0.55f * rnd1(s, 4211), b = (0.52f + 0.30f * rnd1(s, 4212)) * squat, c = 0.75f + 0.45f * rnd1(s, 4213);
	egg e{at, V(r * a, r * b, r * c), 6.28f * rnd1(s, 4214), 0.70f * (rnd1(s, 4215) - 0.5f), 0.80f * (rnd1(s, 4216) - 0.5f) + roll, 0.60f + 0.70f * rnd1(s, 4217), rnd1(s, 4218), top, s, 0};
	e.R = std::fmax(e.r.x, std::fmax(e.r.y, e.r.z));
	for (const egg& o : EGGS) { const v3 g = o.at - e.at; if (std::hypot(std::hypot(g.x, g.y * 1.25f), g.z * (tight > 0.95f ? 1.0f : 0.8f)) < tight * (o.R + e.R) * 0.86f) return false; }
	EGGS.push_back(e); return true;
}
static void egg_sort() {
	for (int i = 0; i < (int)EGGS.size(); i++) for (int k = 0; k < EGG_NZ; k++) for (int c = 0; c < EGG_NX; c++) {
		const float x = EGG_X + EGG_STEP * c, z = EGG_Z + EGG_CELL * k; const egg& e = EGGS[i]; const float far = e.R + 0.09f;
		if (e.at.x + far > x && e.at.x - far < x + EGG_STEP && e.at.z + far > z && e.at.z - far < z + EGG_CELL) EGG_BIN[k * EGG_NX + c].push_back(i);
	}
}
static inline v3 egg_in(v3 p, const egg& e) { return into(p - e.at, e.yaw, e.pitch, e.roll); }
static float egg_d(v3 p, const egg& e) {
	const v3 g = p - e.at; const float far = len(g) - e.R; if (far > 0.06f) return far;
	const v3 q = egg_in(p, e), o = V(e.seed * 1.7f, 0, 0), u = q + V(gn(q * 9.0f + o, 4251), gn(q * 9.0f + o, 4252), gn(q * 9.0f + o, 4253)) * (0.16f * e.R);
	const float k0 = std::pow(std::pow(std::fabs(u.x / e.r.x), 2.35f) + std::pow(std::fabs(u.y / e.r.y), 2.35f) + std::pow(std::fabs(u.z / e.r.z), 2.35f), 1.0f / 2.35f), k1 = len(V(u.x / sqr(e.r.x), u.y / sqr(e.r.y), u.z / sqr(e.r.z)));
	float d = k0 > 0.2f ? k0 * (k0 - 1.0f) / std::fmax(k1, 1e-3f) : -0.8f * std::fmin(e.r.y, e.r.x);
	if (e.flat < 0.24f && e.top > 8.0f) { const v3 n = norm(V(rnd1(e.seed, 4255) - 0.5f, 0.35f * (rnd1(e.seed, 4256) - 0.3f), 0.6f)); d = smax(d, dot(u, n) - e.R * (0.26f + 0.25f * rnd1(e.seed, 4257)) + 0.05f * e.R * facets(u + V(e.seed, 0, 0), 0.06f, 4258), 0.004f); }      // 摔裂过的
	if (e.top < 8.0f) d = smax(d, p.y - e.top - 0.30f * (p.x - e.at.x) * (e.roll > 0.15f ? 1.0f : 0.0f) + 0.003f * gn(p * 22.0f, 4259), 0.013f);
	return d;
}
static float eggs(v3 p, int* which) {
	*which = -1; float d = 0.085f; const int c = (int)std::floor((p.x - EGG_X) / EGG_STEP), k = (int)std::floor((p.z - EGG_Z) / EGG_CELL);
	if (c < 0 || c >= EGG_NX || k < 0 || k >= EGG_NZ) return d;
	for (int i : EGG_BIN[k * EGG_NX + c]) { const float t = egg_d(p, EGGS[i]); if (t < d) { d = t; *which = i; } }
	return d;
}
static float egg_skin(v3 p, float d) {
	int w; eggs(p, &w); if (w < 0) return d; const egg& e = EGGS[w]; const v3 q = egg_in(p, e) + V(e.seed * 0.37f, 0, 0);
	d += 0.0010f * fbm(q * 40.0f, 3, 4261) + 0.0016f * step01(0.30f, 0.55f, gn(q * 95.0f, 4262)) * step01(-0.1f, 0.3f, gn(q * 11.0f, 4263));
	if (rnd1(e.seed, 4264) < 0.35f) d -= 0.0016f * step01(0.030f, 0.0f, std::fabs(q.y + 0.4f * q.x + 0.12f * e.R * gn(q * 12.0f, 4265) - 0.2f * e.R));
	return d;
}
static Paint egg_paint(v3 p, v3 n, float flow, float cave, float edge) {
	int w; eggs(p, &w); if (w < 0) return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f};
	const egg& e = EGGS[w]; const v3 q = egg_in(p, e) + V(e.seed * 0.37f, 0, 0);
	const float vein = rnd1(e.seed, 4264) < 0.35f ? step01(0.030f, 0.004f, std::fabs(q.y + 0.4f * q.x + 0.12f * e.R * gn(q * 12.0f, 4265) - 0.2f * e.R)) : 0.0f, silt = step01(0.35f, 0.0f, n.y) * step01(-0.15f, 0.25f, gn(p * V(9.0f, 5.0f, 9.0f), 4266)) * 0.55f;
	const float t = 0.235f * e.tone * (1.0f + 0.22f * fbm(q * 17.0f, 3, 4267) + 0.15f * gn(q * 70.0f, 4268) + 0.35f * edge) * mix(1.0f, 1.55f, vein) * mix(1.0f, 0.38f, cave), wet = step01(-0.15f, 0.25f, gn(p * 2.3f, 4269) + 0.3f * sat(flow));
	Paint c{V(1.0f + 0.04f * (rnd1(e.seed, 4271) - 0.5f), 1.0f, 0.97f) * t, mix(0.74f, 0.50f, wet), 0.35f + 0.55f * wet};
	c.alb = mix(c.alb, V(0.125f, 0.115f, 0.095f), silt); c.rough = mix(c.rough, 0.90f, silt);            // 缝里糊着的细沙
	return c;
}
