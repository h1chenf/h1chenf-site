// 手打的铁（谁都能包进去用）：黑皮、锤印、一层一层翘起来的锈、手摸亮的边。
//   iron_in(p, worn)                         往里凹多少米（加到形状函数上）
//   iron_paint(p, edge, cave, flow, wet, worn, tone)    颜色、糙度、湿痕
// worn 是人手磨的，0 到 1；tone 整块深浅乘几；edge、cave 是 kernels.hpp 量出来的凸和凹。
// 黑皮的本色在 0.04 上下，锈在 0.09 上下，磨亮的边 0.2：黑白片里是一团黑挑出一条亮边。
#pragma once
#include "core.hpp"

// 锈在哪儿：1 锈透，0 还是黑皮
static inline float rust_at(v3 p) { return step01(-0.12f, 0.22f, gn(p * 9.0f, 781) + 0.50f * gn(p * 27.0f, 782) + 0.22f * gn(p * 80.0f, 783)); }

static float iron_in(v3 p, float worn) {
	float k = 1.0f - 0.85f * worn, r = rust_at(p);
	float d = 0.0012f * chips(p, 0.030f, 751) + 0.0007f * chips(p + V(3, 1, 2), 0.013f, 752);              // 一锤一锤的平面
	// 黑皮一片一片掉了，掉的地方低一层，边上翘
	float scab = gn(p * 38.0f, 753) + 0.5f * gn(p * 90.0f, 754);
	d += r * (0.0011f * step01(-0.10f, 0.02f, scab) - 0.0006f * bell(scab + 0.05f, 0.09f));
	d += r * 0.0010f * step01(0.10f, 0.38f, gn(p * 150.0f, 755)) + 0.0004f * r * gn(p * 380.0f, 756);        // 麻坑
	cell w = worley(p * 70.0f, 757);
	d += 0.0016f * r * step01(0.26f, 0.12f, w.f1) * (rnd(w.id) < 0.25f ? 1.0f : 0.0f);
	return d * k;
}

static Paint iron_paint(v3 p, float edge, float cave, float flow, float wet, float worn, float tone) {
	Paint c;
	float r = rust_at(p) * (1.0f - 0.85f * worn), scab = gn(p * 38.0f, 753) + 0.5f * gn(p * 90.0f, 754);
	float bk = 0.040f * (1.0f + 0.45f * gn(p * 55.0f, 784) + 0.25f * gn(p * 210.0f, 785));
	float rs = 0.088f * (1.0f + 0.55f * gn(p * 47.0f, 786) + 0.35f * gn(p * 170.0f, 787)) * mix(1.25f, 0.70f, step01(-0.10f, 0.05f, scab));
	v3 a = mix(V(0.94f, 1.0f, 1.10f) * bk, V(1.90f, 1.0f, 0.55f) * rs, r);
	float bright = sat(edge * 1.25f * (1.0f - 0.55f * r) + 0.55f * worn * (0.75f + 0.5f * gn(p * 30.0f, 788)));      // 磨到见铁
	a = mix(a, V(0.98f, 1.0f, 1.02f) * 0.21f, bright);
	a = a * (mix(1.0f, 0.30f, cave) * mix(1.0f, 0.70f, sat(wet)) * tone);
	c.alb = V(clampf(a.x, 0.010f, 0.6f), clampf(a.y, 0.010f, 0.6f), clampf(a.z, 0.010f, 0.6f));
	c.rough = clampf(mix(mix(0.50f, 0.86f, r), 0.34f, bright), 0.25f, 0.95f);
	c.damp = sat(0.30f + 0.45f * sat(flow) + 0.4f * wet + 0.2f * cave - 0.25f * r);
	return c;
}
