// 洞壁那几件共用的外沿：两边都不直上直下，上头往外探、脚下收进去（或者反过来），一层石头出来一层石头进去；单放着看也不是一个方块。
// 拼的时候隔三米半左右放一块，互相压着半米，后头垫黑石头。
#pragma once
#include "cave.hpp"

struct span { float y, l, r; };                                                    // 这么高的地方，左边到哪、右边到哪。从下往上排
// 这一点离两边近的那条边还有多远（里头是正的）。b 是岩层里的高低：jag 米的参差顺着岩层走，一层一个头；round 1 的地方水磨过，参差只留一点
template <int N> static inline float from_side(v3 p, const span (&S)[N], float b, float jag, int s) {
	auto at = [&](float y, float* l, float* r) {
		int i = 0; while (i < N - 2 && y > S[i + 1].y) i++;
		const float u = sat((y - S[i].y) / (S[i + 1].y - S[i].y)), v = u * u * (3 - 2 * u);
		*l = mix(S[i].l, S[i + 1].l, 0.5f * (u + v)); *r = mix(S[i].r, S[i + 1].r, 0.5f * (u + v));
	};
	float l, r, l2, r2; at(p.y - 0.05f, &l, &r); at(p.y + 0.05f, &l2, &r2);
	const float kl = std::sqrt(1.0f + sqr((l2 - l) * 10.0f)), kr = std::sqrt(1.0f + sqr((r2 - r) * 10.0f));                  // 斜着的边，横着量会多算
	const float rag = 0.09f * gn(V(p.x > 0 ? 3.3f : 0.3f, p.y * 1.2f, p.z * 0.8f), s) + 0.05f * gn(V(p.x > 0 ? 3.3f : 0.3f, p.y * 3.6f, p.z * 1.7f), s + 1) + jag * (strata(b, p, 0.50f, s + 2, 1.2f) + 0.40f * strata(b, p, 0.17f, s + 3, 0.9f));
	return std::fmin((p.x - 0.5f * (l + l2)) / kl, (0.5f * (r + r2) - p.x) / kr) - rag;
}
// 靠边那半米往里折进去：z 不许超过多少。front 正面大约在哪
static inline float fold_to(float in, float front, float deep) { return front - deep * sqr(step01(0.54f, 0.0f, in)) - 0.12f * step01(0.92f, 0.42f, in); }
// 把折边和两头都切上。in 是上头那个数
static inline float trim(float d, v3 p, float in, float front, float deep, float k = 0.05f) {
	const float steep = (fold_to(in + 0.01f, front, deep) - fold_to(in - 0.01f, front, deep)) / 0.02f;                           // 除以坡度才是真的远近；不除，格子会在侧面上印出一道道竖条
	d = smax(d, (p.z - fold_to(in, front, deep)) / std::sqrt(1.0f + 1.3f * steep * steep), k);
	return std::fmax(d, -in * 0.85f);
}
