// 泥路的细处和颜色，挂在 stonework.hpp 的两个口子上（SOIL_SKIN、SOIL_COAT）。包在 stonework.hpp 前头。
#pragma once
static inline float on_road(v3 p) { return step01(-0.060f, -0.020f, p.y - ramp(p.x) - mud_top(p)) * DIRT(p.x); }                // 是不是路面上
static inline float black_of(v3 p) { return std::fmax(MUD_BLACK(p), step01(0.170f, 0.110f, ply_of(p) + 0.030f * gn(p * V(6.0f, 4.0f, 6.0f), 780) + 0.016f * gn(p * 17.0f, 779))); }        // 上头那一拃黑土
// 踩实、碾实的地方是滑的：把一团一团的土粒压平；车辙里顺着走有轮子拖出来的细道
static float mud_skin(v3 p, float d) {
	const float top = on_road(p), side = (1.0f - top) * DIRT(p.x);
	if (side > 0.0f) {
		// 石子层：带棱的碎石一粒挤一粒；黑土里缠着草根须，一丝一丝耷拉着
		const float g = gravel(p) * side * (1.0f - MUD_BLACK(p)), b = black_of(p) * side;
		if (g > 0.0f) d -= g * (0.0095f * std::fmax(chips(p * V(1.0f, 1.35f, 1.0f), 0.036f, 781), 0.0f) + 0.0050f * std::fmax(chips(p, 0.017f, 782), 0.0f) - 0.003f);
		const float y = side * step01(0.300f, 0.250f, ply_of(p)) * (1.0f - b);                                              // 黄泥：干裂成一坨一坨的，竖着的细缝里往下淌过水
		if (y > 0.0f) d += y * (0.0085f * chips(p * V(1.0f, 0.75f, 1.0f), 0.062f, 791) + 0.0060f * gn(p * V(11.0f, 5.0f, 11.0f), 792) + 0.0060f * step01(0.060f, 0.0f, std::fabs(gn(V(p.x * 9.0f, p.y * 2.2f, p.z * 9.0f), 793))));
		if (b > 0.0f) {
			v3 q = V(p.x * 60.0f + 5.0f * gn(p * V(7.0f, 11.0f, 7.0f), 783), p.y * 7.0f, p.z * 60.0f);
			d += b * (0.0070f * chips(p, 0.044f, 789) + 0.0040f * gn(p * 36.0f, 790));                                       // 一粒一粒的土坷垃
			d -= b * (1.0f - 0.60f * MUD_BLACK(p)) * (0.0034f * step01(0.085f, 0.015f, std::fabs(gn(q, 784))) + 0.0024f * step01(0.075f, 0.010f, std::fabs(gn(p * V(16.0f, 44.0f, 16.0f), 785))));
		}
	}
	if (top <= 0.0f) return d;
	float e, r = rut(p.x, p.z, &e) * (1.0f / 0.075f), worn = std::fmax(sat(r), 0.85f * foot_worn(p));
	float t = body(p) + 0.0022f * fbm(p * 26.0f, 3, 761) * (1.0f - 0.6f * worn) + 0.0020f * sat(r) * gn(V(p.x * 2.5f, 0.5f, p.z * 110.0f), 762) + 0.0014f * gn(p * 90.0f, 763);
	t -= 0.0050f * std::fmax(chips(p, 0.030f, 764), 0.0f) * step01(0.05f, 0.35f, gn(p * 3.0f, 765));                                  // 压进泥里的小石子，露个头
	t += 0.0040f * step01(0.035f, 0.0f, std::fabs(gn(p * V(13.0f, 5.0f, 13.0f), 766) + 0.3f * gn(p * 40.0f, 767))) * step01(0.05f, 0.30f, gn(p * 1.9f, 768)) * (1.0f - sat(r));       // 干过又湿的地方裂了细口
	return mix(d, t, top * mix(0.75f, 0.95f, worn));
}
#define SOIL_SKIN(p, d) d = mud_skin(p, d)
static Paint mud_coat(v3 p, v3 n, float flow, float cave, float edge, Paint c) {
	const float m = DIRT(p.x);
	if (m <= 0.0f) return c;
	// 断面：上头一拃黑土，草根多；黄泥；石子；青灰的胶泥，挂得住水。石子和胶泥中间常年往外渗水，一道黑的湿印子往下淌
	float q = ply_of(p), black = black_of(p), loam = 1.0f - MUD_BLACK(p), grit = gravel(p) * loam, blue = step01(0.350f, 0.390f, q) * loam;
	float g = 1.0f + 0.22f * gn(p * 21.0f, 771) + 0.32f * fbm(p * V(5.0f, 9.0f, 5.0f), 3, 772) + 0.7f * edge;
	float seep = step01(0.345f, 0.375f, q) * step01(0.375f + 0.26f * sat(0.5f + 1.1f * gn(V(p.x * 6.0f, 0.5f, p.z * 6.0f), 786)), 0.370f, q) * loam;
	v3 a = V(1.09f, 1.0f, 0.82f) * (0.150f * g * (1.0f + 0.35f * gn(V(p.x * 3.1f, p.y * 6.0f, p.z * 3.1f), 794)));
	a = mix(a, V(1.05f, 1.0f, 0.90f) * (0.052f * (1.0f + 0.5f * gn(p * 30.0f, 773) + 0.9f * edge)), black);
	const float stone = step01(-0.15f, 0.15f, chips(p * V(1.0f, 1.35f, 1.0f), 0.036f, 781));
	a = mix(a, mix(V(0.085f, 0.078f, 0.066f), V(0.30f, 0.30f, 0.29f) * (0.75f + 0.5f * gn(p * 13.0f, 787)), stone), grit);
	a = mix(a, V(0.96f, 1.0f, 1.02f) * (0.135f * g), blue);
	a = a * mix(1.0f, 0.42f, seep);
	Paint s = {a * mix(1.0f, 0.40f, cave), mix(mix(0.90f, 0.70f, blue), 0.45f, seep), std::fmax(mix(0.40f, 0.70f, blue), 0.95f * seep)};
	c.alb = mix(c.alb, s.alb, 0.88f * m); c.rough = mix(c.rough, s.rough, m); c.damp = mix(c.damp, s.damp, m);
	// 路面：踩实的地方发亮，辙里更黑更滑；一片湿一片半干
	float top = on_road(p) * step01(0.45f, 0.80f, n.y);
	if (top > 0.0f) {
		float e, r = sat(rut(p.x, p.z, &e) * (1.0f / 0.075f)), worn = std::fmax(r, 0.8f * foot_worn(p)), film = step01(-0.20f, 0.30f, gn(V(p.x * 1.9f, 0, p.z * 2.6f), 773) + 0.4f * gn(V(p.x * 8.0f, 0, p.z * 8.0f), 774) + 0.35f * r);
		float t = 0.128f * (1.0f + 0.35f * fbm(p * 5.0f, 3, 775) + 0.25f * gn(p * 48.0f, 776) + 0.8f * edge) * mix(1.0f, 0.78f, film) * mix(1.0f, 0.5f, cave);
		float peb = step01(-0.05f, 0.12f, chips(p, 0.030f, 764)) * step01(0.05f, 0.35f, gn(p * 3.0f, 765));
		Paint w = {mix(V(1.10f, 1.0f, 0.86f) * t, V(0.25f, 0.25f, 0.24f) * (1.0f + 0.5f * gn(p * 17.0f, 788)), 0.75f * peb), mix(0.80f, mix(0.52f, 0.38f, worn), film), 0.35f + 0.60f * film};
		c.alb = mix(c.alb, w.alb, top * m); c.rough = mix(c.rough, w.rough, top * m); c.damp = mix(c.damp, w.damp, top * m);
	}
	// 水从缺口淌下去的那一道：黑的、滑的
	float run = step01(0.5f, 1.6f, flow) * step01(0.95f, 0.6f, n.y);
	c.alb = c.alb * mix(1.0f, 0.60f, run * m); c.rough = mix(c.rough, 0.42f, run * m); c.damp = std::fmax(c.damp, 0.9f * run * m);
	return c;
}
#define SOIL_COAT(p, n, c) c = mud_coat(p, n, flow, cave, edge, c)
