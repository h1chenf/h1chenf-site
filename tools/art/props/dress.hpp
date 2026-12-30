// 大石头从头到尾一道工序：大形（自己的函数）淋一场大雨，换到细格子上崩棱，贴上真石头的高低，再淋一场小雨。
// 用它的 .cpp 先写好 MAIN()（大的那层扫描）、bed(p)、fresh(p)，再在 prepare() 里叫 quarry(…)。
#pragma once
#include "cliff.hpp"
#include "scan.hpp"

static inline int clampi(int x, int a, int b) { return x < a ? a : (x > b ? b : x); }
static float LOD_G = 99.0f;                                    // 格子里已经贴到多细了；剩下更细的烘贴图时再补。草稿里一点没贴，全在后头补
static float EDGE = 1.0f;                                     // 棱上崩得多厉害
static inline float dress(float d, const field& near, v3 p) {
	if (std::fabs(d) > 0.32f) return d;
	v3 n = near.up(p, 0.045f);
	float e = std::fmax(jut(near, p, 0.08f), 0.8f * jut(near, p, 0.18f)), edge = EDGE * step01(0.05f, 0.24f, e + 0.14f * gn(p * 2.3f, 501));
	d += edge * (0.080f * std::fmax(chips(p * V(1.0f, 1.25f, 1.0f), 0.23f, 503) + 0.10f, 0.0f) + 0.026f * std::fmax(chips(p, 0.090f, 505) + 0.15f, 0.0f));          // 棱上一片一片崩掉
	d += 0.020f * chips(p * V(1.0f, 0.72f, 1.0f), 0.62f, 517);
	return d - MAIN().high(p, n, LOD_G);
}
// 细刺、薄得透光的尖片去掉：数一数周围 R 米见方里有几成是石头，平面上是一半，方角的尖上是八分之一，比这还少的就是刺，削掉。棱角不动
static void trim(field& f, float R, float least = 0.095f) {
	const int r = std::max(1, (int)(R / f.h + 0.5f)), n[3] = {f.nx, f.ny, f.nz};
	const size_t st[3] = {1, (size_t)f.nx, (size_t)f.nx * f.ny};
	std::vector<float> a(f.a.size());
	#pragma omp parallel for
	for (size_t i = 0; i < a.size(); i++) a[i] = sat(0.5f - f.a[i] / f.h);
	for (int k = 0; k < 3; k++) {
		const int u = (k + 1) % 3, v = (k + 2) % 3, L = n[k]; const size_t S = st[k];
		#pragma omp parallel
		{
			std::vector<float> q(L);
			#pragma omp for collapse(2) schedule(static)
			for (int j = 0; j < n[v]; j++) for (int i = 0; i < n[u]; i++) {
				float* p = &a[(size_t)i * st[u] + (size_t)j * st[v]];
				for (int x = 0; x < L; x++) q[x] = p[x * S];
				float s = 0; for (int x = -r; x <= r; x++) s += q[clampi(x, 0, L - 1)];
				for (int x = 0; x < L; x++) { p[x * S] = s / (2 * r + 1); s += q[clampi(x + r + 1, 0, L - 1)] - q[clampi(x - r, 0, L - 1)]; }
			}
		}
	}
	#pragma omp parallel for
	for (size_t i = 0; i < a.size(); i++) if (std::fabs(f.a[i]) < 0.25f) f.a[i] = std::max(f.a[i], 4.0f * R * (least - a[i]));
}
struct work { float rough, fine, slack; float per, bite, wide, run; };        // 大雨的格子、细格子（米）、形状函数虚报几倍；大雨一平米多少滴、一口多深、多宽、冲多远
template <class S, class T> static void quarry(const box& all, const work& k, S base, T where) {
	const box B = part(all);
	const float c = draft() ? k.rough * 1.15f : k.rough;
	storm(B, c, base, drops(B, k.per), 230, k.bite, k.wide, k.run, 1, where);
	if (draft()) { fill(G, B.lo, B.hi, c, [&](v3 p) { return base(p) + WORN.at(p); }, k.slack); trim(G, 0.085f); redistance(G, 4); return; }
	field near;
	fill(near, B.lo, B.hi, k.rough, base, k.slack);
	redistance(near, 4);
	soften(near, 2, 0.6f, [](v3) { return 1.0f; });
	LOD_G = MAIN().lod(k.fine);
	fill(G, B.lo, B.hi, k.fine, [&](v3 p) { return dress(base(p) + WORN.at(p), near, p); }, k.slack + 0.4f);
	drizzle(G, drops(B, k.per * 7.0f), 260, k.bite * 0.2f, k.fine * 2.7f, 0.65f, 0.012f, 2, where);
	trim(G, 0.065f);
	keep_big(G);
	redistance(G, 5);
}
