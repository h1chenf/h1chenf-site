// 有棱有面的大石头：几个平面切出来的一块，自己带着层，一层探出来一点、一层缩进去一点。当墩子的、从崖上滚下来的、堵在缝里的都用它，面一个一个挑，没有两块一样。
// 用法：写一个 crag 表（面朝哪、离正中多远），extra() 里问 crags()，编号给 4（跟别的山石一样上料子）。
// 别拿细槽去刻层：槽跟格子斜着碰会断成一截一截，像缠了绳子；层是错开的，不是刻出来的。
#pragma once
#include "core.hpp"
struct crag_face { float x, y, z, off; };
struct crag { v3 at; float R; v3 bed; float thick, step; int seed; crag_face f[9]; int n; float big, small; };          // big、small：大崩口、小崩口有多深
static float crag_d(v3 p, const crag& c) {
	const v3 g = p - c.at; const float far = len(g) - c.R; if (far > 0.12f) return far;
	const v3 o = V(c.seed * 1.37f, c.seed * 0.61f, 0.5f), w = g + V(gn(g * 2.1f + o, 4401), gn(g * 2.1f + o, 4402), gn(g * 2.1f + o, 4403)) * 0.040f, b = norm(c.bed);
	const float l = dot(w, b) / c.thick + 0.35f * gn(g * 1.2f + o, 4404) + 20.0f; const int m = (int)std::floor(l); const float t = step01(0.58f, 1.0f, l - m);          // 错开的那一下别太陡，陡了跟格子斜着碰出一溜锯齿
	float d = -9.0f;
	for (int i = 0; i < c.n; i++) {
		const v3 n = norm(V(c.f[i].x, c.f[i].y, c.f[i].z)); const float lie = 1.0f - std::fabs(dot(n, b)), in = mix(rnd1(m * 13 + i + c.seed * 101, 4405), rnd1((m + 1) * 13 + i + c.seed * 101, 4405), t);
		const float e = dot(w, n) - c.f[i].off + c.step * in * step01(0.15f, 0.60f, lie); d = i ? smax(d, e, 0.009f) : e;
	}
	if (d > 0.10f || d < -0.16f) return d;
	d += c.big * std::fmax(chips(g + o, 0.300f, 4406) - 0.08f, 0.0f) + c.small * std::fmax(chips(g + o, 0.120f, 4407), 0.0f) + 0.012f * step01(-0.05f, 0.40f, gn(g * 3.1f + o, 4410)) * chips(g + o, 0.050f, 4408);          // 小崩口一片有一片没有，铺满了像鳞
	return d + 0.010f * gn(V(5.0f * g.x + 1.7f * g.y, 5.0f * g.y - 1.4f * g.x, 5.0f * g.z) + o, 4409);
}
static float crags(v3 p, const crag* c, int n, int* which = nullptr) { float d = 9.0f; for (int i = 0; i < n; i++) { const float t = crag_d(p, c[i]); if (t < d) { d = t; if (which) *which = i; } } return d; }
