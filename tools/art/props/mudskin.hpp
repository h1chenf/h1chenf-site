// 泥路的细处和颜色，挂在 stonework.hpp 的两个口子上（SOIL_SKIN、SOIL_COAT）。包在 stonework.hpp 前头。
#pragma once
static inline float on_road(v3 p) { return step01(-0.060f, -0.020f, p.y - mud_top(p)) * DIRT(p.x); }                // 是不是路面上
// 踩实、碾实的地方是滑的：把一团一团的土粒压平；车辙里顺着走有轮子拖出来的细道
static float mud_skin(v3 p, float d) {
	float top = on_road(p);
	if (top <= 0.0f) return d;
	float e, r = rut(p.x, p.z, &e) * (1.0f / 0.075f), worn = std::fmax(sat(r), 0.85f * foot_worn(p));
	float t = body(p) + 0.0022f * fbm(p * 26.0f, 3, 761) * (1.0f - 0.6f * worn) + 0.0020f * sat(r) * gn(V(p.x * 2.5f, 0.5f, p.z * 110.0f), 762) + 0.0014f * gn(p * 90.0f, 763);
	t -= 0.0045f * step01(0.36f, 0.16f, worley(p * V(26.0f, 20.0f, 26.0f), 764).f1) * step01(-0.10f, 0.25f, gn(p * 3.0f, 765));                  // 压进泥里的小石子，露个头
	t += 0.0040f * step01(0.035f, 0.0f, std::fabs(gn(p * V(13.0f, 5.0f, 13.0f), 766) + 0.3f * gn(p * 40.0f, 767))) * step01(0.05f, 0.30f, gn(p * 1.9f, 768)) * (1.0f - sat(r));       // 干过又湿的地方裂了细口
	return mix(d, t, top * mix(0.75f, 0.95f, worn));
}
#define SOIL_SKIN(p, d) d = mud_skin(p, d)
static Paint mud_coat(v3 p, v3 n, float flow, float cave, float edge, Paint c) {
	const float m = DIRT(p.x);
	if (m <= 0.0f) return c;
	// 断面：上头一拃黑土，草根多；黄泥；石子；青灰的胶泥，挂得住水
	float q = ply_of(p), black = step01(0.115f, 0.070f, q), grit = gravel(p), blue = step01(0.360f, 0.400f, q);
	float g = 1.0f + 0.30f * gn(p * 21.0f, 771) + 0.25f * fbm(p * 7.0f, 3, 772) + 0.6f * edge;
	v3 a = V(1.08f, 1.0f, 0.84f) * (0.165f * g);
	a = mix(a, V(1.05f, 1.0f, 0.90f) * (0.072f * g), black);
	a = mix(a, V(1.0f, 1.0f, 0.96f) * (0.150f * g), grit);
	a = mix(a, V(0.96f, 1.0f, 1.02f) * (0.120f * g), blue);
	Paint s = {a * mix(1.0f, 0.42f, cave), mix(0.90f, 0.66f, blue), mix(0.45f, 0.80f, blue)};
	c.alb = mix(c.alb, s.alb, 0.85f * m); c.rough = mix(c.rough, s.rough, m); c.damp = mix(c.damp, s.damp, m);
	// 路面：踩实的地方发亮，辙里更黑更滑；一片湿一片半干
	float top = on_road(p) * step01(0.45f, 0.80f, n.y);
	if (top > 0.0f) {
		float e, r = sat(rut(p.x, p.z, &e) * (1.0f / 0.075f)), worn = std::fmax(r, 0.8f * foot_worn(p)), film = step01(-0.20f, 0.30f, gn(V(p.x * 1.9f, 0, p.z * 2.6f), 773) + 0.4f * gn(V(p.x * 8.0f, 0, p.z * 8.0f), 774) + 0.35f * r);
		float t = 0.128f * (1.0f + 0.35f * fbm(p * 5.0f, 3, 775) + 0.25f * gn(p * 48.0f, 776) + 0.8f * edge) * mix(1.0f, 0.78f, film) * mix(1.0f, 0.5f, cave);
		cell k = worley(p * V(26.0f, 20.0f, 26.0f), 764);
		float peb = step01(0.34f, 0.24f, k.f1) * step01(-0.10f, 0.25f, gn(p * 3.0f, 765));
		Paint w = {mix(V(1.10f, 1.0f, 0.86f) * t, V(0.27f, 0.27f, 0.26f) * (0.7f + 0.6f * rnd(k.id)), 0.8f * peb), mix(0.80f, mix(0.52f, 0.38f, worn), film), 0.35f + 0.60f * film};
		c.alb = mix(c.alb, w.alb, top * m); c.rough = mix(c.rough, w.rough, top * m); c.damp = mix(c.damp, w.damp, top * m);
	}
	// 水从缺口淌下去的那一道：黑的、滑的
	float run = step01(0.5f, 1.6f, flow) * step01(0.95f, 0.6f, n.y);
	c.alb = c.alb * mix(1.0f, 0.60f, run * m); c.rough = mix(c.rough, 0.42f, run * m); c.damp = std::fmax(c.damp, 0.9f * run * m);
	return c;
}
#define SOIL_COAT(p, n, c) c = mud_coat(p, n, flow, cave, edge, c)
