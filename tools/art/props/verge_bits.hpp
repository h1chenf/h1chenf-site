// 路前头的地：每件都用得着的几样小东西。包在 verge.hpp 后头。
#pragma once
// 一丛一丛的草根包：0 没有，1 上下最高
static inline float tuft(float x, float z, int s) {
	const float u = x + 0.24f * gn(V(x * 1.4f, 3.5f, z * 1.4f), s), v = z + 0.24f * gn(V(x * 1.4f, 6.5f, z * 1.4f), s);
	const float n = gn(V(u * 1.20f, 0.5f, v * 1.00f), s + 1) + 0.45f * gn(V(u * 2.9f, 0.5f, v * 2.6f), s + 2) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), s + 3);
	return step01(0.03f, 0.23f, n) * (0.48f + 0.9f * sat(n));
}
// 地面大起伏
static inline float swell(float x, float z, int s) { return 0.040f * gn(V(x * 0.60f, 0.5f, z * 0.46f), s) + 0.020f * gn(V(x * 1.7f, 0.5f, z * 1.3f), s + 1); }
// 一个草包着的土包，压一压太空的地方
static inline float mound(float x, float z, float cx, float cz, float rx, float rz, int s) { return bell(std::hypot((x - cx) / rx, (z - cz) / rz) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), s), 0.82f); }
// 撒一地小石头：size(x, z) 说这儿的石头大几成，0 就不放
template <class F> static inline void scatter(std::vector<block>& q, int n, int s, F&& size, float base_ = 0.026f, float big = 0.070f) {
	for (int i = 0; i < n; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, s), z = 1.75f + 8.1f * rnd1(i, s + 1), k = size(x, z); if (k <= 0.0f) continue; const float r = (base_ + big * std::pow(rnd1(i, s + 2), 2.4f)) * k;
		drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, s + 3)), r * (0.50f + 0.35f * rnd1(i, s + 4)), r), 6.28f * rnd1(i, s + 5), 0.4f * (rnd1(i, s + 6) - 0.5f), 0.4f * (rnd1(i, s + 7) - 0.5f), s + 100 + i, 0.30f + 0.22f * rnd1(i, s + 8), 0.65f + 0.3f * rnd1(i, s + 9), 1.0f, 2, i % 3 ? 0.012f : 0.0f);
	}
}
#ifdef NO_EXTRA
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#endif
