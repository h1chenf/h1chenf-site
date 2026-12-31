#pragma once
// 近处压画面边的黑石头，后半：淋雨、颜色。前头要有 BOX、form 一路写到 base()、LULL、MAIN()
// 主美要的：整块 1 以下，只有朝右上的棱到 2；朝着光的面长一层水边的黑垢，又黑又不反光，背光的正面反倒浅一点，石头的纹才看得出
#ifndef FRESH
#define FRESH(p) 0.0f
#endif
#ifndef TOE_SHUT
#define TOE_SHUT 0.10f                                         // 比它两倍还窄的缝，填浅
#define TOE_RAIN 420
#endif
static float fresh(v3 p) { return FRESH(p); }
static float zone(v3 p) { return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(p.x * 0.75f, p.y * 0.10f, p.z * 0.4f + 5.0f), 87)); }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, 20.0f, 0.6f, 0.2f, 0.8f, 0.3f); return c; }
extern "C" void prepare() {
	SHUT = TOE_SHUT; EDGE = 0.8f; SLIM = 0.10f;
	hew(BOX, {0.026f, 0.0105f, 2.4f, TOE_RAIN, 0.0011f, 0.085f, 1.2f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const float TONE = 0.42f;                              // 湿透的黑石头
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.25f + 0.60f * step01(0.35f, -0.10f, p.y + 0.10f * gn(p * V(1.5f, 0, 1.5f), 83)); }
#define OWN_SKIN
#include "patchy.hpp"
#include "hide.hpp"
static float skin(v3 p) { return hide_skin(p); }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	static const v3 L = norm(V(0.45f, 0.55f, -0.70f)); Paint c = hide_paint(p, n, flow, ao, cave, edge);
	const float lit = step01(-0.05f, 0.45f, dot(face_of(p), L)), rim = step01(0.02f, 0.10f, jut(G, p, 0.06f));
	c.alb = c.alb * mix(1.45f, mix(0.24f, 0.42f, rim), lit); c.rough = mix(c.rough, 0.92f, 0.85f * lit); c.damp *= mix(0.7f, 0.15f, lit);
	return c;
}
#include "kernels.hpp"
#include "peek.hpp"
