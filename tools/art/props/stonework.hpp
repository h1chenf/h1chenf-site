// 路、石阶、石桥共用的细处和颜色（way.hpp 或者桥自己的大形在前，body 写好以后再包进来）。
// 一层一层来：石头本来的颜色、凿痕和磕碰、手脚磨亮的地方、水走过的黑痕、溅上来的泥、缝里和背阴处的苔、面上汪着的水。
// 用它的 .cpp 先写好：
//   hit nearest(v3 p)          离谁最近（way.hpp 里有现成的）
//   float walk(v3 p)           离走的那一面多高：0 就在面上，负的在底下
//   float level(v3 p)          这儿汪着的水面多高，没有就 -9
//   INK[] LOW FOOT(p)          见 limestone.hpp
//   float foot_worn(v3 p)      脚磨得多厉害，0 到 1
#pragma once
static thread_local hit AT;                                           // 眼下这一点是谁的
static float bed(v3 p) {
	if (AT.kind == 3) { const laid& q = LAID[AT.id]; v3 e = to_block(p, BLOCK[AT.id], q); return e.y + 0.18f * e.x * (rnd1(BLOCK[AT.id].seed, 71) - 0.5f) + BLOCK[AT.id].seed * 0.37f + 0.010f * gn(p * 3.0f, 72); }
	return p.y + 0.35f + 0.010f * gn(p * 3.0f, 71);
}
static float fresh(v3 p) { return FRESH(p); }
static const crack CRACK[] = {{V(1, 0, 0), 99.0f, 0.0f, 0.0f, 1}};
static const seam SEAM[] = {{0.270f, 0.014f, 0.015f, 171}};
static float crown(v3 p) { return AT.kind == 3 ? 0.42f * step01(0.12f, 0.0f, BLOCK[AT.id].half.y - AT.e.y) * step01(0.2f, 0.5f, gn(p * 1.7f, 73) + 0.35f) : 0.0f; }
static float sore(v3 p) { return step01(-0.04f, -0.14f, walk(p)); }
static const float FILM = 0.8f;
static const float PITS = 0.55f;
#define OWN_SKIN
#include "limestone.hpp"

static inline v3 local_dir(v3 n) { if (AT.kind != 3) return n; const laid& q = LAID[AT.id]; return V(dot(n, q.X), dot(n, q.Y), dot(n, q.Z)); }

// 面上汪着的水：水面平的，雨点打出一点点皱。返回比水面高多少，没水的地方很高
static float pond(v3 p) {
	float y = level(p);
	if (y < -8.0f || p.y < y - 0.035f || p.y > y + 0.07f) return 9.0f;
	if (body(V(p.x, y - 0.034f, p.z)) > 0.0f) return 9.0f;                          // 底下得有东西托着
	return p.y - y - 0.0007f * gn(p * 21.0f, 341) - 0.0003f * gn(p * 55.0f, 342);
}
static float dry_skin(v3 p) {
	float d = body(p);
	if (d > 0.04f || d < -0.04f) return d;
	AT = nearest(p);
	const float up = walk(p);
	if (AT.kind >= 10) return extra_skin(p, d, AT.kind);
	if (AT.kind != 2) {
		float r = rock_skin(p);
		v3 n = G.up(p, 0.010f);
		float top = step01(0.55f, 0.85f, n.y) * step01(-0.05f, -0.015f, up), worn = foot_worn(p) * top;
		if (AT.kind == 3) r += chisel(AT.e, BLOCK[AT.id], local_dir(n), std::fmax(worn, 0.35f * step01(0.3f, 0.0f, n.z)));
		// 面上让脚磨平了：细坑浅，只剩一点点起伏
		if (top > 0.0f) r = mix(r, d + 0.0011f * fbm(p * 30.0f, 3, 301) + 0.0016f * gn(V(p.x * 9.0f + p.z * 60.0f, 0, p.z * 8.0f), 303) * step01(-0.1f, 0.3f, gn(p * 2.0f, 305)), top * mix(0.35f, 0.92f, worn));
		return r;
	}
	// 土：一团一团，嵌着砂粒，还有些核桃大的碎石头露出半个
	cell c = worley(p * 34.0f, 311), g = worley(p * 95.0f, 313), b = worley(p * V(17.0f, 21.0f, 17.0f), 317);
	d -= 0.0100f * step01(0.40f, 0.20f, b.f1 + 0.10f * gn(p * 60.0f, 318)) * (rnd(b.id) < 0.30f ? 1.0f : 0.0f);
	return d - 0.0075f * fbm(p * 17.0f, 3, 315, 0.55f) - 0.0045f * step01(0.6f, 0.1f, c.f1) - 0.0030f * step01(0.45f, 0.1f, g.f1) * (rnd(g.id) < 0.5f ? 1.0f : 0.0f) * step01(0.0f, 0.3f, gn(p * 4.0f, 329));
}
static float skin(v3 p) {
	float d = dry_skin(p);
	if (d < 0.05f) d = std::fmin(d, std::fmax(pond(p), -0.004f));
	return d;
}
static float filled(v3 p) { float d = body(p); return d < 0.05f ? std::fmin(d, std::fmax(pond(p), -0.004f)) : d; }          // 网格照这个建：水把缝填平了

static Paint blend(Paint a, Paint b, float t) { return {mix(a.alb, b.alb, t), mix(a.rough, b.rough, t), mix(a.damp, b.damp, t)}; }
static Paint soil(v3 p, float cave, float edge, float low) {
	Paint c;
	float t = 0.098f * (1.0f + 0.40f * fbm(p * 4.0f, 3, 321) + 0.22f * gn(p * 46.0f, 323)) * (1.0f + 0.7f * edge) * mix(1.0f, 0.55f, cave) * mix(1.0f, 0.62f, low);
	c.alb = V(1.12f, 1.0f, 0.84f) * t; c.rough = 0.92f; c.damp = 0.55f + 0.35f * low;
	cell g = worley(p * 95.0f, 313), b = worley(p * V(17.0f, 21.0f, 17.0f), 317);
	float peb = step01(0.02f, -0.004f, pebbles(p));
	c.alb = mix(c.alb, V(0.150f, 0.147f, 0.140f) * (0.65f + 0.6f * rnd(mixh(b.id + 3))) * mix(1.0f, 0.5f, cave) * mix(1.0f, 0.62f, low), std::fmax(step01(0.40f, 0.27f, b.f1 + 0.10f * gn(p * 60.0f, 318)) * (rnd(b.id) < 0.30f ? 1.0f : 0.0f), 0.9f * peb));
	c.alb = mix(c.alb, V(0.26f, 0.26f, 0.25f), 0.6f * step01(0.0f, 0.3f, gn(p * 4.0f, 329)) * step01(0.40f, 0.20f, g.f1) * (rnd(g.id) < 0.5f ? 1.0f : 0.0f) * (rnd(mixh(g.id)) < 0.5f ? 1.0f : 0.0f));
	return c;
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	AT = nearest(p);
	const float up = walk(p), low = step01(-0.42f, -0.62f, up);
	Paint c;
	float moss = step01(0.05f, 0.35f, gn(p * 3.6f, 331) + 0.25f * gn(p * 15.0f, 333) + 0.35f * cave) * step01(0.15f, 0.65f, n.y) * step01(-0.02f, -0.05f, up);
	if (AT.kind >= 10) { c = extra_paint(p, n, flow, cave, edge, AT.kind); moss *= 0.35f; }
	else if (AT.kind == 2) c = soil(p, cave, edge, low);
	else {
		c = rock_paint(p, n, flow, ao, cave, edge);
		const bool mine = AT.kind == 3;
		float tone = mine ? BLOCK[AT.id].tone * (0.88f + 0.24f * rnd1(BLOCK[AT.id].seed, 81)) : (AT.kind == 1 ? 0.40f : 1.0f);
		float top = step01(0.45f, 0.85f, n.y) * step01(-0.05f, -0.012f, up), worn = foot_worn(p) * top;
		// 走的那一面让脚和雨磨得发黑；断口、朝镜头的面还是石头本来的颜色，越往下越暗
		float grey = 0.125f * (1.0f + 0.9f * fbm(V(p.x * 2.3f, 0, p.z * 5.0f), 3, 351) + 0.5f * step01(0.1f, 0.4f, gn(V(p.x * 7.0f, 0, p.z * 13.0f), 353)));
		c.alb = c.alb * mix(tone * 0.88f * mix(1.0f, 0.62f, low), grey, top);
		c.rough = mix(c.rough, mix(0.95f, 0.62f, worn), top); c.damp = mix(c.damp, 0.12f, top);
		// 挨着土的地方糊着泥，石头缝里黑
		float dirt = step01(0.050f, 0.006f, earth(p)) * step01(-0.012f, -0.05f, up);
		c.alb = mix(c.alb, V(0.085f, 0.076f, 0.064f) * mix(1.0f, 0.5f, cave), 0.70f * dirt); c.damp = mix(c.damp, 0.7f, dirt * 0.6f);
	}
	c.alb = mix(c.alb, V(0.080f, 0.102f, 0.050f) * (1.0f + 0.8f * gn(p * 75.0f, 335) + 0.5f * edge) * mix(1.0f, 0.35f, cave), 0.85f * moss);
	c.rough = mix(c.rough, 0.96f, 0.85f * moss);
	float h = pond(p);
	if (h < 0.05f && n.y > 0.8f) {
		// 水边一圈湿的，发黑；水面映着天，贴着看是亮的：这道亮画在颜色图里，哪间房的光都认得出是水。雨点打皱的地方断开
		c.alb = c.alb * mix(1.0f, 0.55f, step01(0.018f, 0.0f, h)); c.damp = std::fmax(c.damp, 0.6f * step01(0.012f, 0.0f, h));
		float calm = step01(-0.30f, 0.30f, gn(V(p.x * 0.8f, 0, p.z * 3.0f) * 3.1f, 361) + 0.55f * gn(V(p.x, 0, p.z * 5.0f) * 8.0f, 362));
		float deep = step01(0.001f, 0.009f, body(p));
		c = blend(c, {V(0.30f, 0.305f, 0.31f) * mix(0.16f, 1.0f, calm) * mix(0.55f, 1.0f, deep), 0.32f, 0.35f}, step01(0.0016f, 0.0002f, h));
	}
	return c;
}
#include "kernels.hpp"
