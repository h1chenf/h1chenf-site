// 砸进泥里的石头：从上头崖上刚掉下来不久，方方的一大块，一个角朝下扎进泥里；泥往左前翻起来一道沿，裂成几瓣，右后留着一道擦过去的槽。
// 右下角磕掉了一大块，就躺在边上抵着它。影子是左高右低的一大块：左头翘着，右上让一道斜的断面整个削掉，一级一级往右下去，右头是一截陡的断口，右脚边一块碎的。
// 别做成竖着的一片（像碑），也别四面匀称（涂黑了是个六角螺帽）；右头别收成尖，斜面上别留圆窝，尖嘴加一个圆窝就是一颗鱼头。
#include "core.hpp"
static const box BOX = {{-1.30f, -0.22f, -0.86f}, {1.32f, 1.16f, 0.90f}};
#include "erode.hpp"

// 石头自己的坐标：一块方方的、顺着节理断下来的石头，长的那头朝上
static const plane H[] = {
	side(1.0f, 0.05f, 0.06f, 0.410f), side(-1.0f, 0.10f, 0.08f, 0.430f), side(0.10f, 1.0f, -0.05f, 0.400f), side(0.02f, -1.0f, 0.06f, 0.430f),
	side(-0.06f, 0.10f, 1.0f, 0.350f), side(0.10f, 0.02f, -1.0f, 0.360f),
	side(0.62f, 0.78f, 0.16f, 0.520f), side(-0.74f, 0.50f, 0.45f, 0.520f), side(0.80f, -0.52f, 0.34f, 0.410f), side(-0.50f, -0.80f, -0.10f, 0.600f), side(0.30f, 0.66f, -0.72f, 0.520f),
};
static const float WIDE = 1.32f;                                                           // 横着拉长三成
static inline v3 stone(v3 p) { return into(V((p.x - 0.020f) / WIDE, p.y - 0.400f, p.z + 0.020f), 0.42f, 0.24f, 0.720f); }
static inline float lie0(v3 q) { return q.y + 0.10f * q.x - 0.06f * q.z + 0.014f * gn(q * 2.1f, 71); }
static float rock(v3 q) {
	v3 w = q + V(gn(q * 1.7f, 1), 0.6f * gn(q * 1.7f + V(31, 0, 0), 2), gn(q * 1.7f + V(0, 47, 0), 3)) * 0.055f;
	float rim, d = hull(w, H, 11, 0.030f, &rim);
	if (d > 0.35f || d < -0.40f) return d;
	d -= 0.026f * strata(lie0(q), q, 0.170f, 21, 0.70f, 0.14f) + 0.009f * strata(lie0(q) + 0.02f, q, 0.052f, 22, 0.40f);
	d += 0.028f * facets(q, 0.34f, 23) + 0.010f * facets(q + V(3, 0, 0), 0.12f, 24);
	return d;
}
// 泥：砸出来的坑，左前方拱起来一道沿，里头陡、外头缓，雨泡软了往下坐；顺着推的方向起了几道褶，绷开三道口子。右后是擦过来的一道槽
struct gash { float ang, wide, deep; };
static const gash GASH[] = {{2.05f, 0.052f, 1.00f}, {2.86f, 0.034f, 0.80f}, {3.62f, 0.060f, 0.70f}};
static float mud(v3 p) {
	float x = (p.x + 0.02f) / 1.24f, z = p.z - 0.02f, a = std::atan2(z, x), r = std::sqrt(x * x + z * z * 1.15f);
	if (a < -1.2f) a += 6.2831853f;
	float push = 0.5f + 0.5f * std::cos(a - 2.70f);                                            // 往左前推
	float wav = gn(V(std::cos(a) * 1.7f, std::sin(a) * 1.7f, 0.5f), 51), wav2 = gn(V(std::cos(a) * 4.3f, std::sin(a) * 4.3f, 1.5f), 57);
	float lip = 0.012f + 0.170f * std::pow(push, 2.2f) * (1.0f + 0.45f * wav + 0.30f * wav2);  // 沿有多高
	float at = 0.45f + 0.12f * push + 0.090f * wav + 0.035f * wav2;
	float out = 0.17f + 0.20f * push + 0.10f * wav2;                                           // 外头那一面铺多宽
	float h = r < at ? step01(at - 0.13f, at - 0.01f, r) : std::exp(-sqr((r - at) / out) * 2.2f);
	h += 0.10f * std::sin((r - at) * 58.0f + 5.0f * gn(p * V(3.0f, 0, 3.0f), 58)) * step01(at, at + 0.05f, r) * step01(at + 0.30f, at + 0.10f, r) * push;
	for (const gash& g : GASH) {
		float w = std::fabs(a - g.ang + 0.10f * gn(V(r * 6.0f, g.ang, 0.5f), 52) + 0.03f * gn(V(r * 21.0f, g.ang, 0.5f), 53)) * r;
		h *= 1.0f - g.deep * 0.80f * step01(g.wide * step01(at + 0.24f, at - 0.05f, r) + 0.004f, 0.0f, w);
	}
	float y = -0.040f + lip * h;
	y -= 0.075f * step01(0.10f, 0.40f, x) * step01(0.95f, 0.70f, x) * bell(z + 0.45f * x, 0.17f);        // 擦出来的槽
	y += 0.016f * gn(p * V(5.0f, 0, 5.0f), 54) + 0.009f * gn(p * V(14.0f, 0, 14.0f), 55) + 0.012f * push * h * facets(p, 0.10f, 59);
	y -= 0.080f * step01(0.72f, 1.05f, std::sqrt(x * x * 0.86f + z * z * 1.6f) + 0.16f * gn(p * V(2.0f, 0, 2.0f), 56));
	return (p.y - y) * 0.70f;
}
struct lump { v3 at, r; float yaw, pitch, roll; };
static const lump L[] = {
	{{ 0.900f, 0.070f, 0.170f}, {0.210f, 0.112f, 0.155f},  0.55f,  0.12f, -0.30f},          // 磕下来的那一大块
	{{ 1.130f, 0.004f, 0.330f}, {0.060f, 0.042f, 0.052f}, -0.30f,  0.10f,  0.25f},
	{{-1.080f, 0.000f, 0.300f}, {0.044f, 0.030f, 0.038f},  0.70f,  0.20f,  0.10f},
};
static float chunks(v3 p) {
	float d = 9.0f;
	for (int i = 0; i < 3; i++) {
		if (len(p - L[i].at) > 0.45f) continue;
		v3 g = into(p - L[i].at, L[i].yaw, L[i].pitch, L[i].roll);
		float h = brick(g, L[i].r, 0.008f);
		if (h < 0.12f) {
			h = smax(h, dot(norm(V(0.72f, 0.66f, 0.20f - 0.3f * i)), g) - 0.92f * L[i].r.x, 0.008f);
			h += 0.30f * L[i].r.y * facets(g + V(i * 2.3f, 0, 0), L[i].r.x * 1.1f, 65 + i) + 0.10f * L[i].r.y * facets(g, L[i].r.x * 0.4f, 85 + i) - 0.10f * L[i].r.y * strata(g.y + 3.0f * i, g, 0.052f, 95 + i, 0.3f);
		}
		d = std::fmin(d, h);
	}
	return d;
}
// 右上整个削掉的那一角：一道斜面，从左头的顶上一路溜到右边，带几级坎。坎都朝右下，接得着光；朝左的坎是一道黑窝
static const v3 CUT_N = norm(V(0.50f, 0.82f, 0.28f)), END_N = norm(V(0.94f, 0.22f, 0.26f));
static float cut(v3 p) {
	v3 q = p - V(0.020f, 0.400f, -0.020f);
	float along = q.x * 0.82f - q.y * 0.50f + 0.22f * q.z;                               // 顺着坡往下走多远
	along += 0.050f * gn(p * 3.1f, 25) + 0.018f * facets(p, 0.09f, 29);
	static const float AT[] = {-0.60f, -0.190f, 0.075f, 0.345f, 0.90f}, HIGH[] = {0.030f, 0.052f, 0.034f, 0.046f};
	int k = 0; while (k < 3 && along > AT[k + 1]) k++;
	float up = HIGH[k] * sat((along - AT[k]) / (AT[k + 1] - AT[k]));                       // 每一级往外翘着走，到头断下去
	float d = dot(CUT_N, q) - 0.246f - up + 0.022f * facets(p, 0.40f, 26) + 0.007f * facets(p, 0.13f, 27);
	return smax(d, dot(END_N, q) - 0.560f + 0.034f * facets(p, 0.22f, 31) + 0.010f * facets(p, 0.07f, 32), 0.004f);      // 右头那截陡的断口
}
static float block(v3 p) {
	v3 q = stone(p); float d = rock(q) * 0.86f;
	if (d > 0.30f) return d;
	// 朝镜头那面上半截脱掉了一层皮，留一道斜的坎
	float line = q.y + 0.42f * q.x - 0.010f + 0.040f * gn(q * V(4.0f, 4.0f, 0.5f), 33) + 0.022f * facets(q, 0.12f, 34);
	d = smax(d, std::fmin(line, q.z - 0.262f + 0.012f * facets(q, 0.20f, 35)), 0.003f);
	return smax(d, cut(p), 0.004f);
}
static float rocks(v3 p) { return std::fmin(block(p), chunks(p)); }
static float base(v3 p) { return smin(rocks(p), mud(p), 0.012f); }
static bool is_mud(v3 p) { return p.y < 0.40f && mud(p) < rocks(p) - 0.002f; }
static float lie(v3 p) { return lie0(stone(p)) + 1.0f; }
// 朝右上那一面是刚从崖上脱下来的，还没长黑、没长苔
// 磕下来的那几块也是新的：老磕碰别往上敲，敲两个窝就成了一个骷髅头
static float torn(v3 p) {
	if (is_mud(p)) return 0.0f;
	if (chunks(p) < block(p)) return 0.90f;
	v3 q = stone(p);
	return std::fmax(step01(0.36f, 0.48f, dot(norm(V(1.0f, 0.06f, 0.05f)), q) + 0.16f) * step01(-0.30f, -0.20f, q.y), step01(0.040f, 0.018f, std::fabs(cut(p))));
}
static float gutter(v3 p) { return 0.0f; }
extern "C" void prepare() {
	if (form_only(base)) return;
	wear w;
	w.seed = 8; w.fin = 0.016f; w.old = 240; w.old_hi = 0.060f;
	w.chips = 170; w.chip_hi = 0.034f; w.chip_any = 0.35f; w.crumb = 0.0030f;        // 新断面是整片的平面加一层一层的坎，敲多了就成一窝一窝的坑
	w.foot = 0.16f;
	weather(base, lie, torn, gutter, w);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { return lie(p); }
static float fresh(v3 p) { return 0.8f * torn(p); }
static const crack CRACK[] = {
	{norm(V(0.40f, 0.86f, 0.30f)), 0.46f, 0.030f, 1.0f, 141},
	{norm(V(-0.80f, 0.52f, 0.30f)), 0.10f, 0.026f, 0.8f, 151},
};
static const seam SEAM[] = {{1.200f, 0.013f, 0.014f, 171}};                              // 就左上一道。右下再来一道，就是鱼的嘴
static const float LOW = 0.11f;
#define FOOT(p) ((p).y - 0.03f)
static const inkline INK[] = {{1, 0.0f, 0.0f, 0.0f, 0.0f, 1}};
static float crown(v3 p) { v3 q = stone(p); return (1.0f - torn(p)) * step01(0.10f, 0.46f, q.y) * 0.9f; }                // 从前朝天的那头还黑着，现在歪到一边去了
static float sore(v3 p) { v3 q = stone(p); return (1.0f - torn(p)) * sat(0.9f * step01(0.02f, 0.22f, gn(p * 2.4f, 90)) * step01(0.05f, -0.15f, q.x + 0.4f * q.y) + 0.04f); }        // 蚀坑只留在背着断面的那一头
static const float FILM = 0.4f;
static const float PITS = 0.75f;
#define DENT 0.35f
#define DRYCUT 1.0f
#define OWN_SKIN
#include "limestone.hpp"
#include "mud.hpp"
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.04f || d < -0.04f) return d;
	if (!is_mud(p)) return rock_skin(p);
	float a = std::atan2(p.z, p.x), r = std::sqrt(p.x * p.x + p.z * p.z);
	return mud_skin(p, d) + 0.0024f * gn(V(a * 34.0f, r * 7.0f, p.y * 30.0f), 302) * step01(0.38f, 0.46f, r);      // 翻起来那道沿上有一道道蹭出来的印子
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	if (is_mud(p)) return mud_paint(p, n, flow, cave, edge);
	Paint c = rock_paint(p, n, flow, ao, cave, edge);
	float t = torn(p);
	c.alb = c.alb * (1.0f - 0.36f * t) * mix(1.0f, 0.80f, step01(0.32f, 0.48f, dot(n, V(0.45f, 0.55f, -0.70f))) * step01(0.02f, 0.08f, p.y));                                                  // 新断面朝着光，不压一压就是一片白
	return c;
}
#include "kernels.hpp"
