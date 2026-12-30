// 砸穿栈道的那块石头：从头顶上脱下来的一整块石灰岩，上宽下窄，像个楔子卡在两根梁当中；肩膀搁在梁上，尖的那头戳在底下。
// 从前朝天、淋得发黑的那一面掉下来以后歪到左边去了，右肩是新断的；岩层跟着往左沉二十来度，从前顺着石面往下挂的黑水痕也跟着歪了，一看就知道它是滚下来的。顶上踩得平，人从这儿过去。
// 自己的坐标：底在 y = 0，栈道的板面在 1.28（出的时候往下挪 1.28），崖面在 z = -1.30。
#include "core.hpp"
static const box BOX = {{-1.50f, -0.06f, -1.42f}, {1.50f, 2.18f, 0.92f}};
#include "erode.hpp"

// 石头自己的坐标，正中在肩膀底下一点
static const plane UP[] = {                                                      // 肩膀往上：厚厚一层，四角各断掉一块
	side(1.0f, -0.10f, 0.10f, 0.900f), side(-1.0f, 0.22f, 0.12f, 0.900f), side(0.06f, 1.0f, 0.05f, 0.900f), side(0.0f, -1.0f, 0.06f, -0.060f),
	side(0.08f, 0.14f, 1.0f, 0.820f), side(0.0f, 0.06f, -1.0f, 0.900f),
	side(-0.42f, 1.0f, 0.10f, 0.840f), side(0.70f, 0.50f, 0.60f, 1.120f), side(-0.52f, 0.0f, 0.86f, 0.990f), side(0.60f, 0.72f, -0.35f, 1.130f),
};
static const plane LOW_[] = {                                                    // 肩膀往下：越往下越窄，尖头偏右
	side(1.0f, -0.42f, 0.10f, 0.610f), side(-1.0f, -0.62f, 0.05f, 0.560f), side(0.10f, -1.0f, 0.12f, 0.900f), side(0.0f, 1.0f, 0.0f, 0.200f),
	side(0.10f, -0.42f, 1.0f, 0.560f), side(0.05f, -0.30f, -1.0f, 0.640f), side(0.70f, -0.25f, 0.72f, 0.640f), side(-0.75f, -0.80f, 0.55f, 0.720f),
};
static inline v3 stone(v3 p) { return into(p - V(-0.010f, 1.000f, -0.300f), 0.16f, 0.05f, 0.150f); }
static inline float lie0(v3 q) { return q.y - 0.26f * q.x - 0.07f * q.z + 0.016f * gn(q * 1.9f, 71); }
static float whole(v3 q) {
	v3 w = q + V(gn(q * 1.4f, 1), 0.5f * gn(q * 1.4f + V(31, 0, 0), 2), gn(q * 1.4f + V(0, 47, 0), 3)) * 0.075f;
	float ra, rb, a = hull(w, UP, 10, 0.035f, &ra), b = hull(w, LOW_, 8, 0.035f, &rb);
	float d = smin(a, b, 0.030f), rim = a < b ? ra : rb;
	if (d > 0.35f || d < -0.40f) return d;
	float y = lie0(q);
	d -= 0.062f * strata(y, q, 0.290f, 21, 0.95f, 0.10f) + 0.014f * strata(y + 0.02f, q, 0.075f, 22, 0.42f);
	d += 0.034f * facets(q, 0.44f, 23) + 0.012f * facets(q + V(3, 0, 0), 0.15f, 24);
	float tip = step01(-0.36f, -0.66f, q.y);                                                                      // 尖头是一路砸下来磕烂的：大大小小好几个断面，别是一刀切
	if (tip > 0) d += tip * (0.070f * facets(q + V(7, 0, 0), 0.27f, 26) + 0.026f * facets(q + V(0, 9, 0), 0.11f, 27));
	float e = blocks(V(q.x + 0.25f * q.z, y, q.z - 0.25f * q.x), V(0.46f, 0.25f, 0.42f), 25);                     // 顺着节理掉了三四块，只掉靠边的
	d += step01(0.68f, 0.70f, e) * step01(0.30f, 0.14f, rim) * (0.050f + 0.11f * (e - 0.68f) / 0.32f);
	return d;
}
struct lump { v3 at, r; float yaw, pitch, roll; };
static const lump L[] = {                                                       // 砸下来的时候崩开、留在板上的几块
	{{-1.270f, 1.350f, -0.830f}, {0.135f, 0.085f, 0.110f},  0.55f,  0.16f,  0.20f},
	{{ 1.240f, 1.330f,  0.380f}, {0.085f, 0.058f, 0.075f}, -0.40f,  0.10f, -0.22f},
	{{ 1.360f, 1.305f,  0.180f}, {0.040f, 0.030f, 0.036f},  0.80f,  0.20f,  0.10f},
};
static float lumps(v3 p) {
	float d = 1e9f;
	for (int i = 0; i < 3; i++) {
		if (len(p - L[i].at) > 0.40f) continue;
		v3 g = into(p - L[i].at, L[i].yaw, L[i].pitch, L[i].roll);
		float h = brick(g, L[i].r, 0.008f);
		if (h < 0.12f) h += 0.30f * L[i].r.y * facets(g + V(i * 2.3f, 0, 0), L[i].r.x * 1.1f, 65 + i) + 0.10f * L[i].r.y * facets(g, L[i].r.x * 0.4f, 85 + i) - 0.10f * L[i].r.y * strata(g.y + 3.0f * i, g, 0.045f, 95 + i, 0.3f);
		d = std::fmin(d, h);
	}
	return d;
}
static float base(v3 p) { return std::fmin(whole(stone(p)), lumps(p)); }
static float lie(v3 p) { return lie0(stone(p)) + 1.0f; }
// 右肩那一面、左下角磕掉的那一口是新断的
static float torn(v3 p) {
	v3 q = stone(p);
	return std::fmax(step01(-0.10f, -0.03f, dot(UP[0].n, q) - UP[0].d) * step01(-0.02f, 0.10f, q.y), step01(-0.10f, -0.03f, dot(UP[7].n, q) - UP[7].d));
}
static float gutter(v3 p) { return 0.0f; }
extern "C" void prepare() {
	if (form_only(base)) return;
	wear w;
	w.seed = 14; w.fin = 0.024f; w.old = 300; w.old_hi = 0.075f; w.chips = 260; w.chip_hi = 0.040f; w.crumb = 0.0032f; w.foot = -0.40f; w.share = 0.0006f; w.least = 100; w.soft = 2;
	weather(base, lie, torn, gutter, w);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { return lie(p); }
static float fresh(v3 p) { return 0.7f * torn(p); }
static const crack CRACK[] = {
	{norm(V(0.94f, 0.22f, 0.24f)), 0.62f, 0.034f, 1.0f, 141},
	{norm(V(-0.80f, 0.50f, 0.30f)), 0.86f, 0.028f, 0.9f, 151},
	{norm(V(0.30f, 0.10f, 0.95f)), 0.10f, 0.028f, 0.7f, 161},
};
static const seam SEAM[] = {{1.420f, 0.016f, 0.016f, 171}, {0.900f, 0.013f, 0.014f, 177}};
static const float LOW = 0.12f;
#define FOOT(p) 1.0f
// 黑水痕是掉下来以前挂的，照从前的上下走，现在歪着
static inline v3 before(v3 p) { v3 c = V(0, 1.2f, 0); return into(p - c, 0, 0, 0.41f) + c; }
#define ink_d(p, n, k) ink_d(before(p), n, k)
static const inkline INK[] = {{1, -0.40f, 0.074f, 1.86f, 0.66f, 1}, {1, -0.17f, 0.022f, 1.90f, 1.02f, 2}, {1, 0.30f, 0.030f, 1.96f, 0.84f, 3}};
static float crown(v3 p) { v3 q = stone(p); return (1.0f - torn(p)) * step01(0.42f, 0.86f, -q.x + 0.25f * q.y) * 0.9f; }                       // 从前朝天的那头还黑着，现在歪到左边去了
static float sore(v3 p) { v3 q = stone(p); return (1.0f - torn(p)) * sat(0.9f * step01(0.02f, 0.22f, gn(p * 2.2f, 90)) * step01(0.10f, -0.10f, q.y) + 0.04f); }        // 蚀坑在肩膀底下背雨的地方
static const float FILM = 0.6f;
static const float PITS = 0.75f;
#define OWN_SKIN
#include "limestone.hpp"
static float skin(v3 p) { return rock_skin(p); }
// 后头就是山崖，两样石头一个颜色会长到一起：板面往下，沿着正面看过去的轮廓压黑一圈（宽处十公分，窄处三四公分，再慢慢退掉），比后头的崖还黑，看着就是一道缝
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = rock_paint(p, n, flow, ao, cave, edge);
	float in = whole(stone(V(p.x, p.y, -0.42f)));                                                // 离轮廓多远，负的是里头
	float w = 1.0f - 0.50f * clampf((p.x + 0.10f) / 0.62f, -1.0f, 1.0f) * step01(0.10f, 0.45f, p.y);                    // 光从右后头来：左边、底下的缝宽，右边细
	float rim = step01(-0.130f * w, -0.052f * w, in + 0.042f * w * gn(p * 5.0f, 241)) * step01(1.38f, 1.14f, p.y);
	rim = std::fmax(rim, step01(-0.55f, -0.85f, p.z));
	c.alb = c.alb * mix(1.0f, 0.06f, rim); c.alb = V(std::fmax(c.alb.x, 0.018f), std::fmax(c.alb.y, 0.018f), std::fmax(c.alb.z, 0.018f));
	c.rough = mix(c.rough, 0.86f, rim); c.damp *= 1.0f - 0.6f * rim;                              // 黑的地方别再挂一道水光
	return c;
}
#include "kernels.hpp"
