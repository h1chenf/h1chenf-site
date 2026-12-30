// 大石头从头到尾一道工序：大形（自己的函数）淋一场大雨，换到细格子上崩棱，贴上真石头的高低，再淋一场小雨。
// 用它的 .cpp 先写好 MAIN()（大的那层扫描）、bed(p)、fresh(p)，再在 prepare() 里叫 quarry(…)。
#pragma once
#include "cliff.hpp"
#include "scan.hpp"
#include <chrono>

// 掉下来的石块自己翻过身，石纹也得跟着翻：有这种石块的 .cpp 先写 #define OWN_TURN 和自己的 turned(p, n)，返回在石块自己坐标里的位置，n 也转过去
#ifndef OWN_TURN
static inline v3 turned(v3 p, v3&) { return p; }
#endif
// 哪儿是掉下来的石块、哪儿是崖：apart(p) = 离石块多远 - 离崖多远，先记进一层粗格子，用的时候只看正负，两种石纹正好在交界的凹缝里换
template <class T> static field whose(T apart, float cell = 0.05f) { field f; fill(f, BOX.lo, BOX.hi, cell, apart, 40.0f); return f; }

extern "C" void prepare();
static bool WAKING = false;                                   // 大形用的是上次存的：prepare() 再走一遍，只摆好烘贴图要用的那几样，不淋雨
extern "C" void woke() { WAKING = true; prepare(); WAKING = false; }
static float LOD_G = 99.0f;                                    // 格子里已经贴到多细了；剩下更细的烘贴图时再补。草稿里一点没贴，全在后头补
static float EDGE = 1.0f;                                     // 棱上崩得多厉害
#ifndef CRAG
static inline float dress(float d, const field& near, v3 p) {
	if (std::fabs(d) > 0.32f) return d;
	v3 n = near.up(p, 0.045f);
	float e = std::fmax(jut(near, p, 0.08f), 0.8f * jut(near, p, 0.18f)), edge = EDGE * step01(0.05f, 0.24f, e + 0.14f * gn(p * 2.3f, 501));
	d += edge * (0.080f * std::fmax(chips(p * V(1.0f, 1.25f, 1.0f), 0.23f, 503) + 0.10f, 0.0f) + 0.026f * std::fmax(chips(p, 0.090f, 505) + 0.15f, 0.0f));          // 棱上一片一片崩掉
	d += 0.020f * chips(p * V(1.0f, 0.72f, 1.0f), 0.62f, 517);
	v3 q = turned(p, n);
	return d - MAIN().high(q, n, LOD_G);
}
#endif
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
// 又窄又深的缝、里头的空肚子填上：比 2r 窄的口子，从口上算起只留 deep 深。不填的话网格从缝里钻进去，正面看是一块一块死黑的多边形，面数也白白花在看不见的地方
static float SHUT = 0.09f;                                     // r（米）；窄缝留 0.8 r 深
static float SLIM = 0.065f;                                    // 薄片、细脖子：这么大一团里石头占不到一成的削掉。离镜头近二十米以外的大件放到 0.16，不然减完面剩一粒悬在半空
static void plug(field& f, float r) {
	if (r <= 0) return;
	field c; c.size(f.o, f.o + V(f.nx - 1.0f, f.ny - 1.0f, f.nz - 1.0f) * f.h, std::fmax(f.h, r / 3.2f));
	auto each = [&](auto fn) {
		#pragma omp parallel for schedule(static)
		for (int k = 0; k < c.nz; k++) for (int j = 0; j < c.ny; j++) for (int i = 0; i < c.nx; i++) { float& a = c.a[((size_t)k * c.ny + j) * c.nx + i]; a = fn(a, c.o + V((float)i, (float)j, (float)k) * c.h); }
	};
	const int rounds = (int)std::ceil(r / c.h * 2.5f) + 5;
	each([&](float, v3 p) { return f.at(p); }); remeasure(c, rounds);
	each([&](float a, v3) { return a - r; }); remeasure(c, rounds);
	#pragma omp parallel for schedule(static)
	for (int k = 0; k < f.nz; k++) for (int j = 0; j < f.ny; j++) for (int i = 0; i < f.nx; i++) {
		float& a = f.a[((size_t)k * f.ny + j) * f.nx + i];
		if (a > -0.02f && a < 0.4f) a = std::fmin(a, c.at(f.o + V((float)i, (float)j, (float)k) * f.h) + 1.8f * r);
	}
}
// 比两格还窄的缝，格子记不住：断断续续漏成一串黑点，像拉链。干脆填平到口上；两格以上宽的缝照旧
static void darn(field& f, float cells = 1.0f) {
	const float r = cells * f.h; const int rounds = (int)std::ceil(cells * 2.5f) + 3; field c = f; remeasure(c, rounds);
	#pragma omp parallel for schedule(static)
	for (size_t i = 0; i < c.a.size(); i++) c.a[i] -= r;
	remeasure(c, rounds);
	#pragma omp parallel for schedule(static)
	for (size_t i = 0; i < c.a.size(); i++) f.a[i] = std::fmin(f.a[i], c.a[i] + r);
}
// 薄皮垫实：石头正面有的地方只剩几厘米厚的一层皮，后头隔一道窄空才又是石头。减完面，这种皮一片一片戳出来，近看是撕破的纸、带尖角的黑片。把皮后头那道窄空填成石头。
// 只填镜头看不见的空：敞着口的缝、探出来的厚沿不动。先从正面往里查，再从右边（接光的那面）往里查
static void back_up(field& f, float skin = 0.080f, float gap = 0.24f) {
	const int T = std::max(1, (int)(skin / f.h + 0.5f)), W = std::max(1, (int)(gap / f.h + 0.5f)); const size_t sy = f.nx, sz = (size_t)f.nx * f.ny; std::vector<int> front(sz, -1);
	#pragma omp parallel for schedule(dynamic, 8)
	for (int j = 0; j < f.ny; j++) for (int i = 0; i < f.nx; i++) {
		float* a = &f.a[(size_t)j * sy + i]; int k = f.nz - 1;
		while (k >= 0 && a[k * sz] >= 0) k--;
		front[(size_t)j * sy + i] = k;
		while (k >= 0) {
			const int s0 = k; while (k >= 0 && a[k * sz] < 0) k--;                                  // 这一层石头从 s0 到 k+1
			const int e0 = k; while (k >= 0 && a[k * sz] >= 0) k--;                                 // 后头的空从 e0 到 k+1
			if (k < 0 || s0 - e0 > T) { if (s0 - e0 > T) break; continue; }
			if (e0 - k <= W) for (int q = e0; q > k; q--) a[q * sz] = -0.5f * f.h; else break;
		}
	}
	#pragma omp parallel for schedule(dynamic, 4)
	for (int k = 0; k < f.nz; k++) for (int j = 0; j < f.ny; j++) {
		float* a = &f.a[(size_t)k * sz + (size_t)j * sy]; int i = f.nx - 1; while (i >= 0 && a[i] >= 0) i--;
		if (i < 0) continue;
		const int s0 = i; while (i >= 0 && a[i] < 0) i--;
		const int e0 = i; bool hid = true; while (i >= 0 && a[i] >= 0) { hid = hid && front[(size_t)j * sy + i] > k + 1; i--; }
		if (i >= 0 && hid && s0 - e0 <= T && e0 - i <= W) for (int q = e0; q > i; q--) a[q] = -0.5f * f.h;
	}
}
struct work { float rough, fine, slack; float per, bite, wide, run; };        // 大雨的格子、细格子（米）、形状函数虚报几倍；大雨一平米多少滴、一口多深、多宽、冲多远
static inline double now_() { static const auto t0 = std::chrono::steady_clock::now(); return std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count(); }
static inline void tell(const char* what) { if (std::getenv("TELL")) std::fprintf(stderr, "    %6.1f 秒 %s\n", now_(), what); }
#ifndef CRAG
template <class S, class T> static void quarry(const box& all, const work& k, S base, T where) {
	const box B = part(all);
	if (WAKING) { if (!draft() && !std::getenv("TAPER_FORM")) LOD_G = MAIN().lod(k.fine); return; }
	if (std::getenv("TAPER_FORM")) { pour(G, B.lo, B.hi, std::fmax(0.030f, std::fmax(B.hi.x - B.lo.x, B.hi.y - B.lo.y) / 190.0f), base, k.slack); keep_big(G); remeasure(G, 4); return; }                     // 只要个粗壳：不淋雨，几秒
	const float c = draft() ? k.rough * 1.15f : k.rough;
	field near;
	tell("开工");
	storm(B, c, base, drops(B, k.per), 230, k.bite, k.wide, k.run, 1, where, k.slack, &near);
	tell("大雨淋完");
	if (draft()) {
		#pragma omp parallel for
		for (size_t i = 0; i < near.a.size(); i++) near.a[i] += WORN.a[i];
		G = std::move(near); plug(G, SHUT); trim(G, 0.085f); keep_big(G); remeasure(G, 4); return;
	}
	remeasure(near, 4);
	soften(near, 2, 0.6f, [](v3) { return 1.0f; });
	LOD_G = MAIN().lod(k.fine);
	pour(G, B.lo, B.hi, k.fine, [&](v3 p) { return dress(base(p) + WORN.at(p), near, p); }, k.slack + 0.4f);
	tell("细格子填完");
	plug(G, SHUT);
	tell("窄缝填浅");
	drizzle(G, drops(B, k.per * 7.0f), 260, k.bite * 0.2f, k.fine * 2.7f, 0.65f, 0.012f, 2, where);
	trim(G, 0.065f);
	keep_big(G);
	remeasure(G, 5);
	tell("小雨淋完");
}
#endif
