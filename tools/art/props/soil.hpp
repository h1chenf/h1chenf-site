// 土岸、泥滩的皮：高低从真土的扫描里来（立着的面一张、平着的面一张），颜色按土层和离水多远来定。放在 dress.hpp 后头、kernels.hpp 前头包。
// 用它的 .cpp 先写好：
//   earth 型的 MAIN()（dress.hpp 前头）、FINE()
//   under(p)      离地皮往下几米（土层：头一层是带草根的黑土，底下是黄土，再底下泡着水）
//   wet_at(p)     水浸到几成（0 到 1）
//   要自己写 skin、paint 的先写 #define OWN_SOIL
#pragma once
#include "hide.hpp"
static Paint soil_paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c;
	v3 N = face_of(p); const auto& M = MAIN();
	float tone = M.tone(p, N, 0), fine = FINE().tone(p, N, 0), e = jut(G, p, 0.035f), wide = jut(G, p, 0.10f), t0 = under(p) + 0.030f * gn(p * V(1.6f, 0.4f, 1.6f), 401) + 0.012f * gn(p * 7.0f, 402), wet = wet_at(p);
	edge = sat(edge * 0.5f + sat(e * 1.6f)); cave = sat(std::fmax(cave, std::fmax(-e * 1.8f, -wide * 1.2f)));
	float black = step01(0.13f, 0.05f, t0), pale = step01(0.10f, 0.20f, t0) * step01(0.55f, 0.36f, t0), band = 0.5f + 0.5f * std::sin(t0 * 62.0f + 2.2f * gn(p * V(0.9f, 0.2f, 0.9f), 403));
	float t = 0.150f * std::pow(tone, 0.95f) * std::pow(fine, 0.45f) * (1.0f + 0.35f * fbm(p * 0.8f, 3, 405));
	t *= mix(1.0f, 0.55f, black) * (1.0f + pale * (0.22f + 0.16f * (band - 0.5f)));
	t *= (1.0f + 0.30f * edge) * mix(1.0f, 0.38f, cave) * mix(0.40f, 1.0f, step01(0.05f, 0.70f, ao));
	t *= mix(1.0f, 0.46f, wet);
	float dry = step01(0.55f, 0.90f, N.y) * (1 - wet) * step01(-0.1f, 0.3f, gn(p * 1.1f, 407));                       // 朝天、没泡着的地方晒出一层浅的干皮
	t *= 1.0f + 0.35f * dry;
	c.alb = V(1.07f, 1.0f, 0.88f) * clampf(t, 0.012f, 0.6f) * TONE;
	c.rough = clampf(mix(0.90f, 0.40f, wet) + 0.8f * M.rough(p, N, 0) + 0.05f * dry - 0.10f * sat(flow) * wet, 0.20f, 1.0f);
	c.damp = sat(0.18f + 0.80f * wet + 0.35f * sat(flow) + 0.20f * cave - 0.15f * dry);
	return c;
}
#ifndef OWN_SOIL
static float skin(v3 p) { return hide_skin(p); }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) { return soil_paint(p, n, flow, ao, cave, edge); }
#endif
