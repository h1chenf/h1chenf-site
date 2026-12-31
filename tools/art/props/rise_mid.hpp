#pragma once
// 石阶底下的崖身的中段：碎、台面、真崖的起伏。后头接着写 MAIN()、FINE()（要新茬的写 #define FRESH 函数），再包 rise_end.hpp
#ifndef CHOP
#define CHOP {V(3.6f, 3.0f, 1.3f), V(0.40f, 0.30f, 0.28f), 0.050f, 5.0f, 0.16f, 0.14f}
#endif
static const shards S = shatter(V(0, 0.5f * (BOX.lo.y + BOX.hi.y), 0.4f), V(6.5f, 0.5f * (BOX.hi.y - BOX.lo.y) + 1.6f, 3.6f), LAY, TURN_, CHOP, SEED, broken);
static float base(v3 p) {                                    // 台面后半截高一拃多：石阶的肚子越往里越高，不垫上来，从低处往上看漏一线天
	v3 w = warped(p, 1.9f, 0.10f, 1);
	const float edge = 0.36f * sat(1.5f * notches(p.x + 20.0f + 0.12f * gn(p * 1.3f, 12), 0.92f, SEED + 40) - 0.50f);
	const float u = p.x + 0.35f * p.z + 0.16f * gn(p * V(1.1f, 0, 1.1f), 14), bite = 0.48f * sat(1.7f * notches(u + 30.0f, 1.15f, SEED + 50) - 0.62f) + 0.12f * (notches(u + 30.0f, 0.41f, SEED + 51) - 0.5f);      // 石阶前头那一溜，有的地方包上来
	const float top = (p.y - deck(p) - bite * step01(1.18f, 1.46f, p.z) - 0.27f * step01(0.35f, -0.45f, p.z) - 0.018f * gn(p * V(1.6f, 0, 1.6f), 9) + 0.12f * step01(1.15f, 1.9f, p.z) + (0.10f + edge) * step01(1.12f, 1.28f, p.z + 0.05f * gn(p * 2.3f, 13))) / std::sqrt(1 + RISE * RISE);
	float d = cracked(w, S, form);
	d += 0.09f * chips(p * V(1.0f, 0.55f, 1.0f), 1.30f, 21) + 0.05f * fbm(p * 0.62f, 2, 77);
	d = smax(d, top, 0.035f);
#ifdef MORE
	d = smin(d, MORE(p, w), 0.012f);
#endif
	return d;
}
#ifndef LULL
#define LULL(p) V(1, tops(p), 1)        // 台面是压路的，不许起伏
#endif
#include "crag.hpp"
