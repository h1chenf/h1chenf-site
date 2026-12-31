// 路、石阶、石桥共用的细处和颜色（way.hpp 或者桥自己的大形在前，body 写好以后再包进来）。
// 一层一层来：石头本来的颜色、凿痕和磕碰、手脚磨亮的地方、水走过的黑痕、溅上来的泥、缝里和背阴处的苔、面上汪着的水（water.hpp 算出来的）。
// 用它的 .cpp 先写好：
//   hit nearest(v3 p)          离谁最近（way.hpp 里有现成的）
//   float walk(v3 p)           离走的那一面多高：0 就在面上，负的在底下
//   INK[] LOW FOOT(p)          见 limestone.hpp
//   float foot_worn(v3 p)      脚磨得多厉害，0 到 1
#pragma once
#include "water.hpp"
#ifndef ROCK_BED
#define ROCK_BED(p) (p).y                                             // 整块山石的岩层往哪边斜
#define ROCK_LIP(p) 9.0f                                              // 离上沿往下多远：上沿挂着黑水痕
#endif
#ifndef STREAK_BEND
#define STREAK_BEND(p) 0.0f                                           // 整块山石上挂下来的黑水痕往旁边歪多少米：写 0 是笔直的
#endif
#ifndef LAST_COAT
#define LAST_COAT(p, n, c)                                            // 最后再罩一层什么（水线上的一圈黑、绿苔）
#endif
#ifndef SOIL_SKIN
#define SOIL_SKIN(p, d)                                               // 土面上再动点什么（泥路：车辙里是滑的、脚印）
#endif
#ifndef SOIL_COAT
#define SOIL_COAT(p, n, c)                                            // 土上再罩一层什么颜色（泥路：一层一层的土、水淌过的地方）
#endif
#ifndef SOIL_STONES
#define SOIL_STONES 1.0f                                              // 土里要不要圆鼓鼓的小石子（土面大的地方别要，看着像水泡）
#endif
#ifndef ROCK_MARK
#define ROCK_MARK(p, n) 0.0f                                          // 整块山石上人凿出来的印子（采石场的斜錾道），往里凹多少米
#endif
#ifndef LODE
#define LODE(p) 0.0f                                                  // 石头里的白筋：1 就在筋上
#endif
static thread_local hit AT;                                           // 眼下这一点是谁的
static float bed_raw(v3 p) {
	if (AT.kind == 3) { const laid& q = LAID[AT.id]; v3 e = to_block(p, BLOCK[AT.id], q); return e.y + 0.18f * e.x * (rnd1(BLOCK[AT.id].seed, 71) - 0.5f) + BLOCK[AT.id].seed * 0.37f + 0.010f * gn(p * 3.0f, 72); }
	if (AT.kind == 4) return ROCK_BED(p);
	return p.y + 0.35f + 0.010f * gn(p * 3.0f, 71);
}
// 同一点上岩层、离走的面多高、新不新要问好几回，大块山石算一回很贵：记住上一回的，点没动就不重算
template <float (*F)(v3)> static inline float once(v3 p) {
	static thread_local v3 at = {9e9f, 9e9f, 9e9f}; static thread_local float v; static thread_local int kind = -1, id = -1;
	if (p.x == at.x && p.y == at.y && p.z == at.z && AT.kind == kind && AT.id == id) return v;
	v = F(p); at = p; kind = AT.kind; id = AT.id; return v;
}
static float bed(v3 p) { return once<bed_raw>(p); }
static float fresh_raw(v3 p) { return FRESH(p); }
static float fresh(v3 p) { return once<fresh_raw>(p); }
static float over_walk(v3 p) { return once<walk>(p); }
static const crack CRACK[] = {{V(1, 0, 0), 99.0f, 0.0f, 0.0f, 1}};
static const seam SEAM[] = {{0.270f, 0.014f, 0.015f, 171}};
// 石头上沿常年滴水，长着一溜黑：长的长、短的短，一缕一缕往下挂
static float crown(v3 p) {
	if (AT.kind == 4) {
		const float X = p.x + STREAK_BEND(p), Z = p.z + STREAK_BEND(V(p.z, p.y, p.x)), run = 0.012f + 0.42f * std::pow(sat(0.5f + 0.95f * gn(V(X * 4.6f, 0.4f, Z * 2.0f), 75) + 0.45f * gn(V(X * 19.0f, 0.4f, Z * 9.0f), 76)), 3.4f), down = ROCK_LIP(p);
		return 0.62f * step01(run, run * 0.35f, down) * step01(-0.010f, 0.006f, down);
	}
	if (AT.kind != 3) return 0.0f;
	const block& b = BLOCK[AT.id];
	float s = AT.e.x * 1.0f + AT.e.z * 1.0f + b.seed * 2.3f, down = b.half.y - AT.e.y;
	float run = 0.006f + 0.105f * std::pow(sat(0.5f + 0.95f * gn(V(s * 6.5f, 0.4f, b.seed * 0.7f), 73) + 0.45f * gn(V(s * 24.0f, 0.4f, b.seed * 0.7f), 74)), 3.0f);
	return 0.62f * step01(run, run * 0.45f, down) * step01(-0.012f, 0.004f, down);
}
static float sore(v3 p) { return step01(-0.04f, -0.14f, over_walk(p)); }
static const float FILM = 0.8f;
#ifndef ROUGH_PITS
#define ROUGH_PITS 0.50f                                                    // 毛石上的蚀坑多少；一大面石壁要写小些，不然像海绵
#endif
static inline float pits_now() { return AT.kind == 3 && BLOCK[AT.id].rough < 0.6f ? 0.20f : ROUGH_PITS; }         // 剁过的面坑少，毛石多些
#define PITS pits_now()
#define OWN_SKIN
#include "limestone.hpp"

static inline v3 local_dir(v3 n) { if (AT.kind != 3) return n; const laid& q = LAID[AT.id]; return V(dot(n, q.X), dot(n, q.Y), dot(n, q.Z)); }
static inline float top_of(v3 p, v3 n, float up) { return step01(0.55f, 0.85f, n.y) * step01(-0.055f, -0.020f, up); }          // 是不是人踩的那一面
// 踏面：錾子一下一下啄出来的麻点；脚走得多的地方磨平了
static inline float pecks(v3 p, cell* got = nullptr) {
	cell k = worley(p * V(64.0f, 24.0f, 64.0f) + V(gn(p * 21.0f, 375), 0, gn(p * 21.0f, 376)) * 0.35f, 371);
	if (got) *got = k;
	return step01(0.58f, 0.12f, k.f1) * (0.35f + 0.9f * rnd(k.id));
}
static float dry_skin(v3 p) {
	float d = body(p);
	if (d > 0.04f || d < -0.04f) return d;
	AT = nearest(p);
	const float up = over_walk(p);
	if (AT.kind >= 10) return extra_skin(p, d, AT.kind);
	if (AT.kind != 2) {
		float r = rock_skin(p);
		v3 n = G.up(p, 0.010f);
		float top = top_of(p, n, up), worn = foot_worn(p) * top;
		if (AT.kind == 3) {
			const block& b = BLOCK[AT.id];
			r += chisel(AT.e, b, local_dir(n), std::fmax(worn, 0.35f * step01(0.3f, 0.0f, n.z)));
			if (b.split) { const v3 o = V(b.seed * 3.17f, b.seed * 1.31f, b.seed * 5.71f); r += 0.020f * bell(split_at(AT.e, b, LAID[AT.id], o), 0.0036f); }
		}
		if (AT.kind == 4) r += ROCK_MARK(p, n);
		if (top > 0.0f) {
			float t = d + 0.0024f * pecks(p) * (1.0f - 0.80f * worn) * step01(-0.45f, 0.05f, gn(p * 2.6f, 373)) + 0.0018f * fbm(p * 24.0f, 3, 301) + 0.0008f * fbm(p * 95.0f, 2, 303);
			r = mix(r, t, top * 0.92f);
		}
		return r;
	}
	// 土：一团一团，嵌着砂粒，还有些核桃大的碎石头露出半个
	cell g = worley(p * 95.0f, 313), b = worley(p * V(17.0f, 21.0f, 17.0f), 317);
	d -= 0.0100f * SOIL_STONES * step01(0.40f, 0.24f, b.f1 + 0.16f * chips(p, 0.030f, 318)) * (rnd(b.id) < 0.22f ? 1.0f : 0.0f);
	d -= 0.0085f * fbm(p * 15.0f, 4, 315, 0.60f) + 0.0060f * std::fmax(-chips(p, 0.034f, 311), 0.0f) * step01(-0.3f, 0.2f, gn(p * 6.0f, 312));
	d -= 0.0026f * step01(0.45f, 0.1f, g.f1) * (rnd(g.id) < 0.4f ? 1.0f : 0.0f) * step01(0.0f, 0.3f, gn(p * 4.0f, 329));
	SOIL_SKIN(p, d);
	return d;
}
// 平平的泥滩，大形跟水面只差几毫米，细处的疙瘩东冒一个西冒一个，贴图上就是一圈圈小白点。这种地方水边照大形走，疙瘩收掉；陡一点的岸还是毛的
static float land_skin(v3 p) {
	const float d = dry_skin(p), w = d < 0.05f ? pond(p) : 9.0f;
	if (std::fabs(w) > 0.012f) return d;
	const float g = body(p), b = std::fabs(g - w);
	if (b > 0.014f) return d;
	const v3 u = G.up(p, 0.020f);
	return mix(d, mix(g, d, 0.08f), step01(0.014f, 0.006f, b) * step01(0.34f, 0.16f, std::sqrt(std::fmax(1.0f - u.y * u.y, 0.0f))));
}
static float skin(v3 p) {
	float d = land_skin(p);
	return d < POND_THICK ? std::fmin(d, pond(p)) : d;
}
static float filled(v3 p) { float d = body(p); return d < POND_THICK ? std::fmin(d, pond(p)) : d; }          // 网格照这个建：水把洼填平了

static Paint blend(Paint a, Paint b, float t) { return {mix(a.alb, b.alb, t), mix(a.rough, b.rough, t), mix(a.damp, b.damp, t)}; }
// 正冲着光的小斜面又湿又滑，会亮过 8 格（8 格往上只给火）：越冲着光越糙、越干，浅石头再压暗一点。平的踏面不动，只管往右下歪的那些
static inline void tame(v3 n, Paint& c) {
	const float f = step01(0.84f, 0.97f, dot(n, V(0.557f, 0.746f, 0.368f)));
	c.rough = mix(c.rough, std::fmax(c.rough, 0.80f), f); c.damp *= mix(1.0f, 0.25f, f); c.alb = c.alb * mix(1.0f, 0.80f, f * step01(0.10f, 0.28f, c.alb.y));
}
static Paint soil(v3 p, float cave, float edge, float low) {
	Paint c;
	float t = 0.098f * (1.0f + 0.40f * fbm(p * 4.0f, 3, 321) + 0.22f * gn(p * 46.0f, 323)) * (1.0f + 0.7f * edge) * mix(1.0f, 0.55f, cave) * mix(1.0f, 0.62f, low);
	c.alb = V(1.12f, 1.0f, 0.84f) * t; c.rough = 0.92f; c.damp = 0.55f + 0.35f * low;
	cell g = worley(p * 95.0f, 313), b = worley(p * V(17.0f, 21.0f, 17.0f), 317);
	float peb = step01(0.02f, -0.004f, pebbles(p));
	c.alb = mix(c.alb, V(0.150f, 0.147f, 0.140f) * (0.65f + 0.6f * rnd(mixh(b.id + 3))) * mix(1.0f, 0.5f, cave) * mix(1.0f, 0.62f, low), std::fmax(SOIL_STONES * step01(0.40f, 0.27f, b.f1 + 0.10f * gn(p * 60.0f, 318)) * (rnd(b.id) < 0.30f ? 1.0f : 0.0f), 0.9f * peb));
	c.alb = mix(c.alb, V(0.26f, 0.26f, 0.25f), 0.6f * step01(0.0f, 0.3f, gn(p * 4.0f, 329)) * step01(0.40f, 0.20f, g.f1) * (rnd(g.id) < 0.5f ? 1.0f : 0.0f) * (rnd(mixh(g.id)) < 0.5f ? 1.0f : 0.0f));
	return c;
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	AT = nearest(p);
	const float up = over_walk(p), low = step01(-0.42f, -0.62f, up);
	Paint c;
	float moss = step01(0.05f, 0.35f, gn(p * 3.6f, 331) + 0.25f * gn(p * 15.0f, 333) + 0.35f * cave) * step01(0.15f, 0.65f, n.y) * step01(-0.02f, -0.05f, up);
	if (AT.kind >= 10) { c = extra_paint(p, n, flow, cave, edge, AT.kind); moss *= 0.35f; }
	else if (AT.kind == 2) { c = soil(p, cave, edge, low); SOIL_COAT(p, n, c); }
	else {
		c = rock_paint(p, n, flow, ao, cave, edge);
		const bool mine = AT.kind == 3;
		float tone = mine ? BLOCK[AT.id].tone * (0.88f + 0.24f * rnd1(BLOCK[AT.id].seed, 81)) : (AT.kind == 1 ? 0.40f : 1.0f);
		v3 m = G.up(p, 0.010f);
		float top = top_of(p, m, up), worn = foot_worn(p) * top;
		if (mine) {                                                                  // 凿痕的沟里、岩层凹进去的地方存着黑泥
			float groove = chisel(AT.e, BLOCK[AT.id], local_dir(m), std::fmax(worn, 0.35f * step01(0.3f, 0.0f, n.z))) * (1.0f / 0.0034f);
			c.alb = c.alb * mix(1.0f, 0.66f, sat(groove) * (1.0f - top));
			if (BLOCK[AT.id].ply) c.alb = c.alb * mix(1.10f, 0.70f, layers(AT.e, BLOCK[AT.id], V(BLOCK[AT.id].seed * 3.17f, BLOCK[AT.id].seed * 1.31f, BLOCK[AT.id].seed * 5.71f)) * (1.0f - top));
		}
		if (AT.kind == 4) c.alb = c.alb * mix(1.0f, 0.62f, sat(ROCK_MARK(p, m) * (1.0f / 0.0040f)) * (1.0f - top));
		// 走的那一面让脚和雨磨得发黑，麻点里更黑；断口、朝镜头的面还是石头本来的颜色，越往下越暗
		cell k; float peck = pecks(p, &k);
		float grey = 0.135f * (1.0f + 0.8f * fbm(V(p.x * 2.3f, 0, p.z * 2.9f), 3, 351) + 0.35f * fbm(p * 21.0f, 3, 353) + 0.35f * edge) * (1.0f - 0.45f * peck * (1.0f - 0.7f * worn)) * mix(1.0f, 0.5f, cave);
		c.alb = c.alb * mix(tone * 0.88f * mix(1.0f, 0.62f, low), 0.0f, top) + V(grey, grey, grey) * top;
		float film = step01(-0.15f, 0.35f, gn(V(p.x * 2.7f, 0, p.z * 2.2f), 355) + 0.35f * gn(V(p.x * 9.0f, 0, p.z * 8.0f), 356));       // 薄薄一层水，一片有一片没有
		c.rough = mix(c.rough, mix(0.80f, 0.50f, std::fmax(0.8f * worn, 0.6f * film)), top); c.damp = mix(c.damp, 0.30f + 0.60f * film, top);
		// 挨着土的地方糊着泥，石头缝里黑
		float dirt = step01(0.050f, 0.006f, earth(p)) * step01(-0.012f, -0.05f, up);
		c.alb = mix(c.alb, V(0.085f, 0.076f, 0.064f) * mix(1.0f, 0.5f, cave), 0.70f * dirt); c.damp = mix(c.damp, 0.7f, dirt * 0.6f);
	}
	c.alb = mix(c.alb, V(0.080f, 0.102f, 0.050f) * (1.0f + 0.8f * gn(p * 75.0f, 335) + 0.5f * edge) * mix(1.0f, 0.35f, cave), 0.85f * moss);
	c.rough = mix(c.rough, 0.96f, 0.85f * moss);
	LAST_COAT(p, n, c);
#ifdef TAME                                                                      // 新做的石阶都写上；早先过了的几件照旧，重烘出来跟原来一样
	tame(n, c);
#endif
	float h = pond(p);
	if (h < 0.05f) {                                                                 // 水边一圈湿的，发黑；水本身又黑又滑，亮不亮看天
		float rim = step01(0.016f, 0.0f, h);
		c.alb = c.alb * mix(1.0f, 0.55f, rim); c.damp = std::fmax(c.damp, 0.85f * rim);
		// 在不在水底下：看这一点离泥有多远、比水面高多少，差多少换成横着离水边几毫米。平平的泥滩上高低只差一两毫米，光看高低，半湿不干的一条能有几厘米宽，不糙不滑的正好把光晃进镜头
		const v3 u = G.up(p, 0.020f); const float keep = 1.0f - 0.55f * step01(0.36f, 0.48f, gn(p * 5.0f, 357)), dry = land_skin(p), tilt = std::fmax(std::sqrt(std::fmax(1.0f - u.y * u.y, 0.0f)), 0.03f);      // keep：留几小截亮的，别的糊住
		const float under = step01(-0.0015f, 0.0015f, (dry - h) / tilt); LEANING *= 1.0f - under;
		WATERY = step01(0.0050f, 0.0010f, h) * keep;
		// 水边那道白边：从又滑又平的水翻到又糙又歪的岸，贴图上当中隔着的一两个像素两头都沾一点，照见整片天，就亮成一道像描出来的线。
		// 别在水面上拿糙的去垫（平放着的一圈糙的，自己又接着光，亮成一条裙边）；让水和岸两头挨着的那两三厘米都不照天，本来岸影子也压在那儿，是黑的
		DIMMED = std::fmax(DIMMED, mix(0.90f * keep * step01(0.030f, 0.014f, h / tilt), 0.92f * keep * step01(0.055f, 0.020f, std::fmax(dry, 0.0f) / tilt), under));
		c = blend(c, {V(0.030f, 0.031f, 0.032f), 0.13f, 1.0f}, under);
		LEANING = mix(LEANING, 0.80f, 0.9f * WATERY * (1.0f - under) * step01(0.80f, 0.95f, n.y));
	}
	return c;
}
#include "kernels.hpp"
