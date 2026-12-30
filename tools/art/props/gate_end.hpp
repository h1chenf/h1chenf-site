#pragma once
// gate 的后半：劈碎、贴地的土石、两件当中那道缝。跟着写 MAIN()，再包 gate_skin.hpp
static const shards S = shatter(V(-2.0f, 5.0f, -5.5f), V(14.5f, 10.5f, 7.5f), LAY, 5, {V(6.2f, 2.8f, 2.4f), V(0.60f, 0.42f, 0.44f), 0.050f, 3.0f, 0.14f, 0.14f}, 53, torn);
// 崖脚塌下来的：洞口两边各一堆，往外散；路上（z -0.7 往前）不放
static const lumpq BITS[] = { knock({{-9.75f, 0.22f, -1.55f}, {0.72f, 0.42f, 0.50f}, 0.4f, 0.10f, 0.22f, 23}), knock({{-10.85f, 0.10f, -1.35f}, {0.42f, 0.26f, 0.34f}, -0.5f, 0.0f, -0.2f, 31}), knock({{-8.95f, 0.06f, -1.25f}, {0.26f, 0.17f, 0.22f}, 0.9f, 0.1f, 0.3f, 37}),
	knock({{3.35f, 0.30f, -1.60f}, {0.80f, 0.50f, 0.56f}, -0.3f, 0.08f, -0.30f, 41}), knock({{4.35f, 0.12f, -1.30f}, {0.44f, 0.27f, 0.36f}, 0.6f, 0.0f, 0.18f, 43}), knock({{6.55f, 0.34f, -1.55f}, {1.05f, 0.56f, 0.62f}, 0.2f, 0.06f, -0.36f, 47}), knock({{7.75f, 0.14f, -1.25f}, {0.46f, 0.30f, 0.36f}, -0.7f, 0.1f, 0.2f, 53}),
	knock({{8.75f, 0.26f, -1.70f}, {0.70f, 0.44f, 0.52f}, 0.5f, 0.0f, 0.25f, 59}), knock({{-12.6f, 0.24f, -1.45f}, {0.66f, 0.38f, 0.48f}, 0.1f, 0.05f, -0.25f, 61}) };
static float bits(v3 w) { float d = 9; for (const lumpq& q : BITS) d = std::fmin(d, lump_d(w, q)); return d + 0.022f * chips(w, 0.26f, 49); }
static float mud(v3 w) {                                     // 脚边挤起来的泥：洞口两边高、洞口当中平，往前低到路面底下去
	const float side = step01(0.2f, 1.6f, poly_d(w.x, 0.6f, HOLE, 13));
	const float h = -0.05f + 0.34f * side * step01(-0.75f, -1.75f, w.z) + 0.10f * gn(w * V(0.6f, 0, 0.8f), 81) + 0.04f * gn(w * V(2.1f, 0, 2.1f), 82) - 0.45f * step01(-1.05f, -0.55f, w.z) - 0.70f * step01(9.0f, 9.9f, w.x);      // 右边沿以外不许再有泥
	return (w.y - h) * 0.93f;
}
// 两件当中那道缝：洞顶正上头一道立着的裂面，每层石头各断各的，错在层理上
static inline float joint(v3 w) {
	static const float J[][2] = {{5.72f, 0.55f}, {8.58f, -0.70f}, {8.78f, 0.22f}, {9.32f, 0.50f}, {9.98f, -0.36f}, {10.3f, 0.6f}, {13.6f, -0.4f}};
	const float s = lvl(w); float o = -0.2f; for (const auto& j : J) o += j[1] * step01(-0.03f, 0.03f, s - j[0]);
	return along(w) + 3.4f - o + 0.08f * gn(w * 0.6f, 31) + 0.03f * gn(w * 2.1f, 32);
}
static float base(v3 p) {
	const v3 o = W(p), w = warped(o, 2.6f, 0.07f, 1);
	float d = cracked(w, S, form);
	d += 0.022f * chips(o * V(1.0f, 0.65f, 1.0f), 0.8f, 21) + 0.035f * fbm(o * 0.5f, 2, 77);
	d = smin(d, bits(o), 0.012f); d = smin(d, mud(o), 0.05f);
#if SIDE < 0
	return std::fmax(d, joint(w) - 0.10f);                       // 左边那件伸十厘米的舌头，缩在右边那件的脸后头
#else
	return std::fmax(d, -joint(w));
#endif
}
static float fresh(v3 p) { const v3 w = W(p); return step01(0.18f, 0.02f, std::fabs(missing(w))) * step01(-0.45f, 0.05f, gn(w * 0.8f, 91)); }
static float zone(v3 p) { const v3 w = W(p); return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(w.x * 0.55f, w.y * 0.08f, w.z * 0.3f + 5.0f), 87)); }
static inline v3 lull(v3 p) { const v3 w = W(p); const float k = step01(0.05f, 0.60f, std::fabs(joint(w))); return V(0.24f, 0.24f, 1.0f) * (k * (1.0f - step01(0.05f, 0.35f, 0.4f - mud(w)))); }
#define LULL(p) lull(p)
#include "crag.hpp"
