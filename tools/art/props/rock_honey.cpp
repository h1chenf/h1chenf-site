// 泡空了的石头：三层。底下一层硬，露一道边；当中一层软，让水从里头泡成了一窝一窝的，只剩薄薄的隔墙，前后透亮；顶上一层又是硬的，一张石板似的盖着。
// 整块是歪着的，右高左低：左头那截盖子托不住，折下来顺着坡滑到地上，底下泡烂了的隔墙就露了天，高高低低几个残茬。影子：右头伸出去一片薄檐，往左一路斜下来，底下漏着几个大小不一的亮窟窿（搭着的石板是往左上翘的，这块反过来）。
// 别放平，放平了像口石棺；别做成园子里的假山，也别做成几根柱子架一块石板。当中是连成一片的墙，窟窿大小差得多，挤在一处的有，隔得远的也有。
#include "core.hpp"
static const box BOX = {{-1.24f, -0.12f, -0.66f}, {1.16f, 0.98f, 0.70f}};
#include "erode.hpp"

static inline float lie0(v3 p) { return 0.970f * p.y - 0.245f * p.x + 0.06f * p.z + 0.022f * gn(p * 1.7f, 71); }
static inline float lie(v3 p) { return lie0(p) + 1.0f; }
static const float LEDGE = 0.120f, UNDER = 0.455f, TOP = 0.560f;                       // 三层的交界
static const plane LO[] = {                                                          // 右头比盖子缩进去一大截，别伸出来，伸出来像张开的嘴
	face(   4, 0.22f, 0.560f), face(  52, 0.16f, 0.560f), face(  96, 0.16f, 0.420f), face( 138, 0.12f, 0.640f), face( 176, 0.16f, 0.880f),
	face(-138, 0.14f, 0.600f), face( -88, 0.12f, 0.420f), face( -40, 0.14f, 0.560f),
};
static const plane HI[] = {                                                          // 盖着的那张
	face(  16, -0.30f, 0.740f), face(  58, 0.10f, 0.600f), face(  96, -0.10f, 0.430f), face( 130, 0.12f, 0.480f), face(-130, 0.10f, 0.520f),
	face( -84, 0.05f, 0.360f), face( -28, -0.20f, 0.740f),
};
static const plane MID[] = {                                                         // 当中泡烂的：前后都往里缩，薄了才透亮
	face(  10, 0.30f, 0.590f), face(  62, 0.12f, 0.420f), face(  94, 0.10f, 0.220f), face( 128, 0.05f, 0.460f), face( 178, 0.10f, 0.900f),
	face(-120, 0.05f, 0.420f), face( -86, 0.08f, 0.180f), face( -46, 0.10f, 0.460f),
};
static float cups(v3 p, float size, int seed, float lo, float hi) {                     // 一窝一窝圆底的坑，挤着的两个当中剩一道薄墙
	v3 w = p * V(1.0f, 1.22f, 0.92f) + V(gn(p * 5.0f, seed), gn(p * 5.0f, seed + 1), gn(p * 5.0f, seed + 2)) * 0.026f;
	cell c = worley(w * (1.0f / size), seed + 3);
	return mix(lo, hi, rnd(c.id)) - c.f1 * size;
}
static float broke(v3 p) { return -p.x - 0.235f - 0.16f * p.z + 0.09f * facets(p * V(1.0f, 0.45f, 1.0f), 0.17f, 27) + 0.03f * gn(p * 6.0f, 28); }                 // 盖子折在这儿
static float rock(v3 p) {
	v3 w = p + V(gn(p * 1.4f, 1), 0.4f * gn(p * 1.4f + V(31, 0, 0), 2), gn(p * 1.4f + V(0, 47, 0), 3)) * 0.085f;
	float y = lie0(p), r1, r2, r3, a = hull(w, LO, 8, 0.030f, &r1), c = hull(w, HI, 7, 0.030f, &r2), b = hull(w, MID, 8, 0.050f, &r3);
	a = smax(a, y - LEDGE - 0.018f * gn(p * V(3.0f, 0, 3.0f), 20), 0.010f);
	if (a < 0.25f) a += 0.022f * facets(p, 0.34f, 23) - 0.014f * strata(y, p, 0.055f, 22, 0.40f);
	float lid = TOP + 0.022f * facets(p * V(1, 0.1f, 1), 0.36f, 29) + 0.045f * step01(0.012f, -0.012f, 0.16f - p.x - 0.35f * p.z + 0.10f * facets(p * V(1, 0.3f, 1), 0.21f, 34)) + 0.05f * gn(p * V(1.3f, 0, 1.3f), 35);
	c = smax(smax(c, y - lid, 0.010f), UNDER + 0.034f * gn(p * V(3.0f, 0, 3.0f), 30) + 0.05f * step01(0.55f, 0.85f, p.x) - y, 0.014f);
	c = smax(c, 0.8f * broke(p), 0.006f);
	if (c < 0.2f) c += 0.016f * facets(p, 0.24f, 24) - 0.010f * strata(y, p, 0.042f, 31, 0.45f);
	float sky = 0.430f - 0.20f * std::fmax(0.0f, -p.x - 0.22f) - 0.13f * facets(V(p.x, 0.2f * p.y, p.z), 0.125f, 32) - 0.05f * gn(p * 8.0f, 33);              // 露了天的那段墙头
	b = smax(b, y - mix(UNDER + 0.05f, sky, step01(-0.05f, 0.05f, broke(p))), 0.010f);
	b = std::fmax(b, LEDGE - 0.05f - y);
	if (b < 0.25f) {
		b += 0.018f * gn(p * 4.2f, 25) - 0.012f * strata(y, p, 0.090f, 26, 0.45f);
		float where = step01(LEDGE - 0.02f, LEDGE + 0.05f, y) * (1.0f - step01(0.06f, 0.0f, sky - y) * step01(-0.05f, 0.05f, broke(p))) * (1.0f - 0.6f * step01(0.34f, 0.52f, p.x));          // 露天的墙头别泡成蘑菇
		b = smax(b, cups(p, 0.225f, 501, 0.070f, 0.150f) * where - 0.030f * (1.0f - where), 0.010f);
		b = smax(b, cups(p + V(0.4f, 0, 0), 0.090f, 511, 0.016f, 0.054f) * where - 0.030f * (1.0f - where), 0.007f);
	}
	return smin(smin(a, b, 0.018f), c, 0.022f);
}
struct lump { v3 at, r; float yaw, pitch, roll; };
static const lump L[] = {
	{{-0.800f, 0.105f, 0.150f}, {0.250f, 0.050f, 0.200f}, -0.42f,  0.10f,  0.36f},          // 折下来的那截盖子，顺着坡滑下去，一头还搭在底下那层的边上
	{{-0.360f, 0.072f, 0.400f}, {0.085f, 0.036f, 0.052f},  0.40f,  0.16f,  0.30f},
	{{ 0.880f, 0.000f, 0.470f}, {0.066f, 0.044f, 0.054f}, -0.60f,  0.15f, -0.20f},
};
static float base(v3 p) {
	float d = rock(p);
	for (int i = 0; i < 3; i++) {
		if (len(p - L[i].at) > len(L[i].r) + 0.12f) { d = std::fmin(d, len(p - L[i].at) - len(L[i].r)); continue; }
		v3 g = into(p - L[i].at, L[i].yaw, L[i].pitch, L[i].roll);
		float h = brick(g, L[i].r, 0.012f);
		if (h < 0.12f) {
			if (i == 0) h = smax(smax(h, dot(g, norm(V(-0.62f, 0.10f, 0.78f))) - 0.205f, 0.008f), dot(g, norm(V(0.86f, -0.20f, -0.46f))) - 0.235f, 0.008f);             // 缺两个角
			h += 0.42f * L[i].r.y * facets(g + V(i * 2.3f, 0, 0), L[i].r.x * 0.9f, 65 + i) + 0.14f * L[i].r.y * facets(g, L[i].r.x * 0.36f, 85 + i);
		}
		d = std::fmin(d, h);
	}
	float ring = len(V(p.x * 0.64f, 0, p.z * 1.16f)) - 0.60f + 0.07f * gn(p * V(2.2f, 0, 2.2f), 66);
	float soil = std::fmax(ring, p.y + 0.030f - 0.026f * gn(p * 4.0f, 67) - 0.040f * step01(0.0f, -0.26f, ring));
	return smin(d, soil, 0.026f);
}
static float torn(v3 p) { float y = lie0(p); return step01(0.030f, 0.010f, std::fabs(broke(p))) * step01(UNDER - 0.02f, UNDER + 0.01f, y); }     // 盖子折断的茬
static float gutter(v3 p) { (void)p; return 0; }
extern "C" void prepare() {
	if (form_only(base)) return;
	wear w;
	w.seed = 12; w.fin = 0.0080f; w.soft = 3; w.old = 200; w.old_hi = 0.055f; w.chips = 220; w.chip_hi = 0.032f; w.crumb = 0.0025f;
	weather(base, lie, torn, gutter, w);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { return lie(p); }
static float fresh(v3 p) { return 0.6f * torn(p); }
static const crack CRACK[] = {{norm(V(0.96f, 0.10f, 0.24f)), 0.120f, 0.022f, 0.9f, 141}, {norm(V(0.90f, -0.22f, -0.20f)), 0.640f, 0.022f, 0.8f, 151}};
static const seam SEAM[] = {{1.105f, 0.014f, 0.015f, 171}, {1.440f, 0.010f, 0.012f, 177}};
static const float LOW = 0.10f;
static const inkline INK[] = {{1, 0.300f, 0.036f, 0.340f, 0.260f, 1}, {1, 0.560f, 0.014f, 0.300f, 0.200f, 2}};
static float crown(v3 p) { return step01(TOP - 0.05f, TOP + 0.02f, lie0(p) + 0.05f * gn(p * 3.0f, 91)); }
static float sore(v3 p) { float y = lie0(p); return y > UNDER ? 0.25f + 0.4f * step01(0.05f, 0.0f, y - UNDER) : y > LEDGE ? 0.75f : 0.05f; }
static const float FILM = 0.8f;
static const float PITS = 0.95f;
#include "limestone.hpp"
#include "kernels.hpp"
