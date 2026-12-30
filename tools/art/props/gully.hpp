// 一面坡叫雨水冲几百年：沟从坡脚往上长，一分二、二分四，沟跟沟中间剩下一道尖脊。不是照着画的，是算出来的：
// 每一步先看水往哪儿流（坑先灌满再漫出来），上头汇下来的水越多、坡越陡，冲得越深；冲完，陡得站不住的地方往下塌。
// 想让大沟长在哪儿，就在起头那面坡上先划一道浅印子，水自己会顺着它走。
//   gullied(x0, x1, t0, t1, 格子, 几步, 冲多狠, 起头的坡, 土, 哪儿是底)
//     起头的坡(x, t) = 多高；土(x, 高, t) = {多软（1 平常，0.3 硬层）, 站得住多陡（高比远）, 揉多圆（0.02 满是细沟，0.3 素净）, 上头汇到多大一片水才冲得动（边长几米，0 = 哪儿都冲；人身后的坡写一米上下，只长两三道深沟，不然满坡是沟，看着像缩小的大山）}；哪儿是底(x, t) = 真：这儿不冲，水流到这儿就出去了
// x 往右，t 往坡里头。单位米。
#pragma once
#include "core.hpp"
#include <queue>
struct soilkind { float soft, steep, round_ = 0.05f, need = 0; };
struct ground {
	float x0 = 0, t0 = 0, d = 1; int nx = 0, nt = 0; std::vector<float> h, w;
	float get(const std::vector<float>& a, float x, float t) const {
		const float u = clampf((x - x0) / d, 1.0f, nx - 2.001f), v = clampf((t - t0) / d, 1.0f, nt - 2.001f); const int i = (int)u, j = (int)v; const float f = u - i, g = v - j;
		auto c = [](float p, float q, float r, float s, float z) { return q + 0.5f * z * (r - p + z * (2 * p - 5 * q + 4 * r - s + z * (3 * (q - r) + s - p))); };
		float row[4]; for (int k = 0; k < 4; k++) { const float* e = &a[(size_t)std::min(std::max(j + k - 1, 0), nt - 1) * nx]; row[k] = c(e[i - 1], e[i], e[i + 1], e[std::min(i + 2, nx - 1)], f); }
		return c(row[0], row[1], row[2], row[3], g);
	}
	float at(float x, float t) const { return get(h, x, t); }
	float water(float x, float t) const { return get(w, x, t); }       // 上头汇下来多少水（平方米，取过对数：0 = 一格，1 = 十格，2 = 一百格……）
};
template <class S, class K, class B> static ground gullied(float x0, float x1, float t0, float t1, float d, int steps, float cut, S start, K kind, B base) {
	ground g; g.x0 = x0; g.t0 = t0; g.d = d; g.nx = (int)((x1 - x0) / d) + 1; g.nt = (int)((t1 - t0) / d) + 1; const int nx = g.nx, nt = g.nt, N = nx * nt;
	g.h.resize(N); g.w.assign(N, 0); std::vector<float> px(N), pt(N), full(N), area(N), old(N); std::vector<int> to(N), order(N); std::vector<char> fix(N), done(N);
	for (int j = 0; j < nt; j++) for (int i = 0; i < nx; i++) { const int k = j * nx + i; px[k] = x0 + d * (i + 0.62f * (rnd(hsh(i, j, 0, 91)) - 0.5f)); pt[k] = t0 + d * (j + 0.62f * (rnd(hsh(i, j, 1, 91)) - 0.5f)); g.h[k] = start(px[k], pt[k]); fix[k] = i == 0 || j == 0 || i == nx - 1 || j == nt - 1 || base(px[k], pt[k]); }
	static const int nb[16][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}, {1, 1}, {1, -1}, {-1, 1}, {-1, -1}, {2, 1}, {2, -1}, {-2, 1}, {-2, -1}, {1, 2}, {1, -2}, {-1, 2}, {-1, -2}};
	typedef std::pair<float, int> pq_; auto& h = g.h;
	for (int s = 0; s < steps; s++) {
		std::priority_queue<pq_, std::vector<pq_>, std::greater<pq_>> q; std::fill(done.begin(), done.end(), 0); int n = 0;             // 从底往上漫：坑灌满，排好从低到高的次序
		for (int k = 0; k < N; k++) if (fix[k]) { q.push({h[k], k}); full[k] = h[k]; done[k] = 1; to[k] = k; }
		while (!q.empty()) { const int k = q.top().second; q.pop(); order[n++] = k; const int i = k % nx, j = k / nx; for (int b = 0; b < 8; b++) { const int a = i + nb[b][0], c = j + nb[b][1]; if (a < 0 || c < 0 || a >= nx || c >= nt) continue; const int m = c * nx + a; if (done[m]) continue; done[m] = 1; full[m] = std::fmax(h[m], full[k] + 1e-4f); to[m] = k; q.push({full[m], m}); } }
		#pragma omp parallel for
		for (int k = 0; k < N; k++) if (!fix[k]) { const int i = k % nx, j = k / nx; float best = 0; for (int b = 0; b < 8; b++) { const int a = i + nb[b][0], c = j + nb[b][1]; if (a < 0 || c < 0 || a >= nx || c >= nt) continue; const int m = c * nx + a; const float s_ = (full[k] - full[m]) / std::hypot(px[k] - px[m], pt[k] - pt[m]); if (s_ > best) { best = s_; to[k] = m; } } }
		std::fill(area.begin(), area.end(), d * d); for (int a = N - 1; a >= 0; a--) { const int k = order[a]; if (to[k] != k) area[to[k]] += area[k]; }
		for (int a = 0; a < N; a++) { const int k = order[a]; if (fix[k]) continue; const int m = to[k]; const soilkind sk = kind(px[k], h[k], pt[k]); const float l = std::hypot(px[k] - px[m], pt[k] - pt[m]), f = cut * sk.soft * std::fmax(0.0f, std::sqrt(area[k]) - sk.need) / l; if (h[k] > h[m]) h[k] = (h[k] + f * h[m]) / (1 + f); }
		for (int pass = 0; pass < 2; pass++) for (int dir = 0; dir < 2; dir++) for (int e = 0; e < N; e++) {                                  // 太陡的塌下来
			const int k = dir ? N - 1 - e : e; if (fix[k]) continue; const int i = k % nx, j = k / nx; float lim = 1e9f; const float st = kind(px[k], h[k], pt[k]).steep;
			for (int b = 0; b < 16; b++) { const int a = i + nb[b][0], c = j + nb[b][1]; if (a < 0 || c < 0 || a >= nx || c >= nt) continue; const int m = c * nx + a; lim = std::fmin(lim, h[m] + st * std::hypot(px[k] - px[m], pt[k] - pt[m])); }
			if (h[k] > lim) h[k] = lim;
		}
		{ old = h;
			#pragma omp parallel for
			for (int k = 0; k < N; k++) if (!fix[k]) h[k] += kind(px[k], h[k], pt[k]).round_ * (0.25f * (old[k - 1] + old[k + 1] + old[k - nx] + old[k + nx]) - old[k]); }
	}
	for (int k = 0; k < N; k++) g.w[k] = std::log10(area[k] / (d * d));
	return g;
}
