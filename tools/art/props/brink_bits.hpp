// 路沿底下水边上：每件都用得着的几样小东西。包在 brink.hpp 后头。
#pragma once
// 路根底下露出来的一条边：离路根多远（0 = 在边上，正的 = 水里）。wide(x) 说这儿伸出来多宽
// 撒一地碎石：x0 到 x1、z0 到 z1，小的多大的少；size(x, z) 说这儿的石头大几成，0 就不放
template <class F> static inline void crumbs(std::vector<block>& q, int n, int s, float x0, float x1, float z0, float z1, float base_, float big, F&& size) {
	for (int i = 0; i < n; i++) {
		const float x = mix(x0, x1, rnd1(i, s)), z = mix(z0, z1, rnd1(i, s + 1)), k = size(x, z); if (k <= 0.0f) continue; const float r = (base_ + big * std::pow(rnd1(i, s + 2), 2.4f)) * k;
		drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, s + 3)), r * (0.50f + 0.35f * rnd1(i, s + 4)), r), 6.28f * rnd1(i, s + 5), 0.4f * (rnd1(i, s + 6) - 0.5f), 0.4f * (rnd1(i, s + 7) - 0.5f), s * 3 + 100 + i, 0.30f + 0.22f * rnd1(i, s + 8), 0.60f + 0.32f * rnd1(i, s + 9), 1.0f, 2, i % 3 ? 0.0f : 0.012f);
	}
}
// 水底下一片缓缓的泥底子，把几个滩头连起来：水再低一拃（村街那边在路面往下 0.46），露出来的是一片连着的滩，不是一个个圆鼓包。水在 0.31 的地方它全在水底下，看不见
// q：离滩心多远，0.5 以内是平的，1.15 就没了
static inline float apron(float x, float z, float q, int s) {
	q += 0.20f * gn(V(x * 1.3f, 0.5f, z * 1.3f), s) + 0.07f * gn(V(x * 4.2f, 0.5f, z * 4.2f), s + 1);
	return mix(-0.364f, -0.62f, step01(0.50f, 1.15f, q)) + 0.020f * gn(V(x * 2.6f, 0.5f, z * 2.6f), s + 2) + 0.009f * gn(V(x * 8.0f, 0.5f, z * 8.0f), s + 3);
}
#ifdef NO_EXTRA
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#endif
