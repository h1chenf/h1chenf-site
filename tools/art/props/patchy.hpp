#pragma once
// 细的那张扫描两米七就重一遍：八米宽、十四米高的一面崖上，同一道斜痕会排出好几条一模一样的。
// 换成一块一块挪开、转个角度取，一米来宽换一块，交界揉开。包在 hide.hpp 前头，FINE() 就换过去了（大形不动，不用重新淋雨）
struct patchy {
	template <class F> static float both(v3 p, v3 n, F f) {
		const float q = 40.0f + 4.4f * gn(p * 0.47f, 611) + 1.1f * gn(p * 1.3f, 612), k = std::floor(q), t = step01(0.32f, 0.68f, q - k);
		const auto one = [&](int i) {
			const float a = std::fabs(n.z) > 0.55f ? 6.2832f * rnd1(i, 613) : 0.0f, c = std::cos(a), s = std::sin(a);      // 侧面不转：侧着的面是拿 y 当一根轴取的，转了会拉长
			return f(V(c * p.x - s * p.y + 2.7f * rnd1(i, 614), s * p.x + c * p.y + 2.7f * rnd1(i, 615), p.z));
		};
		return t < 0.01f ? one((int)k) : (t > 0.99f ? one((int)k + 1) : mix(one((int)k), one((int)k + 1), t));
	}
	float high(v3 p, v3 n, float l = 0) const { return both(p, n, [&](v3 o) { return FINE().high(o, n, l); }); }
	float tone(v3 p, v3 n, float l = 0) const { return both(p, n, [&](v3 o) { return FINE().tone(o, n, l); }); }
	float rough(v3 p, v3 n, float l = 0) const { return both(p, n, [&](v3 o) { return FINE().rough(o, n, l); }); }
	float lod(float w) const { return FINE().lod(w); }
};
static const patchy PATCHY;
#define FINE() PATCHY
