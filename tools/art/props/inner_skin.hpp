// 路里头那半边的细处和颜色：土照路前头的地（verge_skin.hpp），路面石板照 pave.hpp 那一套压到跟路面一样亮，不然人身后换了一条路。包在最后。
#pragma once
static const float STONE_LIT = 0.62f;
#ifndef STONE_DIM
#define STONE_DIM 0.50f
#endif
#define STONE_WALK(id) ((id) < PAVED)
#ifndef WORN
#define WORN(p) (0.35f * step01(-1.9f, -1.2f, (p).z))                 // 往里脚踩得少
#endif
#define FEET(p) WORN(p)
#ifndef CLAY
#define CLAY(x, z) (0.26f * step01(-1.8f, -2.7f, z))                  // 越往里糊的泥越多
#endif
#ifndef POND_LEAST
#define POND_LEAST 0.0070f                                            // 石板缝里一汪一汪的小水全不要，不然满地白点子；深过七毫米才算
#endif
static bool tread(v3 p, v3 n, Paint& c);
#define HUSH_FIRST(p, n, c) tread(p, n, c)
#ifndef OWN_WATER
static float WATER(float, float) { return -9.0f; }
#endif
#ifndef OWN_EXTRA
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#endif
#include "verge_skin.hpp"
static bool tread(v3 p, v3 n, Paint& c) {
	if (AT.kind != 3 || !STONE_WALK(AT.id)) return false;
	if (c.rough < 0.24f) return true;
	const float up = walk(p), top = step01(0.80f, 0.93f, n.y) * step01(-0.055f, -0.035f, up);
	const float m = 0.62f * gn(V(p.x * 0.9f, 0.5f, p.z * 1.7f), 3901 + VAR) + 0.24f * gn(V(p.x * 3.6f, 0.5f, p.z * 6.0f), 3902) + 0.08f * gn(V(p.x * 15.0f, 0.5f, p.z * 24.0f), 3903) + 0.20f * (rnd1(BLOCK[AT.id].seed, 3904) - 0.5f);
	const float mud = step01(-0.07f, 0.07f, m + 0.255f - 0.12f * sat(WORN(p)) + CLAY(p.x, p.z));
	c.alb = c.alb * mix(0.86f, mix(1.10f, 0.47f, mud), top); c.rough = mix(c.rough, mix(0.42f, 0.93f, mud), top); c.damp = mix(c.damp, mix(0.32f, 0.18f, mud), top);
	return true;
}
static std::vector<tuft> make_grass() { std::vector<tuft> q; GRASS(q); return q; }
static const std::vector<tuft> TUFT = make_grass();
extern "C" int stubs(float* out, int cap) {                             // 种子写成负的：长弯的细草叶，不长稻茬那样的直杆子（straw.py）
	for (int i = 0; i < (int)TUFT.size() && i < cap; i++) { const tuft& b = TUFT[i]; const float r[8] = {b.at.x, b.at.y, b.at.z, b.r, b.tall, b.lean * 0.5f, b.dir, -(float)b.seed}; for (int k = 0; k < 8; k++) out[8 * i + k] = r[k]; }
	return (int)TUFT.size();
}
