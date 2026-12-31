// 过沟的桥和石头：当中空着，底下透着亮，两头接平路（x 正负 4，走的面 y 0）。照 slab_twin 的做法抽出来给后头几座共用，形各写各的，没有两座一样。
// 用它的 .cpp 先写好：
//   VAR、BOX、FLOOR_Y、WATER    号、盒子、沟底、水面
//   BLOCK[] NB                 一块一块的石料（block.hpp）；没有就写一块扔在盒子外头的
//   ROCK[] ROCKS               有棱有面的大石头（crag.hpp）
//   CROSS_STRANDS              有枯枝的：前头写好 STRAND 表、string_up
//   CROSS_BEAMS                有圆木、方料的：前头写好 BEAM 那几张表、pose（beams.hpp）
//   BLOCK_MORE(p, d, id, e)    石料上再动点什么：断头、楔子眼（e 是在那一块自己的坐标里）
//   ROCK_MORE(p, d, id)        大石头上再动点什么：凿平一块、水线上磨进去一道
//   BEAM_MORE(p, d, id)        木头上再动点什么：上头砍平了
//   DECK(p)                    人走的面在那一处多高（世界里的 y）
//   INK[]                      几道黑水痕（limestone.hpp）
#pragma once
#include "erode.hpp"
#include "crag.hpp"
#ifndef BLOCK_MORE
#define BLOCK_MORE(p, d, id, e) (d)
#endif
#ifndef ROCK_MORE
#define ROCK_MORE(p, d, id) (d)
#endif
#ifndef BEAM_MORE
#define BEAM_MORE(p, d, id) (d)
#endif
#ifndef STONE_WARP
#define STONE_WARP(p) (p)                                              // 石板朝下那一面没人剁，厚一段薄一段
#endif
#ifndef RAIN_ON
#define RAIN_ON(p) 1.0f                                                // 哪儿雨水冲得少（大面朝着镜头的，冲多了一条一条像搓衣板）
#endif
static const bool AWAKE = (lay(BLOCK, NB, BOX), true);
static float rocks_(v3 p, int* who) {
	float d = 0.35f; *who = -1;
	for (int i = 0; i < ROCKS; i++) { float t = crag_d(p, ROCK[i]); if (t < 0.12f) t = ROCK_MORE(p, t, i); if (t < d) { d = t; *who = i; } }
	return d;
}
static float stones_(v3 p, int* who, v3* e) {
	int w = -1; v3 u = p; float d = blocks(BLOCK, STONE_WARP(p), &w, &u); if (w >= 0 && std::fabs(d) < 0.12f) d = BLOCK_MORE(p, d, w, u);
	if (who) *who = w; if (e) *e = u; return d;
}
#ifdef CROSS_STRANDS
static on_cord limbs(v3 p, float far = 0.12f) {                                  // 枯枝两头：撕断的长茬，不是一个圆头
	on_cord o = cords(p, far); if (o.which < 0) return o;
	const cord& c = CORDS[o.which]; const float cs = std::cos(o.around), sn = std::sin(o.around), left = c.s.back() - o.along, k0 = c.r.front(), k1 = c.r.back();
	auto jag = [&](float r, int s) { return r * (1.3f + 2.4f * gn(V(cs * 1.6f, 0.5f, sn * 1.6f), c.seed + s) + 1.4f * gn(V(cs * 5.0f, 0.5f, sn * 5.0f), c.seed + s + 7)); };
	o.d = std::fmax(o.d, std::fmax(jag(k1, 1) - left, jag(k0, 3) - o.along) * 0.55f); return o;
}
#endif
static float wood_(v3 p, int* k, float far) {                                    // 木头：k 是 10（枯枝）或者 20 加第几根料；附近没有就是 -1
	*k = -1; float d = far;
#ifdef CROSS_STRANDS
	{ const on_cord o = limbs(p, far); if (o.which >= 0 && o.d < d) { d = o.d; *k = 10; } }
#endif
#ifdef CROSS_BEAMS
	{ int w; float b = beams(p, &w); if (w >= 0 && b < 0.10f) b = BEAM_MORE(p, b, w); if (w >= 0 && b < d) { d = b; *k = 20 + w; } }
#endif
	return d;
}
struct hit { float d; int kind, id; v3 e; float over; };
static hit nearest(v3 p) {
	hit h{9, 4, 0, p, 9}; int w; v3 e = p;
	const float m = rocks_(p, &w); if (w >= 0) h = {m, 4, w, p, 9};
	const float b = stones_(p, &w, &e); if (b < h.d && w >= 0) h = {b, 3, w, e, 9};
	int k; const float t = wood_(p, &k, 0.05f); if (k >= 0 && t < h.d) h = {t, k, k, p, 9};
	return h;
}
static float base(v3 p) { int w; const float a = std::fmin(rocks_(p, &w), stones_(p, nullptr, nullptr)); return std::fmin(a, wood_(p, &w, 0.10f)); }
static inline bool woody(v3 p) { int k; wood_(p, &k, 0.03f); return k >= 0; }
static inline float standing(v3 p) { return bell(p.z + 0.02f, 0.34f) * step01(0.16f, 0.05f, std::fabs(p.y - DECK(p))); }          // 脚踩的那一溜
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, 0.0072f, base, 3.0f);
	auto dry = [](v3 p, v3 n) { return woody(p) ? 0.0f : step01(WATER - 0.15f, WATER + 0.10f, p.y) * (1.0f - 0.9f * standing(p) * step01(0.85f, 0.95f, n.y)); };
	knock(G, 620, 0.012f, 0.060f, VAR * 100 + 1, dry);
	soften(G, 5, 0.50f, [](v3 p) { return woody(p) ? 0.0f : step01(WATER + 0.12f, WATER - 0.04f, p.y + 0.05f * gn(p * 3.0f, VAR * 100 + 2)); });          // 水底下磨得圆，水面上还有棱
	soften(G, 1, 0.40f, [](v3) { return 1.0f; });
	erode(G, 90000, 200, 0.00010f, 0.0150f, 0.25f, 0.45f, VAR * 100 + 3, [](v3 p, v3 n) { return woody(p) ? 0.0f : step01(WATER - 0.30f, WATER - 0.02f, p.y) * step01(-0.3f, 0.0f, n.y) * step01(0.97f, 0.75f, n.y) * RAIN_ON(p); });
	knock(G, 320, 0.010f, 0.034f, VAR * 100 + 4, dry, true);
	keep_big(G, 0.002f, 3000);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float earth(v3) { return 9.0f; }
static float pebbles(v3) { return 9.0f; }
static float walk(v3 p);
static float foot_worn(v3 p) { return standing(p); }
#ifndef CROSS_FRESH
#define CROSS_FRESH(p) 0.0f                                            // 新断的茬：浅
#endif
static float FRESH(v3 p);
#define FOOT(p) ((p).y - FLOOR_Y)
static const float LOW = 0.10f;
static float bed_of(v3 p);
#define ROCK_BED(p) bed_of(p)
#define ROCK_LIP(p) (-walk(p))
// 水线上下：一湿一干的那一圈发黑，长着滑腻的绿苔，上沿一缕一缕；再高一点是溅湿的
static inline float tide(v3 p) { return step01(-0.055f, -0.175f, p.y - WATER - 0.16f + 0.030f * gn(V(p.x * 3.0f, 0.5f, p.z * 3.0f), 5211) + 0.022f * gn(V(p.x * 17.0f, p.y * 3.0f, p.z * 17.0f), 5212)); }
#ifndef LATE_COAT
#define LATE_COAT(p, n, c)
#endif
#define LAST_COAT(p, n, c) { const float t = tide(p), sp = step01(0.02f, -0.10f, (p).y - WATER - 0.26f + 0.03f * gn((p) * 9.0f, 5213)), g = step01(-0.10f, 0.30f, gn((p) * V(5.0f, 2.0f, 5.0f), 5214)); \
	c.alb = mix(c.alb * mix(1.0f, 0.80f, sp), mix(c.alb * 0.36f, V(0.060f, 0.074f, 0.040f) * (1.0f + 0.7f * edge) * mix(1.0f, 0.4f, cave), 0.30f + 0.45f * g), t); \
	c.rough = mix(mix(c.rough, 0.62f, 0.5f * sp), mix(0.46f, 0.62f, g), t); c.damp = std::fmax(c.damp, std::fmax(0.55f * sp, 0.95f * t)); LATE_COAT(p, n, c) }
static float extra_skin(v3 p, float d, int k) {
#ifdef CROSS_BEAMS
	if (k >= 20) return beam_skin(p, d, k - 20, G.up(p, 0.010f));
#endif
#ifdef CROSS_STRANDS
	const on_cord o = limbs(p); if (o.which >= 0) return bark_skin(d, o);
#endif
	return d;
}
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) {
#ifdef CROSS_BEAMS
	if (k >= 20) { LEANING = 0.40f * step01(0.60f, 0.95f, n.y); return beam_paint(p, n, flow, cave, edge, k - 20); }
#endif
#ifdef CROSS_STRANDS
	const on_cord o = limbs(p); if (o.which >= 0) return bark_paint(p, o, cave, edge);
#endif
	return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f};
}
#include "stonework.hpp"
static float FRESH(v3 p) { return CROSS_FRESH(p); }
static float bed_of(v3 p) { const int i = AT.kind == 4 ? AT.id : 0; const crag& c = ROCK[i]; return dot(p - c.at, norm(c.bed)) + 1.7f * i + 0.012f * gn(p * 1.7f, VAR * 100 + 5); }
static float walk(v3 p) {
	if (AT.kind >= 10) return -0.5f;
	const float over = p.y - DECK(p); return over > -0.10f ? over : std::fmin(over, -0.06f);
}
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) out[((size_t)k * ny + j) * nx + i] = filled(V(ox + i * h, oy + j * h, oz + k * h));
}
