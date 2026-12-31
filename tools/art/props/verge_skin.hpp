// 路前头的地：细处和颜色。包在 LAND、STONES、extra 都写好以后（见 verge.hpp）。
// 地皮四样：带草根的黑土、碎石子、水淤出来的细泥、别的都是踩烂的泥。哪儿是哪样照高低图和雨水走过的道来，每件再用 TILT 往一边偏。
#pragma once
// 一装进来就把石头摆好（线、表都在前头写好了，次序不能乱）
static std::vector<block> make_stones() { std::vector<block> q; STONES(q); return q; }
static const std::vector<block> STONE_LIST = make_stones();
static const block* const BLOCK = STONE_LIST.data();
static const int NB = (int)STONE_LIST.size();
static const bool AWAKE = (lay(BLOCK, NB, BOX), true);
struct hit { float d; int kind, id; v3 e; float over; };
static hit nearest(v3 p) {
	int w; v3 e = p; hit h{0.30f, 2, -1, p, 9};
	const float b = blocks(BLOCK, p, &w, &e); h = {b, w >= 0 ? 3 : 2, w, w >= 0 ? e : p, 9};
	int k = 10; const float x = extra(p, &k); if (x < h.d) h = {x, k, -1, p, 9};
	const float g = land(p); if (g < h.d - 0.003f || h.kind == 2) h = {g, 2, -1, p, 9};
	return h;
}
#ifndef KNOCKS
#define KNOCKS (60 + 7 * NB)                                           // 石头上一共磕掉多少片；一小块地方堆着上百块碎石的自己写少些，不然全磕化了
#endif
static float base(v3 p) {
	float g = land(p);
	if (g < 0.10f && g > -0.12f) g += (0.011f * gn(p * 8.0f, 2011) + 0.006f * gn(p * 19.0f, 2012)) * (1.0f - 0.75f * std::fmax(sat(map_().at(map_().silt, p.x, p.z) / 0.012f), TILT(p.x, p.z).bar));
	float d = smin(g, blocks(BLOCK, p, nullptr, nullptr), 0.026f);                    // 石头脚下淤起来一点土
	int k; return std::fmin(d, extra(p, &k));
}
#ifdef FORM_SEA                                                        // 只看大形的时候把房间的水面也画上（brink.hpp），看得出哪截露在外头
static float flooded(v3 p) { return std::fmin(base(p), p.y - FORM_SEA); }
#else
#define flooded base
#endif
extern "C" void prepare() {
	if (form_only(flooded)) return;
	fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, 2.2f);
	auto stony = [](v3 p, v3 n) { int w; const float b = blocks(BLOCK, p, &w, nullptr); return w >= 0 && b < 0.012f && n.y > -0.3f ? loose(p.x) : 0.0f; };
	knock(G, KNOCKS, 0.012f, 0.060f, 2020 + VAR, stony);
	soften(G, 1, 0.35f, [](v3) { return 1.0f; });
	knock(G, KNOCKS * 5 / 7, 0.010f, 0.040f, 2040 + VAR, [&](v3 p, v3 n) { return 0.6f * stony(p, n); }, true);
	keep_big(G, 0, 0);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色 ====
static float body(v3 p) { return G.at(p); }
static inline float earth(v3 p) { return land(p); }
static inline float pebbles(v3) { return 9.0f; }
static float walk(v3 p);
#ifndef FEET
#define FEET(p) 0.5f                                                  // 旧石板的面让脚磨得多厉害
#endif
static float foot_worn(v3 p) { (void)p; return FEET(p); }
static float FRESH(v3 p) { return 0.40f * SCAR.at(p); }
#define FOOT(p) ((p).y - set_on((p).x, (p).z))                         // 离地皮多高
static const float LOW = 0.045f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define SOIL_STONES 0.0f
#ifndef POND_MOST
#define POND_MOST 0.30f
#endif
#define POND_THICK 0.40f
#define POND_SHORE 0.0001f
#define POND_SPILL 1000000
#define POND_OWN(x, z) WATER(x, z)
#define POND_ENDS(x) ((x) < 0.03f || (x) > VERGE_LEN - 0.03f)
#include "water.hpp"

// 这一点的地皮是哪样，四个数加起来是 1
struct skinned { float sod, grit, silt, mud, wet, bar, lap; };        // bar 泥埂有几成，lap 离水面近不近（0 = 就在水边上，让水抹平了）
static skinned what(v3 p) {
	const plain& M = map_(); const float x = p.x, z = p.z, w = loose(x);
	const float low = w * M.at(M.low, x, z), run = w * M.at(M.run, x, z), silt = w * M.at(M.silt, x, z); mixes t = TILT(x, z); t.sod *= w; t.grit *= w; t.litter *= w; t.bar *= w;      // 两头都归成一个样，哪块挨哪块都接得上
	const float n = 0.55f * gn(V(x * 1.1f, 0.5f, z * 0.8f), 2101) + 0.30f * gn(V(x * 3.7f, 0.5f, z * 3.0f), 2102) + 0.16f * gn(V(x * 12.0f, 0.5f, z * 12.0f), 2103), m = 0.6f * gn(V(x * 1.7f, 1.5f, z * 1.3f), 2104) + 0.30f * gn(V(x * 6.0f, 1.5f, z * 6.0f), 2105) + 0.14f * gn(V(x * 17.0f, 1.5f, z * 17.0f), 2106);
	skinned q;
	q.bar = t.bar; q.silt = std::fmax(step01(0.0015f, 0.0080f, silt + 0.0020f * n) * step01(-0.010f, 0.012f, low), t.bar);
	q.sod = step01(0.02f, 0.26f, n - low * 9.0f + t.sod - 1.2f * run + 0.10f) * (1.0f - q.silt);
	q.grit = step01(0.10f, 0.38f, m + 0.9f * run * step01(0.02f, -0.01f, low) + t.grit - 0.10f) * (1.0f - q.silt) * (1.0f - q.sod);
	q.mud = std::fmax(1.0f - q.silt - q.sod - q.grit, 0.0f);
	const float pool = water_at(x, z), up = pool > -8.0f ? 0.0f : 1.0f; q.lap = pool > -8.0f ? step01(0.003f, 0.030f, std::fabs(p.y - pool)) : 1.0f;                                                                          // 挨着水的一圈更湿
	q.wet = sat(0.30f + 9.0f * low + 0.45f * run + 0.35f * q.silt + 0.22f * n + 0.35f * (1.0f - up)) * mix(1.0f, 0.62f, q.sod) * mix(0.80f, 1.0f, w);
	return q;
}
// 落叶、细枝：落下来的，贴着地；水退下去的地方留一溜。返回比地皮高多少（没有就是 0），id 是哪一片
static float fallen(v3 p, uint32_t* id, float* rib) {
	float got = 0.0f; *id = 0; *rib = 0.0f;
	const float all = loose(p.x); const mixes t = TILT(p.x, p.z); const plain& M = map_();
	const float dense = sat(0.10f + all * t.litter + 5.0f * all * std::fmax(M.at(M.low, p.x, p.z), 0.0f) + 0.30f * gn(V(p.x * 1.3f, 2.5f, p.z * 1.0f), 2111));
	if (dense <= 0.0f) return 0.0f;
	for (int kind = 0; kind < 2; kind++) {
		const float W = kind ? 0.17f : 0.085f; const int cx = (int)std::floor(p.x / W), cz = (int)std::floor(p.z / W);
		for (int b = -1; b <= 1; b++) for (int a = -1; a <= 1; a++) {
			const uint32_t h = hsh(cx + a, kind, cz + b, 2112);
			if (rnd(h) > dense * (kind ? 0.42f : 0.62f)) continue;
			const float ox = p.x - (cx + a + rnd(mixh(h + 1))) * W, oz = p.z - (cz + b + rnd(mixh(h + 2))) * W, t0 = 6.283f * rnd(mixh(h + 3)), c = std::cos(t0), s = std::sin(t0);
			float u = c * ox + s * oz, v = -s * ox + c * oz;
			if (kind) {                                                                                                                    // 细枝：十来厘米长，弯一点
				const float L = 0.055f + 0.075f * rnd(mixh(h + 4)); if (std::fabs(u) > L) continue;
				v += 0.10f * L * std::sin(u / L * 2.0f + 6.0f * rnd(mixh(h + 5))); const float r = 0.0026f + 0.0022f * rnd(mixh(h + 6)), e = 1.0f - sqr(v / r) - sqr(sqr(u / L)) * 0.6f;
				if (e > 0.0f && r * std::sqrt(e) * 1.3f > got) { got = r * std::sqrt(e) * 1.3f; *id = h | 1u; *rib = 0.0f; }
			} else {                                                                                                                       // 叶子：两头尖，卷着边，当中一道筋
				const float L = 0.022f + 0.020f * rnd(mixh(h + 4)), B = L * (0.32f + 0.22f * rnd(mixh(h + 5))); if (std::fabs(u) > L) continue;
				const float half = B * std::pow(std::fmax(1.0f - sqr(u / L), 0.0f), 0.8f) * (1.0f + 0.18f * gn(V(u * 160.0f, v > 0 ? 1.0f : 5.0f, h % 97), 2113)); if (std::fabs(v) > half) continue;
				const float up = 0.0022f + 0.0040f * sqr(v / B) * rnd(mixh(h + 6)) + 0.0016f * (u / L) * (rnd(mixh(h + 7)) - 0.3f);
				if (up > got) { got = up; *id = h & ~1u; *rib = step01(0.0014f, 0.0003f, std::fabs(v)); }
			}
		}
	}
	return got;
}
static inline float stones_in(v3 p, float k, cell* c, int s) { *c = worley((p + V(gn(p * 40.0f, s + 2), 0, gn(p * 40.0f, s + 3)) * 0.006f) * V(k, k * 1.3f, k), s); return 0.0f; }
static float ground_skin_at(v3 p, float d) {
	const skinned q = what(p); const float w = 1.0f;
	// 黑土：一坨一坨，草根一丝一丝露着
	if (q.sod > 0.0f) {
		const v3 r = V(p.x * 55.0f + 5.0f * gn(p * V(7.0f, 7.0f, 7.0f), 2121), p.y * 9.0f, p.z * 55.0f + 5.0f * gn(p * V(7.0f, 7.0f, 7.0f), 2122));
		d += q.sod * (0.0110f * chips(p, 0.060f, 2123) + 0.0060f * gn(p * 30.0f, 2124) - 0.0040f * step01(0.095f, 0.015f, std::fabs(gn(r, 2125))));
	}
	// 碎石子：大的核桃大，小的豆子大，一粒挤一粒，棱朝外
	if (q.grit > 0.0f) d -= q.grit * (0.0135f * std::fmax(chips(p * V(1.0f, 1.3f, 1.0f), 0.048f, 2126), -0.2f) + 0.0070f * std::fmax(chips(p, 0.021f, 2127), -0.2f) - 0.0030f);
	// 踩烂的泥：软，坑坑洼洼，偶尔露半颗石子
	if (q.mud > 0.0f) {
		cell g = worley(p * V(17.0f, 19.0f, 17.0f), 2128);
		d += q.mud * mix(0.30f, 1.0f, q.lap) * (0.0065f * fbm(p * 9.0f, 4, 2129, 0.55f) + 0.0018f * gn(p * 60.0f, 2130) - 0.0110f * step01(0.36f, 0.20f, g.f1 + 0.16f * chips(p, 0.030f, 2131)) * (rnd(g.id) < 0.14f ? 1.0f : 0.0f));
	}
	// 淤泥：平，一层一层退水的细印子
	if (q.silt > 0.0f) d += q.silt * (0.0012f * fbm(p * 14.0f, 3, 2132) + 0.0008f * gn(V(p.x * 6.0f, p.y * 420.0f, p.z * 6.0f), 2133));
	uint32_t id; float rib; const float f = fallen(p, &id, &rib);
	return d - w * (f + 0.0006f * rib);
}
// 右头最后那一米慢慢换成左头的花纹（左右差一整块 8 米），两块挨着的地方花纹、颜色才是同一个，不会有一条直缝
#ifdef VERGE_ALONE
static inline float turn_over(float) { return 0.0f; }
#else
static inline float turn_over(float x) { return step01(LEN - 1.10f, LEN - 0.03f, x); }
#endif
static float ground_skin(v3 p, float d) {
	const float t = turn_over(p.x); const v3 q = p - V(LEN, 0, 0);
	return t <= 0.0f ? ground_skin_at(p, d) : t >= 1.0f ? ground_skin_at(q, d) : mix(ground_skin_at(p, d), ground_skin_at(q, d), t);
}
#define SOIL_SKIN(p, d) d = ground_skin(p, d)
static Paint ground_coat_at(v3 p, v3 n, float flow, float cave, float edge) {
	const skinned q = what(p); Paint c;
	const float g = 1.0f + 0.30f * fbm(p * V(4.0f, 9.0f, 4.0f), 3, 2141) + 0.22f * gn(p * 33.0f, 2142) + 0.7f * edge;
	const float hard = step01(-0.15f, 0.15f, chips(p * V(1.0f, 1.3f, 1.0f), 0.048f, 2126)), small = step01(-0.10f, 0.20f, chips(p, 0.021f, 2127));
	cell k = worley(p * V(17.0f, 19.0f, 17.0f), 2128); const float pebble = q.mud * step01(0.37f, 0.27f, k.f1 + 0.10f * gn(p * 60.0f, 2143)) * (rnd(k.id) < 0.14f ? 1.0f : 0.0f);
	const v3 sod = V(1.06f, 1.0f, 0.88f) * (0.042f * g), grit = mix(V(0.050f, 0.046f, 0.040f), V(0.185f, 0.183f, 0.175f) * (0.70f + 0.55f * gn(p * 11.0f, 2144)), std::fmax(hard, 0.7f * small)), silt = V(1.05f, 1.0f, 0.90f) * (0.082f * (1.0f + 0.25f * gn(p * V(3.0f, 60.0f, 3.0f), 2145))), mud = mix(V(1.10f, 1.0f, 0.84f) * (0.070f * g), V(0.17f, 0.17f, 0.16f), 0.85f * pebble);
	c.alb = (sod * q.sod + grit * q.grit + silt * q.silt + mud * q.mud) * mix(1.0f, 0.42f, cave) * mix(1.08f, 0.62f, q.wet);
	c.rough = q.sod * 0.96f + q.grit * mix(0.86f, 0.62f, q.wet) + q.silt * std::fmax(mix(0.66f, 0.36f, q.wet), 0.80f * q.bar) + q.mud * mix(0.86f, 0.50f, q.wet);
	c.damp = sat(0.20f + 0.75f * q.wet) * (1.0f - 0.45f * q.bar);
	uint32_t id; float rib; const float f = fallen(p, &id, &rib);
	if (f > 0.0f) {
		const float old = rnd(mixh(id + 11)); const bool stick = id & 1u;
		const v3 a = stick ? V(0.120f, 0.104f, 0.086f) * (0.6f + 0.7f * old) : V(1.06f, 1.0f, 0.88f) * (0.050f + 0.150f * old * old) * (1.0f + 0.35f * gn(p * 90.0f, 2146)) * mix(1.0f, 1.45f, rib);
		c.alb = a * mix(1.0f, 0.5f, cave); c.rough = stick ? 0.72f : 0.55f; c.damp = 0.55f;
	}
	const float off = 1.0f - loose(p.x) * BRIGHT(p.x, p.z);
	c.alb = c.alb * mix(0.92f, 0.52f, off); c.rough = mix(c.rough, std::fmax(c.rough, 0.90f), off); c.damp *= mix(1.0f, 0.45f, off);
	LEANING = off * (0.32f + 0.36f * q.sod + 0.20f * q.grit) * (f > 0.0f ? 0.6f : 1.0f);
	return c;
}
static Paint ground_coat(v3 p, v3 n, float flow, float cave, float edge) {
	const float t = turn_over(p.x); const v3 q = p - V(LEN, 0, 0);
	if (t <= 0.0f) return ground_coat_at(p, n, flow, cave, edge);
	const Paint b = ground_coat_at(q, n, flow, cave, edge); if (t >= 1.0f) return b;
	const float lean = LEANING; const Paint a = ground_coat_at(p, n, flow, cave, edge); LEANING = mix(LEANING, lean, t);
	return {mix(a.alb, b.alb, t), mix(a.rough, b.rough, t), mix(a.damp, b.damp, t)};
}
#define SOIL_COAT(p, n, c) c = ground_coat(p, n, flow, cave, edge)
// 每件只留一条斜着的亮线，BRIGHT(x, z) 说哪儿是（1 在线上，0 在外头），STONE_LIT 是线上的石头压到几成。线外头的石头也压下去，不然东一颗西一颗地亮
static void hush(v3 p, v3 n, Paint& c);
#define LAST_COAT(p, n, c) hush(p, n, c)
#ifndef STONE_WALK
#define STONE_WALK(id) false                                          // 哪几块是路上掉下来的旧石板（面上磨过、啄过麻点）
#endif
#include "stonework.hpp"
#ifndef TIDE
#define TIDE(p, n, c)                                                 // 泡在水里、刚让水打湿的那一圈（brink.hpp）
#endif
#ifndef STONE_DIM
#define STONE_DIM 0.50f                                               // 亮线以外的石头压到几成
#endif
#ifndef STONE_LEAN
#define STONE_LEAN 0.0f                                              // 亮线上的石头，朝向往镜头歪多少：又大又平的面平视着看反着光，光压颜色压不下去
#endif
#ifndef HUSH_ROCK
#define HUSH_ROCK 0                                                   // 地里露出来的整块山石（kind 4）要不要也照上头那三个数压
#endif
#ifndef HUSH_FIRST
#define HUSH_FIRST(p, n, c) false                                     // 有的石头自己有一套压法（路面石板，inner.hpp），压过了就答 true
#endif
static void hush(v3 p, v3 n, Paint& c) {
	if (HUSH_FIRST(p, n, c)) { TIDE(p, n, c); tame(n, c); return; }
	if (AT.kind != 3 && !(HUSH_ROCK && AT.kind == 4)) { TIDE(p, n, c); tame(n, c); return; }
	const float k = 1.0f - BRIGHT(p.x, p.z), up = step01(0.25f, 0.75f, n.y);
	c.alb = c.alb * mix(STONE_LIT, STONE_DIM, k); c.rough = mix(c.rough, std::fmax(c.rough, 0.86f), k * up); c.damp *= mix(1.0f, 0.5f, k * up); LEANING = mix(STONE_LEAN, std::fmax(STONE_LEAN, 0.40f), k) * up; TIDE(p, n, c); tame(n, c);
}
static float walk(v3 p) { return AT.kind == 3 && STONE_WALK(AT.id) ? AT.e.y - BLOCK[AT.id].half.y : -1.0f; }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		const v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmin(filled(p), p.y - set_on(p.x, p.z) + 0.16f);                  // 地皮往下十六厘米以后全当实的：埋着的石头底不要，也别切出一张永远看不见的底面来（那张底面吃掉过三成三角、三成贴图）
	}
}
