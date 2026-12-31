#pragma once
// 岸的后半：碎、合到一起、淋雨、颜色。前头要有 BOX、CUT_(p)（这一件从哪儿断开）、SEED，后头不用再写别的
static const shards S = shatter(V(0.5f * (BOX.lo.x + BOX.hi.x), -0.25f, 2.7f), V(0.5f * (BOX.hi.x - BOX.lo.x) + 0.5f, 0.6f, 1.4f), LAY, 7, {V(1.7f, 0.42f, 1.10f), V(0.34f, 0.13f, 0.28f), 0.028f, 3.0f, 0.18f, 0.05f}, SEED, broken);
static float loose(v3 p) { float d = 9; for (const lumpq& q : LAID) d = std::fmin(d, lump_d(p, q)); for (const lumpq& q : DOWN) d = std::fmin(d, lump_d(p, q)); return d; }
static float base(v3 p) {
	const v3 w = warped(p, 1.5f, 0.035f, 1);
	float d = cracked(w, S, form) + 0.030f * chips(p * V(0.8f, 1.6f, 0.9f), 0.85f, 21) + 0.018f * fbm(p * 0.8f, 2, 77);
	d = std::fmin(d, loose(w) + 0.016f * chips(p, 0.30f, 43));
	d = smin(d, mud(p), 0.025f);
	d = smax(d, 0.92f - p.z, 0.02f);                             // 往路底下多伸一截：塌口最深的地方路只剩到 z 1.45，后沿露出来是一道笔直的白线
#ifdef SEE_WATER
	return std::fmin(smax(d, CUT_(p), 0.02f), p.y - WATER);
#else
	return smax(d, CUT_(p), 0.02f);
#endif
}
static float fresh(v3 p) { return 0; }
#define LULL(p) (V(0.6f, 0.45f, 1.0f) * step01(0.03f, 0.14f, mud(p)) * mix(0.30f, 1.0f, step01(0.04f, 0.16f, loose(p))))      // 条石、石板是平的，起伏大了像搭着一块布
#include "crag.hpp"
extern "C" void prepare() {
	EDGE = 0.55f; SHUT = 0.05f;
	hew(BOX, {0.026f, 0.0100f, 1.5f, 700, 0.0009f, 0.060f, 1.0f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * step01(WATER, WATER + 0.10f, p.y); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("dry_riverbed_rock", 0.10f, 1.0f, 20.0f, 0.4f, 0.9f, 0.9f, 0.3f); return c; }
static const float TONE = 0.60f;                              // 整条横在画面底下，又给逆光照着：压暗，别抢人和灯
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
#define OWN_SKIN
#include "hide.hpp"
static float skin(v3 p) { return hide_skin(p); }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = hide_paint(p, n, flow, ao, cave, edge);
	const float soil = step01(0.05f, 0.012f, mud(p) + 0.02f * gn(p * 3.0f, 301));                               // 泥比石头深一档、糙：别反出一地碎亮点
	c.alb = c.alb * mix(1.0f, 0.62f, soil); c.rough = mix(c.rough, 0.88f, 0.8f * soil); c.damp *= mix(1.0f, 0.6f, soil);
	const float up = p.y - WATER + 0.022f * gn(p * V(2.1f, 0.4f, 2.1f), 302), slime = step01(0.085f, 0.045f, up), splash = step01(0.26f, 0.08f, up);
	c.alb = c.alb * mix(1.0f, 0.36f, slime) * mix(1.0f, 0.80f, splash); c.rough = clampf(mix(c.rough, 0.46f, 0.7f * slime), 0.40f, 1.0f); c.damp = sat(0.65f * c.damp + 0.40f * slime + 0.12f * splash);
	const float top = step01(0.30f, 0.75f, n.y) * (1.0f - slime);                                                // 朝天的湿面接着逆光，跟天一样亮：压一压，主美要 5 格以内。前脸不动，本来就黑
	c.alb = c.alb * mix(1.0f, 0.42f, top); c.rough = mix(c.rough, 0.95f, 0.9f * top); c.damp *= mix(1.0f, 0.2f, top);
	return c;
}
#include "kernels.hpp"
#include "peek.hpp"
