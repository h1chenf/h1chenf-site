// 灰里埋着的旧石板、垒路基的石头：石灰岩的皮（limestone.hpp），压暗，朝天的凹处淤着灰。灰坎、路前头那几片都用它。先要有 body(p)
#pragma once
static float bed(v3 p) { return p.y + 0.35f + 0.010f * gn(p * 3.0f, 71); }
static float fresh(v3 p) { return 0.6f * step01(0.18f, 0.30f, gn(p * 2.6f, 91)); }
static const crack CRACK[] = {{norm(V(0.92f, 0.05f, 0.40f)), 0.62f, 0.040f, 1.0f, 141}, {norm(V(0.80f, 0.05f, -0.60f)), 1.55f, 0.040f, 1.0f, 151}, {norm(V(0.97f, 0.10f, 0.20f)), 3.42f, 0.030f, 0.8f, 161}};
static const seam SEAM[] = {{9.0f, 0.014f, 0.015f, 171}};
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 9.0f, 0.030f, -0.02f, -0.15f, 1}};
static float crown(v3) { return 0.0f; }
static float sore(v3) { return 0.7f; }
static const float FILM = 0.6f;
static const float PITS = 0.6f;
#define FOOT(p) 1.0f
#define OWN_SKIN
#include "limestone.hpp"
static float old_stone_skin(v3 p) { return rock_skin(p); }
static Paint old_stone_paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = rock_paint(p, n, 0.3f * flow, ao, cave, edge); c.alb = c.alb * 0.42f;
	const float silt = step01(0.22f, 0.60f, cave + 0.20f * gn(p * 21.0f, 945)) * step01(0.1f, 0.6f, n.y), dust = 0.45f * step01(0.10f, 0.45f, gn(p * 6.0f, 946) + 0.3f * gn(p * 23.0f, 947)) * step01(0.45f, 0.85f, n.y); const Paint s = ash_paint(p, n, 0.3f * cave, 0, 0.13f, 0.35f); const float k = sat(0.7f * silt + dust);
	return {mix(c.alb, s.alb, k), mix(c.rough, s.rough, k), mix(c.damp, s.damp, k)};
}
