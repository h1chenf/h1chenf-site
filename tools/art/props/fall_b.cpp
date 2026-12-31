// 塌石后头、没掉完的那面崖（十米宽、十三米高、八米深）：前头那堆石板就是从它身上掉下来的。左边一大片光脸是掉完露出来的新茬，浅一点、素一点；
// 右边一截还立着，往前鼓出来三米，把塌石右头那条切口整个挡在后头。石层往右上斜二十五度，跟塌石里靠着的那片崖一个走向，左沿顺着石层一级一级退上去，出了画。
// 站在“没路了”那个地方往右上看：塌石那条大斜线到了头，接着的是一面还没掉下来的山。两块石头当中那条透天的缝不挡：左沿从 x 8 往右才开始。
// 原点跟 zc_fall_a 一样：第一章 x 186.1，路面 -0.87，路中线。放的时候跟它放在同一个点上，不转不缩。
#include "core.hpp"
#define FLOOR_Y -0.45f
static const box BOX = {{7.70f, -0.45f, -8.60f}, {17.40f, 13.50f, 0.90f}};
#include "cliff.hpp"
#include "scan.hpp"
static const v3 LAY = norm(V(-0.42f, 0.90f, 0.05f));
static const int SEED = 3;
static inline float bed(v3 p) { return dot(LAY, p) + 0.06f * gn(p * 0.6f, 71); }      // 第几层：往右上斜，跟塌石里那片崖一样
// 新茬那面的左沿：从塌石背后出来，先陡着上，咬出去一截，再一级一级退着上去
static const float WALL_[][2] = {{7.9f, -1.0f}, {7.9f, 5.2f}, {8.10f, 6.25f}, {8.55f, 7.02f}, {8.42f, 7.62f}, {8.86f, 7.98f}, {9.02f, 8.86f}, {9.40f, 9.10f}, {9.52f, 10.35f}, {10.35f, 10.90f}, {10.55f, 11.70f}, {11.5f, 12.15f}, {11.62f, 12.75f}, {13.4f, 13.6f}, {18.9f, 15.0f}, {18.9f, -1.0f}};
// 还立着的那一截：左沿盖住塌石的切口
static const float KEEP_[][2] = {{10.75f, -1.0f}, {10.72f, 3.3f}, {11.05f, 4.4f}, {10.78f, 5.25f}, {10.92f, 6.35f}, {11.38f, 6.95f}, {11.20f, 8.05f}, {11.72f, 8.75f}, {11.78f, 9.95f}, {12.55f, 10.75f}, {12.62f, 11.62f}, {13.50f, 12.05f}, {13.62f, 12.62f}, {15.3f, 13.2f}, {18.9f, 14.6f}, {18.9f, -1.0f}};
static const plane OFF_ = thru(V(-0.26f, 0.06f, 0.96f), V(9.8f, 7.5f, -6.45f)), SLAB = thru(V(0.10f, -0.05f, 0.99f), V(14.0f, 9.4f, -3.55f)), CORNER = thru(V(-0.80f, 0.22f, 0.56f), V(11.35f, 7.0f, -4.05f));
static float jag(v3 p, int s) { const float y = bed(p) + 20.0f; return 0.26f * (notches(y, 0.88f, s) - 0.5f) + 0.09f * (notches(y, 0.27f, s + 1) - 0.5f); }
static float wall(v3 p) {
	const float a = jag(p, 31), s = bed(p);
	const float front = out(p, OFF_) - 0.05f * gn(V(p.x * 0.5f, p.y * 0.4f, 1), 35) + 0.10f * bell(s - 6.05f, 0.10f);
	return smax(poly_d(p.x + a, p.y - 0.4f * a, WALL_, 16), front, 0.05f);
}
// 前脸三层：厚的四米，薄的六十公分往里缩，再上头又一层厚的往后退半米
static float keep(v3 p) {
	const float a = jag(p, 41), s = bed(p), shelf = 0.55f * step01(4.35f, 4.50f, s) - 0.42f * step01(3.72f, 3.80f, s) * step01(4.42f, 4.32f, s) * -1.0f + 0.30f * step01(1.05f, 1.15f, s) * 0.0f;
	const float joint = 0.20f * (notches(p.x + 0.45f * p.y + 30.0f, 1.9f, 43) - 0.5f) + 0.30f * (notches(s + 30.0f, 1.6f, 45) - 0.5f);
	const float front = smax(out(p, SLAB) + shelf - joint, out(p, CORNER) - 0.6f * joint, 0.06f) - 0.10f * std::fmax(3.0f - p.y, 0.0f);
	return smax(poly_d(p.x + a, p.y - 0.4f * a, KEEP_, 16), front, 0.05f);
}
// 立着的那截上劈开、还没掉的一大片：缝是斜的，底下已经空了
static const plane SPLIT = thru(V(0.93f, 0.33f, -0.16f), V(14.35f, 7.6f, -3.6f));
static float form(v3 p) {
	float k = keep(p); const float g = std::fabs(out(p, SPLIT) + 0.18f * gn(V(p.y * 0.5f, 2, 0), 47) + 0.14f * (notches(p.y + 30.0f, 1.3f, 49) - 0.5f)) - 0.05f - 0.06f * step01(5.0f, 9.0f, p.y);
	k = carve(k, std::fmax(g, -(p.z + 5.6f)), 0.02f);
	return smax(std::fmin(wall(p), k), -8.4f - p.z, 0.05f);
}
static float broken(v3 p) {
	const float a = std::fabs(poly_d(p.x, p.y, KEEP_, 16)), b = std::fabs(poly_d(p.x, p.y, WALL_, 16)) + 0.10f; float g = std::fmin(a, b);
	g = std::fmin(g, std::fabs(bed(p) - 4.10f) + 0.15f); g = std::fmin(g, std::fabs(out(p, SPLIT)) + 0.12f);
	return sat(step01(0.60f, 0.10f, g) + 0.18f * step01(0.24f, 0.42f, gn(p * V(0.5f, 0.6f, 0.5f) + V(3, 0, 9), 95))) * step01(-0.2f, 0.5f, p.y);
}
static const shards S = shatter(V(13.0f, 6.4f, -4.6f), V(5.6f, 7.4f, 5.0f), LAY, 14, {V(3.0f, 2.2f, 1.3f), V(0.40f, 0.28f, 0.30f), 0.046f, 5.0f, 0.15f, 0.15f}, SEED, broken);
// 掉在脚下的：两大块压在塌石右头后面，几块小的
static const lumpq BIG_[] = { knock({{13.35f, 0.75f, -1.55f}, {1.55f, 0.86f, 1.20f}, 0.35f, 0.10f, 0.42f, 61}), knock({{15.75f, 0.35f, -0.85f}, {1.10f, 0.62f, 0.95f}, -0.45f, 0.05f, -0.20f, 63}), knock({{12.05f, 2.35f, -3.05f}, {0.85f, 0.55f, 0.70f}, 0.8f, 0.25f, 0.50f, 67}) };
static const lumpq BITS[] = { knock({{12.15f, -0.08f, 0.15f}, {0.42f, 0.28f, 0.34f}, 0.4f, 0.0f, 0.2f, 71}), knock({{14.55f, -0.10f, 0.20f}, {0.34f, 0.22f, 0.28f}, 1.1f, 0.1f, -0.1f, 73}), knock({{14.75f, 1.55f, -2.05f}, {0.40f, 0.26f, 0.36f}, 0.2f, 0.2f, 0.5f, 79}), knock({{17.2f, 0.0f, -0.9f}, {0.55f, 0.36f, 0.42f}, 0.7f, 0.0f, 0.15f, 83}) };
static float heap(v3 p, v3 w) {
	float d = 9; for (const lumpq& b : BIG_) d = std::fmin(d, lump_d(w, b) + 0.05f * chips(p, 0.7f, 87));
	for (const lumpq& b : BITS) d = std::fmin(d, lump_d(p, b) + 0.02f * chips(p, 0.25f, 89));
	return d;
}
static float mud(v3 p) { return (p.y + 0.12f - 0.14f * gn(p * V(0.6f, 0, 0.8f), 81) - 0.05f * gn(p * V(2.2f, 0, 2.2f), 82) - 0.10f * std::fmin(std::fmax(-0.6f - p.z, 0.0f), 3.0f) + 0.55f * step01(-0.2f, 0.75f, p.z)) * 0.94f; }
static float base(v3 p) {
	const v3 w = warped(p, 1.9f, 0.09f, 1);
	float d = cracked(w, S, form) + 0.09f * chips(p * V(1.0f, 0.7f, 1.0f), 1.30f, 21) + 0.05f * fbm(p * 0.6f, 2, 77);
	d = smin(d, heap(p, w), 0.012f);
	return smin(d, mud(p), 0.03f);
}
static inline float bare(v3 p) { return step01(0.55f, 0.15f, std::fabs(out(p, OFF_))) * step01(0.3f, -0.1f, poly_d(p.x, p.y, WALL_, 16)); }
static float fresh(v3 p) { return 0.75f * bare(p) * step01(-0.35f, 0.15f, gn(p * V(0.5f, 0.5f, 0.5f), 91)); }
static float zone(v3 p) { return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(p.x * 0.75f, p.y * 0.10f, p.z * 0.4f + 5.0f), 87)); }
#define LULL(p) (V(0.6f, 0.4f, 1.0f) * step01(0.05f, 0.35f, mud(p)) * mix(1.0f, 0.55f, bare(p)))
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", 6.4f, V(78.0f, 8.2f, 0), V(70.0f, 5.0f, 0), V(74.0f, 5.0f, 0), 14.0f, -24.0f, 1.60f, 0.66f, 0.24f); return c; }
extern "C" void prepare() {
	SHUT = 0.15f; EDGE = 0.7f; SLIM = 0.13f;
	hew(BOX, {0.042f, 0.0160f, 2.6f, 400, 0.0011f, 0.100f, 1.5f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, 55.0f, 0.5f, 0.4f, 0.8f, 0.3f); return c; }
static const float TONE = 0.72f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return step01(0.9f, 0.1f, p.y); }
static float tint(v3 p) { return mix(1.0f, 1.30f, bare(p)); }      // 新茬浅一档
#define SHADE(p) tint(p)
#include "patchy.hpp"
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
