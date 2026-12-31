// 石幔：水贴着石头往下淌，一层套一层结出来的，外头的短、里头的长；面上是往里凹的竖沟，沟和沟之间一道利脊，脊的头上往下垂成尖，沿儿崩过几个口。
// 绕着一根柱子的（tier_d）和贴在一面墙上的（flow_d）两种。不是蜡：脊是利的，沿儿是断的、薄的，后头跟石头隔着一道黑缝。
#pragma once
#include "cave.hpp"
#include "cave_mite.hpp"

struct tier { float r, y, x, z; int flutes; };                                     // 多粗、下沿大约多高、正中、几道沟
// 一道沟的样子：w 是沟数（可以是小数），返回往里凹几成；bowl 1 在沟底 0 在脊上，rib 是第几道沟，near_ 是离得最近的那道脊
static inline float flute(float w, int M, int s, float* bowl, int* near_) {
	const float fl = w - std::floor(w);
	const int rib = ((int)std::floor(w) % M + M) % M;
	*near_ = ((int)std::floor(w + 0.5f) % M + M) % M;
	const float deep = rnd1(rib, s);
	*bowl = std::pow(4.0f * fl * (1.0f - fl), 0.85f);
	return (deep < 0.25f ? 0.04f : 0.07f + 0.26f * deep) * *bowl;
}
// q 是在石柱自己坐标里的点；top 顶在多高，fan 顶上往外撑开几成；tag 是给颜色认的号
template <int N> static float tier_d(v3 q, const tier (&T)[N], float top, float fan, int seed, on_mite* at = nullptr, int tag = 60, float ragged = 1.0f) {
	float d = 9.0f;
	for (int i = 0; i < N; i++) {
		const tier& t = T[i];
		const float ex = q.x - t.x, ez = q.z - t.z, r = std::sqrt(ex * ex + ez * ez);
		const float far = std::fmax(r - (1.6f + fan) * t.r, t.y - 0.6f * ragged - q.y);
		if (far > 0.08f) { d = std::fmin(d, far); continue; }
		const float a = std::atan2(ez, ex), ca = std::cos(a), sa = std::sin(a);
		const int M = t.flutes, s = seed + 20 + i;
		const float w = a * M / 6.2831853f + 0.85f * gn(V(ca * 1.1f, q.y * 0.7f + i * 3.0f, sa * 1.1f + seed), 851) + 0.20f * gn(V(ca * 2.0f, q.y * 3.4f + i * 3.0f, sa * 2.0f + seed), 852) + rnd1(i, seed);
		float bowl; int near_; const float groove = flute(w, M, s, &bowl, &near_);
		const float end = t.y + ragged * (0.34f * gn(V(ca * 1.1f, i * 2.1f, sa * 1.1f + seed), 853) + 0.16f * gn(V(ca * 2.8f, i * 2.1f, sa * 2.8f + seed), 854) - 0.30f * sqr(rnd1(near_, s + 10)) * std::pow(std::fmax(1.0f - bowl, 0.0f), 1.6f) + 0.07f * bowl);
		const float up = q.y - end;
		float R = t.r * (1.0f + fan * sqr(sat((q.y - top + 1.0f) / 1.0f)) + 0.10f * gn(V(ca * 1.2f, q.y * 1.9f, sa * 1.2f + i + seed), 855) + 0.045f * gn(V(ca * 2.4f, q.y * 5.5f, sa * 2.4f + i + seed), 856));
		R *= (1.0f - groove) * mix(i ? 0.80f : 1.0f, 1.0f, step01(-0.05f, 0.42f * ragged, up));
		float e = smax((r - R) * 0.66f, -up * 0.70f, 0.016f);
		for (int c = 0; c < 3 && i; c++) {                                             // 沿儿上崩过几个口
			if (rnd1(c, s + 20) < 0.35f) continue;
			const float h = 6.2831853f * rnd1(c, s + 21), ny = -mix(0.5f, 1.1f, rnd1(c, s + 23)), l = 1.0f / std::sqrt(1.0f + ny * ny);
			e = smax(e, (ex * std::cos(h) + ez * std::sin(h) + ny * (q.y - t.y - 0.25f * ragged) - t.r * mix(0.66f, 0.92f, rnd1(c, s + 22)) + 0.04f * t.r * facets(q, 0.5f * t.r, 858)) * l, 0.006f);
		}
		if (at && e < d) *at = {tag + i, sat(up), r, R, a, t.x, t.z};
		d = i ? smin(d, e, 0.016f) : e;
	}
	return d;
}
